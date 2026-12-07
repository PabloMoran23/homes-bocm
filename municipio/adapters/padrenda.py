"""Adapter shell for Padrenda; announcements use the shared Gestiona reader."""
from __future__ import annotations

import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter


class PadrendaAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the Xunta public-information case for Padrenda's basic plan."""

    PLANNING_SOURCE = (
        "https://vivendaeinfraestruturas.xunta.gal/es/transparencia/"
        "procedementos-informacion-publica/urbanismo-territorio"
    )
    PLAN_TITLE = "Plan básico municipal del Ayuntamiento de Padrenda (Ourense)"

    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://padrenda.sedelectronica.es/")

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    @classmethod
    def parse_projects(cls, source_html: str) -> list[dict]:
        class Links(HTMLParser):
            def __init__(self):
                super().__init__(convert_charrefs=True)
                self.links = []
                self.current = None

            def handle_starttag(self, tag, attrs):
                if tag == "a":
                    self.current = {"attrs": dict(attrs), "text": []}

            def handle_data(self, data):
                if self.current is not None:
                    self.current["text"].append(data)

            def handle_endtag(self, tag):
                if tag == "a" and self.current is not None:
                    self.links.append(self.current)
                    self.current = None

        parsed = Links()
        parsed.feed(source_html)
        title = re.escape(cls.PLAN_TITLE)
        if not re.search(title, source_html, re.I):
            raise ValueError("Xunta source no longer exposes Padrenda's basic-plan case")
        links = []
        for item in parsed.links:
            label = " ".join("".join(item["text"]).split())
            href = item["attrs"].get("href", "")
            if label == "Anuncio de información pública (DOG) 21/04/2021":
                links.append(("dog", urljoin(cls.PLANNING_SOURCE, href)))
            elif label == "Documentación" and "20210421_Documentacion_Pedrenda.zip" in href:
                links.append(("docs", urljoin(cls.PLANNING_SOURCE, href)))
        by_kind = {kind: url for kind, url in links}
        if set(by_kind) != {"dog", "docs"}:
            raise ValueError("Xunta Padrenda plan case lacks its DOG notice or documents")
        return [{
            "id": "padrenda-plan-basico-municipal-2021",
            "municipio": "Padrenda",
            "codigo_ine": "32056",
            "titulo": cls.PLAN_TITLE,
            "tipo": "planeamiento_urbanistico",
            "fase": "información pública",
            "fecha": None,
            "fecha_publicacion": date(2021, 4, 21).isoformat(),
            "fecha_aprob": None,
            "url": cls.PLANNING_SOURCE,
            "url_documento": by_kind["docs"],
            "documentos": [{"titulo": "Anuncio de información pública (DOG)", "url": by_kind["dog"]}],
            "source": "xunta_galicia",
            "origen": "expediente_planeamiento_informacion_publica",
            "descripcion": "Expediente del Plan básico municipal publicado para información pública.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría del expediente en la fuente de información pública.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(self.PLANNING_SOURCE, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-padrenda/1.0")
        })
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Xunta planning source exceeds bounded response size")
            rows = self.parse_projects(body.decode(response.headers.get_content_charset() or "utf-8"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": self.PLANNING_SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified public granted-licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
