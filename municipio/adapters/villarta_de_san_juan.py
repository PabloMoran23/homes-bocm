"""Official Villarta de San Juan planning inventory and notice sources."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://villartadesanjuan.sedelectronica.es/board/"
ARCHIVE_URL = "https://villartadesanjuan.es/tablon-anuncios"
PLAN_URL = "https://villartadesanjuan.es/ayuntamiento/administraci%C3%B3n-y-gesti%C3%B3n/normativa/ordenanzas-urban%C3%ADsticas"
PLAN_DOCUMENT_URL = "https://ayuntamientodevillartadesanjuan.es/wp-content/uploads/2026/04/05_Normativa_Urbanistica.pdf"
USER_AGENT = "homes-municipio-villarta-de-san-juan/1.0"
MAX_ARCHIVE_PAGES = 20
PAGE_SIZE = 5


def _iso_date(value: str) -> str | None:
    value = " ".join(value.split())
    for fmt in ("%d %B %Y", "%d %b %Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
              "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
              "octubre": 10, "noviembre": 11, "diciembre": 12}
    match = re.search(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", value.lower())
    if not match:
        match = re.search(r"(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})", value.lower())
    if match and match.group(2) in months:
        try:
            return date(int(match.group(3)), months[match.group(2)], int(match.group(1))).isoformat()
        except ValueError:
            return None
    return None


class _ArchiveParser(HTMLParser):
    """Small stdlib parser for Joomla category archive records."""
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.depth = 0
        self.root_tag: str | None = None
        self.current: dict[str, Any] | None = None
        self.capture: str | None = None
        self.capture_depth = 0
        self.parts: list[str] = []
        self.records: list[dict[str, Any]] = []
        self.links: list[tuple[str, str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_d = dict(attrs)
        classes = set((attrs_d.get("class") or "").split())
        if tag in {"article"} or (tag == "div" and classes.intersection({"item", "blog-item"}) and self.current is None):
            self.current = {"title": "", "url": "", "date": None, "description": "", "attachments": []}
            self.depth = 1
            self.root_tag = tag
        elif self.current is not None:
            self.depth += 1
        if tag == "a" and attrs_d.get("href"):
            href = urljoin(self.base_url, attrs_d["href"] or "")
            text = ""
            self.links.append((href, text, "a"))
            if self.current is not None:
                # The record title link is identified by its heading/title class.
                if classes.intersection({"item-title", "readmore", "btn"}) or "itemid" not in href:
                    if not self.current["url"]:
                        self.current["url"] = href
                if urlparse(href).hostname in {"villartadesanjuan.es", "www.villartadesanjuan.es"}:
                    self.current["attachments"].append({"url": href, "titulo": ""})
        if self.current is not None and tag in {"time", "dd", "p", "h2", "h3", "h4", "span", "div"}:
            cls = set((attrs_d.get("class") or "").split())
            if tag in {"h2", "h3", "h4"} or cls.intersection({"published", "created", "item-date", "category-desc"}):
                self.capture = "date" if cls.intersection({"published", "created", "item-date"}) else "title" if tag in {"h2", "h3", "h4"} else None
                self.capture_depth = self.depth
                self.parts = []
            elif tag == "p" and not self.current["description"]:
                self.capture = "description"
                self.capture_depth = self.depth
                self.parts = []

    def handle_data(self, data: str) -> None:
        if self.current is not None and self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.current is None:
            return
        if self.capture and tag in {"time", "dd", "p", "h2", "h3", "h4", "span", "div"}:
            text = " ".join("".join(self.parts).split())
            if self.capture == "title" and text and not self.current["title"]:
                self.current["title"] = text
            elif self.capture == "date" and text:
                self.current["date"] = _iso_date(text)
            elif self.capture == "description" and text:
                self.current["description"] = text
            self.capture = None
        if tag == self.root_tag and self.current is not None:
            self._finish()
        elif self.current is not None:
            self.depth -= 1

    def _finish(self) -> None:
        if self.current and self.current.get("title") and self.current.get("url"):
            rec = self.current
            extensions = (".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".ods", ".zip", ".jpg", ".png")
            rec["attachments"] = list({x["url"]: x for x in rec["attachments"]
                                        if x["url"] != rec["url"] and
                                        (urlparse(x["url"]).path.lower().endswith(extensions)
                                         or "/images/" in urlparse(x["url"]).path.lower())}.values())
            self.records.append(rec)
        self.current = None
        self.depth = 0
        self.root_tag = None


def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse all archive entries and the explicit Joomla next-page links."""
    parser = _ArchiveParser(page_url)
    parser.feed(page)
    rows: dict[str, dict[str, Any]] = {}
    for item in parser.records:
        item_url = item["url"].split("#", 1)[0]
        if urlparse(item_url).hostname not in {"villartadesanjuan.es", "www.villartadesanjuan.es"}:
            continue
        key = "villarta-web-" + hashlib.sha256(item_url.encode()).hexdigest()[:20]
        rows[key] = {
            "id": key, "fuente": "web_municipal", "url": item_url,
            "titulo": item["title"], "fecha_publicacion": item["date"],
            "descripcion": item["description"], "adjuntos": item["attachments"],
        }
    next_urls: list[str] = []
    for href, _, _ in parser.links:
        if urlparse(href).hostname not in {"villartadesanjuan.es", "www.villartadesanjuan.es"}:
            continue
        qs = parse_qs(urlparse(href).query)
        if "start" in qs:
            next_urls.append(href)
    return list(rows.values()), list(dict.fromkeys(next_urls))


