"""Read La Granada's official AOC e-Tauler, including its public archive."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=809450006"
MUNICIPAL_PAGE = "https://www.lagranada.cat/ajuntament/anuncis-edictes"
PLANNING_ARCHIVE = "https://cido.diba.cat/normativa_local/6772737/planejament-urbanistic-ajuntament-de-la-granada"
ENS_ID = "809450006"
API = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 25
MAX_PAGES = 100
UA = "homes-municipio-la-granada/1.0"


def _request(url: str, *, data: bytes | None = None) -> bytes:
    headers = {"User-Agent": UA, "Accept": "application/json, application/xml, */*"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=40) as response:
        payload = response.read(8_000_001)
    if len(payload) > 8_000_000:
        raise ValueError(f"Response exceeded 8 MB: {url}")
    return payload


def _date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for candidate in (raw[:10],):
        try:
            return date.fromisoformat(candidate).isoformat()
        except ValueError:
            pass
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw[:10], fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _api_url(path: str, **params: str) -> str:
    return f"{API}/{path}?{urllib.parse.urlencode(params)}"


class _PlanningRows(HTMLParser):
    """Rows from the municipal planning archive mirrored by Diputació de Barcelona."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_cell = False
        self.cell_text: list[str] = []
        self.row: list[dict[str, Any]] = []
        self.rows: list[list[dict[str, Any]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if tag == "tr":
            self.in_row, self.row = True, []
        elif tag == "td" and self.in_row:
            self.in_cell, self.cell_text = True, []
        elif tag == "time" and self.in_cell:
            self.cell_text.append(attr.get("datetime") or "")
        elif tag == "a" and self.in_cell:
            self.cell_text.append("\x00URL:" + (attr.get("href") or ""))

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.cell_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("a", "time"):
            return
        elif tag == "td" and self.in_cell:
            raw = " ".join(" ".join(self.cell_text).split())
            urls = re.findall(r"\x00URL:([^\s]+)", raw)
            text = re.sub(r"\x00URL:[^\s]+", " ", raw)
            self.row.append({"text": " ".join(text.split()), "urls": urls})
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.row:
                self.rows.append(self.row)
            self.in_row = False


def parse_planning_archive(page: str) -> list[dict[str, Any]]:
    parser = _PlanningRows()
    parser.feed(page)
    records: dict[str, dict[str, Any]] = {}
    for row in parser.rows:
        if len(row) < 4:
            continue
        publication_date = _date(row[0]["text"])
        gazette = row[1]["text"]
        issue = row[2]["text"]
        text = row[3]["text"]
        if not publication_date or not gazette or not text:
            continue
        # HTML table text may be flattened, but source keeps the action and the
        # instrument together. Preserve the published wording without parsing
        # editorial labels into classification classes.
        pdf_links = [u for cell in row[4:5] for u in cell["urls"]
                     if u.startswith("http://") or u.startswith("https://")]
        phase_match = re.match(r"^(Aprovació inicial|Aprovació definitiva|Pròrroga d'exposició al públic)\s+(.*)$", text, re.I)
        phase = phase_match.group(1) if phase_match else None
        title = phase_match.group(2) if phase_match else text
        identity = "|".join((publication_date, gazette, issue, title))
        record_id = "la-granada-planeamiento-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        records.setdefault(record_id, {
            "id": record_id, "municipio": "La Granada", "codigo_ine": "08094",
            "titulo": title, "tipo": "planeamiento_urbanistico", "fase": phase,
            "fecha": publication_date, "fecha_publicacion": publication_date,
            "url": PLANNING_ARCHIVE, "url_documento": pdf_links[0] if pdf_links else None,
            "documentos": [{"url": u} for u in pdf_links], "boletin": gazette,
            "numero_boletin": issue or None, "source": "Diputació de Barcelona CIDO",
            "origen": "archivo_municipal_planeamiento", "publication_ready": False,
            "geometry_status": "No verified project geometry available from this source",
            "lat": None, "lon": None, "geometry": None,
        })
    if not records:
        raise ValueError("La Granada CIDO planning archive returned no recognizable publication rows")
    return list(records.values())


def _list_page(page: int, fetch: Callable[..., bytes]) -> dict[str, Any]:
    url = (f"{API}/edictes?page={page}&size={PAGE_SIZE}"
           f"&sort=dataPublicacioEfectiva%2Cdesc&ens={ENS_ID}&locale=ca")
    body = json.dumps({"conceptes": [], "cerca": "", "destacat": None, "state": "0"}).encode()
    result = json.loads(fetch(url, data=body).decode("utf-8"))
    if not isinstance(result, dict) or not isinstance(result.get("edictes"), list):
        raise ValueError(f"Unexpected e-Tauler list response for page {page}")
    return result


