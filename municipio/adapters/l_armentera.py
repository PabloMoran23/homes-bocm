"""Public notice and planning feeds for L'Armentera."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=1701180001"
API_BASE = "https://tauler.seu-e.cat/api"
ENS_CODE = "1701180001"
ETAILER_API = f"{API_BASE}/edictes?ens={ENS_CODE}&locale=ca"
MUNICIPAL_EDICTES_URL = "https://armentera.cat/informacio-al-ciutada/edictes/"
PLANNING_URL = "https://armentera.cat/lajuntament/urbanisme/planejament-urbanistic/"
USER_AGENT = "homes-municipio-l-armentera/1.0"
DETAIL_WORKERS = 4


def _get_json(session: requests.Session, url: str, *, timeout: float) -> dict:
    response = session.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    value = response.json()
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _classification_fields(items: list[dict]) -> dict:
    categories = [x for x in items if x.get("concepte") == "Matèries"]
    procedures = [x for x in items if x.get("concepte") != "Matèries"]
    return {
        "categoria": "; ".join(dict.fromkeys(str(x["categoria"]) for x in categories if x.get("categoria"))) or None,
        "subcategoria": "; ".join(dict.fromkeys(str(x["subcategoria"]) for x in categories if x.get("subcategoria"))) or None,
        "procedimiento": "; ".join(
            dict.fromkeys(
                " / ".join(str(x[k]) for k in ("concepte", "categoria", "subcategoria") if x.get(k))
                for x in procedures
            )
        ) or None,
        "clasificaciones_originales": items,
    }


def _anuncio(entry: dict, detail: dict | None = None) -> dict:
    detail = detail or {}
    item_id = str(entry.get("id_edicte") or detail.get("id_edicte") or "")
    if not item_id:
        raise ValueError("e-TAULER entry without id_edicte")
    classifications = detail.get("classificacions") or entry.get("classificacions") or []
    docs = []
    for document in detail.get("documents") or []:
        for key in ("uuidEdicte", "uuidDiligencia"):
            value = document.get(key)
            if value:
                docs.append({"id": value, "url": f"{API_BASE}/documents/{value}/info?ens={ENS_CODE}"})
    for attachment in detail.get("adjunts") or []:
        value = attachment.get("uuid") or attachment.get("uuidDocument") or attachment.get("id")
        if value:
            docs.append({
                "id": value,
                "titulo": attachment.get("descripcio") or attachment.get("titol"),
                "url": f"{API_BASE}/documents/{value}/info?ens={ENS_CODE}",
            })
    docs = list({doc["id"]: doc for doc in docs}.values())
    record = {
        "id": f"armentera-etauler-{item_id}",
        "fuente": "etauler",
        "fuente_original": "etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": item_id,
        "url": f"https://tauler.seu-e.cat/detall?idEns={ENS_CODE}&idEdicte={item_id}",
        "titulo": detail.get("titol") or entry.get("titol") or "",
        "descripcion": detail.get("descripcio") or entry.get("descripcio"),
        "fecha_publicacion": _iso(entry.get("data_publicacio")) or _iso(detail.get("data_publicacio")),
        "fecha_fin": _iso(entry.get("data_retirada")) or _iso(detail.get("data_retirada")),
        "estado_original": "; ".join(entry.get("tags") or detail.get("tags") or []),
        "adjuntos": docs,
        "referencias_originales": detail.get("referencies") or [],
        "enlace_evidencia": f"{API_BASE}/edictes/{item_id}/evidencia?ens={ENS_CODE}",
        **_classification_fields(classifications),
    }
    return record


def parse_municipal_edictes(html: str, page_url: str = MUNICIPAL_EDICTES_URL) -> list[dict]:
    """Parse the municipality's own list of BOP notice PDFs (not the general BOP)."""
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("main")
    if main is None:
        raise ValueError("Municipal edictes page has no main element")
    records: dict[str, dict] = {}
    for anchor in main.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(page_url, anchor["href"])
        if not title or "AJUNTAMENT DE L’ARMENTERA" not in title.upper().replace("'", "’"):
            continue
        parsed = urlparse(target)
        filename = parsed.path.rsplit("/", 1)[-1]
        if parsed.hostname != "armentera.cat" or not filename.lower().endswith(".pdf"):
            continue
        match = re.match(r"(\d{4})(\d{2,3})(\d{4,5})", filename)
        key_source = filename or title
        key = "armentera-edictes-" + hashlib.sha256(key_source.encode()).hexdigest()[:20]
        context = anchor.parent.get_text(" ", strip=True)
        bop = re.search(r"Bop:\s*(\d+)-\d+\s+Edicte:\s*(\d+)", context, re.I)
        if not bop and anchor.parent.parent is not None:
            context = anchor.parent.parent.get_text(" ", strip=True)
            bop = re.search(r"Bop:\s*(\d+)-\d+\s+Edicte:\s*(\d+)", context, re.I)
        records.setdefault(key, {
            "id": key,
            "fuente": "armentera_edictes_mirror",
            "fuente_original": "armentera_edictes_mirror",
            "sede": "armentera.cat",
            "documento_id": f"BOP {bop.group(1)} edicte {bop.group(2)}" if bop else filename,
            "url": target,
            "titulo": title,
            "fecha_publicacion": None,
            "fecha_fin": None,
            "descripcion": None,
            "categoria": None,
            "procedimiento": None,
            "adjuntos": [{"url": target, "titulo": title}],
            "bop_referencia": f"BOP {bop.group(1)}; edicte {bop.group(2)}" if bop else None,
            "bop_numero": int(bop.group(1)) if bop else None,
        })
    return list(records.values())


