"""San Andrés y Sauces public notice board and official planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://sanandresysauces.sedelectronica.es/board/"
PLANNING_URL = (
    "https://datos.canarias.es/catalogos/general/dataset/"
    "planeamiento-urbanistico-de-san-andres-y-sauces"
)
USER_AGENT = "homes-municipio-san-andres-y-sauces/1.0"


class _PlanningLinks(HTMLParser):
    """Extract named planning dataset resources and their public target URLs."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._parts = []

    def handle_data(self, data: str) -> None:
        if self._href:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href:
            title = " ".join("".join(self._parts).split())
            if title and any(term in title for term in ("Planeamiento", "Normas Subsidiarias", "Plan General")):
                self.links.append((title, self._href))
            self._href = None
            self._parts = []


class SanAndresYSaucesAdapter(AyuntamientoAdapter):
    """Reader for the municipal Gestiona board and regional planning catalog."""

    def __init__(self, slug: str = "san-andres-y-sauces", config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or BOARD_URL)

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The sede is Gestiona; use its cookie-aware, complete Wicket pager.
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"status": "ok", "rows": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(
            PLANNING_URL,
            timeout=30,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(PLANNING_URL).hostname:
            raise ValueError("Unexpected redirect from official planning catalog")
        parser = _PlanningLinks()
        parser.feed(response.text)
        rows: dict[str, dict] = {}
        for title, href in parser.links:
            target = urljoin(response.url, href)
            host = (urlparse(target).hostname or "").lower()
            if host not in {"datos.canarias.es", "www.idecanarias.es", "geobdp.grafcan.es", "opendata.sitcan.es"}:
                continue
            if "san andrés y sauces" not in title.lower():
                continue
            clean_title = title.removesuffix("ZIP").removesuffix("HTML").strip()
            # The catalog publishes alternate formats and mirrors. Retain one
            # stable entry per title and preserve its first public resource URL.
            key = "san-andres-y-sauces-plan-" + hashlib.sha256(clean_title.encode()).hexdigest()[:20]
            row = {
                "id": key,
                "municipio": "San Andrés y Sauces",
                "codigo_ine": "38033",
                "titulo": clean_title,
                "tipo": "planeamiento_urbanistico",
                "url": target,
                "inventory_url": response.url,
                "source": "Gobierno de Canarias",
                "origen": "catalogo_planeamiento_sistematizado",
                "publication_ready": False,
                "geometry_status": "unavailable",
            }
            if "Plan General" in clean_title:
                dates = re.findall(r"\b(\d{2})/(\d{2})/(\d{4})\b", clean_title)
                if dates:
                    row["fecha_publicacion"] = f"{dates[0][2]}-{dates[0][1]}-{dates[0][0]}"
                    row["publicaciones_oficiales"] = [
                        {"fuente": "BOC", "fecha": f"{dates[0][2]}-{dates[0][1]}-{dates[0][0]}"}
                    ]
                    if len(dates) > 1:
                        row["publicaciones_oficiales"].append(
                            {"fuente": "BOP", "fecha": f"{dates[1][2]}-{dates[1][1]}-{dates[1][0]}"}
                        )
            rows.setdefault(key, row)
        if not rows:
            raise ValueError("Official planning catalog returned no named municipal resources")
        return self._write(Path(out_jsonl), list(rows.values()))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