def _metadata(edicte_id: str, fetch: Callable[..., bytes]) -> tuple[dict[str, Any], dict[str, str]]:
    url = _api_url(f"edictes/{urllib.parse.quote(edicte_id)}", ens=ENS_ID, locale="ca")
    detail = json.loads(fetch(url).decode("utf-8"))
    if not isinstance(detail, dict):
        raise ValueError(f"Unexpected detail response for e-Tauler id {edicte_id}")
    evidence_url = _api_url(f"edictes/{urllib.parse.quote(edicte_id)}/evidencia", ens=ENS_ID)
    evidence: dict[str, str] = {}
    xml_bytes = fetch(evidence_url)
    root = ET.fromstring(xml_bytes)
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] == "Parametre" and node.get("nom"):
            evidence[node.attrib["nom"].upper()] = (node.text or "").strip()
    return detail, evidence


def collect_notices(
    fetch: Callable[..., bytes], *, max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Fetch every unfiltered e-Tauler page and its available document metadata."""
    notices: dict[str, dict[str, Any]] = {}
    truncated = False
    visited = 0
    total_pages: int | None = None
    listed_items: dict[str, dict[str, Any]] = {}
    for page in range(max_pages):
        try:
            listing = _list_page(page, fetch)
        except Exception:
            truncated = True
            break
        visited += 1
        reported_pages = listing.get("totalPages")
        if isinstance(reported_pages, int):
            total_pages = reported_pages
        entries = listing["edictes"]
        for item in entries:
            if not isinstance(item, dict) or not item.get("id_edicte"):
                truncated = True
                continue
            eid = str(item["id_edicte"])
            listed_items.setdefault(eid, item)
        if not entries or (total_pages is not None and page + 1 >= total_pages):
            break
    else:
        truncated = True
    if total_pages is not None and visited < total_pages:
        truncated = True

    metadata: dict[str, tuple[dict[str, Any], dict[str, str]]] = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(_metadata, eid, fetch): eid for eid in listed_items}
        for future in as_completed(futures):
            eid = futures[future]
            try:
                metadata[eid] = future.result()
            except Exception:
                truncated = True

    for eid, item in listed_items.items():
        detail, evidence = metadata.get(eid, ({}, {}))
        classifications = detail.get("classificacions") or item.get("classificacions") or []
        category_parts = []
        for entry in classifications:
            if not isinstance(entry, dict):
                continue
            for key in ("categoria", "subcategoria"):
                val = entry.get(key)
                if val and str(val) not in category_parts:
                    category_parts.append(str(val))
        dates = [item.get("data_publicacio"), item.get("data_retirada"),
                 detail.get("data_publicacio"), detail.get("data_retirada")]
        publication = _date(dates[0] or dates[2])
        expiry = _date(dates[1] or dates[3])
        doc_ids = [str(d.get("uuidEdicte")) for d in detail.get("documents") or []
                   if isinstance(d, dict) and d.get("uuidEdicte")]
        attachments = []
        for uuid in doc_ids:
            api_link = _api_url(f"documents/{urllib.parse.quote(uuid)}/info", ens=ENS_ID)
            attachments.append({"url": api_link, "uuid": uuid})
        detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={urllib.parse.quote(eid)}"
        # IDs are tied to the issuing board and its stable public e-Tauler ID.
        stable_id = "etauler-la-granada-" + hashlib.sha256(f"{ENS_ID}|{eid}".encode()).hexdigest()[:20]
        notices[stable_id] = {
            "id": stable_id, "fuente": "etauler_aoc", "sede": "tauler.seu-e.cat",
            "documento_id": eid, "url": detail_url,
            "url_fuente": BOARD_URL, "titulo": item.get("titol") or detail.get("titol") or "",
            "descripcion": item.get("descripcio") or item.get("titol") or "",
            "fecha_publicacion": publication, "fecha_fin": expiry,
            "expediente": evidence.get("EXPEDIENT") or None,
            "archivo": evidence.get("FITXER") or None,
            "categoria": "; ".join(category_parts) or None,
            "clasificaciones_originales": classifications,
            "procedimiento": None,
            "estado_original": "; ".join(item.get("tags") or detail.get("tags") or []),
            "adjuntos": attachments,
            "evidencia_url": _api_url(f"edictes/{urllib.parse.quote(eid)}/evidencia", ens=ENS_ID),
            "source_record": {"list": item, "detail": detail, "evidencia": evidence},
        }
    return BoardResult(board_url=BOARD_URL, anuncios=list(notices.values()), clicks=visited, truncated=truncated)


class LaGranadaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = urllib.request.Request(PLANNING_ARCHIVE, headers={"User-Agent": UA})
        with urllib.request.urlopen(request, timeout=40) as response:
            page = response.read(8_000_001)
        if len(page) > 8_000_000:
            raise ValueError("La Granada planning archive exceeded 8 MB")
        rows = parse_planning_archive(page.decode("utf-8", "replace"))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_ARCHIVE,
                "publication_ready": False, "coverage": "municipal_planning_publication_archive"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"Unexpected official e-Tauler URL: {board_url}")
        return collect_notices(_request)
