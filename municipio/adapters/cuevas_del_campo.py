"""Cuevas del Campo notice sources and disabled urbanism inventories.

The primary list is the official Gestiona board. The municipal website also
publishes a separate curated "Anuncios" section, which is merged into the
shared board result without filtering by subject.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_ANNOUNCEMENTS = "https://cuevasdelcampo.es/participacion/anuncios/"
MUNICIPAL_ARCHIVES = (
    ("https://cuevasdelcampo.es/ayuntamiento/bandos-municipales/", "Bandos Municipales", "/export/sites/CuevasDelCampo/.galleries/Bandos-Municipales/"),
    ("https://cuevasdelcampo.es/ayuntamiento/ordenanzas/", "Ordenanzas", "/export/sites/CuevasDelCampo/.galleries/Ordenanzas-Municipales-Documentos/"),
)
USER_AGENT = "homes-municipio-cuevas-del-campo/1.0"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(r"(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo)?\s*(\d{1,2})\s+de\s+(\w+)\s+(\d{4})", re.I)


def _article_date(text: str) -> str | None:
    match = _DATE.search(text.lower())
    if not match or match.group(2) not in MONTHS:
        return None
    try:
        return date(int(match.group(3)), MONTHS[match.group(2)], int(match.group(1))).isoformat()
    except ValueError:
        return None


def _announcement_links(html: str, page_url: str) -> list[tuple[str, str]]:
    """Return the article links under the municipal site's ANUNCIOS heading."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".formatter.noticia.SagaContenidos") or soup.select_one(".contenido") or soup
    in_announcements = False
    links: dict[str, tuple[str, str]] = {}
    for node in content.find_all(["h2", "h3", "a"]):
        if node.name == "h2":
            in_announcements = "anuncios" == node.get_text(" ", strip=True).strip().lower()
        elif in_announcements and node.name == "a":
            href = urljoin(page_url, node.get("href", ""))
            path = urlparse(href).path
            if path.startswith("/participacion/anuncios/") and path.rstrip("/") != "/participacion/anuncios":
                title_node = node.find_next("h3")
                title = title_node.get_text(" ", strip=True) if title_node else node.get_text(" ", strip=True)
                if title and title.lower() != "ir al detalle":
                    links.setdefault(href, (title, href))
    return list(links.values())


def _article_record(title: str, url: str, html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".contenido") or soup
    text = " ".join(content.stripped_strings)
    date_value = _article_date(text)
    attachments = []
    for anchor in content.select("a[href]"):
        target = urljoin(url, anchor["href"])
        if "/pdflink/" in urlparse(target).path:
            attachments.append({"titulo": anchor.get_text(" ", strip=True) or "Documento adjunto", "url": target})
    canonical = url.split("#", 1)[0]
    return {
        "id": "cuevas-del-campo-web-" + hashlib.sha256(canonical.encode()).hexdigest()[:20],
        "fuente": "web_municipal",
        "sede": "cuevasdelcampo.es",
        "documento_id": None,
        "url": canonical,
        "titulo": title,
        "fecha_publicacion": date_value,
        "categoria": "Anuncios",
        "descripcion": text,
        "adjuntos": attachments,
    }


def _archive_records(html: str, page_url: str, category: str, path_prefix: str) -> list[dict[str, Any]]:
    """Extract the published PDF records from one official municipal archive."""
    soup = BeautifulSoup(html, "html.parser")
    records = {}
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        title = anchor.get_text(" ", strip=True)
        if (
            parsed.hostname not in {"cuevasdelcampo.es", "www.cuevasdelcampo.es"}
            or not parsed.path.startswith(path_prefix)
            or not parsed.path.lower().endswith(".pdf")
            or not title
        ):
            continue
        identity = hashlib.sha256(f"{page_url}|{target}".encode()).hexdigest()[:20]
        records[identity] = {
            "id": f"cuevas-del-campo-archive-{identity}",
            "fuente": "web_municipal",
            "sede": "cuevasdelcampo.es",
            "documento_id": None,
            "url": page_url,
            "titulo": title,
            "fecha_publicacion": None,
            "categoria": category,
            "adjuntos": [{"titulo": title, "url": target}],
        }
    return list(records.values())


class CuevasDelCampoAyuntamientoAdapter(AyuntamientoAdapter):
    """Shared Gestiona board plus the municipality's own announcement page."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        rows = {row["id"]: row for row in board.anuncios}
        truncated = board.truncated
        try:
            response = requests.get(
                MUNICIPAL_ANNOUNCEMENTS,
                timeout=30,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            if len(response.content) > 2_000_000:
                raise ValueError("municipal announcement page exceeds 2 MB")
            page_url = response.url
            page_html = response.content.decode(response.encoding or "utf-8", errors="replace")
            for title, article_url in _announcement_links(page_html, page_url):
                try:
                    detail = requests.get(article_url, timeout=30, headers={"User-Agent": USER_AGENT})
                    detail.raise_for_status()
                    if len(detail.content) > 2_000_000 or urlparse(detail.url).hostname not in {"cuevasdelcampo.es", "www.cuevasdelcampo.es"}:
                        raise ValueError("unexpected announcement detail response")
                    article_html = detail.content.decode(detail.encoding or "utf-8", errors="replace")
                    record = _article_record(title, detail.url, article_html)
                    if record["fecha_publicacion"] is None:
                        truncated = True
                    rows.setdefault(record["id"], record)
                except (requests.RequestException, ValueError, UnicodeError):
                    truncated = True
        except (requests.RequestException, ValueError, UnicodeError):
            # Keep the Gestiona records, while signalling the failed second source.
            truncated = True
        for archive_url, category, path_prefix in MUNICIPAL_ARCHIVES:
            try:
                response = requests.get(archive_url, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if len(response.content) > 2_000_000 or urlparse(response.url).hostname not in {"cuevasdelcampo.es", "www.cuevasdelcampo.es"}:
                    raise ValueError("unexpected municipal archive response")
                archive_html = response.content.decode(response.encoding or "utf-8", errors="replace")
                records = _archive_records(archive_html, response.url, category, path_prefix)
                if not records:
                    truncated = True
                for record in records:
                    rows.setdefault(record["id"], record)
            except (requests.RequestException, ValueError, UnicodeError):
                truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=board.clicks,
            truncated=truncated,
        )

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
