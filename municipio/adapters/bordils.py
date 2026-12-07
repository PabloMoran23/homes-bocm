"""Bordils e-Tauler notices and official urban-planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1702550006"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=1702550006"
API = "https://tauler.seu-e.cat/api"
PLANNING_URL = "https://www.bordils.cat/ca/medi-ambient-i-serveis-tecnics/urbanisme/planejament-urbanistic/"
PAGE_SIZE = 500
MAX_PAGES = 100


def _api_url(path: str, **params: Any) -> str:
    return f"{API}/{path}?{urlencode(params)}"


def _request_json(url: str, *, method: str = "GET", payload: dict | None = None) -> dict:
    response = requests.request(method, url, json=payload, timeout=40,
                                 headers={"User-Agent": "homes-municipio-bordils/1.0"})
    response.raise_for_status()
    value = response.json()
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value


def _request_text(url: str) -> str:
    response = requests.get(url, timeout=40,
                            headers={"User-Agent": "homes-municipio-bordils/1.0"})
    response.raise_for_status()
    return response.text


def parse_evidence(xml_text: str) -> dict[str, str]:
    """Extract signed e-Tauler evidence metadata without interpreting it."""
    root = ElementTree.fromstring(xml_text)
    values = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "Parametre":
            continue
        name = (node.get("nom") or "").strip().upper()
        value = (node.text or "").strip()
        if name in {"EXPEDIENTE", "FITXER"} and value:
            values.setdefault(name, value)
    return values


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Map one unfiltered e-Tauler list record to the shared notice shape."""
    notice_id = str(item.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-Tauler record has no id_edicte")
    classes = item.get("classificacions") or (detail or {}).get("classificacions") or []
    categories = []
    for row in classes:
        value = " / ".join(str(row.get(k)).strip() for k in ("concepte", "categoria", "subcategoria")
                           if row.get(k) not in (None, ""))
        if value and value not in categories:
            categories.append(value)
    docs = []
    for field in ("documents", "adjunts"):
        for doc in (detail or {}).get(field) or []:
            # The public info endpoint resolves to the current document URL.
            for key, label in (("uuidEdicte", "Edicte"), ("uuidDiligencia", "Diligència"),
                               ("uuidDocument", "Document"), ("uuid", "Adjunt")):
                uuid = doc.get(key)
                if uuid:
                    docs.append({"titulo": label, "url": _api_url(f"documents/{uuid}/info", ens=ENS_ID)})
    unique_docs = {d["url"]: d for d in docs}
    detail_url = "https://tauler.seu-e.cat/detall?" + urlencode({"idEns": ENS_ID, "idEdicte": notice_id})
    return {
        "id": f"tauler-bordils-{notice_id}",
        "fuente": "tauler_seu_e_cat",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": detail_url,
        "url_detalle": detail_url,
        "url_evidencia": _api_url(f"edictes/{notice_id}/evidencia", ens=ENS_ID),
        "titulo": str(item.get("titol") or (detail or {}).get("titol") or "").strip(),
        "descripcion": str(item.get("descripcio") or (detail or {}).get("descripcio") or "").strip(),
        "fecha_publicacion": _date(item.get("data_publicacio") or (detail or {}).get("data_publicacio")),
        "fecha_fin": _date(item.get("data_retirada") or (detail or {}).get("data_retirada")),
        "fecha_retirada": _date(item.get("data_retirada") or (detail or {}).get("data_retirada")),
        "categoria": " | ".join(categories) or None,
        "procedimiento": None,
        "expediente": None,
        "documentos": list(unique_docs.values()),
        "adjuntos": list(unique_docs.values()),
        "estado_tablero": ", ".join(item.get("tags") or (detail or {}).get("tags") or []) or None,
    }


def _date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def collect_notices(
    fetch_json: Callable[..., dict] = _request_json,
    *, page_size: int = PAGE_SIZE,
    detail_workers: int = 12,
    fetch_text: Callable[[str], str] = _request_text,
) -> BoardResult:
    """Read every page (including the public historic archive) without filters."""
    page = 0
    total_pages: int | None = None
    pages_seen: set[int] = set()
    by_id: dict[str, dict[str, Any]] = {}
    original_items: dict[str, dict[str, Any]] = {}
    truncated = False
    while page not in pages_seen and len(pages_seen) < MAX_PAGES:
        pages_seen.add(page)
        url = _api_url("edictes", page=page, size=page_size,
                       sort="dataPublicacioEfectiva,desc", ens=ENS_ID, locale="CA")
        try:
            payload = fetch_json(url)
        except Exception:
            truncated = True
            break
        records = payload.get("edictes")
        if not isinstance(records, list):
            truncated = True
            break
        if total_pages is None:
            total_pages = int(payload.get("totalPages") or 1)
        for item in records:
            try:
                notice = parse_notice(item)
            except (TypeError, ValueError):
                truncated = True
                continue
            by_id.setdefault(notice["id"], notice)
            original_items.setdefault(notice["documento_id"], item)
        if not records or page + 1 >= total_pages:
            break
        page += 1
    else:
        truncated = True
    if total_pages is not None and len(pages_seen) < total_pages:
        truncated = True

    # Details expose the public edict and diligence attachments. A failed detail
    # request leaves the indexed notice in place and marks the capture partial.
    originals = {notice["documento_id"]: notice for notice in by_id.values()}

    def detail_request(notice_id: str) -> tuple[str, dict | None, dict[str, str] | None]:
        url = _api_url(f"edictes/{notice_id}", ens=ENS_ID, locale="CA")
        try:
            detail = fetch_json(url)
        except Exception:
            return notice_id, None, None
        evidence_url = _api_url(f"edictes/{notice_id}/evidencia", ens=ENS_ID)
        try:
            evidence = parse_evidence(fetch_text(evidence_url))
        except Exception:
            evidence = None
        return notice_id, detail, evidence

    with ThreadPoolExecutor(max_workers=detail_workers) as pool:
        futures = [pool.submit(detail_request, n["documento_id"]) for n in by_id.values()]
        for future in as_completed(futures):
            notice_id, detail, evidence = future.result()
            if detail is None:
                truncated = True
                continue
            if evidence is None:
                truncated = True
            item = originals.get(notice_id)
            if item:
                item.update(parse_notice(original_items[notice_id], detail))
                if evidence:
                    item["expediente"] = evidence.get("EXPEDIENTE")
                    item["archivo"] = evidence.get("FITXER")
    return BoardResult(board_url=BOARD_URL, anuncios=list(by_id.values()),
                       clicks=len(pages_seen), truncated=truncated)


def parse_planning_page(html: str) -> list[dict[str, Any]]:
    """Parse planning document links from Bordils' municipal planning page."""
    soup = BeautifulSoup(html, "html.parser")
    out: dict[str, dict[str, Any]] = {}
    for a in soup.select("a[href]"):
        title = a.get_text(" ", strip=True)
        href = urljoin(PLANNING_URL, a.get("href", ""))
        key = title.casefold()
        if not title or not any(term in key for term in ("normes subsidiàries", "plànol", "plano", "modificació puntual")):
            continue
        if ".pdf" not in href.casefold():
            continue
        if not href.startswith(("https://www.bordils.cat/", "https://seu-e.cat/", "https://docs.hoobaweb.com/")):
            continue
        identity = href.split("#", 1)[0]
        out.setdefault(identity, {
            "id": "bordils-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Bordils", "codigo_ine": "17025", "titulo": title,
            "tipo": "planeamiento_urbanistico", "fase": None, "fecha": None,
            "fecha_publicacion": None, "fecha_aprob": None, "url": PLANNING_URL,
            "url_documento": identity, "source": "ayuntamiento",
            "origen": "planejament_municipal", "descripcion": None,
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría asociada en el inventario municipal.",
        })
    # Capture listed amendments that are described as sections rather than links.
    text = " ".join(soup.stripped_strings)
    for title in ("Modificació puntual de les normes subsidiàries de Bordils 1/2022",
                  "Modificació puntual de les normes subsidiàries de Bordils 1/2025"):
        if title.casefold() in text.casefold() and not any(title.casefold() in r["titulo"].casefold() for r in out.values()):
            identity = PLANNING_URL + "#" + title
            out[identity] = {
                "id": "bordils-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
                "municipio": "Bordils", "codigo_ine": "17025", "titulo": title,
                "tipo": "planeamiento_urbanistico", "fase": None, "fecha": None,
                "fecha_publicacion": None, "fecha_aprob": None, "url": PLANNING_URL,
                "url_documento": PLANNING_URL, "source": "ayuntamiento",
                "origen": "planejament_municipal", "descripcion": None,
                "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
                "geometry_status": "Document listed on the municipal planning inventory.",
            }
    if not out:
        raise ValueError("Bordils planning inventory no longer exposes planning documents")
    return list(out.values())


class BordilsAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.bordils.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # board_url is the official municipal e-Tauler link configured in manifest.
        return collect_notices()

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30,
                               headers={"User-Agent": "homes-municipio-bordils/1.0"})
        response.raise_for_status()
        return self._write(out_jsonl, parse_planning_page(response.text))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Licencias disabled for this adapter"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
