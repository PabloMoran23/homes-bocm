"""Official Guadiana planning document page and disabled licence feed."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLAN_SOURCE = "https://www.ayuntamientoguadiana.es/p/blog-page_19.html"
USER_AGENT = "homes-municipio-guadiana/1.0"


class _PlanPage(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.headings: list[str] = []
        self.in_heading = False
        self.heading_parts: list[str] = []
        self.in_anchor = False
        self.anchor_parts: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag in ("h1", "h2"):
            self.in_heading = True
            self.heading_parts = []
        if tag == "a":
            self.in_anchor = True
            self.anchor_parts = []
            self.href = attrs_dict.get("href") or ""

    def handle_data(self, data: str) -> None:
        if self.in_heading:
            self.heading_parts.append(data)
        if self.in_anchor:
            self.anchor_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("h1", "h2") and self.in_heading:
            self.headings.append(" ".join("".join(self.heading_parts).split()))
            self.in_heading = False
        if tag == "a" and self.in_anchor:
            href = getattr(self, "href", "")
            title = " ".join("".join(self.anchor_parts).split())
            if href and title:
                self.links.append((title, href))
            self.in_anchor = False


def parse_plan_page(page: str) -> list[dict[str, Any]]:
    """Return the published municipal Plan General and source document links."""
    parsed = _PlanPage()
    parsed.feed(page)
    title = next((heading for heading in parsed.headings if "plan general municipal de guadiana" in heading.lower()), "")
    if "plan general municipal de guadiana" not in title.lower():
        raise ValueError("La página oficial no identifica el Plan General Municipal de Guadiana")
    if "aprobación inicial" not in title.lower():
        raise ValueError("La página ya no acredita la fase de aprobación inicial")
    documents = [
        {"titulo": name, "url": url}
        for name, url in parsed.links
        if url.startswith("https://app.box.com/")
    ]
    if not documents:
        raise ValueError("La página del Plan General no expone documentos oficiales enlazados")
    identity = "|".join([PLAN_SOURCE, title, *(d["url"] for d in documents)])
    return [{
        "id": "guadiana-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
        "municipio": "Guadiana",
        "codigo_ine": "06903",
        "titulo": title,
        "tipo": "Plan General Municipal",
        "fase": "aprobación inicial",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_aprob": None,
        "url": PLAN_SOURCE,
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "documentos": documents,
        "descripcion": "Documentación del Plan General Municipal enlazada por el Ayuntamiento.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría asociada a esta ficha de planeamiento.",
    }]


class GuadianaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ayuntamientoguadiana.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLAN_SOURCE, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("La página del Plan General supera el límite de lectura")
            rows = parse_plan_page(body.decode(response.headers.get_content_charset() or "utf-8"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLAN_SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        # This is a single official plan page, refreshed as a complete snapshot.
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
