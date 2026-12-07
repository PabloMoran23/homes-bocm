"""Official Dílar announcements and current planning document inventory."""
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

BOARD_URL = "https://dilar.sedelectronica.es/board/"
ARCHIVE_URL = "https://www.dilar.es/participacion/anuncios/"
PLANNING_URL = "https://www.dilar.es/ayuntamiento/plan-de-ordenacion-urbana/"
USER_AGENT = "homes-municipio-dilar/1.0"
_DMY = re.compile(r"\b(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(\d{4})\b", re.I)
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso_date(text: str) -> str | None:
    match = _DMY.search(text or "")
    if not match:
        return None
    month = _MONTHS.get(match.group(2).lower())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_archive(html: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse all municipal announcement archive entries and discover next pages."""
    soup = BeautifulSoup(html, "html.parser")
    out: dict[str, dict[str, Any]] = {}
    for link in soup.select(".resultados_listado li.elementoListado a[href]"):
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.hostname != "www.dilar.es" or not parsed.path.startswith("/participacion/anuncios/"):
            continue
        if parsed.path.rstrip("/") == "/participacion/anuncios":
            continue
        card = link.find_parent("li", class_="elementoListado")
        if card is None:
            continue
        title = " ".join((card.select_one("h2, h3, .titulo") or card).get_text(" ", strip=True).split())
        if not title:
            continue
        card_text = " ".join(card.get_text(" ", strip=True).split())
        pub_date = _iso_date(card_text)
        canonical = target.split("?", 1)[0]
        identity = hashlib.sha256(canonical.encode()).hexdigest()[:20]
        out.setdefault(identity, {
            "id": f"dilar-web-anuncio-{identity}", "fuente": "web_municipal_archivo",
            "titulo": title, "url": canonical, "url_listado": page_url,
            "fecha_publicacion": pub_date, "categoria": "Anuncios",
            "descripcion": title,
        })
    next_pages: list[str] = []
    for link in soup.select('a[rel="next"], .paginacion a[href], a[href]'):
        label = " ".join(link.get_text(" ", strip=True).lower().split())
        if label not in {"siguiente", "next", "›", "»", "siguiente »"} and link.get("rel") != ["next"]:
            continue
        target = urljoin(page_url, link.get("href", ""))
        if urlparse(target).hostname == "www.dilar.es" and target not in next_pages:
            next_pages.append(target)
    return list(out.values()), next_pages


def parse_archive_detail(html: str, detail_url: str) -> list[dict[str, str]]:
    """Keep the official PDF and Gestiona document links shown on a notice."""
    soup = BeautifulSoup(html, "html.parser")
    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(detail_url, anchor["href"])
        host = urlparse(href).hostname
        if host not in {"www.dilar.es", "dilar.sedelectronica.es"}:
            continue
        label = " ".join(anchor.get_text(" ", strip=True).split())
        path = urlparse(href).path.lower()
        if ".pdf" not in path and "/preview-document/" not in path and "/pdflink/" not in path:
            continue
        attachments.setdefault(href, {"titulo": label or "Documento adjunto", "url": href})
    return list(attachments.values())


def parse_planning(html: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())
    if "Dílar cuenta con PGOU" not in text or "Plan General de Ordenación Urbanística de Dílar" not in text:
        raise ValueError("La página oficial ya no acredita el PGOU vigente de Dílar")
    docs = []
    for anchor in soup.select("a[href]"):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        href = urljoin(page_url, anchor["href"])
        if title and ("REFUNDIDO" in title.upper() or "PARCELARIO" in title.upper() or "FICHAS TÉCNICAS" in title.upper() or "CONSIDERACIONES" in title.upper()):
            docs.append({"titulo": title, "url": href})
    if not docs:
        raise ValueError("No se encontraron documentos PGOU en la página municipal")
    doc_ids = sorted(d["url"] for d in docs)
    identity = hashlib.sha256("|".join(doc_ids).encode()).hexdigest()[:20]
    return [{
        "id": f"dilar-pgou-{identity}", "municipio": "Dílar", "codigo_ine": "18068",
        "titulo": "Plan General de Ordenación Urbanística de Dílar (PGOU vigente)",
        "tipo": "PGOU", "fecha_publicacion": "2014-08-07", "url": page_url,
        "source": "ayuntamiento", "origen": "planeamiento_vigente",
        "descripcion": "La página municipal indica que el documento de aprobación definitiva se publicó en el BOP de Granada n.º 149, el 7 de agosto de 2014.",
        "documentos": docs, "publication_ready": False, "geometry_status": "unavailable",
        "lat": None, "lon": None, "geometry": None,
    }]


class DilarAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://dilar.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the complete live Gestiona board with the municipal web archive."""
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        rows = {
            rec["id"]: {**rec, "url_listado": board_url, "origen_fuente": "sede_electronica_gestiona"}
            for rec in board.anuncios
        }
        visited: set[str] = set()
        pending = [ARCHIVE_URL]
        queued = {ARCHIVE_URL}
        archive_truncated = False
        archive_pages = 0
        while pending and archive_pages < 100:
            page_url = pending.pop(0)
            if page_url in visited:
                continue
            visited.add(page_url)
            try:
                response = session.get(page_url, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                archive_truncated = True
                continue
            if urlparse(response.url).hostname != "www.dilar.es":
                archive_truncated = True
                continue
            parsed_rows, next_pages = parse_archive(response.text, response.url)
            for row in parsed_rows:
                try:
                    detail = session.get(row["url"], timeout=30)
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname != "www.dilar.es":
                        raise ValueError("redirección fuera del dominio municipal")
                    row["adjuntos"] = parse_archive_detail(detail.text, detail.url)
                except (requests.RequestException, ValueError):
                    archive_truncated = True
                rows.setdefault(row["id"], row)
            archive_pages += 1
            for next_page in next_pages:
                if next_page not in visited and next_page not in queued:
                    pending.append(next_page)
                    queued.add(next_page)
        if pending or archive_pages >= 100:
            archive_truncated = True
        return BoardResult(
            board_url=board_url, anuncios=list(rows.values()),
            clicks=board.clicks + max(0, archive_pages - 1),
            truncated=board.truncated or archive_truncated,
        )

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.dilar.es":
            raise ValueError("Redirección inesperada en la página de planeamiento")
        return {**self._write(out_jsonl, parse_planning(response.text, response.url)), "source": PLANNING_URL}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "Sin registro público verificado"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
