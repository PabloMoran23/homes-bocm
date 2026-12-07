"""Public Soba notice boards and the official Cantabria planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://soba.sedelectronica.es/board/"
MUNICIPAL_ARCHIVE_URL = "https://www.soba.es/ayuntamiento/bandos"
SEDE_HOME_URL = "https://soba.sedelectronica.es/info.0"
PLANNING_URL = "https://geoservicios.cantabria.es/inspire/rest/services/Urbanismo/MapServer/7/query"
PLANNING_LAYER_URL = "https://geoservicios.cantabria.es/inspire/rest/services/Urbanismo/MapServer/7"
ARCHIVE_DOCUMENT_DATES = {
    # Dates printed in the linked source PDFs; these are not publication dates.
    "BANDO CIERRE TEMPORAL OFICINAS-1.pdf": "2021-12-22",
    "BANDO DE ALCALDÍA - CORONAVIRUS.pdf": "2020-03-13",
}


class _ArchiveParser(HTMLParser):
    """Extract complete Drupal archive rows without filtering by notice topic."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.in_view_table = False
        self.view_table_depth = 0
        self.in_row = False
        self.row_depth = 0
        self.in_cell = False
        self.cell_depth = 0
        self.cell_class = ""
        self.cell_text: list[str] = []
        self.cells: dict[str, str] = {}
        self.links: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "table" and "views-table" in classes:
            self.in_view_table = True
            self.view_table_depth = 1
        elif tag == "table" and self.in_view_table:
            self.view_table_depth += 1
        if tag == "tr" and self.in_view_table and "headers" not in classes:
            self.in_row = True
            self.row_depth = 1
            self.cells, self.links = {}, []
        elif self.in_row and tag == "tr":
            self.row_depth += 1
        if self.in_row and tag == "td":
            self.in_cell = True
            self.cell_depth = 1
            self.cell_class = next((c for c in classes if c.startswith("views-field-")), "")
            self.cell_text = []
        elif self.in_cell:
            self.cell_depth += 1
        if self.in_row and tag == "a" and a.get("href"):
            self.links.append({"href": str(a["href"]), "text": ""})

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.cell_text.append(data)
        if self.in_row and self.links:
            self.links[-1]["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if self.in_cell:
            if tag == "td":
                self.cells[self.cell_class] = " ".join("".join(self.cell_text).split())
                self.in_cell = False
            else:
                self.cell_depth -= 1
        if self.in_row and tag == "tr":
            self.row_depth -= 1
            if self.row_depth == 0:
                title = self.cells.get("views-field-title", "").strip()
                attachments = [
                    {"titulo": " ".join(link["text"].split()), "url": link["href"]}
                    for link in self.links
                    if "/sites/default/files/" in link["href"]
                ]
                # This archive's first row is a navigation link to the live seat
                # board, paired with an access guide; it is not a notice entry.
                is_board_navigation = (
                    title.lower().startswith("ver tablón de anuncios de la sede electrónica municipal")
                    or any("sedelectronica.es/board" in link["href"].lower() for link in self.links)
                )
                if title and not is_board_navigation:
                    self.rows.append({"titulo": title, "adjuntos": attachments})
                self.in_row = False
        if tag == "table" and self.in_view_table:
            self.view_table_depth -= 1
            if self.view_table_depth <= 0:
                self.in_view_table = False


class _SedeHomeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        a = dict(attrs)
        href = str(a.get("href") or "")
        match = re.search(r"/preview-document/([0-9a-f-]{36})", href, re.I)
        if not match:
            return
        doc_id = match.group(1).lower()
        title = str(a.get("title") or a.get("aria-label") or "").strip()
        absolute = urljoin(SEDE_HOME_URL, href)
        self.rows.append({
            "id": "soba-sede-" + doc_id,
            "fuente": "gestiona_inicio",
            "sede": "soba.sedelectronica.es",
            "documento_id": doc_id,
            "url": absolute,
            "titulo": title or doc_id,
        })


def parse_sede_home(page: str) -> list[dict[str, Any]]:
    parser = _SedeHomeParser()
    parser.feed(page)
    unique = {row["documento_id"]: row for row in parser.rows}
    return list(unique.values())


def parse_municipal_archive(page: str, source_url: str = MUNICIPAL_ARCHIVE_URL) -> list[dict[str, Any]]:
    parser = _ArchiveParser()
    parser.feed(page)
    rows = []
    for source_row in parser.rows:
        attachments = [
            {**file, "url": urljoin(source_url, file["url"])}
            for file in source_row["adjuntos"]
        ]
        document_date = next((ARCHIVE_DOCUMENT_DATES.get(unquote(file["titulo"])) for file in attachments
                              if ARCHIVE_DOCUMENT_DATES.get(unquote(file["titulo"]))), None)
        identity = "|".join([source_url, source_row["titulo"], *(f["url"] for f in attachments)])
        row = {
            "id": "soba-web-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "web_municipal",
            "sede": "www.soba.es",
            "url": source_url,
            "titulo": source_row["titulo"],
            "adjuntos": attachments,
        }
        if document_date:
            row["fecha_documento"] = document_date
        rows.append(row)
    return rows


def _read_url(url: str) -> str:
    response = requests.get(url, headers={"User-Agent": "homes-municipio-soba/1.0"}, timeout=30)
    response.raise_for_status()
    if len(response.content) > 4_000_000:
        raise ValueError(f"respuesta demasiado grande: {url}")
    response.encoding = response.encoding or "utf-8"
    return response.text


class SobaAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures the full official seat board plus Soba's municipal archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://soba.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        anuncios: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        errors: list[str] = []

        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            anuncios.update((row["id"], row) for row in board.anuncios)
            clicks = board.clicks
            truncated = board.truncated
        except Exception as exc:  # noqa: BLE001 - retain rows from the other official source
            errors.append(f"sede: {type(exc).__name__}: {exc}")
            truncated = True

        try:
            home_rows = parse_sede_home(_read_url(SEDE_HOME_URL))
            known_documents = {row.get("documento_id") for row in anuncios.values() if row.get("documento_id")}
            for row in home_rows:
                if row.get("documento_id") not in known_documents:
                    anuncios[row["id"]] = row
                    known_documents.add(row["documento_id"])
        except Exception as exc:  # noqa: BLE001 - dashboard is a distinct exposed listing
            errors.append(f"inicio sede: {type(exc).__name__}: {exc}")
            truncated = True

        archive_url = str(self.config.get("municipal_board_url") or MUNICIPAL_ARCHIVE_URL)
        try:
            archive = parse_municipal_archive(_read_url(archive_url), archive_url)
            anuncios.update((row["id"], row) for row in archive)
        except Exception as exc:  # noqa: BLE001 - expose partial capture via BoardResult
            errors.append(f"archivo municipal: {type(exc).__name__}: {exc}")
            truncated = True

        if errors and not anuncios:
            raise RuntimeError("; ".join(errors))
        return BoardResult(board_url=board_url, anuncios=list(anuncios.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def parse_planning(payload: dict[str, Any]) -> list[dict[str, Any]]:
        if payload.get("error"):
            raise ValueError(f"SIUCAN respondió con error: {payload['error']}")
        features = payload.get("features")
        if not isinstance(features, list):
            raise ValueError("La respuesta SIUCAN no contiene features")
        rows = []
        for feature in features:
            attrs = feature.get("attributes") or {}
            if str(attrs.get("CodINE") or "") != "39083":
                continue
            title = str(attrs.get("FigUrbVig_Des") or "").strip()
            if not title:
                continue
            approval_ms = attrs.get("Fecha_AD")
            boc_ms = attrs.get("Fecha_BOC")
            approval_date = datetime.fromtimestamp(approval_ms / 1000, UTC).date().isoformat() if approval_ms else None
            publication_date = datetime.fromtimestamp(boc_ms / 1000, UTC).date().isoformat() if boc_ms else None
            rows.append({
                "id": "soba-siucan-" + hashlib.sha256(b"39083|" + title.encode()).hexdigest()[:20],
                "municipio": "Soba", "codigo_ine": "39083",
                "titulo": title, "tipo": "planeamiento_urbanistico",
                "fase": "vigente", "fecha": None,
                "fecha_publicacion": publication_date, "fecha_aprob": approval_date,
                "url": PLANNING_LAYER_URL, "url_consulta": PLANNING_URL,
                "source": "ayuntamiento", "origen": "siucan_figura_planeamiento_vigente",
                "organo_aprobacion": attrs.get("Org_Comp_AD"),
                "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
                "geometry_status": "El registro consultado solo publica atributos; geometría no capturada.",
            })
        return rows

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        from urllib.parse import urlencode
        params = urlencode({"where": "CodINE='39083'", "outFields": "*", "returnGeometry": "false", "f": "json"})
        payload = json.loads(_read_url(PLANNING_URL + "?" + params))
        rows = self.parse_planning(payload)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_LAYER_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias."}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
