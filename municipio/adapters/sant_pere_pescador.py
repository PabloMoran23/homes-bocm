"""Official e-TAULER and RSS capture for Sant Pere Pescador."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1717880001"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=1717880001"
RSS_URL = "https://tauler.seu-e.cat/api/rss"
API_BASE = "https://tauler.seu-e.cat/api"
DETAIL_URL = "https://tauler.seu-e.cat/detall"
RPUC_BASE = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_QUERY_URL = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=17178&tema=&idioma=ca&firstRecord=0&rpp=100&sortColumn=&sortDirection=desc"
PAGE_SIZE = 100
MAX_PAGES = 100
USER_AGENT = "homes-municipio-sant-pere-pescador/1.0"


def _text(node: ET.Element | None) -> str | None:
    if node is None or node.text is None:
        return None
    value = " ".join(node.text.split())
    return value or None


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", value)
    if m:
        try:
            return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except ValueError:
            return None
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", value)
    return m.group(1) if m else None


def parse_rss(xml: str | bytes) -> tuple[list[dict[str, Any]], int | None, int | None]:
    """Parse one RSS page, retaining the feed's advertised pagination metadata."""
    root = ET.fromstring(xml)
    channel = root.find("channel")
    if channel is None:
        raise ValueError("e-TAULER RSS has no channel")
    ns = {"os": "http://a9.com/-/spec/opensearch/1.1/"}
    def integer(path: str) -> int | None:
        val = channel.find(path, ns)
        try:
            return int(val.text) if val is not None and val.text else None
        except ValueError:
            return None
    total, start = integer("os:totalResults"), integer("os:startIndex")
    rows = []
    for item in channel.findall("item"):
        url = _text(item.find("link")) or ""
        match = re.search(r"[?&]idEdicte=([^&]+)", url)
        record_id = match.group(1) if match else _text(item.find("guid"))
        title = _text(item.find("title"))
        if not record_id or not title:
            continue
        rows.append({
            "documento_id": record_id,
            "titulo": title,
            "descripcion": _text(item.find("description")),
            "url": url,
            "fecha_publicacion": _iso(_text(item.find("{http://purl.org/dc/elements/1.1/}date"))),
        })
    return rows, total, start


def _http_fetch(url: str, *, data: bytes | None = None) -> bytes:
    req = urllib.request.Request(
        url, data=data,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json, application/rss+xml, application/xml"},
    )
    with urllib.request.urlopen(req, timeout=40) as response:
        return response.read(4_000_001)


