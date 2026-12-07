"""Macotera municipal board and Castilla y León planning archive."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/"
    "searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=37&municipio=174"
)
PLANNING_HOST = "servicios.jcyl.es"
DATE_RE = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*$")
DOC_ID_RE = re.compile(r"[?&]cDocId=(\d+)")
SESSION_RE = re.compile(r";jsessionid=[^/?;]+", re.I)


def _iso_date(value: str) -> str | None:
    match = DATE_RE.match(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _clean_url(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, SESSION_RE.sub("", parts.path), parts.query, ""))


class MacoteraAyuntamientoAdapter(AyuntamientoAdapter):
    INE = "37174"

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://macotera.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona reader so every current board page is read."""
        return read_board(board_url)

    @classmethod
    def parse_projects(cls, source_html: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
        soup = BeautifulSoup(source_html, "html.parser")
        page_text = soup.get_text(" ", strip=True)
        if "Código INE: 37174" not in page_text or "Listado de Documentos" not in page_text:
            raise ValueError("El archivo de planeamiento no confirma el listado de Macotera")

        table = next(
            (candidate for candidate in soup.find_all("table")
             if any(re.search(r"Título", th.get_text(" ", strip=True), re.I)
                    for th in candidate.find_all("th"))),
            None,
        )
        if table is None:
            raise ValueError("No se encontró la tabla oficial de documentos de planeamiento")

        rows: dict[str, dict[str, Any]] = {}
        for tr in table.find_all("tr"):
            cells = tr.find_all("td", recursive=False)
            if len(cells) < 6:
                continue
            title_cell = next((cell for cell in cells if "textoTablaIzquierda" in (cell.get("class") or [])), None)
            if title_cell is None:
                continue
            title = title_cell.get_text(" ", strip=True)
            doc_link = tr.find("a", href=re.compile(r"openDocuIndice\.do.*cDocId=\d+"))
            id_match = DOC_ID_RE.search(doc_link["href"]) if doc_link else None
            if not title or not id_match:
                raise ValueError("Documento de planeamiento sin título o identificador estable")
            doc_id = id_match.group(1)
            if doc_id in rows:
                continue
            book = cells[0].get_text(" ", strip=True)
            instrument = cells[1].get_text(" ", strip=True)
            publication = _iso_date(cells[2].get_text(" ", strip=True))
            agreement = _iso_date(cells[3].get_text(" ", strip=True))
            files_link = tr.find("a", href=re.compile(r"ldoc_files\.do.*cDocId=\d+"))
            detail_url = _clean_url(urljoin(source_url, doc_link["href"]))
            attachments_url = _clean_url(urljoin(source_url, files_link["href"])) if files_link else None
            rows[doc_id] = {
                "id": f"macotera-plau-{doc_id}",
                "municipio": "Macotera",
                "codigo_ine": cls.INE,
                "titulo": title,
                "tipo": instrument,
                "libro": book,
                "fecha": None,
                "fecha_publicacion": publication,
                "fecha_aprob": agreement,
                "url": source_url,
                "url_documento": detail_url,
                "documentos": ([{"titulo": "Listado de ficheros", "url": attachments_url}]
                               if attachments_url else []),
                "source": "ayuntamiento",
                "origen": "archivo_planeamiento_jcyl",
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El archivo consultado no vincula geometría al expediente",
            }
        if not rows:
            raise ValueError("El archivo no devolvió documentos de planeamiento de Macotera")
        return list(rows.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        source_url = str(self.config.get("planning_url") or PLANNING_URL)
        request = Request(source_url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-macotera/1.0")})
        with urlopen(request, timeout=30) as response:
            payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError("El archivo de planeamiento supera el límite de respuesta")
            source_html = payload.decode(response.headers.get_content_charset() or "utf-8")
        rows = self.parse_projects(source_html, source_url)
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": source_url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
