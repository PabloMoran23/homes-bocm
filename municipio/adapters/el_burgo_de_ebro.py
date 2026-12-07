"""Adapter shell for El Burgo de Ebro's official Gestiona sede.

The public announcement board is read by the shared ``gestiona_board`` reader;
this adapter does not replace or filter that capture.
"""

from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = (
    "https://burgodeebro.cumpletransparencia.es/burgodeebro/Ordenacion/"
    "planes-de-ordenacion-urbana-y-modificaciones-al-pgou-y-plane"
)
PLANNING_HOST = "burgodeebro.cumpletransparencia.es"
PLANNING_PATH = "/Entidades/burgodeebro/Ordenacion/PLANES"


class _PlanningLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href = ""
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href") or ""
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((self.href, " ".join("".join(self.text).split())))
            self.href = ""
            self.text = []


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Parse named planning documents listed by the municipal transparency portal."""
    parsed = _PlanningLinks()
    parsed.feed(page)
    rows: dict[str, dict[str, Any]] = {}
    for href, label in parsed.links:
        target = urljoin(page_url, href)
        parts = urlparse(target)
        if (
            parts.scheme != "https"
            or parts.hostname != PLANNING_HOST
            or not parts.path.startswith(PLANNING_PATH)
            or not parts.path.lower().endswith(".pdf")
        ):
            continue
        filename = unquote(parts.path.rsplit("/", 1)[-1])
        label_key = re.sub(r"[()\s]", "", label).lower()
        title = filename if label_key in {"consultarinformación", "consultardocumento"} or not label else label
        title = re.sub(r"\s+", " ", title).strip()
        row_id = "el-burgo-de-ebro-plan-" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:20]
        rows[row_id] = {
            "id": row_id,
            "municipio": "El Burgo de Ebro",
            "codigo_ine": "50062",
            "titulo": title,
            "tipo": "documento de planeamiento urbanístico",
            "url": page_url,
            "url_documento": target,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "No se publica geometría vinculada al documento",
            "lat": None,
            "lon": None,
            "geometry": None,
        }
    if not rows:
        raise ValueError("El inventario municipal de modificaciones del PGOU no expone documentos")
    return list(rows.values())


class ElBurgoDeEbroAdapter(AyuntamientoAdapter):
    slug = "el-burgo-de-ebro"
    base_url = "https://elburgodeebro.sedelectronica.es"

    def __init__(
        self,
        slug: str = "el-burgo-de-ebro",
        config: dict[str, Any] | None = None,
        base_url: str = "",
    ):
        super().__init__(slug=slug, config=config, base_url=base_url or self.base_url)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado una fuente pública fiable de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado una fuente pública fiable de licencias")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-el-burgo-de-ebro/1.0"})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != PLANNING_HOST:
                raise ValueError("Redirección inesperada del inventario de planeamiento")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("La página de planeamiento supera el límite de lectura")
            rows = parse_planning_inventory(body.decode(response.headers.get_content_charset() or "utf-8"), response.geturl())
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
