"""Public AOC e-Tauler capture for Sant Cugat Sesgarrigues."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from threading import local
import time
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "820680001"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=820680001"
API_ROOT = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 100
MAX_PAGES = 100
USER_AGENT = "homes-municipio-sant-cugat-sesgarrigues/1.0"
PLANNING_SOURCE = (
    "https://www.santcugatsesgarrigues.cat/ajuntament/163-informacio-oficial/"
    "aprovacio-dinstruments-de-planejament-urbanistic"
)
MONTHS_CA = {
    name: index for index, name in enumerate(
        ("gener febrer març abril maig juny juliol agost setembre octubre novembre desembre").split(), 1
    )
}


def _iso_date(value: Any) -> str | None:
    """Normalize only dates explicitly supplied by e-Tauler."""
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _source_url(board_url: str, notice_id: str) -> str:
    parsed = urlparse(board_url)
    if parsed.scheme != "https" or parsed.hostname not in {"tauler.seu-e.cat", "tauler.seu.cat"}:
        raise ValueError(f"Unexpected e-Tauler board URL: {board_url}")
    return f"https://tauler.seu-e.cat/detall?ens={ENS_ID}&idEdicte={notice_id}"


def parse_notice(listing: dict[str, Any], detail: dict[str, Any] | None = None,
                 evidence: str | None = None) -> dict[str, Any]:
    """Map one unfiltered e-Tauler record to the shared announcement shape."""
    detail = detail or {}
    notice_id = str(listing.get("id_edicte") or detail.get("id_edicte") or "").strip()
    title = str(detail.get("titol") or listing.get("titol") or "").strip()
    if not notice_id or not title:
        raise ValueError("e-Tauler record is missing id_edicte or titol")

    classifications = detail.get("classificacions") or listing.get("classificacions") or []
    if not isinstance(classifications, list):
        classifications = []
    categories = []
    procedures = []
    for item in classifications:
        if not isinstance(item, dict):
            continue
        concept = str(item.get("concepte") or "").strip()
        category = str(item.get("categoria") or "").strip()
        subcategory = str(item.get("subcategoria") or "").strip()
        if category:
            categories.append(category)
        procedure = " / ".join(part for part in (concept, category, subcategory) if part)
        if procedure:
            procedures.append(procedure)

    attachments: list[dict[str, Any]] = []
    for doc in detail.get("documents") or []:
        if not isinstance(doc, dict):
            continue
        uuid = doc.get("uuidEdicte")
        if uuid:
            attachments.append({
                "titulo": "Documento publicado",
                "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
                "tipo": "documento_principal",
            })
    for item in detail.get("adjunts") or []:
        if not isinstance(item, dict):
            continue
        uuid = item.get("uuid") or item.get("uuidDocument") or item.get("uuidAdjunt")
        if uuid:
            attachments.append({
                "titulo": str(item.get("nom") or item.get("titol") or "Adjunto"),
                "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
                "tipo": "adjunto",
            })

    expediente = None
    filename = None
    if evidence:
        try:
            root = ET.fromstring(evidence)
            for param in root.iter():
                if param.tag.rsplit("}", 1)[-1] != "Parametre":
                    continue
                name = (param.attrib.get("nom") or "").upper()
                value = (param.text or "").strip()
                if name == "EXPEDIENT" and value:
                    expediente = value
                elif name == "FITXER" and value:
                    filename = value
        except ET.ParseError:
            pass

    description = detail.get("descripcio") or listing.get("descripcio")
    return {
        "id": f"etauler-{ENS_ID}-{notice_id}",
        "fuente": "aoc_etauler",
        "sede": ENS_ID,
        "documento_id": notice_id,
        "url": _source_url(BOARD_URL, notice_id),
        "titulo": title,
        "descripcion": str(description).strip() if description else None,
        "fecha_publicacion": _iso_date(detail.get("data_publicacio") or listing.get("data_publicacio")),
        "fecha_fin": _iso_date(detail.get("data_retirada") or listing.get("data_retirada")),
        "expediente": expediente,
        "archivo": filename,
        "categoria": "; ".join(dict.fromkeys(categories)) or None,
        "procedimiento": "; ".join(dict.fromkeys(procedures)) or None,
        "clasificaciones_originales": classifications,
        "estado_original": listing.get("tags") or detail.get("tags") or [],
        "adjuntos": attachments,
    }


def _catalan_date(text: str) -> str | None:
    match = re.search(r"\b(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})\b", text.lower())
    if not match or match.group(2) not in MONTHS_CA:
        return None
    try:
        return date(int(match.group(3)), MONTHS_CA[match.group(2)], int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_planning_index(html: str) -> list[dict[str, str]]:
    """Return the linked records in the municipality's dedicated planning index."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict[str, str]] = {}
    for anchor in soup.select(".articlelist li.article-item a[href]"):
        title = anchor.get_text(" ", strip=True)
        url = anchor.get("href", "").strip()
        parsed = urlparse(url)
        if (not title or parsed.scheme != "https" or
                parsed.hostname != "www.santcugatsesgarrigues.cat" or
                not parsed.path.startswith("/ajuntament/163-informacio-oficial/aprovacio-dinstruments-de-planejament-urbanistic/")):
            continue
        records.setdefault(url, {"titulo": title, "url": url})
    if not records:
        raise ValueError("Municipal planning index no longer contains linked planning records")
    return list(records.values())


