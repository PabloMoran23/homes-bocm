"""Pals official planning feed; notices use the shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://www.pals.cat/ca/arees/urbanisme-planejament-i-habitatge/planejament-en-tramitacio/"
INE = "17124"
_DATE = re.compile(r"\b(\d{1,2})\s+de\s+(gener|febrer|març|abril|maig|juny|juliol|agost|setembre|octubre|novembre|desembre)\s+de\s+(\d{4})\b", re.I)
_MONTHS = {name: index for index, name in enumerate(
    ("gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre", "octubre", "novembre", "desembre"), 1
)}


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text.lower())
    if not match:
        return None
    try:
        return date(int(match.group(3)), _MONTHS[match.group(2)], int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_projects(page: str) -> list[dict[str, Any]]:
    """Extract the named plans currently listed by the municipal planning feed."""
    soup = BeautifulSoup(page, "html.parser")
    groups: list[dict[str, Any]] = []
    for item in soup.select(".contingut .widget-item"):
        current: dict[str, Any] | None = None
        for node in item.find_all(["p", "a"]):
            value = " ".join(node.stripped_strings)
            if node.name == "p" and re.search(r"TRAMITACI[ÓO].*?Exp\.\s*\d{1,5}/\d{4}", value, re.I):
                if current:
                    groups.append(current)
                current = {"parts": [value], "links": []}
            elif current:
                if node.name == "a" and "/preview-document/" in node.get("href", ""):
                    current["links"].append(node)
                elif node.name == "p":
                    current["parts"].append(value)
        if current:
            groups.append(current)
    # Support the small, self-contained markup used by parser fixtures too.
    if not groups:
        groups = [{"parts": [" ".join(section.stripped_strings)], "links": section.select('a[href*="preview-document"]')} for section in soup.select(".contingut .widget-section")]
    projects: list[dict[str, Any]] = []
    for group in groups:
        text = " ".join(group["parts"])
        match = re.search(r"Exp\.\s*(\d{1,5}/\d{4})\.?", text, re.I)
        if not match or not re.search(r"aprov(?:a|at) inicialment", text, re.I):
            continue
        expediente = match.group(1)
        title_match = re.search(r"TRAMITACI[ÓO] (?:DEL|DE LA) (.+?)\.\s*Exp\.", group["parts"][0], re.I)
        if not title_match:
            continue
        source_title = title_match.group(1).strip()
        approval_date = _iso_date(text)
        docs: dict[str, dict[str, str]] = {}
        for link in group["links"]:
            href = link.get("href", "")
            if "/preview-document/" not in href:
                continue
            absolute = href if href.startswith("https://") else "https://pals.eadministracio.cat" + href
            docs.setdefault(absolute, {"titulo": link.get_text(" ", strip=True), "url": absolute})
        if not docs:
            raise ValueError(f"Pals planning expediente {expediente} has no official linked documents")
        identity = f"{INE}|{expediente}"
        projects.append({
            "id": "pals-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Pals", "codigo_ine": INE,
            "titulo": source_title, "tipo": "planeamiento_urbanistico", "fase": "aprobación inicial",
            "expediente": expediente, "fecha": None,
            "fecha_aprob": approval_date, "fecha_publicacion": None,
            "url": PLANNING_URL, "url_documento": next(iter(docs.values()))["url"],
            "documentos": list(docs.values()), "descripcion": text,
            "source": "ayuntamiento", "origen": "planejament_en_tramitacio",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría asociada al expediente",
        })
    if not projects:
        raise ValueError("Pals planning page no longer exposes verified public plan records")
    return projects


class PalsAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://pals.eadministracio.cat")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        import requests
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-pals/1.0")})
        response.raise_for_status()
        return self._write(out_jsonl, parse_projects(response.text))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
