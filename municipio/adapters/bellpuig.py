"""Public readers for Bellpuig's AOC e-TAULER and municipal POUM inventory."""
from __future__ import annotations

import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=2505010007"
BOARD_FEEDS = (
    ("2505010007", "Ajuntament de Bellpuig", "https://tauler.seu-e.cat/inici?idEns=2505010007"),
    ("7006960009", "EMD de Seana", "https://tauler.seu-e.cat/inici?idEns=7006960009"),
)
API = "https://tauler.seu-e.cat/api"
PLANNING_URL = "https://www.bellpuig.cat/tramits/informacio-urbanistica/pla-d2019ordenacio-urbanistica-municipal-poum"
PAGE_SIZE = 25


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_listing(payload: dict[str, Any], ens_id: str, page: int) -> list[dict[str, Any]]:
    """Normalize one unfiltered page from the public e-TAULER API."""
    items = payload.get("edictes")
    if not isinstance(items, list):
        raise ValueError("e-TAULER page has no edictes list")
    rows = []
    for item in items:
        if not isinstance(item, dict) or not item.get("id_edicte") or not item.get("titol"):
            raise ValueError("Malformed e-TAULER notice")
        eid = str(item["id_edicte"])
        classifications = item.get("classificacions") or []
        subject_categories = [
            str(entry.get("categoria")) for entry in classifications
            if entry.get("concepte", "").casefold() in {"matèries", "materies", "matters"} and entry.get("categoria")
        ]
        rows.append({
            "id": f"aoc-etaule-{ens_id}-{eid}",
            "fuente": "aoc-e-tauler",
            "ens_id": ens_id,
            "organismo": "EMD de Seana" if ens_id == "7006960009" else "Ajuntament de Bellpuig",
            "documento_id": eid,
            "url": f"https://tauler.seu-e.cat/detall?idEns={ens_id}&idEdicte={eid}",
            "url_fuente": f"https://tauler.seu-e.cat/inici?idEns={ens_id}",
            "titulo": str(item["titol"]).strip(),
            "descripcion": str(item.get("descripcio") or "").strip() or None,
            "fecha_publicacion": _iso_date(item.get("data_publicacio")),
            "fecha_fin": _iso_date(item.get("data_retirada")),
            "estado": list(item.get("tags") or []),
            "categoria": " / ".join(subject_categories) or None,
            "clasificaciones_originales": classifications,
            "pagina": page,
        })
    return rows


def _evidence_fields(xml_text: str) -> dict[str, str]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return {}
    result = {}
    for node in root.iter():
        if node.tag.endswith("Parametre"):
            key = node.attrib.get("nom", "")
            if key and node.text:
                result[key] = node.text.strip()
    return result


def _api_get(session: requests.Session, url: str, *, params=None) -> requests.Response:
    response = session.get(url, params=params, timeout=35, headers={"User-Agent": "homes-municipio-bellpuig/1.0"})
    response.raise_for_status()
    return response


