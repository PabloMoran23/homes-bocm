"""Official Navarrete planning inventory and shared Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PGM_URL = "https://www.navarrete.es/ayuntamiento/ayuntamiento/plan-general-municipal"
URBANISMO_URL = "https://www.navarrete.es/servicios/urbanismo"
MUNICIPAL_HOST = "www.navarrete.es"


class _ProjectLinks(HTMLParser):
    """Collect only the content links from the two official planning pages."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._href: str | None = None
        self._text: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            title = " ".join("".join(self._text).split())
            if title:
                self.links.append((title, self._href))
            self._href = None
            self._text = []


def parse_planning_page(page: str, source_url: str) -> list[dict[str, Any]]:
    parser = _ProjectLinks()
    parser.feed(page)
    records: dict[str, dict[str, Any]] = {}
    for title, href in parser.links:
        url = urljoin(source_url, href)
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != MUNICIPAL_HOST:
            continue
        path = parsed.path.lower()
        if not (path.endswith(".pdf") and ("modificacion_pg" in path or "reparcelacio" in path)):
            continue
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        records.setdefault(digest, {
            "id": f"navarrete-proy-{digest}",
            "municipio": "Navarrete",
            "codigo_ine": "26105",
            "titulo": title,
            "tipo": "planeamiento_urbanistico" if "plan general" in title.lower() or "modificación" in title.lower() else "reparcelacion",
            "url": source_url,
            "url_documento": url,
            "source": "ayuntamiento",
            "origen": "inventario_municipal_planeamiento",
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_aprob": None,
            "descripcion": "Documento enlazado desde la página oficial municipal de urbanismo o Plan General Municipal.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El documento no aporta geometría comprobada por este adaptador.",
        })
    return list(records.values())


class NavarreteAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://navarrete.sedelectronica.es")

    def _fetch(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": "homes-municipio-navarrete/1.0"})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError(f"Respuesta demasiado grande: {url}")
            return body.decode(response.headers.get_content_charset() or "utf-8")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": [PGM_URL, URBANISMO_URL], "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows: dict[str, dict[str, Any]] = {}
        for source in (PGM_URL, URBANISMO_URL):
            page = self._fetch(source)
            for record in parse_planning_page(page, source):
                rows.setdefault(record["id"], record)
        return self._write(out_jsonl, list(rows.values()))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
