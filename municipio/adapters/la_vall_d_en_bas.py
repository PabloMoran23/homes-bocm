"""Official e-TAULER notice capture and RPUC planning records for La Vall d'en Bas."""
from __future__ import annotations

import json
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENTITY = "1720760009"
API = "https://tauler.seu-e.cat/api"
BOARD = "https://tauler.seu-e.cat/inici?idEns=1720760009"
RPUC_SEARCH = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
RPUC_DETAIL = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/detall"
MAX_PAGES = 1000


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _get_json(url: str, *, params: dict[str, Any] | None = None, timeout: int = 30) -> Any:
    response = requests.get(url, params=params, timeout=timeout, headers={"User-Agent": "homes-municipio-la-vall-d-en-bas/1.0"})
    response.raise_for_status()
    if "json" in (response.headers.get("content-type") or "").lower():
        # AOC serves the signed evidence XML with an application/json MIME type.
        # Prefer JSON where the body is valid JSON, while preserving the original
        # XML text for the evidence parser when it is not.
        try:
            return response.json()
        except ValueError:
            return response.text
    return response.text


def parse_evidence(xml_text: str) -> dict[str, str]:
    """Extract only explicit expediente and original file name from signed evidence."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return {}
    values = {}
    for node in root.iter():
        if node.tag.endswith("Parametre"):
            key = node.attrib.get("nom", "")
            if key == "EXPEDIENT":
                values["expediente"] = (node.text or "").strip()
            elif key == "FITXER":
                values["archivo"] = (node.text or "").strip()
    return {key: value for key, value in values.items() if value}


def _category_fields(detail: dict[str, Any]) -> tuple[list[dict[str, Any]], str | None, str | None]:
    classifications = detail.get("classificacions") or []
    source_categories = []
    procedure = None
    document_type = None
    for item in classifications:
        entry = {key: item.get(key) for key in ("concepte", "categoria", "subcategoria") if item.get(key) is not None}
        if entry:
            source_categories.append(entry)
        if item.get("concepte") == "Matèries":
            procedure = " / ".join(str(item[k]) for k in ("categoria", "subcategoria") if item.get(k)) or None
        if item.get("concepte") in {"Tipus de Document", "Tipus de documents"}:
            document_type = " / ".join(str(item[k]) for k in ("categoria", "subcategoria") if item.get(k)) or None
    return source_categories, procedure, document_type


def parse_notice(summary: dict[str, Any], detail: dict[str, Any] | None = None,
                 attachments: list[str] | None = None, evidence: dict[str, str] | None = None) -> dict[str, Any]:
    detail = detail or summary
    categories, procedure, document_type = _category_fields(detail)
    notice_id = str(summary.get("id_edicte") or detail.get("id_edicte") or "")
    if not notice_id:
        raise ValueError("e-TAULER notice missing id_edicte")
    detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENTITY}&idEdicte={notice_id}"
    row: dict[str, Any] = {
        "id": f"etauler-{ENTITY}-{notice_id}",
        "fuente": "etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": detail_url,
        "url_tablero": BOARD,
        "titulo": detail.get("titol") or summary.get("titol"),
        "descripcion": detail.get("descripcio") or summary.get("descripcio"),
        "fecha_publicacion": _iso(detail.get("data_publicacio") or summary.get("data_publicacio")),
        "fecha_fin": _iso(detail.get("data_retirada") or summary.get("data_retirada")),
        "categoria": document_type,
        "categorias_originales": categories,
        "procedimiento": procedure,
        "estado_original": list(detail.get("tags") or summary.get("tags") or []),
        "adjuntos": attachments or [],
        "referencias": detail.get("referencies") or [],
    }
    row.update(evidence or {})
    if row.get("archivo"):
        row["nombre_archivo"] = row.pop("archivo")
    if attachments:
        row["url_documento"] = attachments[0]
    return row


def read_board(board_url: str, *, get_json: Callable[..., Any] = _get_json,
               max_pages: int = MAX_PAGES, page_size: int = 50,
               sleep: Callable[[float], None] = time.sleep,
               delay_s: float = 0.02) -> BoardResult:
    """Read every page, historic items, detail, attachments and signed metadata."""
    if "1720760009" not in board_url:
        raise ValueError(f"Unexpected La Vall d'en Bas board URL: {board_url}")
    base_params = {"ens": ENTITY, "locale": "ca", "size": page_size, "sort": "dataPublicacioEfectiva,desc"}
    summaries: list[dict[str, Any]] = []
    page_keys: set[tuple[str, ...]] = set()
    pages = 0
    truncated = False
    expected_pages: int | None = None
    for page in range(max_pages):
        data = get_json(f"{API}/edictes", params={**base_params, "page": page})
        rows = data.get("edictes")
        if not isinstance(rows, list) or not isinstance(data.get("totalEdictes"), int) or not isinstance(data.get("totalPages"), int):
            raise ValueError(f"Unexpected e-TAULER page response at page {page}")
        if expected_pages is None:
            expected_pages = data["totalPages"]
        pages += 1
        if not rows:
            if page < expected_pages:
                truncated = True
            break
        key = tuple(str(row.get("id_edicte") or "") for row in rows)
        if key in page_keys:
            truncated = True
            break
        page_keys.add(key)
        summaries.extend(rows)
        if page + 1 >= expected_pages:
            break
        sleep(delay_s)
    else:
        truncated = True
    if expected_pages is not None and pages < expected_pages:
        truncated = True
    expected_total = data.get("totalEdictes") if summaries else 0
    if expected_total is not None and len({str(x.get("id_edicte")) for x in summaries}) < expected_total:
        truncated = True

    notices_by_id: dict[str, dict[str, Any]] = {}
    failures: set[str] = set()

    def enrich(summary: dict[str, Any]) -> tuple[str, dict[str, Any], bool]:
        notice_id = str(summary.get("id_edicte") or "")
        try:
            detail = get_json(f"{API}/edictes/{notice_id}", params={"ens": ENTITY, "locale": "ca"})
            attachment_urls = []
            for doc in detail.get("documents") or []:
                uuid = doc.get("uuidEdicte")
                if not uuid:
                    continue
                response = get_json(f"{API}/documents/{uuid}/info", params={"ens": ENTITY})
                target = response.get("url") if isinstance(response, dict) else None
                if target and target not in attachment_urls:
                    attachment_urls.append(target)
            evidence = {}
            evidence_url = f"{API}/edictes/{notice_id}/evidencia"
            try:
                evidence_xml = get_json(evidence_url, params={"ens": ENTITY})
                if isinstance(evidence_xml, str):
                    evidence = parse_evidence(evidence_xml)
            except Exception:
                return f"etauler-{ENTITY}-{notice_id}", parse_notice(summary, detail, attachment_urls), True
            return f"etauler-{ENTITY}-{notice_id}", parse_notice(summary, detail, attachment_urls, evidence), False
        except Exception:
            # Preserve the list item even when a detail/document endpoint fails.
            return f"etauler-{ENTITY}-{notice_id}", parse_notice(summary), True

    # Bounded parallel reads keep archive captures practical. Results are restored
    # to source page order below, so output remains deterministic.
    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = [executor.submit(enrich, summary) for summary in summaries]
        for future in as_completed(futures):
            key, row, failed = future.result()
            notices_by_id[key] = row
            if failed:
                failures.add(key)
    return BoardResult(
        board_url=board_url,
        anuncios=[notices_by_id[f"etauler-{ENTITY}-{x.get('id_edicte')}"] for x in summaries if f"etauler-{ENTITY}-{x.get('id_edicte')}" in notices_by_id],
        clicks=pages,
        truncated=truncated or bool(failures),
    )


class LaVallDenBasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://vallbas.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        """Capture the municipality's records from the official RPUC index."""
        params = {"municipi": "17207", "idioma": "ca", "first": 0, "rpp": 100,
                  "sortColumn": "data", "sortDirection": "desc"}
        data = _get_json(RPUC_SEARCH, params=params)
        if not isinstance(data, dict) or not isinstance(data.get("llistat"), list) or not isinstance(data.get("totals"), int):
            raise ValueError("Unexpected RPUC planning search response")
        results = list(data["llistat"])
        while len(results) < data["totals"]:
            params["first"] = len(results)
            page = _get_json(RPUC_SEARCH, params=params)
            next_rows = page.get("llistat") if isinstance(page, dict) else None
            if not isinstance(next_rows, list) or not next_rows or len(results) + len(next_rows) <= len(results):
                raise ValueError("RPUC planning search pagination stopped before totals")
            results.extend(next_rows)

        rows = []
        for item in results:
            if item.get("municipi") != "La Vall d'en Bas":
                continue
            record_id = str(item.get("codintExp") or item.get("codi") or "").strip()
            if not record_id:
                continue
            detail = {}
            try:
                candidate = _get_json(RPUC_DETAIL, params={
                    "codiExpedient": record_id, "idioma": "ca", "cercaPublic": "true",
                })
                if isinstance(candidate, dict):
                    detail = candidate
            except Exception:
                # The public index remains useful if one optional detail fails.
                detail = {}
            detail_url = f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/{record_id}"
            merged = {**item, **{key: value for key, value in detail.items() if value is not None}}
            title = str(merged.get("tema") or merged.get("instrumentca") or "Planejament urbanístic")
            rows.append({
                "id": f"rpuc-17207-{record_id}", "municipio": "La Vall d'en Bas", "codigo_ine": "17207",
                "titulo": title, "tipo": merged.get("instrumentca"), "fase": merged.get("vigencia"),
                "fecha": _iso(merged.get("dataAprovacio")), "fecha_publicacion": _iso(merged.get("dataPublicacio")),
                "fecha_aprob": _iso(merged.get("dataAprovacio")), "url": detail_url,
                "url_documento": detail_url, "source": "RPUC", "origen": "planeamiento_municipal",
                "descripcion": f"Expedient RPUC {merged.get('nomComplet') or record_id}; vigència indicada pel registre: {merged.get('vigencia') or 'no informada'}.",
                "expediente": merged.get("numComplet") or merged.get("nomComplet"), "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
                "geometry_status": "No se ha verificado geometría específica de actuaciones.",
            })
        self._write(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": RPUC_SEARCH, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)


def capture_evidence(board_url: str, out_dir: Path) -> dict[str, Any]:
    """Save exact feed pages and parsed output for an auditable live local capture."""
    out_dir.mkdir(parents=True, exist_ok=True)
    page_dir = out_dir / "etauler_pages"
    page_dir.mkdir(parents=True, exist_ok=True)
    params = {"ens": ENTITY, "locale": "ca", "size": 50, "sort": "dataPublicacioEfectiva,desc"}
    pages = []
    page = 0
    expected_pages = None
    while page < MAX_PAGES:
        result = _get_json(f"{API}/edictes", params={**params, "page": page})
        (page_dir / f"page-{page + 1:03}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        pages.append(result)
        expected_pages = result.get("totalPages")
        page += 1
        if page >= expected_pages:
            break
        time.sleep(0.02)
    return {"pages": len(pages), "records": sum(len(x.get("edictes") or []) for x in pages), "total": pages[0].get("totalEdictes") if pages else 0, "truncated": bool(pages and len(pages) < pages[0].get("totalPages", 0))}
