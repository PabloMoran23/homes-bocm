"""Public municipal board and Avisos/Bandos archive for Laguardia."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://laguardia.egoitzaelektronikoa.eus/board"
BANDOS = "https://www.laguardiaparticipa.eus/index.php/es/avisos.html"
PGOU = "https://laguardia.eus/es/pgou"
USER_AGENT = "homes-municipio-laguardia/1.0"
MAX_BANDOS_PAGES = 300


def _stable_id(source: str, url: str) -> str:
    return "laguardia-" + source + "-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]


def parse_bandos_page(document: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one public Joomla Avisos archive page and its article cards."""
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for article in soup.select("article.uk-article"):
        heading = article.select_one("h1 a[href], h2 a[href], h3 a[href]")
        if not heading:
            continue
        url = urljoin(page_url, heading.get("href", ""))
        parsed = urlparse(url)
        if parsed.hostname not in {"www.laguardiaparticipa.eus", "laguardiaparticipa.eus"} or "/avisos/" not in parsed.path:
            continue
        title = heading.get("title") or heading.get_text(" ", strip=True)
        time_tag = article.select_one("time[datetime]")
        posted = None
        if time_tag:
            candidate = (time_tag.get("datetime") or "")[:10]
            try:
                posted = date.fromisoformat(candidate).isoformat()
            except ValueError:
                pass
        content = article.select_one(".uk-article-content") or article
        for node in content.select("h1, h2, h3, .uk-article-meta"):
            node.decompose()
        attachments = []
        for anchor in content.select("a[href]"):
            href = urljoin(url, anchor.get("href", ""))
            if href != url:
                attachments.append({"titulo": anchor.get_text(" ", strip=True) or None, "url": href})
        for image in content.select("img[src]"):
            attachments.append({"titulo": image.get("alt") or None, "url": urljoin(url, image["src"])})
        identity = _stable_id("avisos", url)
        records.setdefault(identity, {
            "id": identity,
            "fuente": "laguardia_avisos_municipales",
            "sede": "laguardiaparticipa.eus",
            "documento_id": None,
            "url": url,
            "titulo": " ".join(title.split()),
            "categoria": "Avisos",
            "fecha_publicacion": posted,
            "descripcion": " ".join(content.get_text(" ", strip=True).split()) or None,
            "adjuntos": attachments,
        })

    starts = []
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        p = urlparse(href)
        query = parse_qs(p.query)
        if (p.hostname in {"www.laguardiaparticipa.eus", "laguardiaparticipa.eus"}
                and p.path.endswith("/avisos.html") and query.get("start")
                and query["start"][0].isdigit()):
            starts.append(int(query["start"][0]))
    return list(records.values()), sorted(set(starts))


def read_bandos_archive(
    fetch: Callable[[str], str], *, start_url: str = BANDOS, max_pages: int = MAX_BANDOS_PAGES,
) -> BoardResult:
    """Follow all discoverable public archive offsets; retain rows on a partial failure."""
    pending = [start_url]
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    while pending and pages < max_pages:
        page_url = pending.pop(0)
        if page_url in visited:
            continue
        visited.add(page_url)
        try:
            document = fetch(page_url)
            rows, offsets = parse_bandos_page(document, page_url)
        except Exception:
            truncated = True
            if pages == 0:
                raise
            break
        pages += 1
        if not rows and not offsets:
            # An empty first response is not enough to claim a complete archive.
            truncated = True
            break
        for row in rows:
            records.setdefault(row["id"], row)
        for offset in offsets:
            parsed = urlparse(start_url)
            query = parse_qs(parsed.query)
            query["start"] = [str(offset)]
            candidate = urlunparse(parsed._replace(query=urlencode(query, doseq=True)))
            if candidate not in visited and candidate not in pending:
                pending.append(candidate)
    if pending:
        truncated = True
    return BoardResult(board_url=start_url, anuncios=list(records.values()), clicks=max(0, pages - 1), truncated=truncated)


def _fetch(url: str) -> str:
    response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    if len(response.content) > 5_000_000:
        raise ValueError(f"Respuesta demasiado grande: {url}")
    return response.text


class LaguardiaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://laguardia.eus")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The Gestiona component deliberately stays on the shared, cookie-aware reader.
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        bandos = read_bandos_archive(_fetch)
        union: dict[str, dict[str, Any]] = {}
        for row in [*board.anuncios, *bandos.anuncios]:
            union.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=board.clicks + bandos.clicks,
            truncated=board.truncated or bandos.truncated,
        )

    def _disabled(self, out_jsonl: Path, reason: str) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def parse_planning_page(document: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(document, "html.parser")
        main = soup.select_one("main") or soup
        text = " ".join(main.get_text(" ", strip=True).split())
        if "Documento de Avance" not in text or "No hay documentación en estos momentos" not in text:
            raise ValueError("La página PGOU ya no acredita el avance publicado ni las fases vacías")
        return [{
            "id": _stable_id("pgou", PGOU), "municipio": "Laguardia", "codigo_ine": "01031",
            "titulo": "Revisión del Plan General de Ordenación Urbana de Laguardia (PGOU)",
            "tipo": "PGOU", "fase": "avance e inicio de la evaluación ambiental estratégica",
            "url": PGOU, "source": "ayuntamiento", "origen": "planeamiento_municipal",
            "descripcion": text, "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "No se encontró geometría de proyectos publicada",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PGOU, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = self.parse_planning_page(response.text)
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PGOU, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
