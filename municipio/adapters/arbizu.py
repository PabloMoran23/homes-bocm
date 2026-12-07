"""Arbizu official notices and municipal HAPO document inventory."""
from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://www.arbizu.eus/eu/orria/hiri-antolamendurako-plan-orokorra-hapo"
BOARD_URL = "https://arbizu.egoitzaelektronikoa.eus/board/"
HOST = "www.arbizu.eus"
EXPECTED_DOCUMENTS = {"PGOU-HAPO", "Planoak", "Ingurumen azterketa.pdf"}


class _Links(HTMLParser):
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
            self.links.append((title, self._href))
            self._href = None
            self._text = []


class _PdfFrames(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "iframe":
            src = dict(attrs).get("src")
            if src:
                self.urls.append(src)

def parse_planning_page(document: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Parse the linked plan documents without deriving dates or geometry."""
    parser = _Links()
    parser.feed(document)
    documents: dict[str, dict[str, str]] = {}
    for title, href in parser.links:
        if title not in EXPECTED_DOCUMENTS:
            continue
        url = urljoin(page_url, href)
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != HOST or not parsed.path.startswith("/files/pages/"):
            continue
        documents.setdefault(title, {"titulo": title, "url": url})
    if documents.keys() != EXPECTED_DOCUMENTS:
        raise ValueError("La página HAPO no expone los tres documentos municipales esperados")
    return [{
        "id": "arbizu-project-hapo",
        "municipio": "Arbizu",
        "codigo_ine": "31027",
        "titulo": "Hiri Antolamendurako Plan Orokorra (HAPO) de Arbizu",
        "tipo": "planeamiento_urbanistico",
        "fase": None,
        "fecha": None,
        "fecha_publicacion": None,
        "url": page_url,
        "source": "ayuntamiento",
        "origen": "inventario_documental_hapo",
        "documentos": [documents[name] for name in sorted(documents)],
        "publication_ready": False,
        "geometry_status": "No se publica geometría de proyectos en esta página",
        "lat": None,
        "lon": None,
        "geometry": None,
    }]


class ArbizuAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona reader to capture all public board rows."""
        result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            user_agent=str(self.config.get("user_agent") or "homes-municipio-arbizu/1.0"),
        )
        # Gestiona exposes the original file in an iframe on each public
        # preview. Preserve that official link alongside the notice metadata.
        import requests

        for notice in result.anuncios:
            response = requests.get(
                notice["url"], timeout=30,
                headers={"User-Agent": str(self.config.get("user_agent") or "homes-municipio-arbizu/1.0")},
            )
            response.raise_for_status()
            parser = _PdfFrames()
            parser.feed(response.text)
            attachments = []
            for src in parser.urls:
                attachment_url = urljoin(notice["url"], src)
                parsed = urlparse(attachment_url)
                if parsed.scheme == "https" and parsed.hostname == "arbizu.egoitzaelektronikoa.eus" and parsed.path.startswith("/preview/pdf/"):
                    attachments.append({"url": attachment_url})
            if attachments:
                notice["adjuntos"] = attachments
        return result

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        import requests

        url = str(self.config.get("planning_url") or PLANNING_URL)
        response = requests.get(
            url, timeout=30,
            headers={"User-Agent": str(self.config.get("user_agent") or "homes-municipio-arbizu/1.0")},
        )
        response.raise_for_status()
        if response.url != url or urlparse(response.url).hostname != HOST:
            raise ValueError("La fuente de planeamiento redirigió fuera de la página municipal verificada")
        rows = parse_planning_page(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público fiable de licencias"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