def _fetch(url: str, timeout: float = 25) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "es-ES,es;q=0.9"})
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status} for {url}")
        return response.read(4_000_001).decode(response.headers.get_content_charset() or "utf-8", "replace")


class VillartaDeSanJuanAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.villartadesanjuan.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board_result = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        collected = {row["id"]: row for row in board_result.anuncios}
        visited: set[str] = set()
        truncated = board_result.truncated
        next_url = ARCHIVE_URL
        try:
            for _ in range(MAX_ARCHIVE_PAGES):
                if next_url in visited:
                    truncated = True
                    break
                visited.add(next_url)
                html = _fetch(next_url)
                rows, links = parse_archive_page(html, next_url)
                if not rows:
                    raise ValueError(f"No se pudieron confirmar entradas del archivo en {next_url}")
                for row in rows:
                    collected.setdefault(row["id"], row)
                candidates = [u for u in links if u not in visited]
                if not candidates:
                    break
                # Joomla pagination emits every page number; follow the lowest
                # start offset greater than this page to visit the complete archive.
                current = int((parse_qs(urlparse(next_url).query).get("start") or ["0"])[0])
                following = sorted((u for u in candidates if int((parse_qs(urlparse(u).query).get("start") or ["0"])[0]) > current),
                                   key=lambda u: int((parse_qs(urlparse(u).query).get("start") or ["0"])[0]))
                if not following:
                    break
                next_url = following[0]
            else:
                truncated = True
        except (HTTPError, URLError, OSError, UnicodeError, ValueError):
            truncated = True
        # Do not mark the archive complete if navigation indicated pages but a
        # repeated URL or page cap stopped traversal.
        return BoardResult(board_url=board_url, anuncios=list(collected.values()),
                           clicks=board_result.clicks + len(visited), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The official PDF states definitive approval on 2025-10-01. It carries
        # no georeferenced project geometry.
        row = {"id": "villarta-plan-ordenacion-municipal", "municipio": "Villarta de San Juan",
               "codigo_ine": "13097", "titulo": "Plan de Ordenación Municipal (texto refundido)",
               "tipo": "planeamiento_urbanistico", "fecha": None, "fecha_publicacion": None,
               "fecha_aprob": "2025-10-01", "url": PLAN_URL, "url_documento": PLAN_DOCUMENT_URL, "source": "ayuntamiento",
               "origen": "inventario_planeamiento_municipal", "publication_ready": False,
               "geometry": None, "geometry_status": "El documento municipal no aporta geometría georreferenciada verificable"}
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
