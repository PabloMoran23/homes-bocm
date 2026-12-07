"""Torà municipal notice boards and portal adapter.

The native Gestiona board is read by the shared reader. The official AOC
e-TAULER mirror exposes current and historic notices through a public API.
"""
from __future__ import annotations

import json
import math
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ENTITY_ID = "2522340003"
TAULER_ROOT = "https://tauler.seu-e.cat"
API_ROOT = TAULER_ROOT + "/api"
_EXPEDIENT = re.compile(r"\bexpedient(?:\s+n[úu]m(?:ero)?\.?|\s*[:#])?\s*([\w./-]+)", re.I)


def _iso_date(value: Any) -> str | None:
    text = str(value or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _request_json(url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    headers = {"User-Agent": "homes-municipio-tora/1.0", "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=headers)
    with urlopen(request, timeout=30) as response:
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError(f"AOC e-TAULER response too large: {url}")
        result = json.loads(raw.decode(response.headers.get_content_charset() or "utf-8"))
    if not isinstance(result, dict):
        raise ValueError(f"AOC e-TAULER returned non-object JSON: {url}")
    return result


def _classification_text(items: Any) -> list[str]:
    out = []
    if not isinstance(items, list):
        return out
    for item in items:
        if not isinstance(item, dict):
            continue
        parts = [str(item.get(key)).strip() for key in ("concepte", "categoria", "subcategoria")
                 if item.get(key)]
        if parts:
            out.append(" / ".join(parts))
    return out


def _notice_record(item: dict[str, Any], details: dict[str, Any] | None = None) -> dict[str, Any]:
    notice_id = str(item.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("AOC e-TAULER notice without id_edicte")
    details = details or {}
    title = str(item.get("titol") or details.get("titol") or "").strip()
    description = str(item.get("descripcio") or details.get("descripcio") or "").strip()
    source_url = f"{TAULER_ROOT}/detall?idEns={ENTITY_ID}&idEdicte={notice_id}"
    classifications = item.get("classificacions") or details.get("classificacions") or []
    attachment_links = []
    for key in ("documents", "adjunts"):
        files = details.get(key) or []
        if not isinstance(files, list):
            continue
        for file in files:
            if not isinstance(file, dict):
                continue
            for field in ("uuidEdicte", "uuidDiligencia", "uuidDocument", "uuid"):
                file_id = file.get(field)
                if file_id:
                    link = (f"{API_ROOT}/documents/{file_id}/info?"
                            f"{urlencode({'ens': ENTITY_ID})}")
                    attachment_links.append({"url": link, "document_id": str(file_id),
                                             "tipo": key})
    match = _EXPEDIENT.search(f"{title}\n{description}")
    return {
        "id": f"tauler-tora-{ENTITY_ID}-{notice_id}",
        "fuente": "tauler_seu",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": source_url,
        "titulo": title,
        "descripcion": description,
        "fecha_publicacion": _iso_date(item.get("data_publicacio") or details.get("data_publicacio")),
        "fecha_fin": _iso_date(item.get("data_retirada") or details.get("data_retirada")),
        "expediente": match.group(1).rstrip(".,;") if match else None,
        "categoria": _classification_text(classifications),
        "clasificaciones_originales": classifications,
        "procedimiento": None,
        "estado_original": item.get("tags") or details.get("tags") or [],
        "adjuntos": attachment_links,
        "raw": {"entity_id": ENTITY_ID},
    }


def _read_etaule(fetch_json: Callable[[str, dict[str, Any] | None], dict[str, Any]] = _request_json
                 ) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every page, including historic notices, and resolve document links."""
    base = f"{API_ROOT}/edictes"
    all_items: dict[str, dict[str, Any]] = {}
    all_details: dict[str, dict[str, Any] | None] = {}
    truncated = False
    max_pages = 1000
    def page_url(page: int) -> str:
        return f"{base}?{urlencode({'page': page, 'ens': ENTITY_ID, 'locale': 'ca'})}"

    try:
        first = fetch_json(page_url(0), {"state": "0"})
    except Exception:
        return [], 0, True
    first_rows = first.get("edictes")
    if not isinstance(first_rows, list) or not isinstance(first.get("totalEdictes"), int):
        return [], 0, True
    total = first["totalEdictes"]
    page_size = max(len(first_rows), 1)
    page_count = math.ceil(total / page_size) if total else 1
    if page_count > max_pages:
        return [], 0, True
    pages = {0: first}
    # Independent API pages/details use bounded parallel reads. Results are
    # reassembled in page order, so capture ordering remains deterministic.
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(fetch_json, page_url(page), {"state": "0"}): page
                   for page in range(1, page_count)}
        for future in as_completed(futures):
            try:
                pages[futures[future]] = future.result()
            except Exception:
                truncated = True
    for page in range(page_count):
        response = pages.get(page)
        if response is None:
            continue
        rows = response.get("edictes")
        if not isinstance(rows, list) or response.get("totalEdictes") != total:
            truncated = True
            continue
        if page < page_count - 1 and not rows:
            truncated = True
        for item in rows:
            if not isinstance(item, dict) or not item.get("id_edicte"):
                truncated = True
                continue
            all_items.setdefault(str(item["id_edicte"]), item)
    if len(all_items) != total:
        truncated = True

    def fetch_detail(entry: tuple[str, dict[str, Any]]) -> tuple[str, dict[str, Any] | None]:
        notice_id = entry[0]
        url = f"{base}/{notice_id}?{urlencode({'ens': ENTITY_ID, 'locale': 'ca'})}"
        try:
            return notice_id, fetch_json(url, None)
        except Exception:
            return notice_id, None

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(fetch_detail, entry) for entry in all_items.items()]
        for future in as_completed(futures):
            notice_id, details = future.result()
            all_details[notice_id] = details
            if details is None:
                truncated = True
    records = [_notice_record(item, all_details.get(key))
               for key, item in all_items.items()]
    return records, max(0, page_count - 1) + len(all_details), truncated


class ToraAyuntamientoAdapter(AyuntamientoAdapter):
    """Minimal adapter while no reliable public project or licence feed exists."""

    def _write_empty(self, path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the shared Gestiona capture with Torà's AOC e-TAULER archive."""
        native = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        archive, extra_requests, archive_truncated = _read_etaule()
        by_id = {row["id"]: row for row in native.anuncios}
        for row in archive:
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=native.clicks + extra_requests,
            truncated=native.truncated or archive_truncated,
        )
