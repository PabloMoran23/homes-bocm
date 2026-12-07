"""Fuentes oficiales de anuncios y planeamiento de Torre del Bierzo."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = (
    "https://torredelbierzo.sedelectronica.es/transparency/"
    "5329d8f4-fbae-4a2b-bb96-443cfa7c14b7/"
)
PLANNING_SOURCE = "https://torredelbierzo.es/"
MUNICIPAL_HOME = "https://torredelbierzo.es/"
ORDINANCES_URL = "https://torredelbierzo.es/ordenanzas-vigentes-ayuntamiento-torre-del-bierzo/"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _spanish_date(value: str) -> str | None:
    match = re.search(r"([a-záéíóú]+)\s+(\d{1,2}),?\s+(\d{4})", value.strip().lower())
    if not match or match.group(1) not in MONTHS:
        return None
    try:
        return date(int(match.group(3)), MONTHS[match.group(1)], int(match.group(2))).isoformat()
    except ValueError:
        return None


def _exposure_deadline(title: str) -> str | None:
    match = re.search(
        r"hasta el\s+(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})",
        title.lower(),
    )
    if not match or match.group(2) not in MONTHS:
        return None
    try:
        return date(int(match.group(3)), MONTHS[match.group(2)], int(match.group(1))).isoformat()
    except ValueError:
        return None


class _NoticeSection(HTMLParser):
    """Links within the municipal homepage section headed Tablón de anuncios."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.collecting = False
        self.heading = False
        self.heading_parts: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.heading = True
            self.heading_parts = []
        if self.collecting and tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(urljoin(MUNICIPAL_HOME, href))

    def handle_data(self, data: str) -> None:
        if self.heading:
            self.heading_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self.heading:
            heading = " ".join("".join(self.heading_parts).split()).casefold()
            if self.collecting:
                self.collecting = False
            if heading == "tablón de anuncios":
                self.collecting = True
            self.heading = False


class _PlanningRows(HTMLParser):
    """Extract the public document labels in the municipal planning folder."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_label = False
        self.parts: list[str] = []
        self.labels: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "tr":
            self.in_row = True
        if self.in_row and tag == "a" and "gIconLink exp" in (attrs_dict.get("class") or ""):
            self.in_label = True
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.in_label:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.in_label:
            label = " ".join("".join(self.parts).split())
            if label:
                self.labels.append(label)
            self.in_label = False
        elif tag == "tr":
            self.in_row = False


class _PdfLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.current: str | None = None
        self.parts: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            href = dict(attrs).get("href")
            if href and ".pdf" in href.lower():
                self.current = href
                self.parts = []

    def handle_data(self, data: str) -> None:
        if self.current:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.current:
            self.links.append((self.current, " ".join("".join(self.parts).split())))
            self.current = None


class TorreDelBierzoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://torredelbierzo.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # This is a Gestiona board; use its shared session-aware paginator.
        board = read_board(board_url)
        records = {row["id"]: row for row in board.anuncios}
        truncated = board.truncated
        user_agent = str(self.config.get("user_agent", "homes-municipio-torre-del-bierzo/1.0"))

        def fetch(url: str) -> str:
            request = Request(url, headers={"User-Agent": user_agent})
            with urlopen(request, timeout=30) as response:
                payload = response.read(2_000_001)
                if len(payload) > 2_000_000:
                    raise ValueError(f"Respuesta oficial supera el límite: {url}")
                return payload.decode(response.headers.get_content_charset() or "utf-8")

        try:
            home = fetch(str(self.config.get("municipal_home") or MUNICIPAL_HOME))
            section = _NoticeSection()
            section.feed(home)
            page_urls = list(dict.fromkeys(section.links))
            for page_url in page_urls:
                if page_url.rstrip("/") == ORDINANCES_URL.rstrip("/"):
                    ordinances = _PdfLinks()
                    ordinances.feed(fetch(page_url))
                    for href, label in ordinances.links:
                        document_url = urljoin(page_url, href)
                        title = label or document_url.rsplit("/", 1)[-1]
                        identity = hashlib.sha256(document_url.encode()).hexdigest()[:20]
                        records.setdefault(f"torre-del-bierzo-web-{identity}", {
                            "id": f"torre-del-bierzo-web-{identity}",
                            "fuente_original": "tablón municipal web",
                            "url": page_url,
                            "url_documento": document_url,
                            "titulo": title,
                            "categoria": "Ordenanzas vigentes",
                            "descripcion": "Documento enlazado desde la página municipal de ordenanzas vigentes.",
                        })
                elif page_url.startswith("https://torredelbierzo.es/"):
                    article = fetch(page_url)
                    title_match = re.search(r'<h[1-6][^>]*class="post-title"[^>]*>(.*?)</h[1-6]>', article, re.I | re.S)
                    title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", title_match.group(1))).strip() if title_match else page_url
                    date_match = re.search(r'<div class="post-meta-date">\s*([^<]+)', article, re.I)
                    published = _spanish_date(date_match.group(1)) if date_match else None
                    category = "Noticias" if re.search(r"\bcategory-noticias\b", article, re.I) else None
                    document_links = _PdfLinks()
                    document_links.feed(article)
                    attachments = [urljoin(page_url, href) for href, _ in document_links.links]
                    identity = hashlib.sha256(page_url.encode()).hexdigest()[:20]
                    records.setdefault(f"torre-del-bierzo-web-{identity}", {
                        "id": f"torre-del-bierzo-web-{identity}",
                        "fuente_original": "tablón municipal web",
                        "url": page_url,
                        "titulo": title,
                        "fecha_publicacion": published,
                        "categoria": category,
                        "descripcion": title,
                        "adjuntos": attachments,
                    })
        except Exception:
            # Keep all records read so far, but signal that the multi-source
            # municipal listing could not be fully checked.
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=board.clicks, truncated=truncated)

    @staticmethod
    def parse_planning(html: str) -> list[dict[str, Any]]:
        parser = _PlanningRows()
        parser.feed(html)
        titles = [label for label in parser.labels if re.search(r"\bNUM\b", label, re.I)]
        if not titles:
            raise ValueError("El directorio municipal de planeamiento no expone registros NUM")
        records = []
        for title in titles:
            # The source provides consultation deadlines within the document
            # title; those dates describe exposure deadlines, not plan approval
            # or publication dates, so no event date is manufactured here.
            identity = hashlib.sha256(f"{PLANNING_URL}|{title}".encode()).hexdigest()[:16]
            records.append({
                "id": f"torre-del-bierzo-plan-{identity}",
                "municipio": "Torre del Bierzo",
                "codigo_ine": "24170",
                "titulo": title,
                "tipo": "Normas Urbanísticas Municipales",
                "fase": "información pública / aprobación inicial",
                "fecha": None,
                "fecha_publicacion": None,
                "fecha_aprob": None,
                "fecha_fin_exposicion": _exposure_deadline(title),
                "url": PLANNING_SOURCE,
                "url_documento": PLANNING_URL,
                "source": "ayuntamiento",
                "origen": "planeamiento_municipal",
                "descripcion": "Registro del directorio oficial de planeamiento municipal.",
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El directorio no aporta geometría del instrumento.",
            })
        return records

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(
            str(self.config.get("planning_url") or PLANNING_URL),
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-torre-del-bierzo/1.0")},
        )
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("El directorio municipal de planeamiento supera el límite de lectura")
            records = self.parse_planning(body.decode(response.headers.get_content_charset() or "utf-8"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"status": "ok", "rows": len(records), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
