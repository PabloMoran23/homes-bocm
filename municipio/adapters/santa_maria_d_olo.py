"""Public AOC e-Tauler reader for Santa Maria d'Oló (active and archived notices)."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "825890004"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API = "https://tauler.seu-e.cat/api"
RPUC_API = "https://dtes.gencat.cat/RPUC-portal/rest/consulta/basica"
USER_AGENT = "homes-municipio-santa-maria-d-olo/1.0"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail = detail or {}
    ident = str(item.get("id_edicte") or detail.get("id_edicte") or "")
    if not ident:
        raise ValueError("e-Tauler record has no id_edicte")
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    category = "; ".join(dict.fromkeys(
        " / ".join(str(c.get(k, "")).strip() for k in ("concepte", "categoria", "subcategoria") if c.get(k))
        for c in classifications if isinstance(c, dict)
    )) or None
    documents = []
    for doc in detail.get("documents", []) or []:
        uuid = doc.get("uuidEdicte")
        if uuid:
            documents.append({"url": f"{API}/documents/{uuid}/info?ens={ENS_ID}", "documento_id": uuid})
    for adj in detail.get("adjunts", []) or []:
        uuid = adj.get("uuid") or adj.get("uuidAdjunts")
        if uuid:
            documents.append({"url": f"{API}/documents/{uuid}/info?ens={ENS_ID}", "documento_id": uuid})
    return {
        "id": f"etauler-{ENS_ID}-{ident}",
        "fuente": "aoc_etauler",
        "documento_id": ident,
        "url": f"{BOARD_URL}&edicteId={ident}",
        "titulo": detail.get("titol") or item.get("titol") or "",
        "descripcion": detail.get("descripcio") or item.get("descripcio") or None,
        "fecha_publicacion": _iso(detail.get("data_publicacio") or item.get("data_publicacio")),
        "fecha_fin": _iso(detail.get("data_retirada") or item.get("data_retirada")),
        "categoria": category,
        "procedimiento": None,
        "clasificaciones_originales": classifications,
        "tags_originales": detail.get("tags") or item.get("tags") or [],
        "referencias": detail.get("referencies") or [],
        "adjuntos": documents,
    }


class SantaMariaDOloAyuntamientoAdapter(AyuntamientoAdapter):
    """All e-Tauler entries, including pages tagged HISTORIC."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.olo.cat")

    @staticmethod
    def parse_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
        entries = payload.get("edictes")
        if not isinstance(entries, list):
            raise ValueError("Unexpected e-Tauler response: missing edictes list")
        total = int(payload.get("totalEdictes", -1))
        page = int(payload.get("currentPage", 0))
        if total < 0:
            raise ValueError("Unexpected e-Tauler response: missing totalEdictes")
        return entries, total, page

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT), "Accept": "application/json"})
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        page = 0
        total: int | None = None
        pages = 0
        seen_ids: set[str] = set()
        while True:
            response = session.get(f"{API}/edictes", params={"ens": ENS_ID, "page": page}, timeout=30)
            response.raise_for_status()
            entries, reported_total, reported_page = self.parse_page(response.json())
            pages += 1
            if total is None:
                total = reported_total
            elif reported_total != total:
                truncated = True
            if reported_page not in (0, page, page + 1):
                truncated = True
            if not entries:
                if len(rows) < (total or 0):
                    truncated = True
                break
            fresh = False
            new_entries: list[dict[str, Any]] = []
            for entry in entries:
                ident = str(entry.get("id_edicte") or "")
                if not ident:
                    truncated = True
                    continue
                if ident in seen_ids:
                    continue
                seen_ids.add(ident)
                fresh = True
                new_entries.append(entry)
                rows[f"etauler-{ENS_ID}-{ident}"] = _notice(entry)
            # Details expose the published documents and categories. Bounded
            # concurrency keeps the entire public archive practical to read.
            pending = new_entries
            def read_detail(entry: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
                ident = str(entry.get("id_edicte") or "")
                try:
                    d = session.get(f"{API}/edictes/{ident}", params={"ens": ENS_ID, "locale": "ca"}, timeout=30)
                    d.raise_for_status()
                    return ident, d.json()
                except (requests.RequestException, ValueError, TypeError):
                    return ident, None
            with ThreadPoolExecutor(max_workers=8) as pool:
                futures = [pool.submit(read_detail, entry) for entry in pending]
                for future in as_completed(futures):
                    ident, detail = future.result()
                    key = f"etauler-{ENS_ID}-{ident}"
                    if detail is None:
                        truncated = True
                    else:
                        rows[key] = _notice(next(e for e in new_entries if str(e.get("id_edicte")) == ident), detail)
            if not fresh:
                truncated = True
                break
            if len(seen_ids) >= (total or len(seen_ids)):
                break
            page += 1
            if pages >= 1000:
                truncated = True
                break
        if total is not None and len(seen_ids) < total:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]], status: str) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": status, "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [], "disabled")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT), "Accept": "application/json"})
        first = 0
        total: int | None = None
        rows: dict[str, dict[str, Any]] = {}
        while True:
            response = session.get(RPUC_API, params={
                "municipi": "08258", "idioma": "ca", "firstRecord": first,
                "sortColumn": "data", "rpp": 100, "sortDirection": "desc",
            }, timeout=30)
            response.raise_for_status()
            payload = response.json()
            entries = payload.get("llistat")
            if not isinstance(entries, list) or "totals" not in payload:
                raise ValueError("RPUC response missing llistat/totals")
            total = int(payload["totals"])
            if not entries:
                if len(rows) < total:
                    raise ValueError("RPUC pagination ended before advertised total")
                break
            for entry in entries:
                if entry.get("municipi") != "Santa Maria d'Oló":
                    continue  # Nearby/territorial plans are not municipal records.
                codi = str(entry.get("codi") or "")
                if not codi:
                    raise ValueError("RPUC record is missing public code")
                record_url = "https://dtes.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=veureExpedient&codiPublic=" + codi
                title = entry.get("tema") or entry.get("instrumentca") or entry.get("nomComplet")
                rows[codi] = {
                    "id": f"rpuc-08258-{codi}", "municipio": "Santa Maria d'Oló", "codigo_ine": "08258",
                    "titulo": title, "tipo": entry.get("instrumentca"),
                    "fecha_publicacion": _iso(entry.get("data")), "url": record_url,
                    "source": "ayuntamiento", "origen": "rpuc_municipal", "expediente": entry.get("nomComplet"),
                    "descripcion": entry.get("tema"), "lat": None, "lon": None, "geometry": None,
                    "publication_ready": False, "geometry_status": "RPUC record has no verified geometry in the municipal search result",
                }
            first += len(entries)
            if first >= total:
                break
            if first > 10000:
                raise ValueError("RPUC pagination cap exceeded")
        return self._write(out_jsonl, list(rows.values()), "ok")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
