"""Lectores públicos para anuncios y planeamiento de Berrioplano/Berriobeiti."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sedeelectronica.berrioplano.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
RSS = "https://sedeelectronica.berrioplano.es/tablondeanuncios/tablon_rss.aspx"
URBANISM = "https://www.berrioplano.es/servicios/urbanismo/"
HOST = "sedeelectronica.berrioplano.es"
TOWN_HOST = "www.berrioplano.es"
DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _date(value: str) -> str | None:
    m = DATE.search(value or "")
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


def parse_listing(page: str, list_url: str) -> list[dict[str, Any]]:
    """Parse one official current/expired board listing without topic filters."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.gridview")
    if table is None:
        raise ValueError(f"Expected official notice list at {list_url}")
    records: dict[str, dict[str, Any]] = {}
    for row in table.select("tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        url = urljoin(list_url, link["href"])
        parsed = urlparse(url)
        if parsed.hostname != HOST or not parsed.path.endswith("/anuncio.aspx"):
            continue
        query = dict(re.findall(r"([^&=?]+)=([^&]*)", parsed.query))
        notice_id = query.get("id")
        if not notice_id or not notice_id.isdigit():
            continue
        cells = row.find_all("td", recursive=False)
        spans = row.select("span")
        date_text = spans[0].get_text(" ", strip=True) if spans else (cells[1].get_text(" ", strip=True) if len(cells) > 1 else "")
        title = cells[-1].get_text(" ", strip=True) if cells else ""
        if not title:
            title = link.get("title", "").strip()
        start, _, end = date_text.partition("-")
        rec = {
            "id": f"berrioplano-sedipualba-{notice_id}", "fuente": "sedipualba",
            "documento_id": notice_id, "url": url, "titulo": title,
            "fecha_publicacion": _date(start), "fecha_fin": _date(end),
            "listado_url": list_url,
        }
        records.setdefault(rec["id"], rec)
    return list(records.values())


def parse_detail(page: str, record: dict[str, Any], detail_url: str | None = None) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    title = soup.select_one("#contenido h2") or soup.select_one("h2")
    if title and title.get_text(" ", strip=True):
        record["titulo"] = title.get_text(" ", strip=True)
    content = soup.select_one("#contenido")
    text = content.get_text(" ", strip=True) if content else soup.get_text(" ", strip=True)
    record["descripcion"] = text
    record["url"] = detail_url or record["url"]
    code = re.search(r"C[oó]digo de anuncio:\s*(\w+)", text, re.I)
    if code:
        record["expediente"] = code.group(1)
    published = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+(\d{1,2}:\d{2}))?", text, re.I)
    if published:
        record["fecha_publicacion"] = _date(published.group(1))
        if published.group(2):
            record["hora_publicacion"] = published.group(2)
    attachments = []
    for a in soup.select('a[href*="documento.aspx"]'):
        href = urljoin(record["url"], a["href"])
        if urlparse(href).hostname == HOST:
            attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
    if attachments:
        record["adjuntos"] = attachments
    return record


class BerrioplanoAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture current and expired public announcements from the municipal board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.berrioplano.es")
        self.fetch = (config or {}).get("fetch") or self._fetch

    @staticmethod
    def _fetch(url: str) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-berrioplano/1.0"})
        with urllib.request.urlopen(req, timeout=40) as response:
            if urlparse(response.geturl()).hostname not in {HOST, TOWN_HOST}:
                raise ValueError("Unexpected official source redirect")
            data = response.read(4_000_001)
            if len(data) > 4_000_000:
                raise ValueError("Official page exceeds response limit")
            return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

    @staticmethod
    def parse_listing(page: str, list_url: str = BOARD) -> list[dict[str, Any]]:
        return parse_listing(page, list_url)

    @staticmethod
    def parse_detail(page: str, record: dict[str, Any], detail_url: str | None = None) -> dict[str, Any]:
        return parse_detail(page, record, detail_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        all_rows: dict[str, dict[str, Any]] = {}
        pages = [board_url, ARCHIVE]
        pages_visited = 0
        truncated = False
        for list_url in pages:
            try:
                rows = parse_listing(self.fetch(list_url), list_url)
                pages_visited += 1
            except Exception:
                truncated = True
                continue
            # The expired-announcements view returns exactly 30 entries and has
            # no visible pager. Treat that apparent server cap as a coverage gap.
            if list_url == ARCHIVE and len(rows) >= 30:
                truncated = True
            for row in rows:
                all_rows.setdefault(row["id"], row)

        # The exposed RSS is read as a second official listing. It is not complete
        # (currently fewer records than the HTML list), so the HTML lists remain
        # the source of the union and RSS failures do not erase captured entries.
        try:
            rss = ET.fromstring(self.fetch(RSS).encode("utf-8"))
            pages_visited += 1
            for item in rss.findall(".//item"):
                url = (item.findtext("link") or "").strip()
                ident = re.search(r"[?&]id=(\d+)", url)
                if not ident:
                    continue
                key = f"berrioplano-sedipualba-{ident.group(1)}"
                row = all_rows.setdefault(key, {
                    "id": key, "fuente": "sedipualba", "documento_id": ident.group(1),
                    "url": url, "titulo": (item.findtext("title") or "").strip(),
                    "fecha_publicacion": _date(item.findtext("pubDate") or ""),
                    "listado_url": RSS,
                })
        except Exception:
            truncated = True

        for row in list(all_rows.values()):
            try:
                detail = self.fetch(row["url"])
                pages_visited += 1
                parse_detail(detail, row)
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=pages_visited, truncated=truncated)

    @staticmethod
    def parse_projects(page: str, source_url: str = URBANISM) -> list[dict[str, Any]]:
        """Read official named planning pages linked from the municipal inventory."""
        soup = BeautifulSoup(page, "html.parser")
        content = soup.select_one("main .contenido") or soup.select_one("main") or soup
        records: dict[str, dict[str, Any]] = {}
        for a in content.select("a[href]"):
            title = a.get_text(" ", strip=True)
            target = urljoin(source_url, a["href"])
            parsed = urlparse(target)
            path = parsed.path.rstrip("/")
            if (parsed.hostname != TOWN_HOST or not title or not path.startswith("/servicios/urbanismo/")
                    or target.split("#", 1)[0].rstrip("/") == source_url.rstrip("/")):
                continue
            key = "berrioplano-proy-" + hashlib.sha256(target.split("#", 1)[0].encode()).hexdigest()[:16]
            records[key] = {
                "id": key, "municipio": "Berrioplano / Berriobeiti", "codigo_ine": "31902",
                "titulo": title, "tipo": "planeamiento_urbanistico", "url": target,
                "source": "ayuntamiento", "origen": "inventario_municipal_planeamiento",
                "inventory_url": source_url, "publication_ready": False,
                "geometry_status": "No se verificó geometría asociada en la fuente municipal",
                "lat": None, "lon": None, "geometry": None,
            }
        if not records:
            raise ValueError("Municipal planning inventory exposes no linked planning records")
        return list(records.values())

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        for source in (URBANISM,):
            rows.extend(self.parse_projects(self.fetch(source), source))
        unique = {row["id"]: row for row in rows}
        return self._write(out_jsonl, list(unique.values()))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
