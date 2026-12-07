"""Public e-TAULER and municipal planning sources for La Vall de Bianya."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=1720820002"
API = "https://tauler.seu-e.cat/api"
ENS = "1720820002"
LOCALE = "ca"
PLANNING_PAGE = "https://valldebianya.cat/urbanisme/urbanisme2/"
MUNICIPAL_PLANNING_PAGE = "https://seu-e.cat/ca/web/valldebianya/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"
MAX_PAGES = 100


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _get_json(url: str, *, timeout: float = 30) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-la-vall-de-bianya/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read(4_000_001).decode("utf-8"))


def _get_text(url: str, *, timeout: float = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-la-vall-de-bianya/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read(2_000_001).decode("utf-8", "replace")


def parse_listing_page(data: dict[str, Any], board_url: str) -> tuple[list[dict[str, Any]], int, int]:
    """Normalize one unfiltered e-TAULER page; returns rows, current and total pages."""
    items = data.get("edictes")
    if not isinstance(items, list):
        raise ValueError("e-TAULER response has no edictes list")
    rows = []
    for item in items:
        if not isinstance(item, dict) or not item.get("id_edicte") or not item.get("titol"):
            raise ValueError("e-TAULER list contains an entry without id_edicte or titol")
        ident = str(item["id_edicte"])
        detail_url = "https://tauler.seu-e.cat/detall?" + urllib.parse.urlencode({"idEns": ENS, "idEdicte": ident})
        classifications = list(item.get("classificacions") or [])
        category, procedure = _classifications({"classificacions": classifications})
        rows.append({
            "id": f"etauler-{ENS}-{ident}",
            "fuente": "etauler",
            "documento_id": ident,
            "url": detail_url,
            "url_tablero": board_url,
            "titulo": str(item["titol"]),
            "descripcion": item.get("descripcio"),
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "estado_original": list(item.get("tags") or []),
            "clasificaciones_originales": classifications,
            "categoria": category,
            "procedimiento": procedure,
            "url_evidencia": f"{API}/edictes/{urllib.parse.quote(ident)}/evidencia?ens={ENS}",
        })
    return rows, int(data.get("currentPage", 0)), int(data.get("totalPages", 1))


def _date_fields(detail: dict[str, Any]) -> tuple[str | None, str | None]:
    return _iso(detail.get("data_publicacio")), _iso(detail.get("data_retirada"))


def parse_evidence(xml: str) -> dict[str, str]:
    """Extract exact expediente and original filename from official e-TAULER evidence XML."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return {}
    wanted = {"EXPEDIENT": "expediente", "FITXER": "archivo"}
    return {wanted[node.attrib.get("nom", "")]: (node.text or "").strip()
            for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "Parametre"
            and node.attrib.get("nom") in wanted and (node.text or "").strip()}


def _classifications(detail: dict[str, Any]) -> tuple[str | None, str | None]:
    classifications = detail.get("classificacions") or []
    categories = []
    procedures = []
    for entry in classifications:
        concept = str(entry.get("concepte") or "")
        category = entry.get("categoria")
        subcategory = entry.get("subcategoria")
        if category or subcategory:
            value = " / ".join(str(v) for v in (category, subcategory) if v)
            categories.append(f"{concept}: {value}" if concept else value)
        if concept.lower() in {"tipus de document", "procediment"} and (category or subcategory):
            procedures.append(" / ".join(str(v) for v in (category, subcategory) if v))
    return ("; ".join(dict.fromkeys(categories)) or None,
            "; ".join(dict.fromkeys(procedures)) or None)


