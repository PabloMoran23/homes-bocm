"""Official planning record for Valle de Abdalajís and its PBOM portal."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


class ValleDeAbdalajisAdapter(AyuntamientoAdapter):
    """Reads the municipality's published PBOM portal hosted by IDEMAP."""

    PLANNING_URL = "https://idemap.es/pbom/php/municipio/municipio.php?cod_mun=29093"
    USER_AGENT = "homes-municipio-valle-de-abdalajis/1.0"

    @classmethod
    def parse_planning_page(cls, page: str, url: str = PLANNING_URL) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page, "html.parser")
        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        normalized_title = title.upper()
        if "VALLE DE ABDALAJIS" not in normalized_title or not (
            "PBOM" in normalized_title or "PLAN BÁSICO DE ORDENACIÓN MUNICIPAL" in normalized_title
        ):
            raise ValueError("La respuesta no corresponde al portal PBOM de Valle de Abdalajís")

        main = soup.find("main") or soup
        description = " ".join(main.get_text(" ", strip=True).split())
        if not description:
            raise ValueError("El portal PBOM no contiene información pública")

        phase = main.select_one(".portal-current-phase strong[data-db-content='fase_actual.titulo']")
        phase_name = " ".join(phase.get_text(" ", strip=True).split()) if phase else None
        phase_description = main.select_one("[data-db-content='fase_actual.estado_tramitacion']")
        description = (
            " ".join(phase_description.get_text(" ", strip=True).split())
            if phase_description
            else description
        )

        documents = []
        for anchor in main.select("a[href]"):
            href = anchor.get("href", "").strip()
            card = anchor.find_parent(class_="participation-resource-card")
            label_node = card.select_one("[data-participation-button-text]") if card else None
            label = label_node.get_text(" ", strip=True) if label_node else anchor.get_text(" ", strip=True)
            if not href or not label or not href.lower().endswith(".pdf"):
                continue
            documents.append({"titulo": label, "url": urljoin(url, href)})

        identity = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
        return [{
            "id": f"valle-de-abdalajis-pbom-{identity}",
            "municipio": "Valle de Abdalajís",
            "titulo": "Plan Básico de Ordenación Municipal (PBOM)",
            "tipo": "planeamiento_urbanistico",
            "url": url,
            "source": "diputacion_malaga_idemap",
            "origen": "portal_publico_pbom",
            "descripcion": description,
            **({"fase": phase_name} if phase_name else {}),
            "documentos": documents,
        }]

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        temporary.replace(path)
        return {"status": "ok", "rows": len(rows)}

    def _planning_rows(self) -> list[dict[str, Any]]:
        response = requests.get(
            self.config.get("planning_url", self.PLANNING_URL),
            timeout=30,
            headers={"User-Agent": self.USER_AGENT},
        )
        response.raise_for_status()
        return self.parse_planning_page(response.text, response.url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_rows())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps({"source": self.config.get("planning_url", self.PLANNING_URL)}, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
