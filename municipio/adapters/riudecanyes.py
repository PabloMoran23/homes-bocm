"""Public e-TAULER and current planning record for Riudecanyes."""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_CODE = "4312700000"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=" + ENS_CODE
API_BASE = "https://tauler.seu-e.cat/api"
PLANNING_URL = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43127"
USER_AGENT = "homes-municipio-riudecanyes/1.0"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
        match = _DMY.fullmatch(text)
        if match:
            day, month, year = (int(part) for part in match.groups())
            return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None
    return None


def parse_edicte(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one record while retaining the source's full taxonomy and fields."""
    record = detail or item
    edicte_id = str(item.get("id_edicte") or record.get("id_edicte") or "").strip()
    if not edicte_id:
        raise ValueError("e-TAULER record lacks id_edicte")
    classifications = record.get("classificacions") or item.get("classificacions") or []
    categories = []
    for classification in classifications:
        concept = classification.get("concepte")
        category = classification.get("categoria")
        subcategory = classification.get("subcategoria")
        label = " / ".join(str(part) for part in (category, subcategory) if part)
        if concept and label:
            categories.append(f"{concept}: {label}")
    attachments = record.get("adjunts") or []
    documents = record.get("documents") or []
    detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_CODE}&idEdicte={edicte_id}"
    return {
        "id": f"etauler-riudecanyes-{edicte_id}",
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": edicte_id,
        "url": detail_url,
        "url_listado": BOARD_URL,
        "titulo": record.get("titol") or item.get("titol") or "",
        "descripcion": record.get("descripcio") or item.get("descripcio") or None,
        "fecha_publicacion": _iso(record.get("data_publicacio") or item.get("data_publicacio")),
        "fecha_fin": _iso(record.get("data_retirada") or item.get("data_retirada")),
        "categoria": " | ".join(categories) or None,
        "clasificaciones_originales": classifications,
        "referencias": record.get("referencies") or [],
        "documentos": documents,
        "adjuntos": attachments,
        "estado_fuente": record.get("tags") or item.get("tags") or [],
        "raw": record,
    }


def parse_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    """Return page records, reported page index, and total page count."""
    if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
        raise ValueError("Unexpected e-TAULER page response")
    rows = payload["edictes"]
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError("Unexpected e-TAULER edicte record")
    return rows, int(payload.get("currentPage", 0)), int(payload.get("totalPages", 1))


def _attachment_urls(value: Any) -> list[str]:
    urls: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if isinstance(child, str) and key.lower() in {"url", "href", "enllac", "link"} and child.startswith(("http://", "https://")):
                urls.append(child)
            else:
                urls.extend(_attachment_urls(child))
    elif isinstance(value, list):
        for child in value:
            urls.extend(_attachment_urls(child))
    return list(dict.fromkeys(urls))


class RiudecanyesAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads active and historical notices from the official AOC e-TAULER."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://seu-e.cat/ca/web/riudecanyes")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return self._read_anuncios(board_url)

    def _read_anuncios(
        self,
        board_url: str,
        *,
        get_json: Callable[[str, dict[str, Any] | None], dict[str, Any]] | None = None,
        max_pages: int = 500,
    ) -> BoardResult:
        if not board_url.startswith("https://tauler.seu-e.cat/"):
            raise ValueError(f"Unexpected official e-TAULER board URL: {board_url}")
        if get_json is None:
            def get_json(url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
                response = requests.get(
                    url,
                    params=params,
                    timeout=20,
                    headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
                )
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, dict):
                    raise ValueError("e-TAULER returned a non-object JSON response")
                return data

        seen: dict[str, dict[str, Any]] = {}
        truncated = False
        total_pages: int | None = None
        page = 0
        pages_visited = 0
        while page < max_pages:
            try:
                payload = get_json(f"{API_BASE}/edictes", {"ens": ENS_CODE, "page": page})
                items, reported_page, reported_total = parse_page(payload)
            except Exception:
                truncated = True
                break
            pages_visited += 1
            if reported_page != page:
                truncated = True
                break
            if reported_total == 0 and not items and int(payload.get("totalEdictes", 0)) == 0:
                total_pages = 0
                break
            if reported_total < 1:
                truncated = True
                break
            if total_pages is None:
                total_pages = reported_total
            elif reported_total != total_pages:
                truncated = True
                total_pages = min(total_pages, reported_total)
            if not items and page < reported_total:
                truncated = True
                break
            for item in items:
                try:
                    record = parse_edicte(item)
                    seen[record["id"]] = record
                except (TypeError, ValueError):
                    truncated = True
            page += 1
            if total_pages is not None and page >= total_pages:
                break
        if total_pages is not None and page < total_pages:
            truncated = True

        # Fetch the public detail JSON for each row so attachment links and the
        # original category/procedure taxonomy are retained when exposed there.
        def enrich(record: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
            edicte_id = record["documento_id"]
            try:
                detail = get_json(f"{API_BASE}/edictes/{edicte_id}", {"ens": ENS_CODE})
                enriched = parse_edicte({"id_edicte": edicte_id}, detail)
                enriched["url_listado"] = board_url
                enriched["adjuntos_urls"] = _attachment_urls(enriched["adjuntos"])
                # The list response is authoritative if detail omits an optional field.
                for key in ("titulo", "descripcion", "fecha_publicacion", "fecha_fin", "categoria", "clasificaciones_originales"):
                    if not enriched.get(key):
                        enriched[key] = record.get(key)
                return record["id"], enriched
            except Exception:
                return record["id"], None

        # Detail endpoints are one request per edict. A small fixed pool keeps
        # a full historic capture practical while retaining stable result order.
        records = list(seen.values())
        with ThreadPoolExecutor(max_workers=8) as pool:
            for record_id, enriched in pool.map(enrich, records):
                if enriched is None:
                    truncated = True
                else:
                    seen[record_id] = enriched
        return BoardResult(board_url=board_url, anuncios=list(seen.values()), clicks=pages_visited, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def _planning_records(self) -> list[dict[str, Any]]:
        # Riudecanyes' own e-office links to this official RPUC search and
        # identifies the current municipal POUM (2006 / 023277 / T).
        return [{
            "id": "riudecanyes-poum-2006-023277-t",
            "municipio": "Riudecanyes",
            "codigo_ine": "43127",
            "titulo": "Pla d'ordenació urbanística municipal de Riudecanyes (POUM)",
            "tipo": "POUM",
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING_URL,
            "source": "Generalitat de Catalunya - RPUC",
            "origen": "planejament_general_vigent",
            "rpuc_id": "2006 / 023277 / T",
            "publication_ready": False,
            "geometry_status": "No se ha verificado geometría de proyectos individuales.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
