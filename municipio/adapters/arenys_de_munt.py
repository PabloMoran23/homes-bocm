"""Public e-Tauler reader for Arenys de Munt.

The official mirror is operated by the Consorci AOC. Its public API exposes
the municipality's active and finalized edicts, including page counts and
the source classifications. No category or date filters are applied.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "800760009"
PAGE_SIZE = 25
MAX_PAGES = 1000
USER_AGENT = "homes-municipio-arenys-de-munt/1.0"


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if match:
        day, month, year = match.groups()
        return f"{int(year):04d}-{int(month):02d}-{int(day):02d}"
    return None


def _classifications(raw: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    def normalized(value: Any) -> str:
        return str(value or "").strip().casefold()

    category = next((item for item in raw if normalized(item.get("concepte")) in {"matèria", "matèries"}), None)
    procedure = next((item for item in raw if normalized(item.get("concepte")) in {
        "tipus de document", "tipus de documents"
    }), None)
    category_value = None
    if category:
        category_value = " / ".join(
            str(v) for v in (category.get("categoria"), category.get("subcategoria")) if v
        )
    procedure_value = None
    if procedure:
        procedure_value = " / ".join(
            str(v) for v in (procedure.get("categoria"), procedure.get("subcategoria")) if v
        )
    return category_value, procedure_value


def _parse_edicte(item: dict[str, Any], board_url: str = "https://tauler.seu-e.cat/inici?idEns=800760009") -> dict[str, Any]:
    edicte_id = str(item.get("id_edicte") or "").strip()
    if not edicte_id:
        raise ValueError("e-Tauler record has no id_edicte")
    title = str(item.get("titol") or "").strip()
    if not title:
        raise ValueError(f"e-Tauler record {edicte_id} has no title")
    classifications = item.get("classificacions") or []
    category, procedure = _classifications(classifications)
    detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={edicte_id}"
    return {
        "id": f"arenys-de-munt-etauler-{edicte_id}",
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": edicte_id,
        "url": detail_url,
        "url_tablero": board_url,
        "titulo": title,
        "descripcion": item.get("descripcio"),
        "fecha_publicacion": _iso_date(item.get("data_publicacio")),
        "fecha_fin": _iso_date(item.get("data_retirada")),
        "categoria": category,
        "procedimiento": procedure,
        "clasificaciones_originales": classifications,
        "estado_original": item.get("tags") or [],
        # Stable official route; it redirects to the source document when one
        # has been attached to the edict.
        "adjuntos": [
            {
                "titulo": "Document de l'edicte",
                "url": f"https://tauler.seu-e.cat/api/edictes/{edicte_id}/evidencia?ens={ENS_ID}",
            }
        ],
    }


class ArenysDeMuntAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://arenysdemunt.cat")

    @staticmethod
    def _post_json(url: str, payload: dict[str, Any], timeout: float = 30) -> dict[str, Any]:
        response = requests.post(
            url,
            json=payload,
            timeout=timeout,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        )
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError("e-Tauler API returned a non-object response")
        return result

    @staticmethod
    def _get_json(url: str, timeout: float = 30) -> dict[str, Any]:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError("e-Tauler API returned a non-object response")
        return result

    def read_anuncios(self, board_url: str) -> BoardResult:
        parsed_url = urlparse(board_url)
        if parsed_url.scheme != "https" or parsed_url.hostname not in {"tauler.seu.cat", "tauler.seu-e.cat"}:
            raise ValueError(f"Unexpected e-Tauler board URL: {board_url}")
        base = "https://tauler.seu-e.cat/api"
        list_endpoint = f"{base}/edictes"
        # state=0 means both active and finalized. Keep all categories and dates.
        filters = {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}
        by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        pages_visited = 0
        expected_pages: int | None = None
        for page in range(MAX_PAGES):
            query = urlencode({
                "page": page,
                "size": PAGE_SIZE,
                "sort": "dataPublicacioEfectiva,desc",
                "ens": ENS_ID,
                "locale": "ca",
            })
            try:
                response = self._post_json(f"{list_endpoint}?{query}", filters)
            except Exception:
                if page == 0:
                    raise
                truncated = True
                break
            pages_visited += 1
            items = response.get("edictes")
            total_pages = response.get("totalPages")
            if not isinstance(items, list) or not isinstance(total_pages, int):
                if page == 0:
                    raise ValueError("e-Tauler page is missing edictes or totalPages")
                truncated = True
                break
            if expected_pages is None:
                expected_pages = total_pages
            elif total_pages != expected_pages:
                truncated = True
            for item in items:
                row = _parse_edicte(item, board_url)
                by_id.setdefault(row["id"], row)
            if not items and page < expected_pages:
                truncated = True
                break
            if page + 1 >= expected_pages:
                break
        else:
            truncated = True
        if expected_pages is not None and pages_visited < expected_pages:
            truncated = True

        # An empty board is complete only when the source explicitly reports
        # zero pages and zero results. Otherwise a malformed empty listing fails.
        if not by_id and expected_pages != 0:
            raise ValueError("e-Tauler returned no edicts without confirming an empty board")
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=max(0, pages_visited - 1),
            truncated=truncated,
        )

    # This municipality has no reliable single planning feed. Its urbanism
    # pages are a manually curated document hub; see RESEARCH.md.
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable consolidated planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
