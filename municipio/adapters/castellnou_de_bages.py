"""Public notice capture for Castellnou de Bages.

The municipal web points to the AOC e-Tauler (including its public archive).
The electronic office also exposes a separate esPublico Gestiona board, read
with the shared Gestiona reader. Both sources are returned as a deduplicated
union; no subject, category, or date filters are applied.
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse
from xml.etree import ElementTree

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ENTITY_ID = "806200000"
ETAILER_BASE = "https://tauler.seu-e.cat"
ETAILER_BOARD = f"{ETAILER_BASE}/inici?idEns={ENTITY_ID}"
ETAILER_API = f"{ETAILER_BASE}/api"
ETAILER_RSS = f"{ETAILER_API}/rss?ens={ENTITY_ID}&locale=ca&page=1"
GESTIONA_BOARD = "https://castellnoudebages.eadministracio.cat/board/"
RPUC_ROOT = "https://planejamenturbanisme.territori.gencat.cat"
RPUC_API = f"{RPUC_ROOT}/RPUC-portal/rest/consulta"
RPUC_SEARCH = ("https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do"
               "?reqCode=cerca&municipiSel=08062")
USER_AGENT = "homes-municipio-castellnou-de-bages/1.0"


def _iso(value: Any) -> str | None:
    """Normalize documented ISO or Catalan/Spanish dates without guessing."""
    if not value:
        return None
    raw = str(value).strip()
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        pass
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", raw)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _classification(detail: dict[str, Any]) -> tuple[str | None, str | None]:
    classes = detail.get("classificacions") or []
    categories = [
        " / ".join(str(c.get(k)).strip() for k in ("categoria", "subcategoria")
                   if c.get(k) not in (None, ""))
        for c in classes
        if c.get("concepte") == "Matèries" and c.get("categoria")
    ]
    document_types = [
        " / ".join(str(c.get(k)).strip() for k in ("categoria", "subcategoria")
                   if c.get(k) not in (None, ""))
        for c in classes
        if c.get("concepte") == "Tipus de documents" and c.get("categoria")
    ]
    return "; ".join(categories) or None, "; ".join(document_types) or None


def parse_edict(row: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Map one unfiltered e-Tauler record to the shared announcement shape."""
    detail = detail or {}
    edict_id = str(row.get("id_edicte") or detail.get("id_edicte") or "")
    if not edict_id:
        raise ValueError("e-Tauler record without id_edicte")
    title = str(detail.get("titol") or row.get("titol") or "").strip()
    url = f"{ETAILER_BASE}/detall?idEns={ENTITY_ID}&idEdicte={edict_id}"
    classes = detail.get("classificacions") or row.get("classificacions") or []
    merged = {**row, **detail, "classificacions": classes}
    categoria, procedimiento = _classification(merged)
    documentos = detail.get("documents") or []
    adjuntos = detail.get("adjunts") or []
    document_links = []
    for doc in documentos:
        for key in ("uuidEdicte", "uuidDiligencia"):
            uid = doc.get(key)
            if uid:
                document_links.append({
                    "tipo": key,
                    "url": f"{ETAILER_API}/documents/{uid}/info?ens={ENTITY_ID}",
                })
    for item in adjuntos:
        if item.get("url"):
            document_links.append({"tipo": item.get("descripcio") or "adjunto", "url": item["url"]})
    return {
        "id": f"etauler-{ENTITY_ID}-{edict_id}",
        "fuente": "etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": edict_id,
        "url": url,
        "titulo": title,
        "fecha_publicacion": _iso(detail.get("data_publicacio") or row.get("data_publicacio")),
        "fecha_fin": _iso(detail.get("data_retirada") or row.get("data_retirada")),
        "expediente": detail.get("expedient") or row.get("expedient"),
        "categoria": categoria,
        "procedimiento": procedimiento,
        "descripcion": detail.get("descripcio") or row.get("descripcio"),
        "clasificaciones": classes,
        "estado": (detail.get("tags") or row.get("tags") or []),
        "adjuntos": document_links,
        "referencias": detail.get("referencies") or [],
        "captura_detalle_url": f"{ETAILER_API}/edictes/{edict_id}?ens={ENTITY_ID}&locale=ca",
    }


def _rss_date(value: str | None) -> str | None:
    if not value:
        return None
    # RSS uses RFC 3339 in dc:date; retain its documented calendar date.
    return _iso(value)


