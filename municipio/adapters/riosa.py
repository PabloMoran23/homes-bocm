"""Official Riosa planning document inventory.

Notices are read by the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_URL = "https://www.ayuntamientoriosa.com/normativa-urbanistica"
USER_AGENT = "homes-municipio-riosa/1.0"
MAX_BYTES = 2_000_000
PLAN_LINK_TEXT = "Plan General de Ordenación y Catalogo urbanístico Ayuntamiento de Riosa"


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            self.links.append((" ".join("".join(self._text).split()), self._href))
            self._href = None
            self._text = []


def parse_planning_inventory(page_html: str, page_url: str = PLANNING_URL) -> list[dict[str, object]]:
    """Return the named municipal plan document, failing closed if it vanishes."""
    parsed = _Links()
    parsed.feed(page_html)
    matches = []
    for label, href in parsed.links:
        target = urljoin(page_url, href)
        parsed_url = urlparse(target)
        if (label.casefold() == PLAN_LINK_TEXT.casefold()
                and parsed_url.scheme == "https"
                and parsed_url.hostname == "www.ayuntamientoriosa.com"
                and "/documents/" in parsed_url.path
                and ".pdf" in parsed_url.path.lower()):
            matches.append(target)
    if len(set(matches)) != 1:
        raise ValueError("Riosa municipal planning page no longer exposes one verified Plan General document")
    document_url = matches[0]
    record_id = "riosa-plan-" + hashlib.sha256(document_url.encode("utf-8")).hexdigest()[:20]
    return [{
        "id": record_id,
        "municipio": "Riosa",
        "codigo_ine": "33058",
        "titulo": PLAN_LINK_TEXT,
        "tipo": "Plan General de Ordenación y Catálogo Urbanístico",
        "url": page_url,
        "url_documento": document_url,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_municipal",
        "fecha": None,
        "fecha_publicacion": None,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se publica geometría ni fecha en la página de inventario consultada",
    }]


class RiosaAyuntamientoAdapter(AyuntamientoAdapter):
    def _planning_records(self) -> list[dict[str, object]]:
        source = str(self.config.get("planning_url") or PLANNING_URL)
        if source != PLANNING_URL:
            raise ValueError("Unexpected Riosa planning source URL")
        request = Request(source, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != "www.ayuntamientoriosa.com":
                raise ValueError("Unexpected redirect from Riosa planning inventory")
            content = response.read(MAX_BYTES + 1)
            if len(content) > MAX_BYTES:
                raise ValueError("Riosa planning inventory exceeds bounded response size")
            charset = response.headers.get_content_charset() or "utf-8"
        return parse_planning_inventory(content.decode(charset), source)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, object]]) -> dict[str, object]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)
