"""Readers for Agolada's official notice board and published planning feed."""
from __future__ import annotations

import hashlib
import http.cookiejar
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import urljoin, urlparse
from urllib.request import HTTPCookieProcessor, Request, build_opener

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://agolada.sedelectronica.gal/board/"
PLANNING_DOCUMENT = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/AGOLADA/documents/6036no001.pdf"
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_UUID = re.compile(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", re.I)


class _BoardParser(HTMLParser):
    """Extract board records and a conventional next-page link."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.next_url: str | None = None
        self._row: dict[str, Any] | None = None
        self._cell: str | None = None
        self._anchor: dict[str, str] | None = None
        self._text_target: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {key: value or "" for key, value in attrs}
        if tag == "a":
            href = a.get("href", "")
            classes = a.get("class", "").lower().split()
            if a.get("rel", "").lower() == "next" or "next" in classes or "more_results" in classes:
                self.next_url = href or None
            self._anchor = a
        if tag == "tr":
            self._row = {"_cells": {}, "_links": []}
        elif tag == "td" and self._row is not None:
            self._cell = a.get("class", "").split()[0] if a.get("class") else None
            if self._cell:
                self._row["_cells"].setdefault(self._cell, [])
                self._text_target = self._row["_cells"][self._cell]

    def handle_data(self, data: str) -> None:
        if self._text_target is not None:
            self._text_target.append(data)
        if self._row is not None and self._anchor and self._cell == "class_name":
            self._row["_links"].append(dict(self._anchor))

    def handle_endtag(self, tag: str) -> None:
        if tag == "td":
            self._cell = None
            self._text_target = None
        elif tag == "a":
            self._anchor = None
        elif tag == "tr" and self._row is not None:
            cells = self._row["_cells"]
            values = {key: " ".join("".join(parts).split()) for key, parts in cells.items()}
            title = values.get("class_name", "")
            if title:
                link = next((x for x in self._row["_links"] if x.get("href")), {})
                self.rows.append({"_values": values, "_link": link})
            self._row = None


def _iso(value: str) -> str | None:
    match = _DATE.fullmatch(value.strip())
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_board_page(source: str, html: str) -> tuple[list[dict[str, Any]], str | None]:
    parser = _BoardParser()
    parser.feed(html)
    result: list[dict[str, Any]] = []
    host = urlparse(source).netloc.lower()
    for row in parser.rows:
        cells, link = row["_values"], row["_link"]
        href = urljoin(source, link.get("href", ""))
        if urlparse(href).netloc.lower() != host:
            href = source
        match = _UUID.search(urlparse(href).path)
        doc_id = match.group(1).lower() if match else None
        title = link.get("title", "").strip() or cells.get("class_name", "")
        # Anchor text is the document's displayed label, while title often has
        # the full description. Preserve both when they differ.
        document_label = cells.get("class_name", "")
        identity = doc_id or "|".join((cells.get("class_folderCode", ""), title, href))
        result.append({
            "id": "agolada-board-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente": "agolada_sede",
            "sede": host,
            "documento_id": doc_id,
            "url": href,
            "source_url": source,
            "titulo": title,
            "documento": document_label,
            "expediente": cells.get("class_folderCode") or None,
            "procedimiento": cells.get("class_folderName") or None,
            "categoria": cells.get("class_boardCategory") or None,
            "descripcion": cells.get("class_description") or None,
            "fecha_publicacion": _iso(cells.get("class_dateFrom", "")),
            "adjuntos": [href] if doc_id else [],
        })
    next_url = urljoin(source, parser.next_url) if parser.next_url else None
    return result, next_url


class AgoladaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://agolada.sedelectronica.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read every page of the official municipal board, without filtering."""
        session_opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        current = board_url
        seen_pages: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        max_pages = 100
        while current:
            if current in seen_pages:
                truncated = True
                break
            if len(seen_pages) >= max_pages:
                truncated = True
                break
            seen_pages.add(current)
            request = Request(current, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-agolada/1.0")})
            try:
                with session_opener.open(request, timeout=30) as response:
                    body = response.read(3_000_001)
                    if len(body) > 3_000_000:
                        truncated = True
                        break
                    charset = response.headers.get_content_charset() or "utf-8"
                    page = body.decode(charset, "replace")
            except (OSError, URLError) as exc:
                if not records:
                    raise RuntimeError(f"No se pudo leer el tablón oficial {current}: {exc}") from exc
                truncated = True
                break
            found, next_url = parse_board_page(current, page)
            if not found and not records:
                raise RuntimeError(f"La respuesta no contiene registros del tablón: {current}")
            if not found and records:
                truncated = True
                break
            for record in found:
                records.setdefault(record["id"], record)
            if next_url:
                if urlparse(next_url).netloc.lower() != urlparse(board_url).netloc.lower():
                    truncated = True
                    break
                clicks += 1
            current = next_url
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _planning_records() -> list[dict[str, Any]]:
        # SIOTUGA publishes this official municipal plan amendment. It is dated
        # October 1990; approval stamps on the scan are conflicting/unclear.
        title = "Modificación puntual de las Normas Subsidiarias de planeamiento de Agolada"
        return [{
            "id": "agolada-plan-6036no001",
            "municipio": "Agolada",
            "codigo_ine": "36020",
            "titulo": title,
            "tipo": "Normas Subsidiarias; modificación puntual",
            "fase": "planeamiento publicado",
            "fecha": None,
            "fecha_aprob": None,
            "fecha_publicacion": None,
            "url": PLANNING_DOCUMENT,
            "url_documento": PLANNING_DOCUMENT,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal_siotuGa",
            "descripcion": "Documento oficial SIOTUGA de la modificación puntual de las Normas Subsidiarias municipales, fechado en octubre de 1990. Las diligencias manuscritas de aprobación del escaneo son parcialmente ilegibles y no permiten fijar una fecha sin ambigüedad; el feed no acredita su publicación en BOP.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El feed documental no aporta geometría de expediente verificada.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        import json
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        rows = self._planning_records()
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_INDEX, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