def read_etauler(
    board_url: str = ETAILER_BOARD,
    *,
    session: Any | None = None,
    timeout: float = 30,
    max_pages: int = 1000,
) -> BoardResult:
    """Read all pages exposed by the AOC e-Tauler public API and their details."""
    session = session or requests.Session()
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    rows_by_id: dict[str, dict[str, Any]] = {}
    pages_visited: set[int] = set()
    truncated = False
    expected_pages: int | None = None
    expected_total: int | None = None
    api_board = f"{ETAILER_API}/edictes"
    # This API is zero-based although the SPA labels its first page "1".
    # Starting at page 1 drops the ten newest records while still reporting
    # them in totalEdictes; page 0 plus pages 1..totalPages-1 is the full set.
    for page in range(0, max_pages):
        try:
            response = session.get(api_board, params={"page": page, "ens": ENTITY_ID, "locale": "ca"},
                                   headers=headers, timeout=timeout)
            response.raise_for_status()
            payload = response.json()
            page_rows = payload.get("edictes")
            if not isinstance(page_rows, list):
                raise ValueError("e-Tauler response has no edictes list")
            current_page = int(payload.get("currentPage", page))
            if current_page != page or current_page in pages_visited:
                truncated = True
                break
            pages_visited.add(current_page)
            total_pages = int(payload.get("totalPages", 1))
            total = int(payload.get("totalEdictes", 0))
            if expected_pages is None:
                expected_pages, expected_total = total_pages, total
            elif total_pages != expected_pages or total != expected_total:
                truncated = True
            if total_pages > max_pages:
                expected_pages = total_pages
                truncated = True
            valid_rows = []
            for row in page_rows:
                edict_id = str(row.get("id_edicte") or "")
                if not edict_id:
                    truncated = True
                    continue
                if edict_id in rows_by_id:
                    continue
                valid_rows.append((edict_id, row))

            def read_detail(edict_id: str) -> dict[str, Any]:
                detail_response = session.get(
                    f"{api_board}/{edict_id}",
                    params={"ens": ENTITY_ID, "locale": "ca"},
                    headers=headers,
                    timeout=timeout,
                )
                detail_response.raise_for_status()
                return detail_response.json()

            # Details expose document and attachment links. Fetch a page's ten
            # records concurrently so the 300+ item public archive remains a
            # practical capture, while preserving deterministic output order.
            with ThreadPoolExecutor(max_workers=10) as pool:
                futures = [pool.submit(read_detail, edict_id) for edict_id, _ in valid_rows]
                for (edict_id, row), future in zip(valid_rows, futures):
                    detail = {}
                    try:
                        detail = future.result()
                    except (requests.RequestException, ValueError, TypeError):
                        truncated = True
                    rows_by_id[f"etauler-{ENTITY_ID}-{edict_id}"] = parse_edict(row, detail)
            if page >= total_pages - 1:
                break
        except (requests.RequestException, ValueError, TypeError, KeyError):
            truncated = True
            break
    else:
        truncated = True
    if expected_pages and len(pages_visited) < expected_pages:
        truncated = True

    # The public RSS feed includes recent edicts missing from the API archive's
    # paginated snapshot. It is an official exposed list, so union it rather
    # than treating the two endpoints as conflicting alternatives.
    try:
        rss_response = session.get(ETAILER_RSS, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml"},
                                   timeout=timeout)
        rss_response.raise_for_status()
        rss_root = ElementTree.fromstring(rss_response.content)
        ns = {"opensearch": "http://a9.com/-/spec/opensearch/1.1/",
              "dc": "http://purl.org/dc/elements/1.1/"}
        items = rss_root.findall("./channel/item")
        total_results = int(rss_root.findtext("./channel/opensearch:totalResults", "0", ns))
        items_per_page = int(rss_root.findtext("./channel/opensearch:itemsPerPage", "100", ns))
        start_index = int(rss_root.findtext("./channel/opensearch:startIndex", "1", ns))
        if total_results > items_per_page or len(items) < total_results:
            truncated = True
        for item in items:
            link = (item.findtext("link") or "").strip()
            parsed = urlparse(link)
            edict_id = (parse_qs(parsed.query).get("idEdicte") or [None])[0]
            if parsed.hostname != "tauler.seu-e.cat" or not edict_id:
                truncated = True
                continue
            key = f"etauler-{ENTITY_ID}-{edict_id}"
            if key in rows_by_id:
                continue
            pubdate = item.findtext("./{http://purl.org/dc/elements/1.1/}date")
            row = {"id_edicte": edict_id, "titol": item.findtext("title") or "",
                   "data_publicacio": _rss_date(pubdate), "descripcio": None, "tags": []}
            detail: dict[str, Any] = {}
            try:
                detail_response = session.get(
                    f"{ETAILER_API}/edictes/{edict_id}",
                    params={"ens": ENTITY_ID, "locale": "ca"}, headers=headers, timeout=timeout)
                detail_response.raise_for_status()
                detail = detail_response.json()
            except (requests.RequestException, ValueError, TypeError):
                truncated = True
            rows_by_id[key] = parse_edict(row, detail)
        # startIndex and the feed count establish whether the RSS listing itself
        # was complete; this feed is not paginated when all results fit its cap.
        if start_index != 1:
            truncated = True
        if expected_total is not None and len(rows_by_id) < expected_total:
            truncated = True
    except (requests.RequestException, ValueError, TypeError, ElementTree.ParseError):
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()),
                       clicks=len(pages_visited) + 1, truncated=truncated)


