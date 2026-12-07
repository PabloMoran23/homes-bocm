"""Capture the municipal Gestiona board and its official e-TAULER archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

INE_CODE = "25158"
ENS_CODE = "2515810007"
GESTIONA_BOARD = "https://elpalaudanglesola.eadministracio.cat/board/"
ETAULER_API = "https://tauler.seu-e.cat/api/edictes"
ETAULER_PAGE_SIZE = 10
MAX_ETAULER_PAGES = 100
USER_AGENT = "homes-municipio-el-palau-d-anglesola/1.0"


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except (ValueError, TypeError):
            pass
    return None


def _get_json(url: str, *, timeout: float = 30) -> dict[str, Any]:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        data = response.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError(f"Response exceeds 2 MB: {url}")
    result = json.loads(data.decode("utf-8"))
    if not isinstance(result, dict):
        raise ValueError(f"Unexpected JSON object: {url}")
    return result


def _etauler_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail = detail or {}
    edicte_id = str(item.get("id_edicte") or detail.get("id_edicte") or "")
    if not edicte_id:
        raise ValueError("e-TAULER record without id_edicte")
    title = str(detail.get("titol") or item.get("titol") or "").strip()
    description = str(detail.get("descripcio") or item.get("descripcio") or "").strip()
    if not title:
        raise ValueError(f"e-TAULER record {edicte_id} without title")
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    document_types = [
        str(row.get("categoria")) for row in classifications
        if row.get("concepte", "").casefold() in {"tipus de documents", "tipus de document"} and row.get("categoria")
    ]
    procedures = [
        str(row.get("categoria")) for row in classifications
        if row.get("concepte", "").casefold() in {"procedència", "procedencia"} and row.get("categoria")
    ]
    detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_CODE}&idEdicte={edicte_id}"
    documents = []
    for doc in detail.get("documents") or []:
        for key in ("uuidEdicte", "uuidDiligencia"):
            uuid = doc.get(key)
            if uuid:
                documents.append({
                    "id": str(uuid),
                    "tipo": key,
                    "url": f"https://tauler.seu-e.cat/api/documents/{uuid}/info?ens={ENS_CODE}",
                })
    for attachment in detail.get("adjunts") or []:
        copied = dict(attachment)
        uuid = copied.get("uuid") or copied.get("uuidDocument")
        if uuid:
            copied.setdefault("url", f"https://tauler.seu-e.cat/api/documents/{uuid}/info?ens={ENS_CODE}")
        documents.append(copied)
    return {
        "id": f"etauler-{ENS_CODE}-{edicte_id}",
        "fuente": "etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": edicte_id,
        "url": detail_url,
        "titulo": title,
        "descripcion": description or None,
        "fecha_publicacion": _iso_date(detail.get("data_publicacio") or item.get("data_publicacio")),
        "fecha_fin": _iso_date(detail.get("data_retirada") or item.get("data_retirada")),
        "categoria": "; ".join(dict.fromkeys(document_types)) or None,
        "procedimiento": "; ".join(dict.fromkeys(procedures)) or None,
        "clasificaciones_originales": classifications,
        "expediente": None,
        "adjuntos": documents,
        "referencias": detail.get("referencies") or [],
        "estado_original": item.get("tags") or detail.get("tags") or [],
    }


def read_etauler_archive(
    *,
    get_json: Callable[[str], dict[str, Any]] = _get_json,
    max_pages: int = MAX_ETAULER_PAGES,
) -> BoardResult:
    """Read every page and each public detail in the municipality's e-TAULER archive."""
    rows: dict[str, dict[str, Any]] = {}
    truncated = False
    total: int | None = None
    pages = 0
    # e-TAULER's API is zero-indexed; page=1 is the *second* page.
    for page in range(max_pages):
        url = f"{ETAULER_API}?page={page}&ens={ENS_CODE}&locale=ca"
        try:
            payload = get_json(url)
        except Exception:
            truncated = True
            break
        entries = payload.get("edictes")
        if not isinstance(entries, list):
            truncated = True
            break
        pages += 1
        try:
            total = int(payload["totalEdictes"])
        except (KeyError, TypeError, ValueError):
            total = None
        if not entries:
            if total is None or len(rows) < total:
                truncated = True
            break
        for item in entries:
            if not isinstance(item, dict) or not item.get("id_edicte"):
                truncated = True
                continue
            edicte_id = str(item["id_edicte"])
            detail_url = f"https://tauler.seu-e.cat/api/edictes/{edicte_id}?ens={ENS_CODE}&locale=ca"
            try:
                detail = get_json(detail_url)
                row = _etauler_notice(item, detail)
            except Exception:
                truncated = True
                try:
                    row = _etauler_notice(item)
                except Exception:
                    continue
            rows.setdefault(row["id"], row)
        if total is not None and len(rows) >= total:
            break
        if len(entries) < ETAULER_PAGE_SIZE:
            if total is None or len(rows) < total:
                truncated = True
            break
    else:
        truncated = True
    if total is not None and len(rows) < total:
        truncated = True
    return BoardResult(
        board_url=f"https://tauler.seu-e.cat/inici?idEns={ENS_CODE}",
        anuncios=list(rows.values()),
        clicks=max(0, pages - 1),
        truncated=truncated,
    )


def _dedupe_key(row: dict[str, Any]) -> str:
    values = (row.get("titulo"), row.get("descripcion"), row.get("fecha_publicacion"))
    normalized = "|".join(re.sub(r"\s+", " ", str(value or "")).strip().casefold() for value in values)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class ElPalauDAnglesolaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.elpalaudanglesola.com")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Keep the shared Wicket/session reader for the Gestiona board; add the
        # official AOC e-TAULER archive, including expired public notices.
        primary = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        archive = read_etauler_archive()
        union: dict[str, dict[str, Any]] = {}
        seen: dict[str, tuple[str, str]] = {}
        for row in primary.anuncios:
            union[row["id"]] = row
            seen[_dedupe_key(row)] = (row["id"], str(row.get("fuente") or ""))
        for row in archive.anuncios:
            key = _dedupe_key(row)
            prior_id = seen.get(key)
            if prior_id and prior_id[1] != str(row.get("fuente") or ""):
                current = union[prior_id[0]]
                sources = list(current.get("fuentes_mirror", [current.get("fuente")]))
                if row.get("fuente") not in sources:
                    sources.append(row.get("fuente"))
                current["fuentes_mirror"] = sources
                current.setdefault("urls_fuente", [current.get("url")]).append(row.get("url"))
                continue
            seen.setdefault(key, (row["id"], str(row.get("fuente") or "")))
            union[row["id"]] = row
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=primary.clicks + archive.clicks,
            truncated=primary.truncated or archive.truncated,
        )

    # This municipality has no verified project or granted-licence feed.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
