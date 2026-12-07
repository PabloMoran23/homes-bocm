"""Campdevànol official e-TAULER archive and municipal POUM."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from xml.etree import ElementTree

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "1703660009"
API = "https://tauler.seu-e.cat/api"
BOARD = "https://tauler.seu-e.cat/"
LISTING = "https://tauler.seu-e.cat/api/edictes"
POUM_PAGE = "https://campdevanol.cat/poum/"
MAX_PAGES = 100
PAGE_SIZE = 25
UA = "homes-municipio-campdevanol/1.0"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None,
                 attachment_urls: list[str] | None = None,
                 evidence: dict[str, str] | None = None) -> dict[str, Any]:
    detail = detail or {}
    source_id = str(item.get("id_edicte") or detail.get("id_edicte") or "")
    if not source_id:
        raise ValueError("e-TAULER record is missing id_edicte")
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    categories = []
    for row in classifications:
        category = row.get("categoria")
        subcategory = row.get("subcategoria")
        concept = row.get("concepte")
        entry = {k: v for k, v in (("concepte", concept), ("categoria", category),
                                    ("subcategoria", subcategory)) if v}
        if entry:
            categories.append(entry)
    stable_id = "campdevanol-etauler-" + hashlib.sha256(source_id.encode()).hexdigest()[:20]
    evidence = evidence or {}
    return {
        "id": stable_id,
        "fuente": "etauler_aoc",
        "sede": ENS,
        "documento_id": source_id,
        "url": f"{BOARD}detall?idEns={ENS}&idEdicte={source_id}",
        "url_evidencia": f"{API}/edictes/{source_id}/evidencia?ens={ENS}",
        "titulo": item.get("titol") or detail.get("titol") or "",
        "descripcion": item.get("descripcio") or detail.get("descripcio") or "",
        "fecha_publicacion": _iso(item.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada") or detail.get("data_retirada")),
        "expediente": evidence.get("EXPEDIENT"),
        "archivo": evidence.get("FITXER"),
        "categoria": categories,
        "procedimiento": None,
        "clasificaciones_originales": classifications,
        "tags_originales": item.get("tags") or detail.get("tags") or [],
        "url_adjuntos": attachment_urls or [],
    }


def collect_pages(fetch_json: Callable[[int], dict[str, Any]], *, max_pages: int = MAX_PAGES
                  ) -> tuple[list[dict[str, Any]], int, bool]:
    """Collect every list page; return records, pages visited and truncation."""
    records: dict[str, dict[str, Any]] = {}
    visited = 0
    truncated = False
    expected_pages: int | None = None
    for page in range(max_pages):
        try:
            payload = fetch_json(page)
        except Exception:
            truncated = True
            break
        visited += 1
        if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
            truncated = True
            break
        if expected_pages is None:
            total = payload.get("totalPages")
            if not isinstance(total, int) or total < 0:
                truncated = True
                break
            expected_pages = total
        for item in payload["edictes"]:
            source_id = item.get("id_edicte")
            if source_id:
                records.setdefault(str(source_id), item)
            else:
                truncated = True
        if page + 1 >= expected_pages:
            return list(records.values()), visited, truncated
        if not payload["edictes"]:
            return list(records.values()), visited, True
    if expected_pages is None or visited < expected_pages:
        truncated = True
    return list(records.values()), visited, truncated


class CampdevanolAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://campdevanol.cat")

    def _json(self, url: str) -> dict[str, Any]:
        response = requests.get(url, timeout=30, headers={"User-Agent": self.config.get("user_agent", UA)})
        response.raise_for_status()
        value = response.json()
        if not isinstance(value, dict):
            raise ValueError("Unexpected e-TAULER JSON payload")
        return value

    def _evidence(self, source_id: str) -> dict[str, str]:
        response = requests.get(
            f"{API}/edictes/{source_id}/evidencia?ens={ENS}", timeout=30,
            headers={"User-Agent": self.config.get("user_agent", UA)},
        )
        response.raise_for_status()
        root = ElementTree.fromstring(response.content)
        return {
            node.get("nom", ""): (node.text or "").strip()
            for node in root.iter()
            if node.tag.endswith("Parametre") and node.get("nom") in {"EXPEDIENT", "FITXER"}
        }

    def read_anuncios(self, board_url: str) -> BoardResult:
        params = {"size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc", "ens": ENS, "locale": "ca"}

        def page_fetch(page: int) -> dict[str, Any]:
            params["page"] = page
            return self._json(f"{LISTING}?{urlencode(params)}")

        items, pages, truncated = collect_pages(page_fetch)
        def capture(item: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            source_id = str(item["id_edicte"])
            try:
                detail_url = f"{API}/edictes/{source_id}?ens={ENS}&locale=ca"
                detail = self._json(detail_url)
                evidence = self._evidence(source_id)
                links = []
                for doc in detail.get("documents") or []:
                    for doc_id in (doc.get("uuidEdicte"), doc.get("uuidDiligencia")):
                        if not doc_id:
                            continue
                        info = self._json(f"{API}/documents/{doc_id}/info?ens={ENS}")
                        target = info.get("url")
                        if target and target not in links:
                            links.append(target)
                row = parse_notice(item, detail, links, evidence)
            except Exception:
                # The list record is still useful; detail failures signal a partial capture.
                row = parse_notice(item)
                return row, True
            return row, False

        with ThreadPoolExecutor(max_workers=8) as pool:
            captured = list(pool.map(capture, items))
        notices = []
        seen = set()
        for row, failed_detail in captured:
            truncated = truncated or failed_detail
            if row["id"] not in seen:
                notices.append(row)
                seen.add(row["id"])
        return BoardResult(board_url=BOARD, anuncios=notices, clicks=pages, truncated=truncated)

    @staticmethod
    def parse_projects(html: str) -> list[dict[str, Any]]:
        if "POUM" not in html or "Normatives i documents" not in html:
            raise ValueError("Campdevànol POUM page no longer contains the verified planning entry")
        pdfs = re.findall(r"https?://campdevanol\.cat/wp-content/uploads/[^\"'<> ]+\.pdf", html, re.I)
        doc = next((url.replace("&amp;", "&") for url in pdfs if "NORMES-URBANISTIQUES" in url.upper()), None)
        if not doc:
            # The POUM source is still verified; the page itself remains the stable source URL.
            doc = POUM_PAGE
        return [{
            "id": "campdevanol-poum-" + hashlib.sha256(doc.encode()).hexdigest()[:16],
            "municipio": "Campdevànol", "codigo_ine": "17036",
            "titulo": "Pla d’Ordenació Urbanística Municipal (POUM) de Campdevànol",
            "tipo": "POUM", "fase": None, "fecha": None, "fecha_publicacion": None,
            "url": POUM_PAGE, "url_documento": doc,
            "source": "ayuntamiento", "origen": "planejament_municipal",
            "descripcion": "Font municipal oficial de normatives i documents del POUM.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "No se ha verificado geometría de proyectos.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(POUM_PAGE, timeout=30, headers={"User-Agent": UA})
        response.raise_for_status()
        rows = self.parse_projects(response.text)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": POUM_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
