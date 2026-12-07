"""Read Monfero's official electronic notice board and its public archive."""

from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://sede.monfero.es/sxc/es/informacion/tablon/index.html"
LEGACY_BOARD_URL = "https://www.concellodemonfero.com/taboeiro/"
ARCHIVE_START = "01/01/1900"
ARCHIVE_END = "31/12/2099"
USER_AGENT = "homes-municipio-anuncios/1.0"
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_EXPEDIENTE = re.compile(r"\bEXP(?:EDIENTE)?\s*:\s*(.+)", re.I)


def _iso_date(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    try:
        day, month, year = (int(part) for part in match.groups())
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_list_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse all notice cards and exposed numeric page links from the official list."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for card in soup.select("div.noticia"):
        link = card.select_one('h3 a[href*="/informacion/tablon/"]')
        if not link:
            continue
        href = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(href)
        if parsed.scheme != "https" or parsed.hostname != "sede.monfero.es":
            continue
        date_node = card.select_one(".fecha")
        paragraphs = card.find_all("p", recursive=False)
        title_node = next((p for p in paragraphs if "fecha" not in p.get("class", [])), None)
        title = title_node.get_text(" ", strip=True) if title_node else ""
        category = link.get_text(" ", strip=True)
        if not title:
            continue
        relative_id = parsed.path.rsplit("/", 1)[-1]
        rows.append({
            "id": "monfero-sede-" + relative_id.rsplit(".", 1)[0].lower(),
            "fuente": "sede_monfero",
            "url": href,
            "titulo": title,
            "categoria": category or None,
            "fecha_publicacion": _iso_date(date_node.get_text(" ", strip=True)) if date_node else None,
        })

    pages = []
    # The Diputación template uses an unclassed <nav> with a pagination UL.
    for link in soup.select('a[href*="page="]'):
        pages.append(urljoin(page_url, link["href"]))
    return rows, list(dict.fromkeys(pages))


def parse_detail(page: str, detail_url: str) -> dict[str, Any]:
    """Extract source metadata and all linked attachments from a notice page."""
    soup = BeautifulSoup(page, "html.parser")
    article = soup.select_one(".article")
    out: dict[str, Any] = {"url": detail_url}
    if not article:
        return out
    content = article.select_one("contenido")
    paragraphs = [p.get_text(" ", strip=True) for p in content.select("p")] if content else []
    if not paragraphs and content:
        paragraphs = [content.get_text(" ", strip=True)]
    descriptions = []
    for paragraph in paragraphs:
        match = _EXPEDIENTE.fullmatch(paragraph)
        if match:
            out["expediente"] = match.group(1).strip()
        elif paragraph:
            descriptions.append(paragraph)
    body_text = " ".join(descriptions)
    if body_text:
        out["descripcion"] = body_text
    attachments: list[dict[str, str]] = []
    for link in article.select("a[href]"):
        href = urljoin(detail_url, link["href"])
        parsed = urlparse(href)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "sede.monfero.es":
            continue
        if "/recursos/downloads/Tablon/" not in parsed.path:
            continue
        filename = link.get("title") or link.get_text(" ", strip=True)
        attachments.append({"titulo": filename.strip(), "url": href})
    if attachments:
        out["adjuntos"] = attachments
        out["archivo"] = attachments[0]["titulo"]
    return out


class MonferoAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the Diputación de A Coruña platform's dedicated Monfero board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.timeout = float(self.config.get("timeout", 45))
        self.delay_s = float(self.config.get("request_delay_s", 0.05))
        self.probe_legacy_archive = self.config.get("probe_legacy_archive", True) is True
        self.evidence_dir = Path(self.config.get("evidence_dir", "evidence"))

    def _save_page(self, name: str, page: str) -> None:
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        (self.evidence_dir / name).write_text(page, encoding="utf-8")

    def _get(self, session: requests.Session, url: str) -> str:
        response = session.get(url, timeout=self.timeout, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        return response.text

    def _detail(self, session: requests.Session, row: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        if self.delay_s:
            time.sleep(self.delay_s)
        page = self._get(session, row["url"])
        return page, parse_detail(page, row["url"])

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"URL de tablón no reconocida: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        truncated = False
        visited: list[str] = []
        rows: dict[str, dict[str, Any]] = {}

        first = self._get(session, BOARD_URL)
        self._save_page("board_page_1.html", first)
        visited.append(BOARD_URL)
        parsed_rows, page_urls = parse_list_page(first, BOARD_URL)
        for row in parsed_rows:
            rows.setdefault(row["id"], row)
        if not parsed_rows:
            raise RuntimeError("La lista oficial no contiene tarjetas de tablón reconocibles")

        # A previous municipal site exposed a separate /taboeiro/ archive. Keep
        # this documented source under observation; its index currently fails TLS
        # validation/access, while the current official sede archive remains usable.
        legacy_gap: str | None = None
        if self.probe_legacy_archive:
            try:
                legacy_response = session.get(LEGACY_BOARD_URL, timeout=self.timeout,
                                             headers={"User-Agent": USER_AGENT})
                legacy_response.raise_for_status()
                legacy_rows, _ = parse_list_page(legacy_response.text, LEGACY_BOARD_URL)
                if legacy_rows:
                    for row in legacy_rows:
                        rows.setdefault(row["id"], row)
                    visited.append(LEGACY_BOARD_URL)
                else:
                    legacy_gap = "La URL oficial antigua no contiene un listado reconocible"
                    truncated = True
            except Exception as exc:
                legacy_gap = f"{type(exc).__name__}: {exc}"[:300]
                truncated = True

        # Walk every page advertised by the board (currently ten pages / 100 recent entries).
        for page_url in page_urls:
            if page_url == BOARD_URL or urlparse(page_url).query == "page=1":
                continue
            try:
                page = self._get(session, page_url)
            except Exception:
                truncated = True
                continue
            visited.append(page_url)
            page_number = urlparse(page_url).query.split("page=", 1)[-1]
            self._save_page(f"board_page_{page_number}.html", page)
            page_rows, _ = parse_list_page(page, page_url)
            if not page_rows:
                truncated = True
                continue
            for row in page_rows:
                rows.setdefault(row["id"], row)

        # The platform states that the default view shows only the latest 100.
        # Its public date search returns the full matching archive in one response.
        try:
            response = session.post(
                BOARD_URL,
                data={"query": "", "search": "search", "startDate": ARCHIVE_START, "endDate": ARCHIVE_END},
                timeout=self.timeout,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            archive = response.text
            self._save_page("board_archive_search.html", archive)
            visited.append(BOARD_URL + " [date search 1900-2099]")
            archive_rows, _ = parse_list_page(archive, BOARD_URL)
            if not archive_rows:
                truncated = True
            for row in archive_rows:
                rows.setdefault(row["id"], row)
            if "Se muestran los 100 anuncios más recientes" in archive and len(archive_rows) <= 100:
                truncated = True
        except Exception:
            truncated = True

        # Fetch each official notice page for its expediente, description and files.
        # Each worker owns a session; results are merged in source order for determinism.
        ordered = list(rows.values())
        details: dict[str, dict[str, Any]] = {}
        failed: set[str] = set()

        def fetch_one(row: dict[str, Any]) -> tuple[str, dict[str, Any]]:
            with requests.Session() as detail_session:
                detail_session.headers.update({"User-Agent": USER_AGENT})
                return self._detail(detail_session, row)

        with ThreadPoolExecutor(max_workers=8) as pool:
            future_rows = {pool.submit(fetch_one, row): row for row in ordered}
            for future in as_completed(future_rows):
                row = future_rows[future]
                try:
                    page, detail = future.result()
                    details[row["id"]] = detail
                    if self.evidence_dir:
                        evidence_name = hashlib.sha1(row["url"].encode()).hexdigest() + ".html"
                        (self.evidence_dir / "detail").mkdir(parents=True, exist_ok=True)
                        (self.evidence_dir / "detail" / evidence_name).write_text(page, encoding="utf-8")
                except Exception:
                    failed.add(row["id"])

        for row in ordered:
            detail = details.get(row["id"])
            if detail:
                row.update({key: value for key, value in detail.items() if key != "url"})
            elif row["id"] in failed:
                row["detalle_inaccesible"] = True
        if failed:
            truncated = True

        if self.evidence_dir:
            self.evidence_dir.mkdir(parents=True, exist_ok=True)
            (self.evidence_dir / "pages_visited.json").write_text(
                json.dumps({"board_url": BOARD_URL, "pages": visited, "details": len(details),
                            "detail_failures": sorted(failed), "rows": len(ordered),
                            "legacy_board_url": LEGACY_BOARD_URL, "legacy_gap": legacy_gap},
                           ensure_ascii=False, indent=2), encoding="utf-8"
            )
        return BoardResult(board_url=BOARD_URL, anuncios=ordered, clicks=len(visited) - 1,
                           truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"rows": 0, "status": "disabled"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
