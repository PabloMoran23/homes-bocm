"""Jacarilla's official planning document inventory; notices use shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

URBANISMO_URL = "https://www.jacarilla.es/el-ayuntamiento/urbanismo/"
HOST = "www.jacarilla.es"


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._href: str | None = None
        self._text: list[str] = []
        self.items: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.items.append((" ".join("".join(self._text).split()), self._href))
            self._href = None
            self._text = []


def parse_planning_inventory(document: str, source_url: str = URBANISMO_URL) -> list[dict[str, Any]]:
    """Return named planning instruments and their official linked documents."""
    links = _Links()
    links.feed(document)
    plan_docs: dict[str, dict[str, str]] = {}
    consultation: dict[str, str] | None = None
    for label, href in links.items:
        # Two map links on the official page are malformed as ``http:/wp-content``.
        # Their path is otherwise the same site-root upload path used by every
        # other plan sheet; normalize that broken scheme to the page's origin.
        if re.match(r"^https?:/wp-content/", href, re.I):
            href = re.sub(r"^https?:/", "/", href, flags=re.I)
        target = urljoin(source_url, href)
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != HOST:
            continue
        if not parsed.path.lower().endswith(".pdf"):
            continue
        clean_label = re.sub(r"\s+", " ", label).strip()
        doc = {"titulo": clean_label, "url": target}
        if "ENCUESTA DEL PLAN DE PARTICIPACIÓN PÚBLICA" in clean_label.upper():
            consultation = doc
        elif clean_label.upper().startswith("PLAN GENERAL DE JACARILLA") or re.fullmatch(r"(?:OE|OP)-\d[A-Z]?", clean_label, re.I):
            plan_docs.setdefault(target, doc)

    if not consultation or not any("PLAN GENERAL DE JACARILLA" in d["titulo"].upper() for d in plan_docs.values()):
        raise ValueError("Jacarilla planning page no longer exposes the verified PGOU and Modificación puntual nº 1 documents")

    plan_id = "jacarilla-proy-" + hashlib.sha256((URBANISMO_URL + "|pgou").encode()).hexdigest()[:16]
    modification_id = "jacarilla-proy-" + hashlib.sha256(consultation["url"].encode()).hexdigest()[:16]
    return [
        {
            "id": plan_id,
            "municipio": "Jacarilla",
            "codigo_ine": "03080",
            "titulo": "Plan General de Jacarilla",
            "tipo": "planeamiento_urbanistico",
            "fecha": None,
            "fecha_publicacion": None,
            "url": URBANISMO_URL,
            "url_documento": next(d["url"] for d in plan_docs.values() if "PLAN GENERAL DE JACARILLA" in d["titulo"].upper()),
            "documentos": sorted(plan_docs.values(), key=lambda item: item["titulo"]),
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "El inventario documental no expone geometría descargable estructurada",
        },
        {
            "id": modification_id,
            "municipio": "Jacarilla",
            "codigo_ine": "03080",
            "titulo": "Encuesta del Plan de Participación Pública del Estudio de Integración Paisajística de la Modificación Puntual nº 1 de Jacarilla",
            "tipo": "modificacion_planeamiento_urbanistico",
            "fecha": None,
            "fecha_publicacion": None,
            "url": URBANISMO_URL,
            "url_documento": consultation["url"],
            "documentos": [consultation],
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "No se expone geometría estructurada en el inventario documental",
        },
    ]


def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return {"status": "ok", "rows": len(rows), "publication_ready": False}


class JacarillaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.jacarilla.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        source = str(self.config.get("urbanismo_url") or URBANISMO_URL)
        request = Request(source, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-jacarilla/1.0")})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.url).hostname != HOST:
                raise ValueError("Unexpected redirect away from official Jacarilla planning site")
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Jacarilla planning page exceeds bounded response size")
            text = raw.decode(response.headers.get_content_charset() or "utf-8", "replace")
        rows = parse_planning_inventory(text, source)
        return {**_write(Path(out_jsonl), rows), "source": source, "coverage": "current_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**_write(Path(out_jsonl), []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
