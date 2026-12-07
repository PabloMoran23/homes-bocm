"""Public notice board reader for the Diputación de Málaga municipal seat."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://sede.malaga.es/humilladero/tablon-de-anuncios/"
USER_AGENT = "homes-municipio-humilladero/1.0"
MAX_PAGES = 100


def _date(value: str) -> str | None:
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _cell_text(cell: Any, label: str) -> str:
    value = cell.get_text(" ", strip=True)
    return value.removeprefix(f"{label}:").strip()


def parse_page(page: str, page_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one publicly exposed board page and its explicit next-page link."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.card-list-table")
    if table is None:
        raise ValueError(f"No se encontró el listado oficial de anuncios: {page_url}")
    rows: list[dict[str, Any]] = []
    for tr in table.select("tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        form = tr.select_one("form[id^=form_]")
        if form is None:
            continue
        values = [_cell_text(cell, label) for cell, label in zip(cells[:4], ("FECHA", "TÍTULO", "UNIDAD TRAMITADORA", "DESCRIPCIÓN"))]
        published, title, unit, description = values
        id_input = form.select_one('input[name="ID"]') if form else None
        token = form.select_one('input[id^="ID_TKN"]') if form else None
        source_id = id_input.get("value", "").strip() if id_input else ""
        if not title or not source_id:
            # Keep rows the board publishes even if its action control is absent.
            identity = "|".join((published, title, unit, description))
        else:
            identity = source_id
        stable = hashlib.sha256(f"humilladero|{identity}".encode()).hexdigest()[:24]
        rows.append(
            {
                "id": f"malaga-sede-humilladero-{stable}",
                "fuente": "sede_malaga_humilladero",
                "sede": "sede.malaga.es/humilladero",
                "documento_id": source_id or None,
                "url": page_url,
                "titulo": title,
                "fecha_publicacion": _date(published),
                "unidad_tramitadora": unit or None,
                "descripcion": description or None,
                "documentos": [],
                "_id_token": token.get("value") if token else None,
            }
        )

    if not rows and not any(
        phrase in soup.get_text(" ", strip=True).lower()
        for phrase in ("no existen elementos a mostrar", "no hay anuncios", "no existen anuncios")
    ):
        raise ValueError(f"El tablón no contiene filas ni confirma que esté vacío: {page_url}")

    next_url = None
    for link in soup.select("a[href]"):
        label = " ".join(
            [link.get_text(" ", strip=True), str(link.get("aria-label") or ""), str(link.get("rel") or "")]
        ).lower()
        href = link.get("href", "").strip()
        if href and href not in ("#", "javascript:void(0)") and (
            "next" in label or "siguiente" in label or "próxima" in label or "proxima" in label
        ):
            candidate = urljoin(page_url, href)
            if urlparse(candidate).netloc == urlparse(BOARD_URL).netloc:
                next_url = candidate
                break
    return rows, next_url


class HumilladeroAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures the complete public list exposed by Humilladero's official seat."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.humilladero.es")

    @classmethod
    def read_board(
        cls,
        board_url: str = BOARD_URL,
        *,
        fetch: Callable[[str], str] | None = None,
        max_pages: int = MAX_PAGES,
    ) -> BoardResult:
        if fetch is None:
            session = requests.Session()
            session.headers.update({"User-Agent": USER_AGENT})

            def fetch(url: str) -> str:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                return response.text

        current = board_url
        visited: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        while current:
            if current in visited or len(visited) >= max_pages:
                truncated = True
                break
            visited.add(current)
            try:
                page = fetch(current)
                rows, next_url = parse_page(page, current)
            except Exception:
                if not records:
                    raise
                truncated = True
                break
            for row in rows:
                row.pop("_id_token", None)
                records.setdefault(row["id"], row)
            current = next_url
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=max(0, len(visited) - 1),
            truncated=truncated,
        )

    def read_anuncios(self, board_url: str) -> BoardResult:
        return self.read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"rows": len(rows), "status": "ok"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
