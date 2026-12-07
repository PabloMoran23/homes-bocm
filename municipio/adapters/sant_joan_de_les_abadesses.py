"""Public e-TAULER and planning sources for Sant Joan de les Abadesses."""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1716740003"  # AOC entity code; municipality INE is 17167.
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=1716740003"
API_ROOT = "https://tauler.seu-e.cat/api"
MUNICIPAL_BOARD_INDEX = (
    "https://seu-e.cat/ca/web/santjoandelesabadesses/"
    "govern-obert-i-transparencia/accio-de-govern-i-normativa/"
    "accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
)
LEGACY_BOARD_INDEX = (
    "https://www.santjoandelesabadesses.cat/ca/perfil-del-contractant-2"
    "?catid=67&id=1513%3Atauler-d-anuncis&view=article"
)
PLANNING_INDEX = (
    "https://seu-e.cat/ca/web/santjoandelesabadesses/"
    "govern-obert-i-transparencia/accio-de-govern-i-normativa/"
    "urbanisme/planejament-urbanistic"
)
RPUC_URL = (
    "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do"
    "?reqCode=cerca&municipiSel=17167"
)
RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
USER_AGENT = "homes-municipio-sant-joan-de-les-abadesses/1.0"
DEFAULT_MAX_PAGES = 100


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _request_json(url: str, *, method: str = "GET", payload: Any = None) -> dict[str, Any]:
    response = requests.request(
        method, url, json=payload, timeout=40,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    if not response.ok:
        raise RuntimeError(f"HTTP {response.status_code}: {response.text[:200]}")
    value = response.json()
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value


def _classification(row: dict[str, Any]) -> str | None:
    values = []
    for item in row.get("classificacions", []) or []:
        if not isinstance(item, dict):
            continue
        parts = [item.get("concepte"), item.get("categoria"), item.get("subcategoria")]
        text = " / ".join(str(part).strip() for part in parts if part)
        if text:
            values.append(text)
    return " | ".join(values) or None


def _as_notice(row: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail = detail or {}
    notice_id = str(row.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-TAULER returned an item without id_edicte")
    board_item_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={notice_id}"
    files = []
    for doc in detail.get("documents", []) or []:
        if not isinstance(doc, dict):
            continue
        for field in ("uuidEdicte", "uuidDiligencia"):
            uuid = doc.get(field)
            if uuid:
                files.append({
                    "tipo": field,
                    "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
                    "id": str(uuid),
                })
    for doc in detail.get("adjunts", []) or []:
        if isinstance(doc, dict):
            files.append(doc)
    return {
        "id": "aoc-etau-" + hashlib.sha256(f"{ENS_ID}|{notice_id}".encode()).hexdigest()[:24],
        "fuente": "aoc_etaule",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": board_item_url,
        "url_tablero": BOARD_URL,
        "titulo": row.get("titol") or detail.get("titol"),
        "descripcion": row.get("descripcio") or detail.get("descripcio"),
        "fecha_publicacion": _iso(row.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(row.get("data_retirada") or detail.get("data_retirada")),
        "expediente": detail.get("expedient") or detail.get("numero_expedient") or notice_id,
        "categoria": _classification(row) or _classification(detail),
        "procedimiento": detail.get("procediment") or detail.get("procedimiento"),
        "adjuntos": files,
        "referencias": detail.get("referencies", []),
        "estado": ", ".join(row.get("tags", []) or detail.get("tags", [])) or None,
        "clasificaciones": row.get("classificacions", []) or detail.get("classificacions", []),
        "raw": {"lista": row, "detalle": detail},
    }


class SantJoanDeLesAbadessesAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.santjoandelesabadesses.cat")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch_json: Callable[..., dict[str, Any]] | None = None,
        max_pages: int = DEFAULT_MAX_PAGES,
    ) -> BoardResult:
        """Return the active and archived e-TAULER records from every list page."""
        api_root = API_ROOT
        parsed = urlparse(board_url)
        if parsed.hostname not in {"tauler.seu-e.cat", "tauler.seu.cat"}:
            raise ValueError(f"Unexpected municipal board host: {board_url}")
        get_json = fetch_json or _request_json
        records: dict[str, dict[str, Any]] = {}
        list_pages: list[dict[str, Any]] = []
        details_evidence: list[dict[str, Any]] = []
        detail_errors: list[dict[str, str]] = []
        total: int | None = None
        page = 0
        # The official municipal index advertises a separate pre-2013 archive;
        # its current public page is blocked by SiteGuard, so completeness cannot
        # be asserted even when the AOC e-TAULER endpoint is fully paged.
        truncated = bool(self.config.get("legacy_archive_unavailable", True))
        while page < max_pages:
            try:
                response = get_json(
                    f"{api_root}/edictes?page={page}&ens={ENS_ID}&locale=ca"
                )
            except Exception:
                if not list_pages:
                    raise
                truncated = True
                break
            items = response.get("edictes")
            if not isinstance(items, list):
                if not list_pages:
                    raise ValueError(f"e-TAULER page {page} did not contain an edictes list")
                truncated = True
                break
            page_total = response.get("totalEdictes")
            if not isinstance(page_total, int) or page_total < 0:
                if not list_pages:
                    raise ValueError(f"e-TAULER page {page} did not contain totalEdictes")
                truncated = True
                break
            if total is None:
                total = page_total
            elif total != page_total:
                truncated = True
                total = max(total, page_total)
            list_pages.append(response)
            for item in items:
                if isinstance(item, dict) and item.get("id_edicte"):
                    records[str(item["id_edicte"])] = item
            page += 1
            if len(records) >= total:
                break
            if not items:
                truncated = True
                break
        if total is None:
            raise ValueError("e-TAULER returned no pages")
        if len(records) < total and page >= max_pages:
            truncated = True

        def load_detail(notice_id: str) -> tuple[str, dict[str, Any] | None, str | None]:
            try:
                detail = get_json(
                    f"{api_root}/edictes/{notice_id}?ens={ENS_ID}&locale=ca"
                )
                return notice_id, detail, None
            except Exception as exc:  # noqa: BLE001 - retain list record; mark the result partial.
                return notice_id, None, f"{type(exc).__name__}: {exc}"[:300]

        details: dict[str, dict[str, Any]] = {}
        # Bounded parallel reads keep the capture practical while staying read-only.
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(load_detail, notice_id) for notice_id in records]
            for future in as_completed(futures):
                notice_id, detail, error = future.result()
                if detail is None:
                    truncated = True
                    detail_errors.append({"id_edicte": notice_id, "error": error or "empty detail"})
                else:
                    details[notice_id] = detail
                    details_evidence.append({"id_edicte": notice_id, "detalle": detail})

        notices = [_as_notice(row, details.get(notice_id)) for notice_id, row in records.items()]
        evidence_dir = self.config.get("evidence_dir")
        if evidence_dir:
            target = Path(str(evidence_dir))
            target.mkdir(parents=True, exist_ok=True)
            for index, content in enumerate(list_pages):
                (target / f"tauler-page-{index:03d}.json").write_text(
                    json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8"
                )
            (target / "tauler-details.jsonl").write_text(
                "".join(
                    json.dumps(item, ensure_ascii=False) + "\n"
                    for item in sorted(details_evidence, key=lambda value: value["id_edicte"])
                ),
                encoding="utf-8",
            )
            (target / "tauler-detail-errors.json").write_text(
                json.dumps(detail_errors, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        return BoardResult(
            board_url=board_url,
            anuncios=notices,
            clicks=page,
            truncated=truncated or len(records) != total,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        """Capture the official RPUC municipal query as a plan inventory."""
        response = requests.get(
            RPUC_API,
            params={"municipi": "17167", "idioma": "ca", "firstRecord": 0, "rpp": 100, "sortDirection": "desc"},
            timeout=40,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        )
        response.raise_for_status()
        payload = response.json()
        items = payload.get("llistat")
        total = payload.get("totals")
        if not isinstance(items, list) or not isinstance(total, int) or len(items) != total:
            raise ValueError(f"RPUC municipal query incomplete: {len(items) if isinstance(items, list) else 'no list'} / {total}")
        rows = []
        for item in items:
            rpuc_id = str(item.get("codi") or "").strip()
            if not rpuc_id:
                raise ValueError("RPUC municipal query returned a row without its record code")
            title = str(item.get("tema") or item.get("nomComplet") or "").strip()
            if not title:
                raise ValueError(f"RPUC record {rpuc_id} has no public title")
            rows.append({
                "id": f"sant-joan-rpuc-{rpuc_id}",
                "municipio": "Sant Joan de les Abadesses",
                "codigo_ine": "17167",
                "titulo": title,
                "tipo": item.get("instrumentca"),
                "fase": item.get("vigencia"),
                "fecha": _iso(item.get("data")),
                "fecha_aprob": _iso(item.get("dataAprovacio")),
                "fecha_publicacion": _iso(item.get("dataPublicacio")),
                "expediente": item.get("numComplet") or item.get("codintExp"),
                "url": RPUC_URL,
                "source": "Generalitat de Catalunya - RPUC",
                "origen": "inventario_planeamiento",
                "rpuc_id": rpuc_id,
                "descripcion": title,
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "RPUC list result provides no project geometry",
                "raw": item,
            })
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        if self.config.get("evidence_dir"):
            evidence = Path(str(self.config["evidence_dir"]))
            evidence.mkdir(parents=True, exist_ok=True)
            (evidence / "rpuc-municipi-17167.json").write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        return {"status": "ok", "rows": len(rows), "source": RPUC_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

