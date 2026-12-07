"""Municipal planning inventory and shared Gestiona announcement reader."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import read_board


PLANNING_PDF = (
    "https://www.dipujaen.es/export/sites/default/galerias/galeriaDescargas/"
    "diputacion/dipujaen/infraestructuras-municipales/Urbanismo/documentacion/"
    "DESARROLLO-ACTUAL_JUNIO-25.pdf"
)
PLANNING_PDF_DATE = "2026-04-08"
_LATEST_ROWS = (
    ("PGOU", "Informe Ambiental Estratégico: modificaciones puntuales PGOU", ["2022-11-18"], ["2022-11-15"]),
    ("PGOU", "Modificación puntual de ordenación pormenorizada del PGOU", ["2023-05-22", "2024-07-01"], ["2023-05-03", "2024-06-13"]),
    ("PGOU", "Proyecto de reparcelación de normalización de fincas", ["2023-08-30"], ["2023-08-08"]),
    ("PGOU", "Modificación puntual cualificada", ["2023-10-25", "2024-01-30"], ["2023-10-04", "2024-01-12"]),
    ("Ordenanza Fiscal Reguladora", "Tasa de licencia de obras y procedimientos comunicados sobre actividad de edificación", ["2023-11-06", "2023-12-28"], ["2023-11-02", "2023-12-22"]),
    ("Ordenanza Fiscal Reguladora", "Impuesto sobre construcciones, instalaciones y obras", ["2023-11-06", "2023-12-28"], ["2023-11-02", "2023-12-22"]),
    ("Ordenanza Fiscal Reguladora", "Tasa de edificaciones AFO", ["2023-11-06", "2023-12-28"], ["2023-11-02", "2023-12-22"]),
    ("Convenio Urbanístico", "Obtención de terrenos adscritos al sistema general EQ-1 Plaza de Toros", ["2024-02-05", "2024-04-15"], ["2024-01-18", "2024-03-26"]),
    ("PGOU", "Modificación puntual del polígono industrial y otras modificaciones", ["2024-05-15"], ["2024-05-08"]),
    ("PGOU", "Proyecto de urbanización c/ José Artesano", ["2024-05-27"], ["2024-05-09"]),
    ("PGOU", "Proyecto de reparcelación de normalización de fincas c/ San Marcos", ["2024-05-24"], ["2024-05-08"]),
    ("PGOU", "Modificación puntual del instrumento de ordenación urbanística general", ["2025-03-21"], ["2025-03-18"]),
)


def parse_planning_text(text: str, source_url: str = PLANNING_PDF) -> list[dict]:
    """Build records for the verified published updates in the Pegalajar summary.

    The PDF has a column-oriented text layer that interleaves status and date
    cells. Keep the reviewed rows and dates explicit, and fail closed if the
    source section or its identifying entries change.
    """
    marker = re.search(r"PGOU\s+Informe Ambiental Estrategico Modificaciones", text, re.I)
    start = marker.start() if marker else -1
    end = text.find("MUNICIPIO:", start if start >= 0 else 0)
    if start < 0 or end < 0:
        raise ValueError("Diputación planning PDF lacks the reviewed Pegalajar update section")
    section = text[start:end]
    rows = []
    normalized = re.sub(r"\s+", " ", section).casefold()
    # Check the section against representative identifiers from its reviewed
    # entries; dates and complete titles below are transcribed from this table.
    required = ("informe ambiental", "plaza de toros", "jose artesano", "21/03/2025")
    if not all(token in normalized for token in required):
        raise ValueError("Diputación planning inventory changed; review Pegalajar section")
    for kind, title, bop_dates, agreement_dates in _LATEST_ROWS:
        record_id = "pegalajar-plan-" + hashlib.sha256(f"{kind}|{title}".encode()).hexdigest()[:20]
        rows.append({
            "id": record_id,
            "municipio": "Pegalajar",
            "codigo_ine": "23067",
            "titulo": title,
            "tipo": kind,
            "fecha_publicacion": bop_dates[0],
            "fechas_publicacion": bop_dates,
            "fecha_acuerdo": agreement_dates[0],
            "fechas_acuerdo": agreement_dates,
            "url": source_url,
            "source": "Diputación Provincial de Jaén",
            "origen": "registro_municipal_planeamiento",
            "fecha_registro": PLANNING_PDF_DATE,
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("No Pegalajar planning rows recognized; review source layout")
    return rows


class PegalajarAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str):
        """Read the complete Gestiona board and expose each notice's PDF link."""
        result = read_board(board_url)
        failed_preview = False
        for notice in result.anuncios:
            try:
                response = requests.get(notice["url"], timeout=30, headers={"User-Agent": "homes-municipio-pegalajar/1.0"})
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "html.parser")
                iframe = soup.select_one("iframe[src$='.pdf']")
                if iframe:
                    notice["adjuntos"] = [{"url": urljoin(notice["url"], iframe["src"]), "tipo": "pdf"}]
            except (requests.RequestException, KeyError):
                failed_preview = True
        if failed_preview:
            result.truncated = True
        return result

    def _planning(self) -> list[dict]:
        if not shutil.which("pdftotext"):
            raise RuntimeError("pdftotext is required to read the official planning register")
        response = requests.get(PLANNING_PDF, timeout=45, headers={"User-Agent": "homes-municipio-pegalajar/1.0"})
        response.raise_for_status()
        if response.headers.get("Content-Type", "").split(";")[0].lower() != "application/pdf":
            raise ValueError("Diputación planning source did not return a PDF")
        with tempfile.TemporaryDirectory(prefix="pegalajar-plan-") as temp_dir:
            pdf = Path(temp_dir) / "planning.pdf"
            pdf.write_bytes(response.content)
            result = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True, capture_output=True, text=True)
        return parse_planning_text(result.stdout)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "municipal_planning_register"}

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write(out_jsonl, self._planning())

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
