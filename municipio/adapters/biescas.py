"""Lectores de planeamiento y anuncios públicos del Ayuntamiento de Biescas."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLAN_URL = "https://www.biescas.es/secretaria/urbanismo/plan-general-de-ordenacion-urbana/"
USER_AGENT = "homes-municipio-biescas/1.0"


class _PlanLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.heading = False
        self.heading_text: list[str] = []
        self.has_plan_heading = False
        self.links: list[tuple[str, str]] = []
        self.current_href = ""
        self.current_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag in ("h1", "h2"):
            self.heading = True
            self.heading_text = []
        if tag == "a":
            self.current_href = attrs_dict.get("href") or ""
            self.current_text = []

    def handle_data(self, data: str) -> None:
        if self.heading:
            self.heading_text.append(data)
        if self.current_href:
            self.current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("h1", "h2") and self.heading:
            heading = " ".join("".join(self.heading_text).split()).lower()
            if "plan general de ordenación urbana" in heading:
                self.has_plan_heading = True
            self.heading = False
        if tag == "a" and self.current_href:
            self.links.append((" ".join("".join(self.current_text).split()), self.current_href))
            self.current_href = ""
            self.current_text = []


class BiescasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.biescas.es")

    @staticmethod
    def parse_plan(page: str) -> list[dict[str, Any]]:
        parsed = _PlanLinks()
        parsed.feed(page)
        docs = [(label, href) for label, href in parsed.links
                if label and ".pdf" in href.lower() and href.startswith("https://www.biescas.es/")]
        if not parsed.has_plan_heading or not docs:
            raise ValueError("La página oficial no expone el PGOU y sus documentos")
        identity = PLAN_URL
        return [{
            "id": "biescas-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Biescas",
            "codigo_ine": "22059",
            "titulo": "Plan General de Ordenación Urbana de Biescas",
            "tipo": "PGOU",
            "fase": "planeamiento municipal vigente publicado",
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_aprob": None,
            "url": PLAN_URL,
            "url_documento": docs[0][1],
            "documentos": [{"titulo": title, "url": url} for title, url in docs],
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal",
            "descripcion": "Página municipal de planeamiento con textos, fichas y planos del PGOU.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría vectorial municipal.",
        }]

    def _plan_rows(self) -> list[dict[str, Any]]:
        request = Request(PLAN_URL, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            content = response.read(2_000_001)
            if len(content) > 2_000_000:
                raise ValueError("La página de planeamiento supera el límite de lectura")
            page = content.decode(response.headers.get_content_charset() or "utf-8")
        return self.parse_plan(page)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._plan_rows()
        self._write(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": PLAN_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            user_agent=self.config.get("user_agent", USER_AGENT),
        )
