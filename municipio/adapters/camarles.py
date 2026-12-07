"""Public AOC e-TAULER reader for Camarles, including its public archive."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=4390390004"
API_ROOT = "https://tauler.seu-e.cat/api"
ENS_CODE = "4390390004"
PAGE_SIZE = 25
MAX_PAGES = 100
USER_AGENT = "homes-municipio-anuncios/1.0 (public read-only)"


def _iso_date(value: Any) -> str | None:
    """Normalize only dates explicitly supplied by the e-TAULER API."""
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _ensure_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def parse_notice(listing: dict[str, Any], detail: dict[str, Any] | None = None,
                 attachment_urls: list[dict[str, str]] | None = None) -> dict[str, Any]:
    """Map one list/detail pair to the shared, subject-neutral notice shape."""
    detail = detail or {}
    notice_id = str(listing.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-TAULER notice missing id_edicte")
    title = str(detail.get("titol") or listing.get("titol") or "").strip()
    if not title:
        raise ValueError(f"e-TAULER notice {notice_id} missing title")
    description = str(detail.get("descripcio") or listing.get("descripcio") or "").strip()
    classifications = _ensure_list(detail.get("classificacions") or listing.get("classificacions"))
    references = _ensure_list(detail.get("referencies"))
    documents = _ensure_list(detail.get("documents"))
    attachments = list(attachment_urls or [])
    for document in documents:
        uuid = str(document.get("uuidEdicte") or "").strip()
        if uuid and not any(item.get("uuid") == uuid for item in attachments):
            info_url = f"{API_ROOT}/documents/{uuid}/info?ens={ENS_CODE}"
            attachments.append({"uuid": uuid, "url": info_url, "url_info": info_url})
    for attachment in _ensure_list(detail.get("adjunts")):
        if isinstance(attachment, dict):
            url = attachment.get("url") or attachment.get("enllac")
            if url:
                attachments.append({"titulo": str(attachment.get("descripcio") or ""), "url": str(url)})
    public_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_CODE}&idEdicte={notice_id}"
    return {
        "id": f"aoc-etaule-{ENS_CODE}-{notice_id}",
        "fuente": "aoc_etaule",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": public_url,
        "url_fuente": BOARD_URL,
        "titulo": title,
        "descripcion": description or None,
        "fecha_publicacion": _iso_date(detail.get("data_publicacio") or listing.get("data_publicacio")),
        "fecha_fin": _iso_date(detail.get("data_retirada") or listing.get("data_retirada")),
        "categoria": classifications,
        "expediente": references or None,
        "procedimiento": None,
        "estado": _ensure_list(detail.get("tags") or listing.get("tags")),
        "referencias": references,
        "documentos": attachments,
        "esmena": detail.get("esmena"),
        "esmenat": detail.get("esmenat"),
        "raw": {"listado": listing, "detalle": detail},
    }


class CamarlesAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads every e-TAULER page, including historic notices, without filters."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://camarles.cat")
        self.timeout = float(self.config.get("timeout", 30))
        self.max_pages = int(self.config.get("max_pages", MAX_PAGES))
        self.detail_workers = max(1, int(self.config.get("detail_workers", 8)))

    def read_anuncios(self, board_url: str) -> BoardResult:
        query = parse_qs(urlparse(board_url).query)
        ens = (query.get("idEns") or query.get("idens") or [ENS_CODE])[0]
        if ens != ENS_CODE:
            raise ValueError(f"Unexpected e-TAULER authority code: {ens}")
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        params = {
            "page": 0,
            "size": PAGE_SIZE,
            "sort": "dataPublicacioEfectiva,desc",
            "ens": ENS_CODE,
            "locale": "ca",
        }
        by_id: dict[str, dict[str, Any]] = {}
        listings: list[dict[str, Any]] = []
        truncated = False
        total_pages: int | None = None
        for page in range(self.max_pages):
            params["page"] = page
            response = requests.get(f"{API_ROOT}/edictes", params=params, headers=headers, timeout=self.timeout)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
                raise ValueError("Unexpected e-TAULER listing response")
            batch = payload["edictes"]
            listings.extend(batch)
            reported = payload.get("totalPages")
            if reported is not None:
                total_pages = int(reported)
            elif payload.get("totalEdictes") is not None:
                total_pages = (int(payload["totalEdictes"]) + PAGE_SIZE - 1) // PAGE_SIZE
            if total_pages is not None and page + 1 >= total_pages:
                break
            if not batch:
                if total_pages is None:
                    break
                truncated = True
                break
        else:
            truncated = True
        if total_pages is not None and min(self.max_pages, total_pages) < total_pages:
            truncated = True
        if total_pages is None and listings:
            # An absent page count is only complete if the source ended with a
            # short page; otherwise the boundary could be hidden.
            if len(listings) % PAGE_SIZE == 0:
                truncated = True
        unique_listings: dict[str, dict[str, Any]] = {}
        for listing in listings:
            notice_id = str(listing.get("id_edicte") or "").strip()
            if not notice_id:
                truncated = True
            else:
                unique_listings.setdefault(notice_id, listing)

        def capture_one(item: tuple[str, dict[str, Any]]):
            notice_id, listing = item
            detail: dict[str, Any] = {}
            attachment_urls: list[dict[str, str]] = []
            failed = False
            try:
                detail_response = requests.get(
                    f"{API_ROOT}/edictes/{notice_id}",
                    params={"ens": ENS_CODE, "locale": "ca"}, headers=headers, timeout=self.timeout,
                )
                detail_response.raise_for_status()
                detail = detail_response.json()
                for document in _ensure_list(detail.get("documents")):
                    uuid = str(document.get("uuidEdicte") or "").strip()
                    if not uuid:
                        continue
                    info_response = requests.get(
                        f"{API_ROOT}/documents/{uuid}/info", params={"ens": ENS_CODE},
                        headers=headers, timeout=self.timeout,
                    )
                    info_response.raise_for_status()
                    info = info_response.json()
                    if info.get("url"):
                        attachment_urls.append({
                            "uuid": uuid,
                            "url": str(info["url"]),
                            "url_info": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_CODE}",
                        })
            except (requests.RequestException, ValueError, json.JSONDecodeError):
                # Keep list metadata and the stable detail URL, but flag that
                # the full metadata/document capture had a source gap.
                failed = True
            try:
                row = parse_notice(listing, detail, attachment_urls)
            except ValueError:
                row = None
                failed = True
            return notice_id, row, failed

        # Fetch document metadata concurrently; preserve listing order when
        # assembling the result so repeated reads have deterministic ordering.
        with ThreadPoolExecutor(max_workers=self.detail_workers) as pool:
            captured = pool.map(capture_one, unique_listings.items())
            for notice_id, row, failed in captured:
                truncated = truncated or failed
                if row is not None:
                    by_id[notice_id] = row
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=max(0, min(self.max_pages, total_pages or page + 1) - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