def _read_feed(
    session: requests.Session,
    ens_id: str,
    *,
    page_size: int = PAGE_SIZE,
    detail: bool = True,
    pause: Callable[[float], None] = time.sleep,
) -> tuple[list[dict[str, Any]], int, bool]:
    rows: dict[str, dict[str, Any]] = {}
    visited = 0
    truncated = False
    page = 0
    total: int | None = None
    while True:
        params = {"page": page, "size": page_size, "sort": "dataPublicacioEfectiva,desc", "ens": ens_id, "locale": "ca"}
        try:
            response = _api_get(session, f"{API}/edictes", params=params)
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("totalEdictes"), int):
                raise ValueError("Invalid e-TAULER pagination response")
            if total is None:
                total = payload["totalEdictes"]
            elif payload["totalEdictes"] != total:
                truncated = True
            visited += 1
            batch = parse_listing(payload, ens_id, page)
        except Exception:
            if not rows:
                raise
            truncated = True
            break
        for row in batch:
            rows.setdefault(row["id"], row)
        if not batch:
            if len(rows) < (total or 0):
                truncated = True
            break
        if detail:
            def enrich(row: dict[str, Any]) -> tuple[dict[str, Any], bool]:
                try:
                    worker = requests.Session()
                    info = _api_get(worker, f"{API}/edictes/{row['documento_id']}", params={"ens": ens_id, "locale": "ca"}).json()
                    row["clasificaciones_originales"] = info.get("classificacions") or row["clasificaciones_originales"]
                    row["referencias"] = info.get("referencies") or []
                    row["adjuntos"] = [
                        {"url": f"{API}/documents/{doc['uuidEdicte']}/info?ens={ens_id}", "documento_id": doc["uuidEdicte"]}
                        for doc in info.get("documents") or [] if doc.get("uuidEdicte")
                    ]
                    evidence = _api_get(worker, f"{API}/edictes/{row['documento_id']}/evidencia", params={"ens": ens_id})
                    source_evidence = _evidence_fields(evidence.text)
                    row["expediente"] = source_evidence.get("EXPEDIENT")
                    row["fichero"] = source_evidence.get("FITXER")
                    row["evidencia_url"] = evidence.url
                    return row, False
                except Exception:
                    return row, True

            with ThreadPoolExecutor(max_workers=16) as pool:
                enriched = list(pool.map(enrich, batch))
            truncated = truncated or any(failed for _row, failed in enriched)
        if len(rows) >= (total or 0):
            break
        # A returned page smaller than PAGE_SIZE is only complete if its count
        # agrees with the announced total.
        if page >= 10000:
            truncated = True
            break
        page += 1
    if total is None or len(rows) != total:
        truncated = True
    return list(rows.values()), visited, truncated


def parse_planning_inventory(html: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select("a[href]"):
        title = " ".join(link.get_text(" ", strip=True).split())
        target = urljoin(page_url, link.get("href", ""))
        if not title or "poum" not in title.lower() and "normes urban" not in title.lower():
            continue
        if "/pla-d" not in target or not target.lower().endswith((".pdf/view", ".pdf")):
            continue
        key = "bellpuig-plan-" + hashlib.sha256(target.encode()).hexdigest()[:16]
        rows[key] = {
            "id": key, "municipio": "Bellpuig", "codigo_ine": "25050",
            "titulo": title, "tipo": "planeamiento urbanístico municipal",
            "fecha": None, "fecha_publicacion": None, "url": target,
            "inventory_url": page_url, "source": "ayuntamiento",
            "origen": "inventario_POUM", "publication_ready": False,
            "geometry_status": "El inventario documental no publica geometría de proyecto",
        }
    if not rows:
        raise ValueError("Bellpuig POUM page no longer exposes planning documents")
    return list(rows.values())


class BellpuigAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.bellpuig.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Bellpuig's official link and its EMD de Seana link point to two
        # separate AOC e-TAULER entities; read their full active + historic lists.
        if "tauler.seu-e.cat" not in board_url:
            raise ValueError(f"Unexpected Bellpuig e-TAULER URL: {board_url}")
        session = requests.Session()
        union: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        for ens_id, _name, _url in BOARD_FEEDS:
            items, visited, incomplete = _read_feed(session, ens_id)
            pages += visited
            truncated = truncated or incomplete
            for item in items:
                union.setdefault(item["id"], item)
        return BoardResult(board_url=board_url, anuncios=list(union.values()), clicks=max(0, pages - len(BOARD_FEEDS)), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=35, headers={"User-Agent": "homes-municipio-bellpuig/1.0"})
        response.raise_for_status()
        rows = parse_planning_inventory(response.text, response.url)
        result = self._write(out_jsonl, rows)
        return {**result, "source": PLANNING_URL, "publication_ready": False, "coverage": "municipal_POUM_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"disabled": True, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