def parse_planning_detail(html: str, url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.select_one("h1")
    if not heading:
        raise ValueError(f"Planning record has no title: {url}")
    title = heading.get_text(" ", strip=True)
    # The source puts substantive narrative in the same module as the project
    # links. Do not treat the page's CMS update timestamp as an approval date.
    content = soup.select_one("#readspeakerPage") or soup.select_one(".dinamic")
    description = content.get_text(" ", strip=True) if content else ""
    date_text = description or soup.get_text(" ", strip=True)
    date_value = _catalan_date(date_text)
    upper = date_text.lower()
    if "aprovat inicialment" in upper or "aprovar inicialment" in upper or "aprovació inicial" in upper:
        phase = "aprobación inicial"
    elif "aprovat definitivament" in upper or "aprovar definitivament" in upper or "aprovació definitiva" in upper:
        phase = "aprobación definitiva"
    elif "aprovació" in upper or "aprovada" in upper:
        phase = "aprobación"
    else:
        phase = None

    documents: list[dict[str, str]] = []
    doc_area = soup.select_one("#page-documents")
    if doc_area:
        for anchor in doc_area.select("a[href]"):
            href = anchor.get("href", "").strip()
            absolute = requests.compat.urljoin(url, href)
            parsed = urlparse(absolute)
            if parsed.scheme == "https" and parsed.hostname == "www.santcugatsesgarrigues.cat":
                documents.append({"titulo": anchor.get_text(" ", strip=True) or "Documento", "url": absolute})
    unique_docs = list({doc["url"]: doc for doc in documents}.values())
    if "poum" in title.lower():
        kind = "modificacion_poum" if "modific" in title.lower() else "planeamiento_urbanistico"
    elif "expropi" in title.lower():
        kind = "expropiacion"
    elif "pla parcial" in title.lower() or "sud" in title.lower():
        kind = "planeamiento_urbanistico"
    else:
        kind = "planeamiento_urbanistico"
    identifier = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return {
        "id": f"sant-cugat-sesgarrigues-proy-{identifier}",
        "municipio": "Sant Cugat Sesgarrigues",
        "codigo_ine": "08206",
        "titulo": title,
        "tipo": kind,
        "fase": phase,
        "fecha": date_value,
        "fecha_publicacion": None,
        "fecha_aprob": date_value if phase else None,
        "url": url,
        "url_documento": unique_docs[0]["url"] if unique_docs else None,
        "documentos": unique_docs,
        "descripcion": description or None,
        "source": "ayuntamiento",
        "origen": "planejament_municipal",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se publican geometrías o coordenadas verificables en esta fuente",
    }


class SantCugatSesgarriguesAdapter(AyuntamientoAdapter):
    """Reads all exposed e-Tauler pages, retaining historic and active notices."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.santcugatsesgarrigues.cat")
        self.ens_id = str(self.config.get("id_ens") or ENS_ID)
        self.locale = str(self.config.get("locale") or "ca")
        self.user_agent = str(self.config.get("user_agent") or USER_AGENT)
        self._thread_sessions = local()

    def _session(self) -> requests.Session:
        session = getattr(self._thread_sessions, "session", None)
        if session is None:
            session = requests.Session()
            self._thread_sessions.session = session
        return session

    def _json(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = self._session().get(
                    url, params=params, timeout=30,
                    headers={"User-Agent": self.user_agent, "Accept": "application/json"},
                )
                response.raise_for_status()
                value = response.json()
                if not isinstance(value, dict):
                    raise ValueError(f"Expected a JSON object from {response.url}")
                return value
            except Exception as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(0.25 * (attempt + 1))
        assert last_error is not None
        raise last_error

    def _text(self, url: str) -> str:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = self._session().get(
                    url, timeout=30,
                    headers={"User-Agent": self.user_agent, "Accept": "application/xml,text/xml,*/*"},
                )
                response.raise_for_status()
                return response.text
            except Exception as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(0.25 * (attempt + 1))
        assert last_error is not None
        raise last_error

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname not in {"tauler.seu-e.cat", "tauler.seu.cat"}:
            raise ValueError(f"Unexpected e-Tauler board URL: {board_url}")

        page_results: list[dict[str, Any]] = []
        page_count: int | None = None
        truncated = False
        seen_pages: set[tuple[int, tuple[str, ...]]] = set()
        for page in range(MAX_PAGES):
            params = {
                "page": page, "size": PAGE_SIZE,
                "sort": "dataPublicacioEfectiva,desc",
                "ens": self.ens_id, "locale": self.locale,
            }
            try:
                result = self._json(f"{API_ROOT}/edictes", params)
            except Exception:
                truncated = True
                break
            records = result.get("edictes")
            if not isinstance(records, list):
                truncated = True
                break
            current = result.get("currentPage")
            total_pages = result.get("totalPages")
            if not isinstance(current, int) or current != page or not isinstance(total_pages, int):
                truncated = True
                break
            key = (page, tuple(str(row.get("id_edicte", "")) for row in records if isinstance(row, dict)))
            if key in seen_pages:
                truncated = True
                break
            seen_pages.add(key)
            page_results.extend(row for row in records if isinstance(row, dict))
            page_count = total_pages
            if total_pages > MAX_PAGES:
                truncated = True
                break
            if page + 1 >= total_pages:
                break
        else:
            truncated = True

        if page_count is None:
            return BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
        if len(seen_pages) < page_count:
            truncated = True

        # A page may be repeated across an API boundary. Preserve the first copy.
        listings: dict[str, dict[str, Any]] = {}
        for record in page_results:
            notice_id = str(record.get("id_edicte") or "").strip()
            if notice_id:
                listings.setdefault(notice_id, record)

        def enrich(item: tuple[str, dict[str, Any]]) -> tuple[dict[str, Any] | None, bool]:
            notice_id, listing = item
            detail_url = f"{API_ROOT}/edictes/{notice_id}"
            params = {"ens": self.ens_id, "locale": self.locale}
            detail: dict[str, Any] = {}
            evidence_text: str | None = None
            failed = False
            try:
                detail = self._json(detail_url, params)
            except Exception:
                failed = True
            try:
                evidence_text = self._text(f"{API_ROOT}/edictes/{notice_id}/evidencia?ens={self.ens_id}")
            except Exception:
                # The public listing and detail remain useful, but evidence may
                # be unavailable for an archived or newly published item.
                failed = True
            try:
                return parse_notice(listing, detail, evidence_text), failed
            except (TypeError, ValueError):
                return None, True

        notices: list[dict[str, Any]] = []
        # A small fixed pool keeps the board capture practical while remaining
        # read-only and bounded. executor.map preserves the source ordering.
        with ThreadPoolExecutor(max_workers=8) as pool:
            for notice, failed in pool.map(enrich, listings.items()):
                truncated = truncated or failed
                if notice is not None:
                    notices.append(notice)

        return BoardResult(
            board_url=board_url,
            anuncios=notices,
            clicks=max(0, len(seen_pages) - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write_projects(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_SOURCE, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        index_html = self._text(PLANNING_SOURCE)
        records = parse_planning_index(index_html)
        rows = []
        for record in records:
            detail_html = self._text(record["url"])
            row = parse_planning_detail(detail_html, record["url"])
            # Keep the index title, which is the municipality's published label.
            row["titulo"] = record["titulo"]
            rows.append(row)
        return self._write_projects(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