def collect_notices(
    board_url: str,
    *,
    get_json: Callable[[str], dict[str, Any]] = _get_json,
    get_text: Callable[[str], str] = _get_text,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Fetch every advertised list page and enrich records; any failed page is partial."""
    parsed = urllib.parse.urlsplit(board_url)
    if parsed.scheme != "https" or parsed.netloc != "tauler.seu-e.cat" or ENS not in parsed.query:
        raise ValueError(f"Unexpected e-TAULER board URL: {board_url}")
    base = f"{API}/edictes?ens={ENS}&locale={LOCALE}"
    rows: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    expected_pages: int | None = None
    seen_page_ids: set[tuple[str, ...]] = set()
    for page in range(max_pages):
        url = base + (f"&page={page}" if page else "")
        try:
            payload = get_json(url)
        except Exception:
            truncated = True
            break
        page_rows, current, total = parse_listing_page(payload, board_url)
        if current != page or (expected_pages is not None and total != expected_pages):
            truncated = True
            break
        page_ids = tuple(row["id"] for row in page_rows)
        if page_ids and page_ids in seen_page_ids:
            truncated = True
            break
        seen_page_ids.add(page_ids)
        expected_pages = total
        pages += 1
        for row in page_rows:
            rows.setdefault(row["id"], row)
        if page + 1 >= total:
            break
    else:
        truncated = True
    if expected_pages is not None and pages < expected_pages:
        truncated = True

    # Detail metadata provides the complete official classifications and linked PDFs.
    def enrich(row: dict[str, Any]) -> bool:
        ident = row["documento_id"]
        detail_url = f"{API}/edictes/{urllib.parse.quote(ident)}?ens={ENS}&locale={LOCALE}"
        partial = False
        try:
            detail = get_json(detail_url)
            row["descripcion"] = detail.get("descripcio") or row.get("descripcion")
            row["fecha_publicacion"], row["fecha_fin"] = _date_fields(detail)
            row["estado_original"] = list(detail.get("tags") or row.get("estado_original") or [])
            row["clasificaciones_originales"] = list(detail.get("classificacions") or row.get("clasificaciones_originales") or [])
            category, procedure = _classifications(detail)
            row["categoria"] = category or row.get("categoria")
            row["procedimiento"] = procedure or row.get("procedimiento")
            row["referencias"] = detail.get("referencies") or []
            attachments = []
            for document in detail.get("documents") or []:
                uuid = document.get("uuidEdicte")
                if not uuid:
                    continue
                info_url = f"{API}/documents/{urllib.parse.quote(str(uuid))}/info?ens={ENS}"
                try:
                    info = get_json(info_url)
                    if info.get("url"):
                        attachments.append({"url": info["url"], "documento_id": uuid})
                    else:
                        partial = True
                except Exception:
                    partial = True
            for attachment in detail.get("adjunts") or []:
                if isinstance(attachment, dict):
                    attachments.append(attachment)
            row["adjuntos"] = attachments
        except Exception:
            partial = True
        # Evidence is an independently exposed official endpoint. Some old
        # detail records return 403 while their signed evidence remains public.
        try:
            row.update(parse_evidence(get_text(row["url_evidencia"])))
        except Exception:
            partial = True
        return partial

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(enrich, row) for row in rows.values()]
        for future in as_completed(futures):
            try:
                truncated = future.result() or truncated
            except Exception:
                truncated = True
    return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=pages, truncated=truncated)


class LaVallDeBianyaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://valldebianya.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return collect_notices(board_url)

    @staticmethod
    def parse_projects(page_html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page_html, "html.parser")
        rows = {}
        for anchor in soup.select("a[href]"):
            title = anchor.get_text(" ", strip=True)
            url = urljoin(PLANNING_PAGE, anchor["href"])
            if not title or not re.search(r"\bPAE\b|Projecte d'actuaci", title, re.I):
                continue
            if not url.startswith("https://www.ddgi.cat/municipis/ValldeBianya/projectes/"):
                continue
            rows[url] = {
                "id": "vall-bianya-project-" + hashlib.sha256(url.encode()).hexdigest()[:16],
                "municipio": "La Vall de Bianya", "codigo_ine": "17208",
                "titulo": title, "tipo": "planeamiento_urbanistico", "fase": None,
                "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
                "url": PLANNING_PAGE, "url_documento": url,
                "source": "ayuntamiento", "origen": "planejament_municipal",
                "descripcion": None, "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
                "geometry_status": "El registro y su PDF no publican geometría consultable en esta captura.",
            }
        if not rows:
            raise ValueError("No linked municipal PAE project documents found")
        return list(rows.values())

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self.parse_projects(_get_text(PLANNING_PAGE)))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
