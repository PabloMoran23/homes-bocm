"""Public e-TAULER reader for Prats de Lluçanès."""
from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "817120002"
API_ROOT = "https://tauler.seu-e.cat/api"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=817120002"
CIDO_PLANNING_URL = "https://cido.diba.cat/normativa_local/8184932/planejament-urbanistic-ajuntament-de-prats-de-llucanes"
DETAIL_URL = "https://tauler.seu-e.cat/detall?idEns=817120002&idEdicte="
USER_AGENT = "homes-municipio-prats-de-llucanes/1.0"
PAGE_SIZE = 50
MAX_PAGES = 100
DETAIL_WORKERS = 12


def _http_json(url: str, *, timeout: float = 30) -> Any:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError(f"Respuesta demasiado grande: {url}")
    return json.loads(raw.decode("utf-8"))


def _http_text(url: str, *, timeout: float = 30) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urlopen(request, timeout=timeout) as response:
        raw = response.read(2_000_001)
        charset = response.headers.get_content_charset() or "utf-8"
    if len(raw) > 2_000_000:
        raise ValueError(f"Respuesta demasiado grande: {url}")
    return raw.decode(charset, "replace")


class _CidoRows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[dict[str, Any]]] = []
        self.row: list[dict[str, Any]] | None = None
        self.cell: dict[str, Any] | None = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "tr":
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = {"text": [], "links": []}
        elif tag == "a" and self.cell is not None and attrs.get("href"):
            self.cell["links"].append(attrs["href"])

    def handle_data(self, data):
        if self.cell is not None:
            self.cell["text"].append(data)

    def handle_endtag(self, tag):
        if tag in {"td", "th"} and self.cell is not None and self.row is not None:
            self.cell["text"] = " ".join("".join(self.cell["text"]).split())
            self.row.append(self.cell)
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def parse_planning(html: str) -> list[dict[str, Any]]:
    """Parse the dedicated CIDO municipal urban-planning index."""
    parser = _CidoRows()
    parser.feed(html)
    records = []
    for cells in parser.rows:
        values = [str(cell.get("text") or "") for cell in cells]
        if len(values) < 5 or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", values[0]):
            continue
        try:
            published = datetime.strptime(values[0], "%d/%m/%Y").date().isoformat()
        except ValueError:
            continue
        title = values[3]
        if not title:
            continue
        links = [url for cell in cells[4:] for url in cell.get("links", []) if str(url).startswith(("http://", "https://"))]
        phase_match = re.search(r"aprovaci[oó] (?:inicial|definitiva)", title, re.I)
        identity = f"{published}|{values[1]}|{values[2]}|{title}"
        records.append({
            "id": "prats-cido-planejament-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20],
            "municipio": "Prats de Lluçanès", "codigo_ine": "08171", "titulo": title,
            "tipo": "planeamiento urbanístico", "fase": phase_match.group(0).casefold() if phase_match else None,
            "fecha": published, "fecha_publicacion": published,
            "boletin": values[1] or None, "numero_boletin": values[2] or None,
            "url": CIDO_PLANNING_URL, "url_documento": links[0] if links else None,
            "url_documentos": links, "source": "ayuntamiento", "origen": "planejament_municipal",
            "descripcion": title, "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "El índice CIDO no proporciona geometría del ámbito",
        })
    if not records:
        raise ValueError("El índice CIDO ya no expone registros de planeamiento con el formato esperado")
    return records


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _classifications(items: Any) -> tuple[list[dict[str, Any]], str | None, str | None]:
    normalized = []
    category = None
    procedure = None
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        record = {
            key: item.get(key)
            for key in ("concepte", "categoria", "subcategoria", "tipus")
            if item.get(key) is not None
        }
        normalized.append(record)
        concept = str(item.get("concepte") or "").casefold()
        if concept in {"matèries", "materies", "matèria", "materia"} and item.get("categoria"):
            category = str(item["categoria"])
        if concept in {"tipus de document", "tipus de documents"}:
            procedure = " / ".join(str(item[k]) for k in ("categoria", "subcategoria") if item.get(k)) or None
    return normalized, category, procedure


