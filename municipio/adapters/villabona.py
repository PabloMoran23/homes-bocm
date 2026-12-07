"""Read the official Villabona notice mirror and its municipal board page."""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib3
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BASE = "https://www.villabona.eus"
NOTICE_PAGES = (
    "https://www.villabona.eus/es/anuncios",
    "https://www.villabona.eus/es/tablon-de-anuncios",
    "https://www.villabona.eus/es/ofertas-empleo",
    "https://www.villabona.eus/es/subvenciones",
)
MAX_PAGES_PER_SOURCE = 100
DATE_RE = re.compile(r"(?<!\d)(\d{1,2})[./·-](\d{1,2})[./·-](\d{4})(?!\d)")


def _plain(node: Any) -> str:
    return " ".join(node.stripped_strings) if node else ""


def _canonical(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def _dates(text: str) -> list[str]:
    values = []
    for match in DATE_RE.finditer(text):
        day, month, year = (int(value) for value in match.groups())
        try:
            from datetime import date
            values.append(date(year, month, day).isoformat())
        except ValueError:
            continue
    return values


def parse_notice_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all notice cards from a municipal page and its next-page link."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    articles = soup.select(".journal-content-article")
    for article in articles:
        heading = article.find(["h1", "h2"])
        if not heading:
            continue
        for card in article.select(".destacado_relacionados"):
            title = _plain(card.find(["h3", "h4"]))
            description = _plain(card.select_one(".descripcion"))
            attachments = []
            for link in card.select("a[href]"):
                href = urljoin(page_url, link.get("href", ""))
                if urlsplit(href).scheme in {"http", "https"}:
                    attachments.append({"titulo": _plain(link), "url": _canonical(href)})
            if not title and not description and not attachments:
                continue
            material = "|".join([*(item["url"] for item in attachments)] or
                                  [_canonical(page_url), title, description])
            rec: dict[str, Any] = {
                "id": "villabona-notice-" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:24],
                "fuente": "villabona_web",
                "titulo": title or (attachments[0]["titulo"] if attachments else "Anuncio municipal"),
                "url": _canonical(page_url),
                "url_fuente": _canonical(page_url),
                "descripcion": description,
                "adjuntos": attachments,
            }
            records.append(rec)

        # Employment and subsidy pages also expose official notice lists as
        # tables, including active and finalized subsidy rows.
        if not article.select(".destacado_relacionados"):
            for table in article.select("table"):
                heading_text = _plain(article.find(["h1", "h2"]))
                column_heading = _plain(table.find("th"))
                category = heading_text if column_heading.upper() == "PLAZO" else (column_heading or heading_text)
                for row in table.select("tbody tr"):
                    cells = row.find_all("td", recursive=False)
                    links = []
                    for link in row.select("a[href]"):
                        href = urljoin(page_url, link.get("href", ""))
                        if urlsplit(href).scheme in {"http", "https"}:
                            links.append({"titulo": _plain(link), "url": _canonical(href)})
                    is_subsidy = bool(re.search(r"subvencion|dirulaguntza", heading_text, re.I))
                    if len(cells) > 1 and is_subsidy:
                        title = _plain(cells[1])
                    else:
                        title = " · ".join(item["titulo"] for item in links) or _plain(row)
                    if not title:
                        continue
                    material = "|".join([*(item["url"] for item in links)] or
                                          [_canonical(page_url), category, title])
                    record = {
                        "id": "villabona-notice-" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:24],
                        "fuente": "villabona_web",
                        "titulo": title,
                        "categoria": category,
                        "descripcion": _plain(row),
                        "url": _canonical(page_url),
                        "url_fuente": _canonical(page_url),
                        "adjuntos": links,
                    }
                    dates = _dates(_plain(cells[0])) if is_subsidy and cells else []
                    if dates:
                        record["plazo_inicio"] = dates[0]
                    if len(dates) > 1:
                        record["plazo_fin"] = dates[1]
                    records.append(record)

    next_url = None
    for link in soup.select("a[href]"):
        label = _plain(link).strip().lower()
        rel = {str(item).lower() for item in (link.get("rel") or [])}
        if label in {"siguiente", "next", "hurrengoa", "»", "›"} or "next" in rel:
            href = urljoin(page_url, link["href"])
            if urlsplit(href).hostname == "www.villabona.eus":
                next_url = href
                break
    return records, next_url


class VillabonaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; project feeds are unavailable pending research."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read the municipal notices, employment and subsidy lists."""
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-villabona/1.0"})
        by_id: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        pages_visited: list[str] = []
        for source in NOTICE_PAGES:
            current: str | None = source
            seen: set[str] = set()
            for _ in range(MAX_PAGES_PER_SOURCE):
                if not current:
                    break
                current = urljoin(board_url, current)
                canonical = _canonical(current)
                # Keep pagination parameters in the traversal key; the
                # canonical URL used in record IDs deliberately drops them.
                if current in seen:
                    truncated = True
                    break
                seen.add(current)
                try:
                    response = session.get(current, timeout=30, verify=False)
                    response.raise_for_status()
                except requests.RequestException:
                    truncated = True
                    break
                pages_visited.append(current)
                evidence_dir = self.config.get("evidence_dir")
                if evidence_dir:
                    evidence = Path(str(evidence_dir))
                    evidence.mkdir(parents=True, exist_ok=True)
                    name = hashlib.sha256(current.encode("utf-8")).hexdigest()[:16] + ".html"
                    (evidence / name).write_text(response.text, encoding="utf-8")
                rows, next_page = parse_notice_page(response.text, canonical)
                for row in rows:
                    by_id.setdefault(row["id"], row)
                clicks += 1
                if not next_page:
                    break
                current = next_page
                time.sleep(0.2)
            else:
                truncated = True
        for row in by_id.values():
            row["paginas_fuente"] = [url for url in pages_visited if _canonical(url) == row["url"]]
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)
