"""Official portal and municipal lists for Barruelo de Santullán."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://barruelodesantullan.sedelectronica.es/board/"
BANDOS_URL = "https://barruelodesantullan.es/ayuntamiento/documentacion-oficial/bandos/"
URBANISMO_LISTS = (
    ("https://barruelodesantullan.es/ayuntamiento/urbanismo/?g=10&st=0", "Documentación informativa"),
    ("https://barruelodesantullan.es/ayuntamiento/urbanismo/?g=10&st=1", "Planeamiento en tramitación: periodo de información pública"),
    ("https://barruelodesantullan.es/ayuntamiento/urbanismo/?g=10&st=2", "Cerrado"),
    ("https://barruelodesantullan.es/ayuntamiento/urbanismo/?g=20", "Licencias y otros actos de intervención en el uso del suelo"),
)
USER_AGENT = "homes-municipio-barruelo/1.0"


def _record(title: str, url: str, source_url: str, category: str, description: str = "") -> dict[str, Any]:
    parts = urlsplit(url)
    stable_url = urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    identity = hashlib.sha256(f"{source_url}|{stable_url}".encode("utf-8")).hexdigest()[:20]
    rec: dict[str, Any] = {
        "id": f"barruelo-{identity}",
        "fuente": "ayuntamiento_barruelo",
        "url": url,
        "fuente_url": source_url,
        "titulo": title,
        "categoria": category,
    }
    if description:
        rec["descripcion"] = description
    return rec


def parse_municipal_list(html: str, source_url: str, category: str) -> list[dict[str, Any]]:
    """Parse all linked documents on the official Bandos/Urbanismo pages."""
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one(".entry-content")
    if container is None:
        # The Bandos list is rendered as a download list outside the article body.
        container = soup
    records: dict[str, dict[str, Any]] = {}
    for anchor in container.select("a.download-link[href]"):
        item_text = anchor.parent.get_text(" ", strip=True) if anchor.parent else anchor.get_text(" ", strip=True)
        title = anchor.get_text(" ", strip=True)
        title = re.sub(r"\s*\(\s*\d+\s+descargas\s*\)\s*", "", title, flags=re.I).strip()
        url = urljoin(source_url, anchor["href"])
        if not title:
            continue
        record = _record(title, url, source_url, category)
        record["adjuntos"] = [url]
        published = parse_publication_date(item_text)
        if published:
            record["fecha_publicacion"] = published
        records.setdefault(record["id"], record)
    return list(records.values())


def parse_publication_date(text: str) -> str | None:
    """Read an explicitly presented numeric date; never infer one."""
    match = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", text)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


class BarrueloDeSantullanAdapter(AyuntamientoAdapter):
    """Gestiona notices plus official municipal notice mirrors and planning lists."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona paging, cookies and stable board IDs are handled by the shared reader.
        try:
            board = read_board(board_url)
            union = {row["id"]: row for row in board.anuncios}
            clicks = board.clicks
            truncated = board.truncated
        except Exception:  # noqa: BLE001 - retain rows from other official lists
            union = {}
            clicks = 0
            truncated = True
        sources = [(BANDOS_URL, "Bandos"), *URBANISMO_LISTS]
        for source_url, category in sources:
            try:
                response = requests.get(source_url, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if "Barruelo de Santullán" not in response.text:
                    raise ValueError("La respuesta no identifica el portal oficial de Barruelo")
                for row in parse_municipal_list(response.text, source_url, category):
                    union.setdefault(row["id"], row)
            except Exception:  # noqa: BLE001 - retain rows from accessible official sources
                truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=clicks,
            truncated=truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_rows(out_jsonl, [], "No se verificó un registro público de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        for source_url, category in URBANISMO_LISTS[:3]:
            try:
                response = requests.get(source_url, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if "Barruelo de Santullán" not in response.text:
                    raise ValueError("La respuesta no identifica el portal oficial de Barruelo")
                for record in parse_municipal_list(response.text, source_url, category):
                    record.update({
                        "municipio": "Barruelo de Santullán",
                        "codigo_ine": "34027",
                        "tipo": "publicación de planeamiento municipal",
                        "source": "ayuntamiento",
                        "origen": "inventario_planeamiento",
                        "publication_ready": False,
                        "geometry_status": "unavailable",
                    })
                    records.setdefault(record["id"], record)
            except Exception:  # noqa: BLE001 - preserve accessible source records
                truncated = True
        result = self._write_rows(out_jsonl, list(records.values()), "Feed oficial de planeamiento municipal")
        result["disabled"] = False
        result["truncated"] = truncated
        result["coverage"] = "official_urbanismo_lists"
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_rows(out_jsonl: Path, rows: list[dict[str, Any]], reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "disabled": not rows, "reason": reason}
