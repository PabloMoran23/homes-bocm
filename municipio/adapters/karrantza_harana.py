"""Lectores oficiales de anuncios de Karrantza Harana / Valle de Carranza."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://www.karrantza.org/es-ES/Ayuntamiento/Bandos/Paginas/default.aspx"
BOARD_PATH = "/es-ES/Ayuntamiento/Bandos/Paginas/default.aspx"
BOARD_HOST = "www.karrantza.org"
ITEM_SELECTOR = ".linkitem.item"
PAGE_SUMMARY = re.compile(r"Resultados\s+(\d+)\s*-\s*(\d+)\s+de\s+(\d+)", re.I)
PAGE_LIMIT = 200
PGOU_URL = "https://www.karrantza.org/es-ES/Ayuntamiento/Urbanismo/Paginas/PGOU.aspx"
PGOU_PHASES = {
    "Documentos de participación previa": "PGOU_pre_01_Documentosdeparticipacionprevia.aspx",
    "Documento de información": "PGOU_pre_02_Documwntodeinformacion.aspx",
    "Documento Pre-avance": "PGOU_pre_03_DocumentoPre-avance.aspx",
    "Documento de inicio": "PGOU_pre_04_Documentodeinicio.aspx",
    "Participación sobre el Pre-avance": "PGOU_pre_05_ParticipacionsobreelPre-avance.aspx",
    "Avance documento": "PGOU_Fase2_01_Avancedocumento.aspx",
    "Avance resumen ejecutivo": "PGOU_Fase2_02_Avanceresumenejecutivo.aspx",
}


def _clean_title(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\s*\(PDF\s+[^)]*\)\s*$", "", value, flags=re.I)).strip()


def _page_url(board_url: str, page: int) -> str:
    parsed = urlparse(board_url)
    query = parse_qs(parsed.query, keep_blank_values=True)
    query["page"] = [str(page)]
    return urlunparse(parsed._replace(query=urlencode(query, doseq=True)))


def parse_listing(page_html: str, board_url: str, page_number: int = 1) -> tuple[list[dict], int, int, int]:
    """Parse one SharePoint archive page without subject or date filtering."""
    soup = BeautifulSoup(page_html, "html.parser")
    visible_text = " ".join(soup.stripped_strings)
    summary = PAGE_SUMMARY.search(visible_text)
    if not summary:
        raise ValueError(f"No se encontró el contador del archivo municipal en la página {page_number}")
    start, end, total = (int(value) for value in summary.groups())
    rows: dict[str, dict] = {}
    for item in soup.select(ITEM_SELECTOR):
        for link in item.select("a[href]"):
            absolute_url = urljoin(board_url, link["href"])
            parsed = urlparse(absolute_url)
            if parsed.scheme != "https" or parsed.hostname != BOARD_HOST or not parsed.path.startswith(
                "/es-ES/Ayuntamiento/Bandos/Documents/"
            ):
                continue
            title = _clean_title(link.get_text(" ", strip=True) or link.get("title", ""))
            if not title:
                continue
            canonical_url = urlunparse(parsed._replace(query="", fragment=""))
            uid = "karrantza-notice-" + hashlib.sha256(f"{BOARD_HOST}|{canonical_url}".encode()).hexdigest()[:24]
            rows.setdefault(uid, {
                "id": uid,
                "fuente": "karrantza_municipal_board",
                "sede": BOARD_HOST,
                "titulo": title,
                "url": canonical_url,
                "fuente_url": _page_url(board_url, page_number),
                "archivo": parsed.path.rsplit("/", 1)[-1],
                "adjuntos": [{"titulo": title, "url": canonical_url}],
            })
    return list(rows.values()), total, start, end


class KarrantzaHaranaAyuntamientoAdapter(AyuntamientoAdapter):
    """Full reader for the municipal «Anuncios, bandos y edictos» archive."""

    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)

    def read_anuncios(self, board_url: str, *, fetch: Callable[[str], str] | None = None) -> BoardResult:
        parsed_board = urlparse(board_url)
        if parsed_board.scheme != "https" or parsed_board.hostname != BOARD_HOST or parsed_board.path != BOARD_PATH:
            raise ValueError(f"URL del tablón municipal no reconocida: {board_url}")

        if fetch is None:
            session = requests.Session()
            session.headers.update({"User-Agent": "homes-municipio-karrantza/1.0"})

            def fetch(url: str) -> str:
                response = session.get(url, timeout=40)
                response.raise_for_status()
                if urlparse(response.url).hostname != BOARD_HOST:
                    raise ValueError("El tablón redirigió fuera del dominio municipal")
                return response.text

        records: dict[str, dict] = {}
        expected_total: int | None = None
        page_number = 1
        pages_seen: set[str] = set()
        truncated = False
        while page_number <= PAGE_LIMIT:
            page_url = _page_url(board_url, page_number)
            if page_url in pages_seen:
                truncated = True
                break
            pages_seen.add(page_url)
            try:
                html = fetch(page_url)
                rows, total, start, end = parse_listing(html, board_url, page_number)
            except Exception:
                if page_number == 1:
                    raise
                truncated = True
                break
            if expected_total is None:
                expected_total = total
            elif total != expected_total:
                truncated = True
                break
            expected_start = (page_number - 1) * 10 + 1
            expected_end = min(page_number * 10, total)
            if start != expected_start or end != expected_end or len(rows) != end - start + 1:
                for row in rows:
                    records.setdefault(row["id"], row)
                truncated = True
                break
            for row in rows:
                records.setdefault(row["id"], row)
            if end >= total:
                break
            page_number += 1
        else:
            truncated = True
        if expected_total is not None and len(records) != expected_total:
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=max(0, len(pages_seen) - 1),
            truncated=truncated,
        )

    @staticmethod
    def parse_planning_inventory(page_html: str) -> list[dict]:
        soup = BeautifulSoup(page_html, "html.parser")
        phases: dict[str, str] = {}
        for link in soup.select("#main-content a[href]"):
            label = " ".join(link.get_text(" ", strip=True).split())
            target = urljoin(PGOU_URL, link["href"])
            if label in PGOU_PHASES and target == urljoin(PGOU_URL, PGOU_PHASES[label]):
                phases[label] = target
        if set(phases) != set(PGOU_PHASES):
            raise ValueError("La página PGOU ya no expone todas las fases de planeamiento verificadas")
        uid = "karrantza-plan-" + hashlib.sha256(PGOU_URL.encode()).hexdigest()[:16]
        return [{
            "id": uid,
            "municipio": "Karrantza Harana / Valle de Carranza",
            "codigo_ine": "48022",
            "titulo": "Plan General de Ordenación Urbana de Karrantza",
            "tipo": "planeamiento_urbanistico",
            "fase": "avance",
            "url": PGOU_URL,
            "source": "ayuntamiento",
            "origen": "inventario_municipal_PGOU",
            "descripcion": "La página municipal expone documentación del PGOU en fases de pre-avance y avance.",
            "documentos": [
                {"titulo": title, "url": phases[title]}
                for title in PGOU_PHASES
            ],
            "publication_ready": False,
            "geometry_status": "No se verificó geometría de proyectos individuales",
        }]

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PGOU_URL, timeout=30, headers={"User-Agent": "homes-municipio-karrantza/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != BOARD_HOST:
            raise ValueError("La página PGOU redirigió fuera del dominio municipal")
        rows = self.parse_planning_inventory(response.text)
        return {**self._write_jsonl(out_jsonl, rows), "source_url": PGOU_URL}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write_jsonl(out_jsonl, []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
