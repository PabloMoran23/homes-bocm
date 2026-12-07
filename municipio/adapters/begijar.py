"""Adapter for Begíjar's official urban-planning index.

Announcements use the shared Gestiona reader, configured in the manifest.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = (
    "https://www.dipujaen.es/export/sites/default/galerias/galeriaDescargas/"
    "diputacion/dipujaen/infraestructuras-municipales/Urbanismo/"
    "documentacion/DESARROLLO-ACTUAL_JUNIO-25.pdf"
)
_ATTACHMENT = re.compile(r'(?:href|src)="([^"]*/preview/pdf/[^"]+)"', re.IGNORECASE)


def parse_current_plan(text: str) -> dict[str, Any]:
    """Return the general planning figure from the municipal registry section."""
    match = re.search(
        r"MUNICIPIO:\s*014\.\s*BEG[IÍ]JAR\s+([^\n]+)", text, re.IGNORECASE
    )
    if not match:
        raise ValueError("The Diputación planning PDF has no Begíjar (014) section")
    title = re.sub(
        r"\s+\d{1,2}/\d{1,2}/\d{4}(?:\s+\d{1,2}/\d{1,2}/\d{4})?\s*$",
        "",
        " ".join(match.group(1).split()),
    )
    if title.upper() != "NN.SS. (REVISIÓN)":
        raise ValueError(f"Unexpected Begíjar planning figure: {title!r}")
    return {
        "id": "begijar-plan-" + hashlib.sha256(
            f"23014|{PLANNING_URL}|{title}".encode("utf-8")
        ).hexdigest()[:16],
        "municipio": "Begíjar",
        "codigo_ine": "23014",
        "titulo": "Normas Subsidiarias (Revisión) de Begíjar",
        "tipo": "Normas Subsidiarias",
        "fase": "figura general identificada en el registro urbanístico",
        "fecha": None,
        "url": PLANNING_URL,
        "url_documento": PLANNING_URL,
        "source": "Diputación Provincial de Jaén",
        "origen": "registro_urbanistico_provincial",
        "descripcion": (
            "Figura de planeamiento general identificada para Begíjar en el "
            "inventario oficial de desarrollo urbanístico de Diputación de Jaén. "
            "La fuente consultada no aporta geometría GIS."
        ),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No verified geometry in the official index",
    }


class BegijarAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://begijar.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona pagination and expose official PDF links."""
        result = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        for notice in result.anuncios:
            try:
                request = Request(
                    notice["url"],
                    headers={"User-Agent": self.config.get("user_agent", "homes-municipio-begijar/1.0")},
                )
                with urlopen(request, timeout=30) as response:
                    body = response.read(2_000_001)
                    if len(body) > 2_000_000:
                        raise ValueError("Begíjar notice preview exceeds bounded response size")
                html = body.decode("utf-8", "replace")
                links = list(dict.fromkeys(urljoin(notice["url"], href) for href in _ATTACHMENT.findall(html)))
                notice["adjuntos"] = [{"url": link} for link in links]
            except Exception:  # noqa: BLE001 - preserve notice and mark attachment gap
                notice["adjuntos"] = []
                result.truncated = True
        return result

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(
            PLANNING_URL,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-begijar/1.0")},
        )
        with urlopen(request, timeout=45) as response:
            pdf = response.read(20_000_001)
            if len(pdf) > 20_000_000:
                raise ValueError("Begíjar planning PDF exceeds bounded response size")
        extracted = subprocess.run(
            ["pdftotext", "-layout", "-", "-"],
            input=pdf,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        rows = [parse_current_plan(extracted.stdout.decode("utf-8", "replace"))]
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {
            "status": "ok",
            "rows": len(rows),
            "source": PLANNING_URL,
            "publication_ready": False,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
