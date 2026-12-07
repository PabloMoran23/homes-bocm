"""Silleda municipal notices and published planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://silleda.sedelectronica.gal/board/"
ARCHIVE_URL = "https://silleda.es/boletins-e-anuncios/"
PXOM_URL = "https://silleda.es/pxom/"
USER_AGENT = "homes-municipio-silleda/1.0"


def _stable_id(source: str, url: str) -> str:
    return f"silleda-{source}-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]


def _archive_date(title: str) -> str | None:
    match = re.search(r"(?<!\d)(\d{1,2})[.-](\d{1,2})[.-](\d{4})(?!\d)", title)
    if not match:
        return None
    try:
        return date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_employment_archive(page: str, page_url: str = ARCHIVE_URL) -> list[dict]:
    """Return every distinct PDF bulletin linked from the municipality's archive page."""
    soup = BeautifulSoup(page, "html.parser")
    found: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname not in {"silleda.es", "www.silleda.es"} or not parsed.path.lower().endswith(".pdf"):
            continue
        if "bolet" not in title.lower() and "bolet" not in parsed.path.lower():
            continue
        clean_url = url.split("#", 1)[0]
        if not title or title.lower() in {"silleda", "_silleda"}:
            continue
        record = {
            "id": _stable_id("web", clean_url),
            "fuente": "web_municipal_boletines",
            "sede": "silleda.es",
            "documento_id": None,
            "url": clean_url,
            "titulo": title,
            "fecha_publicacion": _archive_date(title),
            "categoria": "Boletín municipal de ofertas de emprego",
            "descripcion": "Documento publicado en el archivo municipal Boletíns e Anuncios.",
            "adjuntos": [{"titulo": title, "url": clean_url}],
            "fuente_url": page_url,
        }
        found[clean_url] = record
    if not found:
        raise ValueError("The municipal bulletin archive page exposed no PDF records")
    return list(found.values())


def parse_pxom_inventory(page: str, page_url: str = PXOM_URL) -> list[dict]:
    """Represent the official published PXOM and retain its linked plan documents."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one("article.post_item_single .post_content")
    if content is None:
        raise ValueError("The official PXOM page has no main content section")
    attachments: dict[str, dict[str, str]] = {}
    for anchor in content.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname not in {"silleda.es", "www.silleda.es"}:
            continue
        if not (".pdf" in parsed.path.lower() or "wpdmdl=" in target.lower()):
            continue
        attachments[target] = {"titulo": title or Path(parsed.path).name or "Documento PXOM", "url": target}
    if not attachments:
        raise ValueError("The official PXOM page contains no linked plan documents")
    return [{
        "id": _stable_id("pxom", page_url),
        "municipio": "Silleda",
        "codigo_ine": "36052",
        "titulo": "Plan Xeral de Ordenación Municipal (PXOM) de Silleda",
        "tipo": "planeamiento_urbanistico",
        "url": page_url,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_oficial",
        "documentos": list(attachments.values()),
        "publication_ready": False,
        "geometry_status": "unavailable",
    }]


class SilledaAyuntamientoAdapter(AyuntamientoAdapter):
    """Combine the shared Gestiona reader and Silleda's municipal bulletin archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        truncated = board.truncated
        try:
            response = requests.get(ARCHIVE_URL, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlparse(response.url).hostname not in {"silleda.es", "www.silleda.es"}:
                raise ValueError(f"Unexpected archive redirect: {response.url}")
            archive = parse_employment_archive(response.text, response.url)
        except (requests.RequestException, ValueError):
            archive = []
            truncated = True

        by_id = {record["id"]: record for record in board.anuncios}
        by_id.update({record["id"]: record for record in archive})
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks,
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PXOM_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"silleda.es", "www.silleda.es"}:
            raise ValueError(f"Unexpected PXOM redirect: {response.url}")
        rows = parse_pxom_inventory(response.text, response.url)
        return {**self._write(out_jsonl, rows), "publication_ready": False, "coverage": "official_current_plan_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
