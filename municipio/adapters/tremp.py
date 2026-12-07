"""Public AOC e-Tauler reader for the Ajuntament de Tremp."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=2523470005"
API_ROOT = "https://tauler.seu-e.cat/api"
RPUC_ROOT = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_WEB = "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/"
ENS_ID = "2523470005"
INE = "25234"
LIST_SIZE = 100
MAX_PAGES_PER_STATE = 200
USER_AGENT = "homes-municipio-tremp/1.0"
_EXPEDIENTE = re.compile(r"\b(?:EXP(?:EDIENT)?\.?\s*)?([A-Z]\d{4,}[A-Z0-9-]*)\b", re.I)
_PROCEDURE = re.compile(r"\b(?:procediment|procedimiento)\b[^.;\n]*", re.I)


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw[:10], fmt).date().isoformat()
        except ValueError:
            pass
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        return None


def _http_json(url: str, *, data: dict[str, Any] | None = None, timeout: float = 45) -> Any:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _detail_url(edicte_id: str) -> str:
    query = urllib.parse.urlencode({"idEns": ENS_ID, "idEdicte": edicte_id})
    return f"https://tauler.seu-e.cat/detall?{query}"


def parse_notice(item: dict[str, Any], *, state: str) -> dict[str, Any]:
    """Normalize one unfiltered e-Tauler API record."""
    notice_id = str(item.get("id_edicte") or "").strip()
    title = str(item.get("titol") or "").strip()
    if not notice_id or not title:
        raise ValueError("e-Tauler record has no id_edicte or titol")
    description = str(item.get("descripcio") or "").strip()
    categories = item.get("classificacions") or []
    source_id = hashlib.sha256(f"{ENS_ID}|{notice_id}".encode("utf-8")).hexdigest()[:20]
    match = _EXPEDIENTE.search(f"{title} {description}")
    procedure = _PROCEDURE.search(f"{title}. {description}")
    return {
        "id": f"etauler-tremp-{source_id}",
        "fuente": "aoc_etauler",
        "sede": ENS_ID,
        "documento_id": notice_id,
        "url": _detail_url(notice_id),
        "titulo": title,
        "descripcion": description,
        "fecha_publicacion": _iso(item.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada")),
        "expediente": match.group(1) if match else None,
        "categoria": categories,
        "clasificaciones": categories,
        "procedimiento": procedure.group(0).strip() if procedure else None,
        "tags_origen": list(item.get("tags") or []),
        "estado_origen": state,
    }


def _read_state(state: str, *, get_json: Callable[..., Any]) -> tuple[list[dict[str, Any]], int, bool]:
    query = urllib.parse.urlencode({
        "page": 0,
        "size": LIST_SIZE,
        "sort": "dataPublicacioEfectiva,desc",
        "ens": ENS_ID,
        "locale": "ca",
    })
    first = get_json(f"{API_ROOT}/edictes?{query}", data={
        "conceptes": [], "cerca": "", "destacat": None, "state": state,
    })
    total = int(first.get("totalEdictes", 0))
    expected_pages = max(1, (total + LIST_SIZE - 1) // LIST_SIZE)
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    truncated = expected_pages > MAX_PAGES_PER_STATE
    pages_visited = 1
    for page in range(min(expected_pages, MAX_PAGES_PER_STATE)):
        try:
            payload = first if page == 0 else get_json(
                f"{API_ROOT}/edictes?" + urllib.parse.urlencode({
                    "page": page, "size": LIST_SIZE,
                    "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca",
                }),
                data={"conceptes": [], "cerca": "", "destacat": None, "state": state},
            )
            if page > 0:
                pages_visited += 1
        except Exception:
            truncated = True
            break
        for item in payload.get("edictes") or []:
            rec = parse_notice(item, state=state)
            if rec["documento_id"] not in seen:
                seen.add(rec["documento_id"])
                rows.append(rec)
        if page < expected_pages - 1 and not payload.get("edictes"):
            truncated = True
            break
    if len(seen) < total:
        truncated = True
    return rows, pages_visited, truncated


def read_board(board_url: str, *, get_json: Callable[..., Any] = _http_json) -> BoardResult:
    if urllib.parse.urlparse(board_url).hostname not in {"tauler.seu.cat", "tauler.seu-e.cat"}:
        raise ValueError(f"Unexpected e-Tauler host: {board_url}")
    # e-Tauler state 1 is active and state 2 is the public historical archive.
    all_rows: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    for state in ("1", "2"):
        try:
            rows, pages, state_truncated = _read_state(state, get_json=get_json)
        except Exception:
            if not all_rows:
                raise
            truncated = True
            continue
        pages_visited += pages
        truncated |= state_truncated
        for row in rows:
            all_rows.setdefault(row["id"], row)
    return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=pages_visited, truncated=truncated)


class TrempAyuntamientoAdapter(AyuntamientoAdapter):
    """e-Tauler adapter; project and licence feeds are deliberately disabled."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ajuntamentdetremp.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def read_proyectos(*, get_json: Callable[..., Any] = _http_json) -> list[dict[str, Any]]:
        """Read Tremp's current, applicable instruments from the Generalitat RPUC."""
        records: dict[str, dict[str, Any]] = {}
        first_record = 0
        total: int | None = None
        while total is None or first_record < total:
            query = urllib.parse.urlencode({
                "municipi": INE, "idioma": "ca", "firstRecord": first_record,
                "rpp": 100, "sortDirection": "desc",
            })
            payload = get_json(f"{RPUC_ROOT}/basica?{query}")
            total = int(payload.get("totals", 0))
            rows = payload.get("llistat") or []
            if not rows:
                if first_record < total:
                    raise ValueError("RPUC returned an empty page before its reported total")
                break
            for listing in rows:
                codi = str(listing.get("codintExp") or listing.get("codi") or "").strip()
                title = str(listing.get("tema") or listing.get("instrumentca") or "").strip()
                if not codi or not title:
                    continue
                detail_query = urllib.parse.urlencode({
                    "codiExpedient": codi, "idioma": "ca", "cercaPublic": "false",
                })
                detail = get_json(f"{RPUC_ROOT}/detall?{detail_query}")
                docs = detail.get("documents") or []
                attachments = [
                    {
                        "nombre": doc.get("nomDocument"),
                        "url": f"{RPUC_ROOT}/documents?" + urllib.parse.urlencode({
                            "documentId": doc["idDocument"], "downloadType": "0", "idioma": "ca",
                        }),
                    }
                    for doc in docs if doc.get("idDocument")
                ]
                record_id = f"tremp-rpuc-{codi}"
                records.setdefault(record_id, {
                    "id": record_id,
                    "municipio": "Tremp",
                    "codigo_ine": INE,
                    "titulo": title,
                    "tipo": listing.get("instrumentca"),
                    "url": RPUC_WEB + urllib.parse.quote(codi, safe=""),
                    "source": "Generalitat de Catalunya - RPUC",
                    "origen": "planejament_urbanistic_vigent",
                    "fecha": None,
                    "fecha_aprob": _iso(detail.get("dataAprovacio")),
                    "fecha_publicacion": _iso(detail.get("dataPublicacio")),
                    "expediente": detail.get("numComplet"),
                    "vigencia": listing.get("vigencia"),
                    "descripcion": detail.get("tema") or title,
                    "adjuntos": attachments,
                    "publication_ready": False,
                    "geometry_status": "RPUC register does not provide verified project geometry",
                })
            first_record += len(rows)
            if len(rows) < 100 and first_record < total:
                raise ValueError("RPUC pagination ended before its reported total")
        if not records:
            raise ValueError("RPUC returned no Tremp planning records")
        return list(records.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        rows = self.read_proyectos()
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_WEB, "coverage": "current_RPUC_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
