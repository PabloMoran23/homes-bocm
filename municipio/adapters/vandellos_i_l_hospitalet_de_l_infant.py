"""Public AOC e-TAULER adapter for Vandellòs i l'Hospitalet de l'Infant."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from html.parser import HTMLParser
import hashlib
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENTITY_ID = "4316280001"
API_ROOT = "https://tauler.seu-e.cat/api"
BOARD_URL = "https://tauler.seu.cat/inici.do?idens=4316280001"
BOARD_APP_URL = "https://tauler.seu-e.cat/inici?idEns=4316280001"
MIRROR_URL = "https://seu-e.cat/ca/web/vandellosilhospitaletdelinfant/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
USER_AGENT = "homes-municipio-vandellos-anuncios/1.0"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _detail_url(edicte_id: str) -> str:
    return f"https://tauler.seu-e.cat/detall?idEns={ENTITY_ID}&idEdicte={edicte_id}"


def _document_url(uuid: str) -> str:
    return f"{API_ROOT}/documents/{uuid}/info?ens={ENTITY_ID}"


def _categories(detail: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for item in detail.get("classificacions") or []:
        if not isinstance(item, dict):
            continue
        result.append({k: item.get(k) for k in ("concepte", "categoria", "subcategoria") if item.get(k)})
    return result


class _MirrorTable(HTMLParser):
    """Read every row in the dedicated seu-e.cat notice mirror table."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_table = False
        self.in_row = False
        self.cell: dict[str, Any] | None = None
        self.cells: list[dict[str, Any]] = []
        self.rows: list[list[dict[str, Any]]] = []
        self.found_table = False

    def _finish_row(self) -> None:
        if self.cells:
            self.rows.append(self.cells)
        self.in_row = False
        self.cell = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "table" and "_dataTable" in (attrs_dict.get("id") or ""):
            self.in_table = True
            self.found_table = True
        elif self.in_table and tag == "tr":
            if self.in_row:
                self._finish_row()
            self.in_row, self.cells = True, []
        elif self.in_row and tag in ("td", "th"):
            self.cell = {"text": [], "links": []}
        elif self.cell is not None and tag == "a" and attrs_dict.get("href"):
            self.cell["links"].append(attrs_dict["href"])

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell["text"].append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.cell is not None and tag in ("td", "th"):
            self.cell["value"] = " ".join("".join(self.cell.pop("text")).split())
            self.cells.append(self.cell)
            self.cell = None
        elif self.in_table and tag == "tr" and self.in_row:
            self._finish_row()
        elif tag == "table" and self.in_table:
            if self.in_row:
                self._finish_row()
            self.in_table = False


def parse_mirror(html: str) -> list[dict[str, Any]]:
    parser = _MirrorTable()
    parser.feed(html)
    if not parser.found_table:
        raise ValueError("dedicated municipal notice table not found in seu-e.cat mirror")
    records = []
    for row in parser.rows:
        if len(row) < 10:
            continue
        values = [cell.get("value", "") for cell in row]
        title, description = values[1], values[2]
        links = [link for cell in row for link in cell.get("links", [])]
        doc_url = next((url for url in links if url.startswith("https://")), None)
        publication, removal = _iso(values[0]), _iso(values[5])
        if publication is None:
            continue
        identity = "|".join((doc_url or "", values[6], title, publication or ""))
        record_id = "seue-tauler-43162-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        records.append({
            "id": record_id,
            "fuente": "seu-e-tauler",
            "sede": "seu-e.cat/1090555",
            "documento_id": values[6] or None,
            "url": doc_url or MIRROR_URL,
            "url_fuente": MIRROR_URL,
            "titulo": title,
            "descripcion": description,
            "fecha_publicacion": publication,
            "fecha_fin": removal,
            "expediente": values[6] or None,
            "categoria": [values[4]] if values[4] else [],
            "clasificaciones": [],
            "procedimiento": None,
            "attachments": ([{"titulo": "Enllaç edicte", "url": doc_url}] if doc_url else []),
            "raw": {"extern": values[7] or None, "codi_ens_origen": values[8] or None,
                    "nom_ens_origen": values[9] or None},
        })
    return records


