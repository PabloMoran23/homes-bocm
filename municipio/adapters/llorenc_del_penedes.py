"""Public notice and planning feeds for Llorenç del Penedès."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://llorenc.eadministracio.cat/board/"
ARCHIVE_URL = (
    "https://seu-e.cat/ca/web/llorencdelpenedes/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
)
PLANNING_URL = (
    "https://seu-e.cat/ca/web/llorencdelpenedes/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"
)
USER_AGENT = "homes-municipio-llorenc-del-penedes/1.0"


def _get_text(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        raw = response.read(4_000_001)
        if len(raw) > 4_000_000:
            raise ValueError(f"Source exceeds response bound: {url}")
        return raw.decode(response.headers.get_content_charset() or "utf-8", "replace")


def _date_dmy(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\s*", value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_archive(html: str, source_url: str = ARCHIVE_URL) -> list[dict[str, Any]]:
    """Parse the Seu-e municipal historic board archive without category filters."""
    soup = BeautifulSoup(html, "html.parser")
    table = next(
        (candidate for candidate in soup.select("table") if candidate.select_one("tr td")),
        None,
    )
    if table is None:
        raise ValueError("Seu-e archive table is missing")
    rows: dict[str, dict[str, Any]] = {}
    for tr in table.select("tr"):
        cells = tr.find_all(["td", "th"], recursive=False)
        if len(cells) < 10 or cells[0].name == "th":
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        title = values[1]
        if not title:
            continue
        attachment_link = cells[3].find("a", href=True)
        attachment_url = urljoin(source_url, attachment_link["href"]) if attachment_link else None
        record_key = attachment_url or "|".join((values[0], title, values[6]))
        stable = hashlib.sha256(f"seue-lpd|{record_key}".encode("utf-8")).hexdigest()[:24]
        record: dict[str, Any] = {
            "id": f"seue-lpd-{stable}",
            "fuente": "seu-e-archivo-municipal",
            "origen_fuente": "seu-e-archivo-municipal",
            "sede": "seu-e.cat",
            "url": source_url,
            "titulo": title,
            "descripcion": values[2] or None,
            "fecha_publicacion": _date_dmy(values[0]),
            "fecha_fin": _date_dmy(values[5]),
            "expediente": values[6] or None,
            "externo": values[7] or None,
            "codigo_ens_origen": values[8] or None,
            "ens_origen": values[9] or None,
            "celdas": {"palabras_clave": values[4]} if values[4] else {},
        }
        if attachment_url:
            record["adjuntos"] = [{"titulo": attachment_link.get_text(" ", strip=True) or title, "url": attachment_url}]
        rows.setdefault(record["id"], record)
    if not rows:
        raise ValueError("Seu-e archive exposed no announcement rows")
    return list(rows.values())


def parse_planning(html: str) -> list[dict[str, Any]]:
    """Parse the official municipal planning inventory, retaining source fields."""
    soup = BeautifulSoup(html, "html.parser")
    table = next((candidate for candidate in soup.select("table") if candidate.select_one("tr td")), None)
    if table is None:
        raise ValueError("Official planning inventory table is missing")
    rows: list[dict[str, Any]] = []
    for tr in table.select("tr"):
        cells = tr.find_all(["td", "th"], recursive=False)
        if len(cells) < 10 or cells[0].name == "th":
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        title = values[7]
        if not title:
            continue
        document_urls = list(dict.fromkeys(urljoin(PLANNING_URL, a["href"]) for a in cells[7].select("a[href]")))
        key = document_urls[0] if document_urls else "|".join(values)
        rows.append({
            "id": "llorenc-planning-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:20],
            "municipio": "Llorenç del Penedès",
            "codigo_ine": "43074",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": None,
            "fecha": _date_dmy(values[0]),
            "fecha_aprob": _date_dmy(values[0]),
            "fecha_publicacion": _date_dmy(values[1]),
            "url": PLANNING_URL,
            "url_documento": document_urls[0] if document_urls else None,
            "documentos": [{"titulo": title, "url": url} for url in document_urls],
            "source": "ayuntamiento",
            "origen": "planejament_municipal_seu_e",
            "instrumento": values[3] or None,
            "expediente": values[4] or None,
            "competencia": values[5] or None,
            "tema": values[6] or None,
            "publicaciones_diarios_oficiales": title,
            "descripcion": title,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El inventario municipal no aporta geometría vinculada al expediente.",
        })
    if not rows:
        raise ValueError("Official planning inventory contains no plan records")
    return rows


class LlorencDelPenedesAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://llorenc.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the live Gestiona board and Seu-e's preserved municipal archive."""
        live = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        rows = {
            record["id"]: {**record, "origen_fuente": "gestiona", "url_tablero": board_url}
            for record in live.anuncios
        }
        truncated = live.truncated
        try:
            archive = parse_archive(_get_text(ARCHIVE_URL))
        except Exception:  # Archive failure is a known source gap; retain live notices.
            archive = []
            truncated = True
        for record in archive:
            rows.setdefault(record["id"], record)
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=live.clicks,
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_planning(_get_text(PLANNING_URL))
        return {**self._write(out_jsonl, rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "status": "disabled", "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