def _record(listing: dict[str, Any], detail: dict[str, Any] | None) -> dict[str, Any]:
    detail = detail or {}
    edict_id = str(listing.get("id_edicte") or detail.get("id_edicte") or "")
    if not edict_id:
        raise ValueError("El e-TAULER ha devuelto un anuncio sin id_edicte")
    classes, category, procedure = _classifications(detail.get("classificacions") or listing.get("classificacions"))
    doc_links = []
    for document in detail.get("documents") or []:
        uuid = document.get("uuidEdicte") if isinstance(document, dict) else None
        if uuid:
            doc_links.append({
                "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
                "documento_id": uuid,
                "tipo": "documento_edital",
            })
    for key in ("referencies", "adjunts"):
        for attachment in detail.get(key) or []:
            if isinstance(attachment, dict) and attachment.get("url"):
                doc_links.append({
                    "url": str(attachment["url"]),
                    "titulo": attachment.get("descripcio"),
                    "documento_id": attachment.get("uuid"),
                    "tipo": key,
                })
    unique_links = {link["url"]: link for link in doc_links}
    title = str(detail.get("titol") or listing.get("titol") or "")
    source_url = DETAIL_URL + edict_id
    return {
        "id": "prats-etauler-" + hashlib.sha256(edict_id.encode("utf-8")).hexdigest()[:20],
        "fuente": "aoc_etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": edict_id,
        "url": source_url,
        "url_fuente": BOARD_URL,
        "titulo": title,
        "descripcion": detail.get("descripcio") or listing.get("descripcio"),
        "fecha_publicacion": _iso_date(detail.get("data_publicacio") or listing.get("data_publicacio")),
        "fecha_fin": _iso_date(detail.get("data_retirada") or listing.get("data_retirada")),
        "categoria": category,
        "procedimiento": procedure,
        "clasificaciones_originales": classes,
        "estado_original": ", ".join(detail.get("tags") or listing.get("tags") or []),
        "adjuntos": list(unique_links.values()),
    }


class PratsDeLlucanesAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the AOC e-TAULER active and historic municipal lists."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://pratsdellucanes.cat")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch_json: Callable[[str], Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> BoardResult:
        """Fetch every page; list API returns active and historic edicts together."""
        if urlsplit(board_url).scheme != "https" or urlsplit(board_url).hostname != "tauler.seu-e.cat":
            raise ValueError(f"URL e-TAULER inesperada: {board_url}")
        fetch = fetch_json or _http_json
        evidence_dir = self.config.get("evidence_dir")
        evidence_pages = Path(evidence_dir) / "tauler_pages" if evidence_dir else None
        if evidence_pages:
            evidence_pages.mkdir(parents=True, exist_ok=True)
            for old in evidence_pages.glob("*.json"):
                old.unlink()
        rows: dict[str, dict[str, Any]] = {}
        seen_page_ids: set[tuple[str, ...]] = set()
        clicks = 0
        truncated = False
        expected_total: int | None = None
        for page in range(MAX_PAGES):
            params = urlencode({"ens": ENS_ID, "locale": "ca", "page": page, "size": PAGE_SIZE})
            listing_url = f"{API_ROOT}/edictes?{params}"
            try:
                result = fetch(listing_url)
            except Exception:
                if page == 0:
                    raise
                truncated = True
                break
            if not isinstance(result, dict) or not isinstance(result.get("edictes"), list):
                truncated = True
                break
            if expected_total is None:
                total = result.get("totalEdictes")
                expected_total = int(total) if total is not None else None
            records = result["edictes"]
            ids = tuple(str(row.get("id_edicte") or "") for row in records if isinstance(row, dict))
            if ids in seen_page_ids and ids:
                truncated = True
                break
            seen_page_ids.add(ids)
            if evidence_pages:
                (evidence_pages / f"page-{page:03d}.json").write_text(
                    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
                )
            if page:
                clicks += 1
            def read_detail(listing: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
                edict_id = str(listing.get("id_edicte") or "")
                try:
                    detail_url = f"{API_ROOT}/edictes/{edict_id}?ens={ENS_ID}&locale=ca"
                    detail = fetch(detail_url)
                    if not isinstance(detail, dict):
                        raise ValueError("detalle de edicto inesperado")
                    return edict_id, detail
                except Exception:
                    return edict_id, None

            valid_listings = [listing for listing in records if isinstance(listing, dict) and listing.get("id_edicte")]
            if len(valid_listings) != len(records):
                truncated = True
            with ThreadPoolExecutor(max_workers=DETAIL_WORKERS) as pool:
                detail_results = list(pool.map(read_detail, valid_listings))
            details_by_id = dict(detail_results)
            for listing in records:
                if not isinstance(listing, dict):
                    truncated = True
                    continue
                edict_id = str(listing.get("id_edicte") or "")
                if not edict_id:
                    truncated = True
                    continue
                detail = details_by_id.get(edict_id)
                if detail is None:
                    truncated = True
                if evidence_pages and detail is not None:
                    (evidence_pages / f"detail-{hashlib.sha256(edict_id.encode()).hexdigest()[:16]}.json").write_text(
                        json.dumps(detail, ensure_ascii=False, indent=2), encoding="utf-8"
                    )
                rows.setdefault(edict_id, _record(listing, detail))
            if not records:
                if expected_total and len(rows) < expected_total:
                    truncated = True
                break
            if expected_total is not None and len(rows) >= expected_total:
                break
            if len(records) < PAGE_SIZE:
                if expected_total is None or len(rows) < expected_total:
                    truncated = bool(expected_total and len(rows) < expected_total) or truncated
                break
            sleep(0)
        else:
            truncated = True
        if expected_total is not None and len(rows) < expected_total:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    # Licence capture is disabled in the manifest.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_planning(_http_text(CIDO_PLANNING_URL))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": CIDO_PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
