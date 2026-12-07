"""Piera's official notice board and current planning document inventory."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = (
    "https://www.viladepiera.cat/ajuntament/ordenances-i-reglaments/"
    "urbanisme/urbanisme-normes-subsidiaries"
)
PLANNING_HOST = "www.viladepiera.cat"
BOARD_HOST = "piera.eadministracio.cat"
LEGACY_BOARD_URL = "https://tauler.seu.cat/inici.do?idens=816140003"


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return the active planning instrument documented by the municipal page."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    if "Text refós de les normes subsidiàries de planejament" not in text:
        raise ValueError("Municipal page no longer identifies the applicable Normes Subsidiàries")
    if "es veu obligat a aplicar" not in text or not any(
        phrase in text for phrase in ("ha declarat nul", "hagin declarat nul")
    ):
        raise ValueError("Municipal page no longer verifies the current planning status")

    documents: dict[str, dict[str, str]] = {}
    wanted = (
        "Sentències del Tribunal Superior de Justicia de Catalunya i Tribunal Suprem",
        "Text refós de les normes subsidiàries",
    )
    for link in soup.select("a[href]"):
        title = " ".join(link.get_text(" ", strip=True).split())
        if not any(title.startswith(label) for label in wanted):
            continue
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != PLANNING_HOST or not parsed.path.startswith("/media/"):
            continue
        documents[target] = {"titulo": title, "url": target}
    if not any("Text refós de les normes subsidiàries" in d["titulo"] for d in documents.values()):
        raise ValueError("Official page does not link the current planning text")

    identity = "piera|normes-subsidiaries|" + "|".join(sorted(documents))
    return [{
        "id": "piera-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
        "municipio": "Piera",
        "codigo_ine": "08161",
        "titulo": "Text refós de les Normes Subsidiàries de planejament de Piera",
        "tipo": "planeamiento_urbanistico_vigente",
        "fase": "aplicación vigente",
        "fecha": None,
        "fecha_publicacion": None,
        "url": page_url,
        "source": "ayuntamiento",
        "origen": "inventario_municipal_planeamiento_vigente",
        "descripcion": (
            "La página municipal indica que, tras la nulidad del POUM de 2018, "
            "se aplica el texto refundido de las Normas Subsidiarias de 2005."
        ),
        "documentos": [documents[url] for url in sorted(documents)],
        "publication_ready": False,
        "geometry_status": "No se publican geometrías en este inventario",
        "lat": None,
        "lon": None,
        "geometry": None,
    }]


def parse_notice_attachments(page: str, preview_url: str) -> list[dict[str, str]]:
    """Extract the public PDF preview link exposed on a notice detail page."""
    soup = BeautifulSoup(page, "html.parser")
    attachments: dict[str, dict[str, str]] = {}
    for frame in soup.select("#pdfPreview iframe[src]"):
        target = urljoin(preview_url, frame["src"])
        parsed = urlparse(target)
        if parsed.scheme == "https" and parsed.hostname == BOARD_HOST:
            attachments[target] = {"titulo": frame.get("title", "Documento PDF"), "url": target}
    return [attachments[url] for url in sorted(attachments)]


class PieraAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the Piera portal; notices use the shared Gestiona reader."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://piera.eadministracio.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        parsed = urlparse(board_url)
        if parsed.scheme != "https" or parsed.hostname != BOARD_HOST or parsed.path.rstrip("/") != "/board":
            raise ValueError(f"Unexpected Piera official board URL: {board_url}")
        result = read_board(board_url, user_agent=self.config.get("user_agent", "homes-municipio-piera/1.0"))
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-piera/1.0")})
        for notice in result.anuncios:
            try:
                response = session.get(notice["url"], timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != BOARD_HOST:
                    raise ValueError("unexpected notice detail redirect")
                notice["adjuntos"] = parse_notice_attachments(response.text, response.url)
            except (requests.RequestException, KeyError, ValueError):
                notice["adjuntos"] = []
        # The predecessor board is officially linked as an archive through
        # 2024-05-31, but its public endpoint currently serves only an SPA shell.
        # Preserve current records while surfacing that archive coverage gap.
        return BoardResult(result.board_url, result.anuncios, result.clicks, True)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            PLANNING_URL,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-piera/1.0")},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != PLANNING_HOST:
            raise ValueError("Unexpected redirect from official Piera planning page")
        rows = parse_planning_inventory(response.text, response.url)
        return {**self._write(out_jsonl, rows), "publication_ready": False, "source": PLANNING_URL}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
