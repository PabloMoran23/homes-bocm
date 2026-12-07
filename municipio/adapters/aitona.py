"""Public AOC e-Tauler reader for Ajuntament d'Aitona."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "2503870005"
INE_CODE = "25038"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API_URL = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 100
MAX_PAGES = 100
USER_AGENT = "homes-municipio-aitona/1.0 (public read-only)"


def _get(url: str, *, timeout: float = 30) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json, application/xml, */*"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(5_000_001)


def _json(url: str, fetch: Callable[[str], bytes] = _get) -> dict[str, Any]:
    raw = fetch(url)
    if len(raw) > 5_000_000:
        raise ValueError("AOC response exceeds 5 MB")
    value = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError("AOC returned a non-object JSON response")
    return value


def _classification(record: dict[str, Any]) -> tuple[str | None, str | None, str | None]:
    items = record.get("classificacions") or []
    if not isinstance(items, list):
        return None, None, None
    concepts, categories, procedures = [], [], []
    for item in items:
        if not isinstance(item, dict):
            continue
        for key, target in (("concepte", concepts), ("categoria", categories), ("subcategoria", categories)):
            value = item.get(key)
            if value and str(value) not in target:
                target.append(str(value))
        if item.get("procediment"):
            procedures.append(str(item["procediment"]))
    return "; ".join(categories) or None, "; ".join(concepts) or None, "; ".join(procedures) or None


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if m:
        day, month, year = map(int, m.groups())
        try:
            from datetime import date
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", value)
    return m.group(1) if m else None


def _parse_evidence(xml: bytes) -> dict[str, str]:
    """Extract explicit expediente and original filenames from signed evidence XML."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return {}
    values = {node.attrib.get("nom", ""): (node.text or "").strip()
              for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "Parametre"}
    out = {}
    if values.get("EXPEDIENT"):
        out["expediente"] = values["EXPEDIENT"]
    if values.get("FITXER"):
        out["fichero"] = values["FITXER"]
    return out


