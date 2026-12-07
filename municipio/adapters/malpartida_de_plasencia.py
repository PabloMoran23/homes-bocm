"""Official planning record and Gestiona notice board for Malpartida de Plasencia."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37280"
INE_CODE = "10116"
PLANNING_DOCUMENTS = {
    "Memoria justificativa": ("c116anexo.pdf", "c116mj.pdf"),
    "Memoria informativa": ("c116mi.pdf",),
}


def parse_planning_record(page: str, url: str = PLANNING_URL) -> list[dict]:
    """Parse the municipality's registered planning instruments from SITEX."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    if "Plan General Municipal" not in text or "Malpartida de Plasencia" not in text:
        raise ValueError("SITEX page does not identify Malpartida de Plasencia's PGM")
    if "Vigente" not in text:
        raise ValueError("SITEX no longer identifies the municipal plan as vigente")

    docs = []
    for label, names in PLANNING_DOCUMENTS.items():
        for name in names:
            link = next((
                a for a in soup.select("a[href]")
                if name.lower() in (a.find_parent("tr").get_text(" ", strip=True)
                                    if a.find_parent("tr") else a.get_text(" ", strip=True)).lower()
            ), None)
            if link:
                docs.append({"titulo": name, "url": urljoin(url, link["href"]), "grupo": label})
    if not docs:
        raise ValueError("SITEX PGM record exposes no planning documents")

    doe_links = [
        {"titulo": a.get_text(" ", strip=True), "url": urljoin(url, a["href"])}
        for a in soup.select("a[href]")
        if "doe.juntaex.es/pdfs/doe/" in a["href"] and "aprobación definitiva" in a.get_text(" ", strip=True).lower()
    ]
    return [{
        "id": "sitex-pgm-malpartida-de-plasencia-37280",
        "municipio": "Malpartida de Plasencia",
        "codigo_ine": INE_CODE,
        "titulo": "Plan General Municipal de Malpartida de Plasencia",
        "tipo": "planeamiento_urbanistico",
        "estado": "Vigente",
        "referencia": "PGM",
        "expediente": "CC/056/2022",
        "fecha_aprobacion_definitiva": "2022-09-29",
        "fecha_deposito": "2022-11-25",
        "fecha_publicacion": "2022-12-01",
        "url": url,
        "documentos": docs,
        "publicaciones_oficiales": doe_links,
        "source": "SITEX Junta de Extremadura",
        "origen": "registro_oficial_planeamiento",
        "publication_ready": False,
        "geometry_status": "unavailable",
    }]


class MalpartidaDePlasenciaAdapter(AyuntamientoAdapter):
    """Adapter whose notice capture delegates to the shared Gestiona reader."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, insecure_ssl=bool(self.config.get("insecure_ssl")))

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": "homes-municipio-malpartida/1.0"})
        response.raise_for_status()
        if response.url != PLANNING_URL:
            raise ValueError(f"Unexpected SITEX redirect: {response.url}")
        rows = parse_planning_record(response.text, response.url)
        return {**self._write(out_jsonl, rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
