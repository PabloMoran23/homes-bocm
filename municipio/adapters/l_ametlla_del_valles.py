"""Capture the current municipal board and its official AOC e-Tauler archive."""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SLUG = "l-ametlla-del-valles"
BOARD_URL = "https://ametlladelvalles.eadministracio.cat/board/"
ARCHIVE_URL = "https://tauler.seu-e.cat/inici?idEns=800570005"
ARCHIVE_API = "https://tauler.seu-e.cat/api/edictes"
ARCHIVE_DETAIL = "https://tauler.seu-e.cat/detall?idEns=800570005&idEdicte={}"
ENS_CODE = "800570005"
DEFAULT_TIMEOUT = 30
MAX_ARCHIVE_PAGES = 1000


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        pass
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse_archive_page(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize one unfiltered page from the official AOC e-Tauler API."""
    records = []
    for item in payload.get("edictes", []):
        source_id = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not source_id or not title:
            continue
        classifications = item.get("classificacions") or []
        original_categories = [
            {key: value for key, value in category.items() if value not in (None, "")}
            for category in classifications
        ]
        category_text = "; ".join(
            ": ".join(
                str(part)
                for part in (entry.get("concepte"), entry.get("categoria"), entry.get("subcategoria"))
                if part not in (None, "")
            )
            for entry in original_categories
        )
        rows = [{
            "id": f"etauler-{ENS_CODE}-{source_id}",
            "fuente": "etauler_aoc",
            "sede": "tauler.seu-e.cat",
            "documento_id": source_id,
            "url": ARCHIVE_DETAIL.format(source_id),
            "url_listado": ARCHIVE_URL,
            "titulo": title,
            "descripcion": item.get("descripcio") or None,
            "expediente": None,
            "procedimiento": None,
            "categoria": category_text or None,
            "categorias_originales": original_categories,
            "fecha_publicacion": _iso_date(item.get("data_publicacio")),
            "fecha_fin": _iso_date(item.get("data_retirada")),
            "estado_original": item.get("tags") or [],
            "adjuntos": [],
        }]
        records.extend(rows)
    return records


def _get_json(fetch: Callable[..., Any], url: str, *, params: dict[str, Any], timeout: int) -> dict[str, Any]:
    response = fetch(url, params=params, timeout=timeout, headers={"User-Agent": "homes-municipio-lametlla/1.0"})
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object from {response.url}")
    return payload


def read_etauler_archive(
    *,
    fetch: Callable[..., Any] = requests.get,
    timeout: int = DEFAULT_TIMEOUT,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read every page in AOC's dedicated historic municipal archive."""
    rows_by_id: dict[str, dict[str, Any]] = {}
    # AOC uses zero-based page indices here. Its totalPages/totalEdictes
    # metadata would be short by the first 10 records if reading began at 1.
    first = _get_json(fetch, ARCHIVE_API, params={"page": 0, "ens": ENS_CODE, "locale": "ca"}, timeout=timeout)
    total_pages = int(first.get("totalPages") or 0)
    advertised_count = int(first.get("totalEdictes") or 0)
    current_page = int(first.get("currentPage") if first.get("currentPage") is not None else -1)
    if current_page != 0 or total_pages < 1:
        raise ValueError("AOC archive did not confirm a valid first page")
    pages_to_read = min(total_pages, max_pages)
    for row in parse_archive_page(first):
        rows_by_id.setdefault(row["id"], row)
    truncated = total_pages > max_pages
    for page in range(1, pages_to_read):
        try:
            payload = _get_json(
                fetch, ARCHIVE_API,
                params={"page": page, "ens": ENS_CODE, "locale": "ca"}, timeout=timeout,
            )
            if int(payload.get("currentPage") or 0) != page:
                truncated = True
                break
            for row in parse_archive_page(payload):
                rows_by_id.setdefault(row["id"], row)
        except Exception:
            truncated = True
            break
    if total_pages and len(rows_by_id) == 0:
        raise ValueError("AOC archive returned no parseable notices")
    truncated = truncated or len(rows_by_id) != advertised_count
    return BoardResult(ARCHIVE_URL, list(rows_by_id.values()), max(0, pages_to_read - 1), truncated)


class L_AmetllaDelVallesAyuntamientoAdapter(AyuntamientoAdapter):
    """Shared Gestiona reader plus the municipality's linked historical board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ametlla.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Keep the shared reader responsible for all active Gestiona notices.
        active = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        # The linked AOC "Antic tauler" is an official historic mirror with its
        # own public, paginated API. A failure preserves live rows and marks the
        # combined result partial.
        try:
            archive = read_etauler_archive(timeout=int(self.config.get("timeout") or DEFAULT_TIMEOUT))
            archive_rows = archive.anuncios
            archive_truncated = archive.truncated
            archive_clicks = archive.clicks
        except Exception:
            archive_rows, archive_truncated, archive_clicks = [], True, 0
        rows = {row["id"]: row for row in active.anuncios}
        for row in archive_rows:
            rows.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=active.clicks + archive_clicks,
            truncated=active.truncated or archive_truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
