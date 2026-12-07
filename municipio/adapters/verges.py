"""Public capture for Verges' AOC e-TAULER and its POUM planning record."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENTITY_ID = "1721160009"  # e-TAULER entity identifier from the municipal link
BOARD_URL = "https://tauler.seu.cat/inici.do?idens=1721160009"
API_ROOT = "https://tauler.seu-e.cat/api"
PLANNING_PAGE = "https://verges.cat/projectes-informes-i-memories/aprovacio-text-refos-del-poum/"
PLANNING_NOTICE = "https://verges.cat/aprovat-el-nou-planejament-municipal-de-verges/"
MAX_PAGES_PER_STATE = 100
PAGE_SIZE = 25


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _json_fetch(url: str, body: dict[str, Any] | None = None) -> Any:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"User-Agent": "homes-municipio-verges/1.0", "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read(2_000_001).decode("utf-8"))


def _text_fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-verges/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read(2_000_001).decode("utf-8")


def _evidence_fields(xml_text: str) -> dict[str, str]:
    """Read the source's signed evidence metadata without interpreting it."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return {}
    result: dict[str, str] = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] == "Parametre" and node.get("nom") in {"EXPEDIENT", "FITXER"}:
            if node.text and node.text.strip():
                result[node.get("nom", "")] = node.text.strip()
    return result


class VergesAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture active and historical notices from the dedicated municipal board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://verges.cat")
        # Kept injectable for deterministic contract tests.
        self._fetch_json: Callable[[str, dict[str, Any] | None], Any] = _json_fetch
        self._fetch_text: Callable[[str], str] = _text_fetch

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"Unexpected Verges board URL: {board_url}")
        records: dict[str, dict[str, Any]] = {}
        source_items: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        for state in ("1", "2"):  # AOC state 1 = active; 2 = finalized/archive
            page = 0
            total_pages: int | None = None
            while total_pages is None or page < total_pages:
                if page >= MAX_PAGES_PER_STATE:
                    truncated = True
                    break
                query = urllib.parse.urlencode({
                    "page": page, "size": PAGE_SIZE,
                    "sort": "dataPublicacioEfectiva,desc", "ens": ENTITY_ID, "locale": "ca",
                })
                url = f"{API_ROOT}/edictes?{query}"
                try:
                    listing = self._fetch_json(url, {"cerca": "", "destacat": None, "state": state, "conceptes": []})
                    pages_visited += 1
                    total_pages = int(listing["totalPages"])
                    items = listing["edictes"]
                    if not isinstance(items, list):
                        raise ValueError("edictes response is not a list")
                except Exception:  # Keep the accessible union and mark it partial.
                    truncated = True
                    break
                if not items and total_pages and page < total_pages:
                    truncated = True
                    break
                for item in items:
                    notice_id = str(item.get("id_edicte") or "").strip()
                    if not notice_id:
                        truncated = True
                        continue
                    source_items.setdefault(notice_id, item)
                page += 1
        def enrich(item: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str], bool]:
            notice_id = str(item["id_edicte"])
            encoded_id = urllib.parse.quote(notice_id, safe="")
            detail_url = f"{API_ROOT}/edictes/{encoded_id}?ens={ENTITY_ID}&locale=ca"
            evidence_url = f"{API_ROOT}/edictes/{encoded_id}/evidencia?ens={ENTITY_ID}"
            errors = False
            try:
                detail = self._fetch_json(detail_url, None)
            except Exception:
                detail, errors = item, True
            try:
                evidence = _evidence_fields(self._fetch_text(evidence_url))
            except Exception:
                evidence, errors = {}, True
            return detail, evidence, errors

        # The e-TAULER has hundreds of archived entries. Fetch per-notice
        # metadata concurrently while keeping list pagination sequential.
        with ThreadPoolExecutor(max_workers=8) as pool:
            enriched = list(pool.map(enrich, source_items.values()))
        for item, (detail, evidence, enrich_failed) in zip(source_items.values(), enriched):
            truncated = truncated or enrich_failed
            notice_id = str(item["id_edicte"])
            encoded_id = urllib.parse.quote(notice_id, safe="")
            evidence_url = f"{API_ROOT}/edictes/{encoded_id}/evidencia?ens={ENTITY_ID}"
            refs: list[dict[str, Any]] = []
            for doc in detail.get("documents", []) or []:
                uuid = doc.get("uuidEdicte") or doc.get("uuidDiligencia")
                if uuid:
                    refs.append({"titulo": "Document publicat", "url": f"{API_ROOT}/documents/{urllib.parse.quote(str(uuid), safe='')}/info?ens={ENTITY_ID}"})
            for attachment in detail.get("adjunts", []) or []:
                uuid = attachment.get("uuid") or attachment.get("uuidDocument")
                if uuid:
                    refs.append({"titulo": attachment.get("nom") or attachment.get("linkText") or "Adjunt", "url": f"{API_ROOT}/documents/{urllib.parse.quote(str(uuid), safe='')}/info?ens={ENTITY_ID}"})
            classifications = detail.get("classificacions") or item.get("classificacions") or []
            categories = [" / ".join(x for x in (c.get("categoria"), c.get("subcategoria")) if x) for c in classifications if c.get("categoria")]
            procedures = [str(detail[key]) for key in ("procediment", "procedure", "nomProcediment") if detail.get(key)]
            row = {
                "id": f"aoc-etaule-{ENTITY_ID}-{notice_id.rsplit('_', 1)[-1]}",
                "fuente": "aoc_e-tauler", "sede": "tauler.seu-e.cat", "documento_id": notice_id,
                "url": f"https://tauler.seu-e.cat/detall?idEns={ENTITY_ID}&idEdicte={encoded_id}",
                "titulo": detail.get("titol") or item.get("titol"),
                "descripcion": detail.get("descripcio") or item.get("descripcio"),
                "fecha_publicacion": _iso(detail.get("data_publicacio") or item.get("data_publicacio")),
                "fecha_fin": _iso(detail.get("data_retirada") or item.get("data_retirada")),
                "expediente": evidence.get("EXPEDIENT") or None, "archivo": evidence.get("FITXER") or None,
                "categoria": categories or None, "procedimiento": procedures or None,
                "clasificaciones_originales": classifications,
                "estado": (detail.get("tags") or item.get("tags") or [None])[0],
                "adjuntos": refs, "url_evidencia": evidence_url,
            }
            records.setdefault(row["id"], row)
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=pages_visited, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    @staticmethod
    def _planning_records() -> list[dict[str, Any]]:
        # The municipal POUM is an official planning record and its definitive
        # approval was published by the municipality on 2023-07-20.
        return [{
            "id": "verges-proy-poum-17211",
            "municipio": "Verges", "codigo_ine": "17211",
            "titulo": "Pla d'Ordenació Urbanística Municipal (POUM) de Verges",
            "tipo": "POUM", "fase": "aprobación definitiva",
            "fecha": "2023-07-20", "fecha_publicacion": "2023-07-20",
            "url": PLANNING_PAGE, "url_documento": PLANNING_NOTICE,
            "source": "ayuntamiento", "origen": "planejament_municipal",
            "descripcion": "Planejament urbanístic municipal. Documentació i normativa del text refós disponible al portal oficial de Verges.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se ha verificado geometría de expedientes desde el feed de planeamiento.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
