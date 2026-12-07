"""Official Ablitas planning document inventory."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

SOURCE = "https://ablitas.es/normativa-municipal/"
HOST = "ablitas.es"


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.href = ""
        self.parts: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href") or ""
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            title = " ".join(" ".join(self.parts).split())
            self.links.append((title, self.href))
            self.href, self.parts = "", []


def parse_planning_inventory(document: str) -> list[dict[str, str | None]]:
    """Extract named municipal PGM documents; leave publication dates unknown."""
    parser = _Links()
    parser.feed(document)
    records: dict[str, dict[str, str | None]] = {}
    for title, href in parser.links:
        parsed = urlparse(href)
        if parsed.hostname != HOST or not parsed.path.startswith("/wp-content/uploads/"):
            continue
        plain_title = "".join(c for c in unicodedata.normalize("NFD", title) if unicodedata.category(c) != "Mn")
        if not re.search(r"plan general|planeamiento urbanistico|planos de (?:informacion|ordenacion)|anuncio y modificacion|aprobacion definitiva del texto", plain_title, re.I):
            continue
        key = "ablitas-plan-" + hashlib.sha256(href.encode("utf-8")).hexdigest()[:16]
        records.setdefault(key, {
            "id": key,
            "municipio": "Ablitas",
            "codigo_ine": "31006",
            "titulo": title,
            "tipo": "documentación del Plan General Municipal",
            "fecha": None,
            "fecha_publicacion": None,
            "url": SOURCE,
            "url_documento": href,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "El inventario documental no ofrece geometría vinculada",
        })
    if not records:
        raise ValueError("La página de normativa municipal ya no expone documentos del PGM")
    return list(records.values())


class AblitasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://ablitas.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(SOURCE, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-ablitas/1.0")})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.url).hostname != HOST:
                raise ValueError("Redirección fuera del dominio oficial municipal")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("La página de planeamiento supera el límite de lectura")
            charset = response.headers.get_content_charset() or "utf-8"
        rows = parse_planning_inventory(body.decode(charset, "replace"))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified complete public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
