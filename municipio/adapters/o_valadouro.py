"""Fuentes oficiales de planificación de O Valadouro."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLAN_URL = "https://www.valadouro.gal/plan-de-ordenacion-municipal/"
PXOM_TITLE = "Plan Xeral de Ordenación Municipal de O Valadouro (PXOM)"


class _PlanPage(HTMLParser):
    """Retain visible plan content and document links from the official page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.heading = False
        self.in_link = False
        self.link_href = ""
        self.link_text: list[str] = []
        self.paragraph = False
        self.paragraph_text: list[str] = []
        self.paragraphs: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_map = dict(attrs)
        if tag in ("h1", "h2", "h3", "h4"):
            self.heading = True
        if tag == "p":
            self.paragraph = True
            self.paragraph_text = []
        if tag == "a":
            self.in_link = True
            self.link_href = attrs_map.get("href") or ""
            self.link_text = []

    def handle_data(self, data: str) -> None:
        if self.in_link:
            self.link_text.append(data)
        if self.paragraph:
            self.paragraph_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.in_link:
            label = " ".join("".join(self.link_text).split())
            if self.link_href and label:
                self.links.append((label, self.link_href))
            self.in_link = False
        if tag == "p" and self.paragraph:
            value = " ".join("".join(self.paragraph_text).split())
            if value:
                self.paragraphs.append(value)
            self.paragraph = False
        if tag in ("h1", "h2", "h3", "h4"):
            self.heading = False


def parse_plan_page(page: str) -> list[dict[str, Any]]:
    """Parse the current official PXOM entry; no crawl-time dates are inferred."""
    parsed = _PlanPage()
    parsed.feed(page)
    content = " ".join(parsed.paragraphs).lower()
    if "plan de ordenación municipal" not in page.lower() or "avaliación ambiental estratéxica" not in content:
        raise ValueError("La página oficial ya no acredita el proceso del PXOM")

    attachments = []
    for label, href in parsed.links:
        lowered = label.lower()
        if "documento" in lowered or "alternativa" in lowered:
            if href.startswith("http://") or href.startswith("https://"):
                attachments.append({"titulo": label, "url": href})
            elif href.startswith("/"):
                attachments.append({"titulo": label, "url": "https://www.valadouro.gal" + href})
    if not attachments:
        raise ValueError("La página oficial no expone enlaces verificables del PXOM")

    identity = PLAN_URL
    return [{
        "id": "o-valadouro-pxom-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "municipio": "O Valadouro",
        "codigo_ine": "27063",
        "titulo": PXOM_TITLE,
        "tipo": "PXOM",
        "fase": "elaboración; documento de inicio para evaluación ambiental estratégica",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_acuerdo": None,
        "url": PLAN_URL,
        "url_documento": attachments[0]["url"],
        "adjuntos": attachments,
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "descripcion": " ".join(parsed.paragraphs),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "La página municipal no publica geometría verificable del PXOM.",
    }]


class OValadouroAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.valadouro.gal")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLAN_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-o-valadouro/1.0")})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("La página del PXOM supera el límite de lectura")
            page = body.decode(response.headers.get_content_charset() or "utf-8")
        rows = parse_plan_page(page)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLAN_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
