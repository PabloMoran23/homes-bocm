"""Official Cilleros planning page; notices are read by the shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://ayuntamientodecilleros.es/plan-general-de-ordenacion-urbana"
OFFICIAL_HOST = "ayuntamientodecilleros.es"


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._anchor: list[str] = []
        self._in_anchor = False
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._anchor = []
            self._in_anchor = True

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if self._in_anchor:
            self._anchor.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_anchor:
            if self._href:
                self.links.append((" ".join("".join(self._anchor).split()), self._href))
            self._href = None
            self._in_anchor = False


def parse_planning_page(page: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return the documented municipal PGOU item and its official documents."""
    parsed = _Page()
    parsed.feed(page)
    body = " ".join(" ".join(parsed.text).split())
    if "PLAN GENERAL DE ORDENACIÓN URBANA" not in body.upper():
        raise ValueError("Cilleros PGOU page no longer documents the municipal plan")
    links: list[tuple[str, str]] = []
    for title, href in parsed.links:
        absolute = urljoin(page_url, href)
        target = urlparse(absolute)
        host = target.hostname or ""
        path = target.path.lower()
        if (
            host.lower() == OFFICIAL_HOST
            and path.startswith("/wp-content/uploads/")
            and path.endswith((".pdf", ".doc", ".docx", ".zip"))
            and title
        ):
            links.append((title, absolute))
    if not links:
        raise ValueError("Cilleros PGOU page exposes no official document links")
    records = []
    for title, document_url in links:
        key = "cilleros-plan-" + hashlib.sha256(document_url.encode()).hexdigest()[:16]
        records.append({
            "id": key,
            "municipio": "Cilleros",
            "codigo_ine": "10064",
            "titulo": title,
            "tipo": "PGOU",
            "fase": "información previa a la aprobación inicial",
            "fecha": None,
            "fecha_publicacion": None,
            "url": page_url,
            "url_documento": document_url,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "No se publica geometría verificable en la fuente consultada",
        })
    return records


class CillerosAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-cilleros/1.0")
        })
        with urlopen(request, timeout=30) as response:
            if (urlparse(response.geturl()).hostname or "").lower() != OFFICIAL_HOST:
                raise ValueError("Unexpected redirect from Cilleros PGOU page")
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Cilleros PGOU page exceeds bounded response size")
            rows = parse_planning_page(
                raw.decode(response.headers.get_content_charset() or "utf-8"), response.geturl()
            )
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
