"""Adapter for Olocau's public municipal notice board."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://www.olocau.es/v2/pagina.php?lang=esp&slug=legislacion-municipal"
MONTHS = {
    "ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
    "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12,
}


def _listed_date(text: str) -> str | None:
    match = re.search(r"\b(\d{1,2})\s+([a-záéíóú]{3})\s+(\d{4})\b", text.lower())
    if not match:
        return None
    month = MONTHS.get(match.group(2))
    if not month:
        return None
    try:
        from datetime import date

        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def _documents(folder, base_url: str) -> list[dict[str, Any]]:
    docs = []
    for link in folder.select(":scope > div > ul > li.legis-file > a.legis-doc"):
        href = link.get("href")
        title = link.select_one(".legis-doc-nombre")
        date_label = link.select_one(".legis-doc-fecha")
        if not href or not title:
            continue
        docs.append({
            "titulo": title.get_text(" ", strip=True),
            "url": urljoin(base_url, href),
            "fecha_listado": _listed_date(date_label.get_text(" ", strip=True)) if date_label else None,
        })
    return docs


def parse_planning_inventory(page: str) -> list[dict[str, Any]]:
    """Group the official PGOU folder and its modifications, retaining every PDF."""
    soup = BeautifulSoup(page, "html.parser")
    root = None
    for name in soup.select(".legis-nombre"):
        if name.get_text(" ", strip=True).casefold() == "plan general de ordenación urbana".casefold():
            root = name.find_parent("li", class_="legis-folder")
            break
    if root is None:
        raise ValueError("Olocau planning inventory no longer exposes the PGOU folder")

    children = root.select(":scope > div > ul > li")
    base_docs = _documents(root, PLANNING_URL)
    modifications = []
    for child in children:
        folder_name = child.select_one(":scope > button .legis-nombre")
        if not folder_name:
            continue
        name = folder_name.get_text(" ", strip=True)
        if name.casefold() == "planos":
            base_docs.extend(_documents(child, PLANNING_URL))
        elif name.casefold().startswith("modificación puntual"):
            modifications.append((name, _documents(child, PLANNING_URL)))
    if not base_docs or not modifications:
        raise ValueError("Olocau planning inventory is missing base plan documents or modifications")

    groups = [("Plan General de Ordenación Urbana de Olocau", "olocau-pgou", base_docs)]
    for name, docs in modifications:
        number = re.search(r"n\.?\s*(\d+)", name, re.I)
        key = f"olocau-pgou-modificacion-{number.group(1)}" if number else "olocau-pgou-" + hashlib.sha1(name.encode()).hexdigest()[:10]
        groups.append((f"{name} del Plan General de Olocau", key, docs))

    rows = []
    for title, key, docs in groups:
        rows.append({
            "id": key,
            "municipio": "Olocau",
            "codigo_ine": "46182",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": None,
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING_URL,
            "url_documento": docs[0]["url"],
            "documentos": docs,
            "source": "ayuntamiento",
            "origen": "legislacion_municipal_pgou",
            "descripcion": f"Grupo oficial de documentación del PGOU; {len(docs)} documentos enlazados.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El inventario documental no publica geometría de proyectos.",
        })
    return rows


class OlocauAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader for the complete public notice listing."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-olocau/1.0"})
        with urlopen(request, timeout=30) as response:
            page = response.read(2_000_001)
            if len(page) > 2_000_000:
                raise ValueError("Olocau planning inventory exceeds bounded response size")
            rows = parse_planning_inventory(page.decode(response.headers.get_content_charset() or "utf-8"))
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "documents": sum(len(row["documentos"]) for row in rows)}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public granted-licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
