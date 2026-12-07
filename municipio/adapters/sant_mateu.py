"""Sant Mateu official planning inventory and shared Gestiona notice board."""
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

PLANNING_URL = "https://santmateu.com/modificacio-puntual-no-5/"
PLANNING_HOST = "santmateu.com"
PDF_PATH = re.compile(r"/wp-content/uploads/[^?#]+\.pdf(?:[?#]|$)", re.I)


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchor: dict[str, str] | None = None
        self.parts: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.anchor = {key: value or "" for key, value in attrs}
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.anchor is not None:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.anchor is not None:
            self.links.append((" ".join(" ".join(self.parts).split()), self.anchor.get("href", "")))
            self.anchor = None


def parse_planning_page(source_html: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Parse the municipality's named Modificació puntual nº 5 document page."""
    host = (urlparse(page_url).hostname or "").lower()
    if host != PLANNING_HOST or urlparse(page_url).path.rstrip("/") != "/modificacio-puntual-no-5":
        raise ValueError("Unexpected Sant Mateu planning inventory URL")
    parsed = _Page()
    parsed.feed(source_html)
    docs: dict[str, dict[str, str]] = {}
    for label, href in parsed.links:
        target = urljoin(page_url, href)
        parts = urlparse(target)
        if parts.hostname != PLANNING_HOST or not PDF_PATH.search(parts.path):
            continue
        target = parts._replace(query="", fragment="").geturl()
        docs.setdefault(target, {"titulo": label, "url": target})
    if not docs:
        raise ValueError("Sant Mateu planning page no longer exposes its municipal source documents")
    key = "sant-mateu-plan-" + hashlib.sha256(page_url.encode()).hexdigest()[:16]
    return [{
        "id": key,
        "municipio": "Sant Mateu",
        "codigo_ine": "12100",
        "titulo": "Modificació puntual nº 5 Sant Mateu",
        "tipo": "modificación puntual de planeamiento",
        "url": page_url,
        "url_documento": docs[next(iter(docs))]["url"],
        "documentos": list(docs.values()),
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_municipal",
        "publication_ready": False,
        "geometry_status": "No se ha verificado geometría del expediente",
    }]


class SantMateuAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://santmateu.sedelectronica.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-sant-mateu/1.0")})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != PLANNING_HOST:
                raise ValueError("Unexpected redirect from Sant Mateu planning source")
            content = response.read(2_000_001)
            if len(content) > 2_000_000:
                raise ValueError("Sant Mateu planning page exceeds bounded response size")
            html = content.decode(response.headers.get_content_charset() or "utf-8", "replace")
        rows = parse_planning_page(html, url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
