"""Montesa: shared Gestiona announcements and official GVA planning index."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_INDEX = (
    "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/"
    "4%20VALENCIA/46174%20MONTESA/"
)
USER_AGENT = "homes-municipio-montesa/1.0"
_PLANNING_CODE = re.compile(r"^(46174-\d{4})\s+(.+)$", re.I)


def _links(page: str, base_url: str) -> list[tuple[str, str]]:
    soup = BeautifulSoup(page, "html.parser")
    output = []
    for anchor in soup.select("a[href]"):
        label = " ".join(anchor.get_text(" ", strip=True).split()).rstrip("/")
        href = urljoin(base_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.scheme != "https" or parsed.hostname != "mediambient.gva.es":
            continue
        if parsed.query or parsed.fragment or href.rstrip("/") == base_url.rstrip("/"):
            continue
        output.append((label, href))
    return output


def parse_planning_index(
    fetch: Callable[[str], str], index_url: str = PLANNING_INDEX
) -> list[dict[str, Any]]:
    """Read all instrument folders in Montesa's official planning register."""
    root = fetch(index_url)
    root_links = _links(root, index_url)
    category_url = next((url for label, url in root_links if label.upper().startswith("1 P.")), None)
    if not category_url:
        raise ValueError("Montesa planning register no longer lists its general planning folder")

    category_page = fetch(category_url)
    folders = [
        (label, url)
        for label, url in _links(category_page, category_url)
        if _PLANNING_CODE.match(label) and url.endswith("/")
    ]
    if not folders:
        raise ValueError("Montesa planning register contains no identifiable instrument folders")

    rows: dict[str, dict[str, Any]] = {}
    for label, folder_url in folders:
        match = _PLANNING_CODE.match(label)
        assert match is not None
        code, source_title = match.groups()
        folder_page = fetch(folder_url)
        documents_by_url: dict[str, dict[str, str]] = {}
        for name, url in _links(folder_page, folder_url):
            if url.endswith("/") or not url.lower().endswith(".pdf"):
                continue
            documents_by_url.setdefault(url, {"titulo": name, "url": url})
        record_id = "montesa-plan-" + hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
        title = source_title.replace("_", " ").strip()
        rows[record_id] = {
            "id": record_id,
            "municipio": "Montesa",
            "codigo_ine": "46174",
            "titulo": title,
            "expediente": code,
            "tipo": "instrumento de planeamiento urbanístico",
            "fecha": None,
            "fecha_publicacion": None,
            "url": folder_url,
            "url_indice": index_url,
            "source": "Generalitat Valenciana",
            "origen": "registro_autonomico_planeamiento",
            "documentos": list(documents_by_url.values()),
            "publication_ready": False,
            "geometry_status": "El registro ofrece documentación, no geometría enlazada al expediente.",
        }
    return list(rows.values())


class MontesaAyuntamientoAdapter(AyuntamientoAdapter):
    """Official capture for Montesa's notice board and planning register."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://montesa.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def _fetch(self, url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "mediambient.gva.es":
            raise ValueError("Unexpected redirect while reading the official planning register")
        return response.text

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_INDEX, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, parse_planning_index(self._fetch))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
