"""Public notice-board readers for Ramirás (Eidolocal + municipal archive)."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SEDE_BOARD = "https://ramiras.sedelectronica.gal/board/"
MUNICIPAL_BANDOS = "https://www.concelloderamiras.gal/bandos/"
USER_AGENT = "homes-municipio-ramiras/1.0"
MAX_PAGES_PER_SOURCE = 50
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_PREVIEW_ID = re.compile(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", re.I)


def _clean(text: str) -> str:
    return " ".join(text.split())


def _iso_date(value: str) -> str | None:
    match = _DMY.fullmatch(_clean(value))
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _stable_id(source: str, identity: str) -> str:
    return "ramiras-" + hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]


def _dedupe_key(record: dict[str, Any]) -> str:
    description = re.sub(r"\W+", "", str(record.get("descripcion") or "").casefold())
    if len(description) >= 25:
        return "description:" + description
    title = re.sub(r"\W+", "", str(record.get("titulo") or "").casefold())
    identity = "|".join(str(record.get(key) or "") for key in ("fecha_publicacion", "expediente"))
    return "metadata:" + "|".join((title, identity))


def parse_sede_board(page: str, board_url: str = SEDE_BOARD) -> list[dict[str, Any]]:
    """Parse all rows in a public Eidolocal notice-board page."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        raise ValueError("Eidolocal response has no AdvertisementBoardListPanel")
    rows = []
    for tr in table.select("tbody tr"):
        cells = {}
        for td in tr.select("td[class]"):
            value = _clean(td.get_text(" ", strip=True))
            if value:
                cells[" ".join(td.get("class", []))] = value
        if not cells:
            continue
        link = tr.select_one("a.gIconLink[href]")
        title = _clean(link.get_text(" ", strip=True)) if link else cells.get("class_name", "")
        if not title:
            continue
        doc_url = urljoin(board_url, link["href"]) if link else board_url
        preview = _PREVIEW_ID.search(doc_url)
        document_id = preview.group(1).lower() if preview else None
        record: dict[str, Any] = {
            "id": _stable_id("eidolocal", document_id or doc_url),
            "fuente": "eidolocal",
            "url": doc_url,
            "source_url": board_url,
            "titulo": title,
        }
        field_map = {
            "class_folderCode": "expediente",
            "class_folderName": "procedimiento",
            "class_boardCategory": "categoria",
            "class_description": "descripcion",
        }
        for css, key in field_map.items():
            if cells.get(css):
                record[key] = cells[css]
        publication = _iso_date(cells.get("class_dateFrom", ""))
        if publication:
            record["fecha_publicacion"] = publication
        if document_id:
            record["documento_id"] = document_id
        filename = urlparse(doc_url).path.rsplit("/", 1)[-1]
        if filename and "." in filename:
            record["archivo"] = filename
        record["adjuntos"] = [{"titulo": title, "url": doc_url}]
        rows.append(record)
    return rows


def parse_municipal_bandos(page: str, page_url: str = MUNICIPAL_BANDOS) -> list[dict[str, Any]]:
    """Parse the municipality's complete exposed "Bandos e anuncios" page."""
    soup = BeautifulSoup(page, "html.parser")
    sections = soup.select(".section-content")
    if not any("BANDOS E ANUNCIOS" in _clean(s.get_text(" ", strip=True)).upper() for s in sections):
        raise ValueError("Municipal response has no Bandos e anuncios archive")
    rows = []
    for section in sections:
        headings = section.select("h1, h2, h3, h4")
        if len(_clean(section.get_text(" ", strip=True))) < 20:
            continue
        for heading in headings:
            title = _clean(heading.get_text(" ", strip=True))
            if not title or title.upper() == "BANDOS E ANUNCIOS":
                continue
            links = []
            for link in section.select("a[href]"):
                href = urljoin(page_url, link["href"])
                if urlparse(href).hostname != urlparse(page_url).hostname:
                    continue
                if "/wp-content/uploads/" not in urlparse(href).path:
                    continue
                links.append({
                    "titulo": _clean(link.get_text(" ", strip=True)),
                    "url": href,
                    "archivo": urlparse(href).path.rsplit("/", 1)[-1],
                })
            content = _clean(section.get_text(" ", strip=True))
            description = content[len(title):].strip() if content.startswith(title) else content
            canonical = links[0]["url"] if links else f"{page_url}#{hashlib.sha256(title.encode()).hexdigest()[:12]}"
            rows.append({
                "id": _stable_id("municipal-bandos", canonical),
                "fuente": "web_municipal_bandos",
                "url": page_url,
                "source_url": page_url,
                "titulo": title,
                "descripcion": description or None,
                "adjuntos": links,
            })
    return rows


