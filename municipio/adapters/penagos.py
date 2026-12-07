"""Penagos official planning files from the AUCAN tree, Cantabria."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests

from municipio.adapters.portal import AyuntamientoAdapter


AUCAN_HOME = "https://aplicacionesweb.cantabria.es/aucan/public/home"
AUCAN_SEARCH = "https://aplicacionesweb.cantabria.es/aucan/public/busqueda"
AUCAN_PLANES = "https://aplicacionesweb.cantabria.es/aucan/public/planes"
AUCAN_DOWNLOAD = "https://aplicacionesweb.cantabria.es/aucan/public/documento/download.do/"
MUNICIPIO_ID = "48"
USER_AGENT = "homes-municipio-penagos/1.0"
_BOC_DATE = re.compile(r"\bBOC\s+(\d{1,2})/(\d{1,2})/(\d{4})", re.I)


def _iso_dmy(match: re.Match[str]) -> str:
    day, month, year = (int(value) for value in match.groups())
    return datetime(year, month, day).date().isoformat()


def _walk_tree(nodes: list[dict[str, Any]], parents: tuple[str, ...] = ()):
    for node in nodes:
        label = str(node.get("text") or "").strip()
        if node.get("id") is not None:
            yield node, parents
        elif node.get("nodes"):
            yield from _walk_tree(node["nodes"], parents + ((label,) if label else ()))


def parse_planning_tree(tree: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return every public AUCAN file for Penagos, retaining source hierarchy."""
    records: dict[str, dict[str, Any]] = {}
    for node, parents in _walk_tree(tree):
        file_id = str(node["id"])
        title = str(node.get("text") or "").strip()
        if not title:
            continue
        # AUCAN marks the official BOC date explicitly in a parent instrument label.
        # Leaf suffixes with unlabeled dates are retained verbatim but not interpreted.
        publication = None
        for ancestor in reversed(parents):
            match = _BOC_DATE.search(ancestor)
            if match:
                publication = _iso_dmy(match)
                break
        url = urljoin(AUCAN_HOME, "documento/download.do/" + file_id)
        records.setdefault(
            file_id,
            {
                "id": f"aucan-penagos-file-{file_id}",
                "municipio": "Penagos",
                "codigo_ine": "39048",
                "titulo": title,
                "tipo": "documento de planeamiento",
                "fecha_publicacion": publication,
                "url": url,
                "source": "Gobierno de Cantabria AUCAN",
                "origen": "archivo_planeamiento_municipal",
                "expediente": " > ".join(parents),
                "categoria_original": parents[-1] if parents else None,
                "procedimiento_original": " > ".join(parents),
                "inventory_url": f"{AUCAN_PLANES}?idMunicipio={MUNICIPIO_ID}",
                "publication_ready": False,
                "geometry_status": "unavailable",
            },
        )
    return list(records.values())


class PenagosAyuntamientoAdapter(AyuntamientoAdapter):
    """AUCAN municipal inventory adapter; announcements use shared Gestiona reader."""

    def _planning_records(self) -> list[dict[str, Any]]:
        headers = {"User-Agent": self.config.get("user_agent", USER_AGENT)}
        with requests.Session() as session:
            home = session.get(AUCAN_HOME, headers=headers, timeout=30)
            home.raise_for_status()
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(home.text, "html.parser")
            selector = soup.select_one('select[name="municipio"]')
            option = next(
                (item for item in selector.select("option") if item.get("value") == MUNICIPIO_ID),
                None,
            ) if selector else None
            if option is None or option.get_text(" ", strip=True) != "Penagos":
                raise ValueError("AUCAN no presenta el municipio Penagos esperado")
            response = session.post(
                AUCAN_SEARCH,
                data={"municipio": MUNICIPIO_ID, "municipioTexto": ""},
                headers=headers,
                timeout=30,
            )
            response.raise_for_status()
            if "/aucan/public/zona/" not in response.url or not response.url.endswith("/penagos"):
                raise ValueError(f"AUCAN devolvió una zona inesperada: {response.url}")
            tree_response = session.get(
                AUCAN_PLANES,
                params={"idMunicipio": MUNICIPIO_ID},
                headers=headers,
                timeout=30,
            )
            tree_response.raise_for_status()
            tree = tree_response.json()
        rows = parse_planning_tree(tree)
        if not rows:
            raise ValueError("El árbol público AUCAN de Penagos no contiene documentos")
        return rows

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
