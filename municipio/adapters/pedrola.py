"""Pedrola municipal planning page adapter; notices use the shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PGOU_URL = "https://www.pedrola.es/areas/urbanismo-vivienda-y-obras/pgou/"


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._in_title = False
        self._link = ""
        self._link_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("h1", "h2"):
            self._in_title = True
        if tag == "a":
            self._link = attrs.get("href", "")
            self._link_text = []

    def handle_data(self, data):
        text = " ".join(data.split())
        if not text:
            return
        self.text_parts.append(text)
        if self._in_title:
            self.title_parts.append(text)
        if self._link:
            self._link_text.append(text)

    def handle_endtag(self, tag):
        if tag in ("h1", "h2"):
            self._in_title = False
        if tag == "a" and self._link:
            self.links.append((self._link, " ".join(self._link_text).strip()))
            self._link = ""
            self._link_text = []


def parse_pgou_page(body: str, source_url: str = PGOU_URL) -> list[dict]:
    """Return the official PGOU record and its linked documents."""
    page = _Page()
    page.feed(body)
    text = " ".join(page.text_parts)
    if "Plan General de Ordenación Urbana" not in text or "Pedrola" not in text:
        raise ValueError("La página no acredita el PGOU de Pedrola")
    links: dict[str, dict[str, str]] = {}
    for href, label in page.links:
        absolute = urljoin(source_url, href)
        host = urlparse(absolute).hostname or ""
        if host not in {"www.pedrola.es", "idearagon.aragon.es"}:
            continue
        if absolute.lower().split("?", 1)[0].endswith((".pdf", ".zip", ".gml")) or "idearagon" in host:
            links.setdefault(absolute, {"titulo": label or "Documento de planeamiento", "url": absolute})
    # The published municipal text states the decision and the publication dates.
    approval = "2022-06-10" if "10 de junio de 2022" in text else None
    publication = "2022-07-09" if "9 de julio" in text and "2022" in text else None
    title = "Plan General de Ordenación Urbana de Pedrola (PGOU)"
    return [{
        "id": "pedrola-pgou-" + hashlib.sha256(source_url.encode()).hexdigest()[:16],
        "municipio": "Pedrola", "codigo_ine": "50204", "titulo": title,
        "tipo": "PGOU", "fase": "aprobación definitiva", "fecha": None,
        "fecha_aprob": approval, "fecha_publicacion": publication,
        "url": source_url, "documentos": list(links.values()),
        "descripcion": "Instrumento municipal de planeamiento general; se conservan los documentos enlazados por el Ayuntamiento.",
        "source": "ayuntamiento", "origen": "planeamiento_municipal",
        "lat": None, "lon": None, "geometry": None,
        "publication_ready": False,
    }]


class PedrolaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        url = str(self.config.get("pgou_url") or PGOU_URL)
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-pedrola/1.0")})
        with urlopen(request, timeout=30) as response:
            body = response.read(3_000_001)
            if len(body) > 3_000_000:
                raise ValueError("La página del PGOU supera el límite de lectura")
            rows = parse_pgou_page(body.decode(response.headers.get_content_charset() or "utf-8"), url)
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias municipales"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