def parse_planning_inventory(html: str, page_url: str = PLANNING_URL) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("main")
    if main is None:
        raise ValueError("Planning page has no main element")
    rows = {}
    for anchor in main.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if not title or parsed.hostname != "armentera.cat" or "/wp-content/uploads/" not in parsed.path:
            continue
        if parsed.path.lower().endswith((".png", ".jpg", ".jpeg", ".svg")):
            continue
        key = "armentera-plan-" + hashlib.sha256(target.split("?")[0].encode()).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key,
            "municipio": "L'Armentera",
            "codigo_ine": "17011",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "url": target,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_vigente",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("No planning documents found in the official inventory")
    return list(rows.values())


class LArmenteraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str = "l-armentera", config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://armentera.cat")
        self.timeout = float((config or {}).get("timeout", 35))

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read all e-TAULER pages plus the municipal BOP-edict mirror."""
        session = requests.Session()
        first_url = ETAILER_API
        first = _get_json(session, first_url, timeout=self.timeout)
        total_pages = first.get("totalPages")
        if not isinstance(total_pages, int) or total_pages < 1:
            raise ValueError("e-TAULER did not expose a valid page count")
        result_rows: dict[str, dict] = {}
        pages_visited = 0
        truncated = False

        def hydrate(entry: dict) -> tuple[dict | None, bool]:
            try:
                item_id = entry["id_edicte"]
                detail = _get_json(
                    session,
                    f"{API_BASE}/edictes/{item_id}?ens={ENS_CODE}&locale=ca",
                    timeout=self.timeout,
                )
                return _anuncio(entry, detail), False
            except Exception:
                if not entry.get("id_edicte"):
                    return None, True
                return _anuncio(entry), True

        for page_number in range(total_pages):
            try:
                page = first if page_number == 0 else _get_json(
                    session, f"{first_url}&page={page_number}", timeout=self.timeout
                )
                if page_number and page.get("currentPage") not in (None, page_number):
                    raise ValueError(f"e-TAULER returned unexpected page {page.get('currentPage')}")
                entries = page.get("edictes")
                if not isinstance(entries, list):
                    raise ValueError("e-TAULER page omitted edictes")
                pages_visited += 1
            except Exception:
                truncated = True
                break
            # The public archive has hundreds of entries. A small fixed pool
            # avoids a long serial wait while keeping requests read-only and bounded.
            with ThreadPoolExecutor(max_workers=DETAIL_WORKERS) as pool:
                hydrated = list(pool.map(hydrate, entries))
            for record, detail_failed in hydrated:
                truncated = truncated or detail_failed
                if record is None:
                    continue
                result_rows.setdefault(record["id"], record)
            if page_number == 0:
                actual_total = first.get("totalPages")
                if actual_total != total_pages:
                    truncated = True
                    break

        # This is a municipal page mirroring selected BOP edicts, not the general BOP.
        try:
            response = session.get(MUNICIPAL_EDICTES_URL, timeout=self.timeout, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            mirror_rows = parse_municipal_edictes(response.text, response.url)
            for record in mirror_rows:
                result_rows.setdefault(record["id"], record)
        except Exception:
            truncated = True

        return BoardResult(
            board_url=board_url,
            anuncios=list(result_rows.values()),
            clicks=max(pages_visited - 1, 0),
            truncated=truncated,
        )

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_URL, timeout=self.timeout, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "armentera.cat":
            raise ValueError("Unexpected planning inventory redirect")
        rows = parse_planning_inventory(response.text, response.url)
        result = self._write_jsonl(out_jsonl, rows)
        result.update({"publication_ready": False, "coverage": "municipal_current_planning_document_inventory"})
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_jsonl(out_jsonl, []) | {"disabled": True, "reason": "No reliable public municipal licence feed verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