def parse_notice(summary: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one unfiltered e-TAULER result and its public detail metadata."""
    detail = detail or {}
    edicte_id = str(summary.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not edicte_id:
        raise ValueError("e-TAULER notice is missing id_edicte")
    title = detail.get("titol") or summary.get("titol") or ""
    description = detail.get("descripcio") or summary.get("descripcio") or ""
    categories = _categories(detail or summary)
    docs: list[dict[str, Any]] = []
    for group in (detail.get("documents") or [], detail.get("adjunts") or []):
        for item in group:
            if not isinstance(item, dict):
                continue
            doc_id = item.get("uuidDocument") or item.get("uuidEdicte") or item.get("uuid")
            if not doc_id:
                continue
            docs.append({"titulo": item.get("nom") or item.get("titol") or item.get("filename"),
                         "url": _document_url(str(doc_id)), "documento_id": str(doc_id)})
    # Keep attachment order while removing any duplicate document IDs.
    unique_docs = list({doc["documento_id"]: doc for doc in reversed(docs)}.values())[::-1]
    source_url = _detail_url(edicte_id)
    return {
        "id": f"aoc-etauler-{ENTITY_ID}-{edicte_id}",
        "fuente": "aoc-etauler",
        "sede": ENTITY_ID,
        "documento_id": edicte_id,
        "url": source_url,
        "url_fuente": BOARD_APP_URL,
        "titulo": title,
        "descripcion": description,
        "fecha_publicacion": _iso(detail.get("data_publicacio") or summary.get("data_publicacio")),
        "fecha_fin": _iso(detail.get("data_retirada") or summary.get("data_retirada")),
        "expediente": detail.get("expediente") or summary.get("expediente"),
        "categoria": [x["categoria"] for x in categories if x.get("categoria")],
        "clasificaciones": categories,
        "procedimiento": detail.get("procedimiento") or summary.get("procedimiento"),
        "tags": detail.get("tags") or summary.get("tags") or [],
        "attachments": unique_docs,
        "raw": {"id_edicte": edicte_id, "referencias": detail.get("referencias") or [],
                "esmena": detail.get("esmena"), "esmenat": detail.get("esmenat")},
    }


def read_etauler(
    *, get_json: Callable[..., Any] | None = None,
    get_text: Callable[[str], str] | None = None, max_pages: int = 100,
) -> BoardResult:
    """Read every page (including history) and detail record from the public API."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    if get_json is None:
        def get_json(url: str, payload: dict[str, Any] | None = None) -> Any:
            response = session.post(url, json=payload, timeout=30) if payload is not None else session.get(url, timeout=30)
            response.raise_for_status()
            return response.json()

    if get_text is None:
        def get_text(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.text

    summaries: dict[str, dict[str, Any]] = {}
    truncated = False
    pages_visited = 0
    for state in ("1", "0"):  # AOC uses state=1 for active, state=0 for history.
        page = 0
        expected_pages: int | None = None
        while page < max_pages:
            query = urlencode({"page": page, "ens": ENTITY_ID, "locale": "ca"})
            filters = {"conceptes": [], "cerca": "", "destacat": False, "state": state}
            try:
                payload = get_json(f"{API_ROOT}/edictes?{query}", filters)
            except Exception:
                truncated = True
                break
            if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
                truncated = True
                break
            if expected_pages is None:
                expected_pages = int(payload.get("totalPages") or 0)
                if expected_pages == 0 and int(payload.get("totalEdictes") or 0) > 0:
                    truncated = True
                    break
            if payload.get("currentPage") is not None and int(payload["currentPage"]) != page:
                truncated = True
                break
            pages_visited += 1
            for item in payload["edictes"]:
                if not isinstance(item, dict) or not item.get("id_edicte"):
                    truncated = True
                    continue
                summaries.setdefault(str(item["id_edicte"]), item)
            page += 1
            if page >= expected_pages:
                break
        if expected_pages is None or page < expected_pages:
            truncated = True

    def load_one(edicte_id: str, summary: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
        query = urlencode({"ens": ENTITY_ID, "locale": "ca"})
        detail = get_json(f"{API_ROOT}/edictes/{edicte_id}?{query}")
        if not isinstance(detail, dict):
            raise ValueError("invalid notice detail")
        return edicte_id, detail

    details: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(load_one, edicte_id, summary): (edicte_id, summary)
                   for edicte_id, summary in summaries.items()}
        for future in as_completed(futures):
            edicte_id, _summary = futures[future]
            try:
                _, details[edicte_id] = future.result()
            except Exception:  # Keep successful records; detail gaps make snapshot incomplete.
                truncated = True
    rows = [parse_notice(summary, details.get(edicte_id))
            for edicte_id, summary in summaries.items()]
    try:
        mirror_rows = parse_mirror(get_text(MIRROR_URL))
    except Exception:
        mirror_rows = []
        truncated = True
    by_id = {row["id"]: row for row in rows}
    mirror_keys = {
        (" ".join(str(row.get("descripcion") or "").lower().split()), row.get("fecha_publicacion"), row.get("fecha_fin"))
        for row in rows if row.get("descripcion") and row.get("fecha_publicacion")
    }
    for row in mirror_rows:
        key = (" ".join(str(row.get("descripcion") or "").lower().split()), row.get("fecha_publicacion"), row.get("fecha_fin"))
        if row.get("descripcion") and row.get("fecha_publicacion") and key in mirror_keys:
            continue
        by_id.setdefault(row["id"], row)
    return BoardResult(board_url=BOARD_URL, anuncios=list(by_id.values()),
                       clicks=max(0, pages_visited - 2), truncated=truncated)


class VandellosHospitaletAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://vandellos-hospitalet.eadministracio.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_etauler()

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