def parse_notice(record: dict[str, Any], *, detail: dict[str, Any] | None = None,
                 evidence: dict[str, str] | None = None) -> dict[str, Any]:
    """Normalize one unfiltered listing entry and its optional public detail."""
    notice_id = str(record.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-Tauler record has no id_edicte")
    category, concept, procedure = _classification(record)
    detail = detail or {}
    evidence = evidence or {}
    pub = _iso(record.get("data_publicacio"))
    end = _iso(record.get("data_retirada"))
    docs = []
    for item in detail.get("documents") or []:
        if isinstance(item, dict):
            uuid = item.get("uuidEdicte") or item.get("uuidDiligencia")
            if uuid:
                docs.append({"url": f"{API_URL}/documents/{urllib.parse.quote(str(uuid))}/info?ens={ENS_ID}",
                             "documento_id": str(uuid), "tipo": "documento"})
    for item in detail.get("adjunts") or []:
        if isinstance(item, dict):
            uuid = item.get("uuidDocument") or item.get("uuid") or item.get("id")
            if uuid:
                docs.append({"url": f"{API_URL}/documents/{urllib.parse.quote(str(uuid))}/info?ens={ENS_ID}",
                             "documento_id": str(uuid), "tipo": "adjunto",
                             "titulo": item.get("nom") or item.get("titol")})
    result: dict[str, Any] = {
        "id": f"etauler-{ENS_ID}-{notice_id}",
        "fuente": "etauler_aoc",
        "sede": ENS_ID,
        "documento_id": notice_id,
        "url": BOARD_URL,
        "url_detalle": f"{API_URL}/edictes/{urllib.parse.quote(notice_id)}?ens={ENS_ID}&locale=ca",
        "titulo": str(record.get("titol") or ""),
        "descripcion": record.get("descripcio"),
        "fecha_publicacion": pub,
        "fecha_fin": end,
        "categoria": category,
        "procedencia": concept,
        "procedimiento": procedure,
        "estado": "; ".join(str(x) for x in record.get("tags", []) if x) or None,
        "expediente": evidence.get("expediente"),
        "fichero": evidence.get("fichero"),
        "adjuntos": docs,
        "referencias": detail.get("referencies") or [],
    }
    # Preserve the source taxonomy and original listing values without interpretation.
    result["raw"] = {
        "classificacions": record.get("classificacions") or [],
        "tags": record.get("tags") or [],
        "id_edicte": notice_id,
        "data_publicacio": record.get("data_publicacio"),
        "data_retirada": record.get("data_retirada"),
        "evidencia": evidence,
    }
    return result


class AitonaAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads all current and archived notices exposed by Aitona's AOC e-Tauler."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.aitona.cat")
        self.fetch = self.config.get("fetch_bytes") or _get
        self.page_size = int(self.config.get("anuncios_page_size") or PAGE_SIZE)
        self.max_pages = int(self.config.get("anuncios_max_pages") or MAX_PAGES)

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The AOC API includes HISTORIC records when the authority's ens config
        # has amagarHistoric=false. No category/date/status filters are submitted.
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        pages_seen: set[int] = set()
        total: int | None = None
        pages = 0
        while pages < self.max_pages:
            query = urllib.parse.urlencode({
                "page": pages, "size": self.page_size,
                "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca",
            })
            data = _json(f"{API_URL}/edictes?{query}", self.fetch)
            entries = data.get("edictes")
            if not isinstance(entries, list):
                raise ValueError("AOC listing did not include an edictes list")
            pages_seen.add(pages)
            total = int(data.get("totalEdictes") or 0)
            for entry in entries:
                if isinstance(entry, dict):
                    parsed = parse_notice(entry)
                    rows.setdefault(parsed["id"], parsed)
            pages += 1
            if len(rows) >= total:
                break
            if not entries:
                truncated = True
                break
        if total is None or len(rows) < total or pages >= self.max_pages and len(rows) < total:
            truncated = True

        # Detail endpoints supply attachment identifiers; signed evidence records
        # supply original expediente/file names. A failed detail is a coverage gap.
        def enrich(row: dict[str, Any]) -> tuple[str, dict[str, Any] | None, dict[str, str]]:
            notice_id = row["documento_id"]
            detail, evidence = None, {}
            try:
                detail = _json(f"{API_URL}/edictes/{urllib.parse.quote(notice_id)}?ens={ENS_ID}&locale=ca", self.fetch)
            except Exception:
                return row["id"], None, {}
            try:
                url = f"{API_URL}/edictes/{urllib.parse.quote(notice_id)}/evidencia?ens={ENS_ID}"
                evidence = _parse_evidence(self.fetch(url))
            except Exception:
                pass
            return row["id"], detail, evidence

        # Preserve the list even when individual detail resources fail. Every
        # failed metadata page is reported as truncated to prevent false completeness.
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(enrich, row) for row in rows.values()]
            for future in as_completed(futures):
                row_id, detail, evidence = future.result()
                if detail is None:
                    truncated = True
                    continue
                listing = rows[row_id]
                enriched = parse_notice({
                    "id_edicte": listing["documento_id"], "titol": listing["titulo"],
                    "descripcio": listing["descripcion"], "data_publicacio": listing["fecha_publicacion"],
                    "data_retirada": listing["fecha_fin"], "classificacions": listing["raw"]["classificacions"],
                    "tags": listing["raw"]["tags"],
                }, detail=detail, evidence=evidence)
                rows[row_id] = enriched
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    # The Aitona planning page points to Generalitat's RPUC/MUC interactive
    # viewers. RPUC exposes a public REST search filtered by INE municipality;
    # its complete result set is also used for the normal projects output.
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows: dict[str, dict[str, Any]] = {}
        total: int | None = None
        page = 1
        page_size = 10
        endpoint = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
        while page <= 100:
            query = urllib.parse.urlencode({
                "municipi": INE_CODE, "idioma": "ca", "cercaPublic": "true",
                "firstRecord": page, "rpp": page_size, "sortDirection": "desc",
            })
            data = _json(f"{endpoint}?{query}", self.fetch)
            entries = data.get("llistat")
            if not isinstance(entries, list):
                raise ValueError("RPUC response did not include a llistat")
            total = int(data.get("totals") or 0)
            for entry in entries:
                if not isinstance(entry, dict) or not entry.get("codi"):
                    continue
                code = str(entry["codi"])
                detail_query = urllib.parse.urlencode({
                    "codiExpedient": code, "idioma": "ca", "cercaPublic": "true",
                })
                detail = _json(
                    "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/detall?" + detail_query,
                    self.fetch,
                )
                pub_date = _iso(detail.get("dataPublicacio") or entry.get("data"))
                approval_date = _iso(detail.get("dataAprovacio"))
                title = str(entry.get("tema") or entry.get("instrumentca") or entry.get("nomComplet") or code)
                documents = []
                for document in detail.get("documents") or []:
                    if isinstance(document, dict) and document.get("idDocument"):
                        documents.append({
                            "titulo": document.get("nomDocument"),
                            "url": "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?" + urllib.parse.urlencode({
                                "documentId": document["idDocument"], "downloadType": "download", "idioma": "ca",
                            }),
                        })
                rows.setdefault(code, {
                    "id": f"aitona-rpuc-{code}",
                    "municipio": "Aitona", "codigo_ine": INE_CODE,
                    "titulo": title,
                    "tipo": entry.get("instrumentca"),
                    "fase": None,
                    "fecha_publicacion": pub_date,
                    "fecha_aprob": approval_date,
                    "url": "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=25038&reqCode=cerca",
                    "url_documento": f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/consulta/detallExpedient/{urllib.parse.quote(code)}",
                    "source": "ayuntamiento",
                    "origen": "RPUC Generalitat de Catalunya",
                    "expediente": detail.get("numComplet") or entry.get("nomComplet"),
                    "municipi_rpuc": entry.get("municipi"),
                    "vigencia": entry.get("vigencia"),
                    "registrado": entry.get("registrat"),
                    "descripcion": detail.get("tema") or entry.get("tema"),
                    "documentos": documents,
                    "lat": None, "lon": None, "geometry": None,
                    "publication_ready": False,
                    "geometry_status": "El registro RPUC consultado no vincula geometría del expediente",
                })
            if len(rows) >= total:
                break
            if not entries:
                raise ValueError("RPUC pagination ended before total records were retrieved")
            page += 1
        if total is None or len(rows) < total:
            raise ValueError(f"RPUC pagination incomplete: {len(rows)} of {total} records")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": endpoint, "pages": page, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public municipal licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