class CastellnouDeBagesAyuntamientoAdapter(AyuntamientoAdapter):
    """Read AOC's full municipal e-Tauler archive and Gestiona's current board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        etauler = read_etauler(board_url)
        gestiona_url = str(self.config.get("board_url") or GESTIONA_BOARD)
        try:
            gestiona = read_board(gestiona_url, delay_s=0.4)
        except Exception:
            gestiona = BoardResult(gestiona_url, [], 0, True)
        union = {row["id"]: row for row in etauler.anuncios}
        for row in gestiona.anuncios:
            union.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=etauler.clicks + gestiona.clicks,
            truncated=etauler.truncated or gestiona.truncated,
        )

    @staticmethod
    def _read_projects() -> list[dict[str, Any]]:
        """Fetch the official RPUC municipality search and its document links."""
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        params = {"tema": "", "comarca": "", "municipi": "08062", "idioma": "ca",
                  "firstRecord": 0, "rpp": 100, "sortColumn": "", "sortDirection": "desc"}
        response = requests.get(f"{RPUC_API}/basica", params=params, headers=headers, timeout=30)
        response.raise_for_status()
        payload = response.json()
        items = payload.get("llistat")
        total = int(payload.get("totals", 0))
        if not isinstance(items, list):
            raise ValueError("RPUC response has no llistat")
        if len(items) < total:
            raise ValueError(f"RPUC result cap: received {len(items)} of {total}")
        local = [item for item in items if item.get("municipi") == "Castellnou de Bages"]
        records = []
        for item in local:
            code = str(item.get("codi") or "")
            if not code:
                raise ValueError("RPUC planning record without codi")
            detail_params = {"codiExpedient": code, "idioma": "ca", "cercaPublic": "true"}
            detail_response = requests.get(f"{RPUC_API}/detall", params=detail_params,
                                           headers=headers, timeout=30)
            detail_response.raise_for_status()
            detail = detail_response.json()
            if detail.get("municipi") != "Castellnou de Bages":
                raise ValueError(f"RPUC detail municipality mismatch for {code}")
            title = str(detail.get("tema") or item.get("tema") or item.get("instrumentca") or "").strip()
            detail_url = (f"{RPUC_ROOT}/rpucportal/#/consulta/detallExpedient/{code}")
            attachments = [
                {"titulo": document.get("nomDocument"),
                 "url": (f"{RPUC_API}/documents?documentId={document['idDocument']}"
                         "&downloadType=pdf&idioma=ca")}
                for document in (detail.get("documents") or [])
                if document.get("idDocument")
            ]
            records.append({
                "id": f"rpuc-08062-{code}",
                "municipio": "Castellnou de Bages",
                "codigo_ine": "08062",
                "titulo": title,
                "tipo": detail.get("tipologiaCA") or item.get("instrumentca"),
                "fecha_publicacion": _iso(detail.get("dataPublicacio")),
                "fecha_aprob": _iso(detail.get("dataAprovacio")),
                "expediente": detail.get("numComplet") or item.get("nomComplet"),
                "descripcion": detail.get("tema") or item.get("tema"),
                "url": detail_url,
                "url_busqueda": RPUC_SEARCH,
                "url_api": f"{RPUC_API}/detall?codiExpedient={code}&idioma=ca&cercaPublic=true",
                "adjuntos": attachments,
                "source": "rpuc",
                "origen": "registro_planeamiento_urbanistico_catalunya",
                "rpuc_id": code,
                "vigencia": item.get("vigencia"),
                "publication_ready": False,
                "geometry_status": "RPUC publica documents; no s'ha verificat geometria descarregable per al registre.",
            })
        return records

    def backfill_proyectos(self, out_jsonl: Path):
        rows = self._read_projects()
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                                  encoding="utf-8")
        return {"status": "ok", "count": len(rows), "source": RPUC_SEARCH,
                "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