def _classification_fields(detail: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    classifications = detail.get("classificacions") or []
    original = []
    labels = []
    for value in classifications:
        if not isinstance(value, dict):
            continue
        item = {key: value.get(key) for key in ("concepte", "categoria", "subcategoria", "tipus") if value.get(key) is not None}
        if item:
            original.append(item)
            labels.append(" / ".join(str(item[k]) for k in ("concepte", "categoria", "subcategoria") if item.get(k)))
    return original, labels


def capture_board(
    *, fetch: Callable[..., bytes] = _http_fetch,
    max_pages: int = MAX_PAGES,
    pause: Callable[[float], None] = time.sleep,
    delay_s: float = 0.0,
) -> BoardResult:
    """Read every RSS page, then enrich records from the public record API."""
    if max_pages < 1:
        raise ValueError("max_pages must be positive")
    rows_by_id: dict[str, dict[str, Any]] = {}
    pages, truncated, expected = 0, False, None
    previous_page: tuple[str, ...] | None = None
    while pages < max_pages:
        query = urlencode({"ens": ENS_ID, "locale": "ca", "page": pages + 1})
        raw = fetch(f"{RSS_URL}?{query}")
        rows, total, start = parse_rss(raw)
        if total is None or start is None:
            truncated = True
        if expected is None:
            expected = total
        elif total != expected:
            truncated = True
        if not rows:
            if expected and len(rows_by_id) < expected:
                truncated = True
            break
        signature = tuple(r["documento_id"] for r in rows)
        if signature == previous_page:
            truncated = True
            break
        previous_page = signature
        for row in rows:
            rows_by_id.setdefault(row["documento_id"], row)
        pages += 1
        # This service returns a 100-row first page and remaining archive entries
        # on following pages. The advertised total is the terminal condition.
        if expected is not None and len(rows_by_id) >= expected:
            break
        if len(rows) < PAGE_SIZE:
            if expected is not None and len(rows_by_id) < expected:
                truncated = True
            break
        if delay_s:
            pause(delay_s)
    else:
        truncated = True

    for record_id, row in rows_by_id.items():
        q = urlencode({"ens": ENS_ID, "locale": "ca"})
        try:
            detail = json.loads(fetch(f"{API_BASE}/edictes/{record_id}?{q}").decode("utf-8"))
            row["titulo"] = detail.get("titol") or row["titulo"]
            row["descripcion"] = detail.get("descripcio") or row.get("descripcion")
            row["fecha_publicacion"] = _iso(detail.get("data_publicacio")) or row.get("fecha_publicacion")
            row["fecha_fin"] = _iso(detail.get("data_retirada"))
            clasificaciones, labels = _classification_fields(detail)
            row["clasificaciones_originales"] = clasificaciones
            row["categoria"] = next((c.get("categoria") for c in clasificaciones if c.get("concepte") == "Matèries"), None)
            row["procedimiento"] = next((c.get("subcategoria") or c.get("categoria") for c in clasificaciones if c.get("concepte") == "Tipus de Document"), None)
            row["clasificacion_fuente"] = labels
            row["adjunts"] = []
            for document in detail.get("documents") or []:
                uuid = document.get("uuidEdicte")
                if uuid:
                    row["adjunts"].append(f"{API_BASE}/documents/{uuid}/info?ens={ENS_ID}")
            for attachment in detail.get("adjunts") or []:
                uuid = attachment.get("uuidDocument") or attachment.get("uuid")
                if uuid:
                    row["adjunts"].append(f"{API_BASE}/documents/{uuid}/info?ens={ENS_ID}")
            row["raw"] = {key: value for key, value in detail.items() if key not in {"titol", "descripcio"}}
            row["fuente_detalle_url"] = f"{API_BASE}/edictes/{record_id}?{q}"
            evidence_url = f"{API_BASE}/edictes/{record_id}/evidencia?ens={ENS_ID}"
            try:
                evidence_xml = ET.fromstring(fetch(evidence_url))
                params = {
                    node.get("nom"): node.get("valor") or node.text
                    for node in evidence_xml.iter()
                    if node.tag.rsplit("}", 1)[-1] == "Parametre" and node.get("nom")
                }
                row["expediente"] = params.get("EXPEDIENT")
                row["archivo_publicado"] = params.get("FITXER")
                row["fuente_evidencia_url"] = evidence_url
                row["raw"]["evidencia"] = {k: v for k, v in params.items() if k not in {"FITXER-RESUM", "FITXER-RESUM-ALGORITME"}}
            except (OSError, ET.ParseError, ValueError):
                truncated = True
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            truncated = True
        row["id"] = "seue-tauler-" + hashlib.sha256(f"{ENS_ID}|{record_id}".encode()).hexdigest()[:20]
        row["fuente"] = "seue_tauler"
        row["sede"] = "tauler.seu-e.cat"
        row["fuente_lista_url"] = f"{RSS_URL}?ens={ENS_ID}&locale=ca&page=1"
    return BoardResult(board_url=BOARD_URL, anuncios=list(rows_by_id.values()), clicks=pages, truncated=truncated)


class SantPerePescadorAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.santpere.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return capture_board()

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def parse_planning_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
        total = int(payload.get("totals") or 0)
        records = payload.get("llistat")
        if not isinstance(records, list):
            raise ValueError("RPUC response has no llistat")
        rows = []
        for item in records:
            if not isinstance(item, dict) or not item.get("codi"):
                continue
            code = str(item["codi"])
            title = item.get("tema") or item.get("instrumentca") or item.get("nomComplet") or "Planejament urbanístic"
            rows.append({
                "id": "sant-pere-pescador-rpuc-" + hashlib.sha256(f"17178|{code}".encode()).hexdigest()[:18],
                "municipio": "Sant Pere Pescador",
                "codigo_ine": "17178",
                "titulo": title,
                "tipo": item.get("instrumentca"),
                "fase": item.get("vigencia"),
                "fecha": None,
                "fecha_publicacion": _iso(item.get("dataPublicacio")),
                "fecha_aprob": _iso(item.get("dataAprovacio")),
                "data_registro": _iso(item.get("data")),
                "url": RPUC_QUERY_URL,
                "url_documento": None,
                "source": "ayuntamiento",
                "origen": "gencat_rpuc",
                "rpuc_id": code,
                "expediente": item.get("nomComplet"),
                "descripcion": item.get("tema"),
                "municipi_resultat": item.get("municipi"),
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El RPUC aporta registros de planeamiento; no se ha vinculado geometría de expediente.",
                "raw": item,
            })
        return rows, total

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        total: int | None = None
        first_record, page_size = 0, 100
        while total is None or first_record < total:
            params = urlencode({
                "municipi": "17178", "tema": "", "idioma": "ca",
                "firstRecord": first_record, "rpp": page_size,
                "sortColumn": "", "sortDirection": "desc",
            })
            payload = json.loads(_http_fetch(f"{RPUC_BASE}/basica?{params}").decode("utf-8"))
            page_rows, page_total = self.parse_planning_page(payload)
            if total is None:
                total = page_total
            elif total != page_total:
                raise ValueError("RPUC total changed during planning capture")
            if not page_rows:
                if first_record < (total or 0):
                    raise ValueError("RPUC returned an empty page before the advertised end")
                break
            rows.extend(page_rows)
            first_record += len(page_rows)
            if len(page_rows) < page_size and first_record < (total or 0):
                raise ValueError("RPUC page ended before its advertised total")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_QUERY_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