def _next_page(page: str, current_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    for link in soup.select("a[rel~=next][href], a.next[href], a.page-numbers.next[href]"):
        href = urljoin(current_url, link["href"])
        if href != current_url:
            return href
    for link in soup.select("a[href]"):
        label = _clean(link.get_text(" ", strip=True)).lower()
        if label in {"next", "siguiente", "seguinte", "older posts", "entradas antiguas", "anterior"}:
            href = urljoin(current_url, link["href"])
            if href != current_url:
                return href
    return None


class RamirasAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Ramirás public boards; planning and licences are unverified."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.concelloderamiras.gal")

    def _fetch(self, url: str) -> str:
        injected: Callable[[str], str] | None = self.config.get("fetch")
        if injected:
            return injected(url)
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=float(self.config.get("timeout", 45))) as response:
            raw = response.read(4_000_001)
            if len(raw) > 4_000_000:
                raise ValueError(f"Source page too large: {url}")
            return raw.decode(response.headers.get_content_charset() or "utf-8", "replace")

    def _crawl(self, start_url: str, parser: Callable[[str, str], list[dict[str, Any]]]) -> tuple[list[dict[str, Any]], int, bool]:
        url = start_url
        seen_urls: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        while url and pages < MAX_PAGES_PER_SOURCE:
            if url in seen_urls:
                truncated = True
                break
            seen_urls.add(url)
            try:
                page = self._fetch(url)
                found = parser(page, url)
            except Exception:
                if pages == 0:
                    raise
                truncated = True
                break
            pages += 1
            for record in found:
                records.setdefault(record["id"], record)
            following = _next_page(page, url)
            if following and following in seen_urls:
                truncated = True
                break
            url = following
        if url and pages >= MAX_PAGES_PER_SOURCE:
            truncated = True
        return list(records.values()), pages, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        all_rows: dict[str, dict[str, Any]] = {}
        fingerprints: dict[str, str] = {}
        pages_total = 0
        truncated = False
        failures = []
        sources = (
            (board_url, parse_sede_board),
            (MUNICIPAL_BANDOS, parse_municipal_bandos),
        )
        successful_sources = 0
        for source_url, parser in sources:
            try:
                rows, pages, partial = self._crawl(source_url, parser)
                successful_sources += 1
                pages_total += pages
                truncated = truncated or partial
                for row in rows:
                    key = _dedupe_key(row)
                    prior_id = fingerprints.get(key)
                    if prior_id is None:
                        fingerprints[key] = row["id"]
                        all_rows[row["id"]] = row
                    else:
                        prior = all_rows[prior_id]
                        prior_links = {item.get("url") for item in prior.get("adjuntos", [])}
                        prior.setdefault("adjuntos", []).extend(
                            item for item in row.get("adjuntos", []) if item.get("url") not in prior_links
                        )
                        prior_sources = prior.setdefault("fuentes_adicionales", [])
                        source = {"fuente": row.get("fuente"), "url": row.get("source_url")}
                        if source not in prior_sources:
                            prior_sources.append(source)
            except Exception as exc:  # retain the other official source if one fails
                failures.append(f"{source_url}: {type(exc).__name__}: {exc}")
        if not successful_sources:
            raise URLError("; ".join(failures) or "No official notice sources could be read")
        if failures:
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(all_rows.values()),
            clicks=max(0, pages_total - successful_sources),
            truncated=truncated,
        )

    # Ramirás has no verified public planning feed or licence register. The
    # required portal interface still provides deterministic disabled outputs.
    def _write_empty(self, path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
