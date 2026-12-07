"""Combined reader for Ascó's Gestiona board and Generalitat e-TAULER archive."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://asco.eadministracio.cat/board/"
ETALER_BASE = "https://tauler.seu-e.cat"
ETALER_ENS_ID = "4301920002"
PAGE_SIZE = 25
USER_AGENT = "homes-municipio-asco-anuncios/1.0"
_EXPEDIENTE = re.compile(r"\b(?:expd|exp(?:edient)?)\.?\s*[:.]?\s*([A-Z0-9][A-Z0-9./_-]+)", re.I)


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _request_json(url: str, *, data: dict[str, Any] | None = None,
                  timeout: float = 30) -> dict[str, Any]:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=body, headers=headers)
    with urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read(2_000_001).decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"e-TAULER returned an unexpected response from {url}")
    return payload


def _etaler_records(
    base_url: str = ETALER_BASE,
    ens_id: str = ETALER_ENS_ID,
    *,
    request_json: Callable[..., dict[str, Any]] = _request_json,
    timeout: float = 30,
) -> BoardResult:
    """Fetch current and archived entries from the dedicated Ascó e-TAULER.

    The public API uses state=1 for current entries and state=0 for its archive.
    It reports totalPages, so every page is visited; `state=2` aliases the
    archive results and is intentionally not fetched a second time.
    """
    board_url = f"{base_url.rstrip('/')}/inici?idEns={ens_id}"
    by_id: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    for state in ("1", "0"):
        page = 0
        while True:
            params = urlencode({
                "page": page,
                "size": PAGE_SIZE,
                "sort": "dataPublicacioEfectiva,desc",
                "ens": ens_id,
                "locale": "ca",
            })
            url = f"{base_url.rstrip('/')}/api/edictes?{params}"
            filters = {"conceptes": [], "cerca": "", "destacat": None, "state": state}
            try:
                result = request_json(url, data=filters, timeout=timeout)
            except (OSError, HTTPError, URLError, ValueError, json.JSONDecodeError):
                truncated = True
                break
            pages += 1
            entries = result.get("edictes")
            total_pages = result.get("totalPages")
            if not isinstance(entries, list) or not isinstance(total_pages, int):
                truncated = True
                break
            for entry in entries:
                if not isinstance(entry, dict) or not entry.get("id_edicte"):
                    continue
                entry_id = str(entry["id_edicte"])
                detail_url = f"{base_url.rstrip('/')}/detall?idEns={ens_id}&idEdicte={entry_id}"
                description = str(entry.get("descripcio") or "").strip()
                categories = entry.get("classificacions") or []
                category = "; ".join(
                    "/".join(str(c.get(k, "")).strip() for k in ("concepte", "categoria", "subcategoria") if c.get(k))
                    for c in categories if isinstance(c, dict)
                ) or None
                expediente_match = _EXPEDIENTE.search(description)
                rec = {
                    "id": f"etauler-{ens_id}-{entry_id}",
                    "fuente": "generalitat_etauler",
                    "fuente_nombre": "e-TAULER Generalitat de Catalunya (Ascó)",
                    "url_fuente": board_url,
                    "url": detail_url,
                    "documento_id": entry_id,
                    "titulo": str(entry.get("titol") or "").strip(),
                    "descripcion": description or None,
                    "fecha_publicacion": _iso(entry.get("data_publicacio")),
                    "fecha_fin": _iso(entry.get("data_retirada")),
                    "expediente": expediente_match.group(1).rstrip(".,)") if expediente_match else None,
                    "categoria": category,
                    "procedimiento": None,
                    "etiquetas": list(entry.get("tags") or []),
                    "adjuntos": [],
                }
                by_id.setdefault(rec["id"], rec)
            if total_pages == 0 or page + 1 >= total_pages:
                break
            page += 1

    # Resolve public document links for rows found above. The resolver URL is
    # stable; the signed storage URL it returns expires and is not retained.
    for rec in by_id.values():
        entry_id = rec["documento_id"]
        detail_api = f"{base_url.rstrip('/')}/api/edictes/{entry_id}?ens={ens_id}&locale=ca"
        try:
            detail = request_json(detail_api, timeout=timeout)
        except (OSError, HTTPError, URLError, ValueError, json.JSONDecodeError):
            truncated = True
            continue
        rec["referencias"] = detail.get("referencies") or []
        rec["esmena"] = detail.get("esmena") or None
        documents = detail.get("documents") or []
        attachments = detail.get("adjunts") or []
        for doc in documents:
            if not isinstance(doc, dict):
                continue
            uuid = doc.get("uuidEdicte") or doc.get("uuidDiligencia")
            if uuid:
                rec["adjuntos"].append({
                    "nombre": "Documento publicado",
                    "url": f"{base_url.rstrip('/')}/api/documents/{uuid}/info?ens={ens_id}",
                    "documento_id": str(uuid),
                })
        for attachment in attachments:
            if isinstance(attachment, dict):
                uuid = attachment.get("uuidDocument") or attachment.get("uuid")
                if uuid:
                    rec["adjuntos"].append({
                        "nombre": str(attachment.get("nombre") or attachment.get("titol") or "Adjunto"),
                        "url": f"{base_url.rstrip('/')}/api/documents/{uuid}/info?ens={ens_id}",
                        "documento_id": str(uuid),
                    })
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=pages, truncated=truncated)


def _dedupe(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Union rows by stable ID and exact title/date document identity."""
    unique: dict[str, dict[str, Any]] = {}
    by_document: dict[tuple[str, str, str], str] = {}
    for row in records:
        key = str(row.get("id") or "")
        if not key:
            key = hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        title = unicodedata.normalize("NFKD", str(row.get("titulo") or "").casefold())
        title = " ".join("".join(c for c in title if not unicodedata.combining(c)).split())
        natural = (title, str(row.get("fecha_publicacion") or ""), str(row.get("expediente") or ""))
        if title and natural in by_document:
            existing = unique[by_document[natural]]
            existing.setdefault("otras_fuentes", []).append({
                "id": key, "fuente": row.get("fuente_nombre") or row.get("fuente"),
                "url": row.get("url"), "url_fuente": row.get("url_fuente"),
            })
            existing["adjuntos"] = list(existing.get("adjuntos") or []) + [
                link for link in row.get("adjuntos", [])
                if link not in (existing.get("adjuntos") or [])
            ]
            continue
        unique.setdefault(key, row)
        if title:
            by_document[natural] = key
    return list(unique.values())


class AscoAyuntamientoAdapter(AyuntamientoAdapter):
    """Uses the shared Gestiona reader and unions the dedicated e-TAULER archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://asco.eadministracio.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Always route the Gestiona source through the project's shared reader.
        gestion = read_board(board_url, timeout=float(self.config.get("request_timeout", 30)))
        for row in gestion.anuncios:
            row.setdefault("fuente_nombre", "Seu Electrònica d'Ascó (Gestiona)")
            row.setdefault("url_fuente", board_url)
        etaler = _etaler_records(
            self.config.get("etaler_base_url", ETALER_BASE),
            str(self.config.get("etaler_ens_id", ETALER_ENS_ID)),
            timeout=float(self.config.get("request_timeout", 30)),
        )
        return BoardResult(
            board_url=board_url,
            anuncios=_dedupe(gestion.anuncios + etaler.anuncios),
            clicks=gestion.clicks + etaler.clicks,
            truncated=gestion.truncated or etaler.truncated,
        )

    # The selected manifest has no verified project/licence feeds.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
