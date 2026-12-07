"""Villamanrique municipal notices and verified planning inventory."""
from __future__ import annotations

import json
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://villamanrique.sedelectronica.es/board/"
DIPUTACION_BOARD = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=065"
PLANNING_INVENTORY = "https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_Castilla-La-Mancha.pdf"


class VillamanriqueAyuntamientoAdapter(AyuntamientoAdapter):
    """Use Gestiona for the municipal list and check the official Diputación mirror."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Preserve every record from the official municipal Gestiona board.
        primary = read_board(board_url)
        partial = primary.truncated
        notices = [dict(row) for row in primary.anuncios]

        # Document pages expose the published PDF in an iframe. Keep that
        # absolute official attachment URL alongside the stable preview URL.
        for row in notices:
            try:
                document = requests.get(row["url"], timeout=30)
                document.raise_for_status()
                soup = BeautifulSoup(document.text, "html.parser")
                pdf = soup.select_one('#pdfPreview iframe[src$=".pdf"]')
                if pdf and pdf.get("src"):
                    row["adjuntos"] = [urljoin(document.url, pdf["src"])]
            except requests.RequestException:
                partial = True

        # The Diputación's Villamanrique page links to this dedicated municipal
        # edict board. Its currently observed response is an application error,
        # which is a source gap rather than an empty board.
        try:
            response = requests.get(
                DIPUTACION_BOARD,
                timeout=30,
                headers={"User-Agent": "homes-municipio-villamanrique/1.0"},
                verify=False,
            )
            response.raise_for_status()
            body = response.text
            if "Cant instantiate class: es.dipucr.tablon.view.beans.BeanEntidad" in body:
                partial = True
            else:
                # The mirror's response format is not documented and no notice
                # rows were exposed in the verified response. Fail closed so a
                # changed/empty response cannot silently claim complete coverage.
                partial = True
        except requests.RequestException:
            partial = True

        return BoardResult(
            board_url=board_url,
            anuncios=notices,
            clicks=primary.clicks,
            truncated=partial,
        )

    def backfill_proyectos(self, out_jsonl: Path):
        # The MIVAU official municipal planning inventory identifies the
        # Villamanrique general plan as "Plan General", year 2019.
        row = {
            "id": "villamanrique-plan-general-2019",
            "municipio": "Villamanrique",
            "codigo_ine": "13090",
            "titulo": "Plan General de Villamanrique",
            "tipo": "Plan General",
            "anio_planeamiento": 2019,
            "url": PLANNING_INVENTORY,
            "inventory_url": PLANNING_INVENTORY,
            "source": "ayuntamiento",
            "origen": "inventario_oficial_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"count": 1, "written": 1, "publication_ready": False,
                "coverage": "official_current_general_plan_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True,
                "reason": "No se verificó un registro público municipal de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
