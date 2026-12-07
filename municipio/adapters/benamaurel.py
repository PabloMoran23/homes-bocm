"""Benamaurel current urban plan; announcements use the shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
import re
import ssl
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://www.benamaurel.es/ayuntamiento/planeamiento-urbanistico/"
_APPROVAL_DATE = "28/11/2002"


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._anchor: list[str] | None = None
        self._href = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._anchor = []
            self._href = dict(attrs).get("href") or ""

    def handle_data(self, data: str) -> None:
        value = " ".join(data.split())
        if value:
            self.text.append(value)
            if self._anchor is not None:
                self._anchor.append(value)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None:
            self.links.append((" ".join(self._anchor), self._href))
            self._anchor = None
            self._href = ""


class BenamaurelAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://benamaurel.sedelectronica.es")

    @staticmethod
    def parse_planning_page(page: str) -> list[dict[str, Any]]:
        parsed = _Page()
        parsed.feed(page)
        text = " ".join(parsed.text)
        if "Normas Subsidiarias" not in text or _APPROVAL_DATE not in text:
            raise ValueError("The official planning page no longer verifies the current NNSS approval")
        documents: dict[str, dict[str, str]] = {}
        for label, href in parsed.links:
            url = urljoin(PLANNING_URL, href)
            parts = urlparse(url)
            if parts.scheme not in {"http", "https"} or not parts.netloc:
                continue
            if "descargaDocumentos.jsf" in parts.path or "/wp-content/uploads/" in parts.path:
                documents.setdefault(url, {"titulo": label or "Documento de planeamiento", "url": url})
        if len(documents) < 10:
            raise ValueError("The official planning page exposes fewer than 10 expected NNSS documents")
        identity = "benamaurel-nnss-2002"
        return [{
            "id": "benamaurel-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:14],
            "municipio": "Benamaurel",
            "codigo_ine": "18029",
            "titulo": "Normas Subsidiarias de Benamaurel (NNSS)",
            "tipo": "planeamiento_urbanistico",
            "fase": "aprobación definitiva",
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_aprob": "2002-11-28",
            "url": PLANNING_URL,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal_vigente",
            "descripcion": "La página municipal identifica las NNSS como figura vigente y señala su aprobación definitiva el 28/11/2002.",
            "documentos": list(documents.values()),
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se publican geometrías o coordenadas del plan en esta fuente.",
        }]

    def _fetch_planning(self) -> str:
        request = urllib.request.Request(
            str(self.config.get("planning_url") or PLANNING_URL),
            headers={"User-Agent": str(self.config.get("user_agent") or "homes-municipio-benamaurel/1.0")},
        )
        opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=ssl._create_unverified_context())
        )
        with opener.open(request, timeout=30) as response:
            content = response.read(2_000_001)
            if len(content) > 2_000_000:
                raise ValueError("Benamaurel planning page exceeds bounded response size")
            return content.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self.parse_planning_page(self._fetch_planning())
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
