"""Public notice capture for Calldetenes (AOC e-Tauler and municipal archive)."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE = "08037"
PROVINCE = "Barcelona"
REGION = "catalunya"
MUNICIPALITY = "Calldetenes"
BOARD = "https://tauler.seu-e.cat/inici?idEns=803700000"
API = "https://tauler.seu-e.cat/api"
ARCHIVE = "https://www.calldetenes.cat/ajuntament/18-tauler-danuncis/"
PLANNING = "https://www.calldetenes.cat/ajuntament/normativa/normativa-urbanistica-poum/"
USER_AGENT = "homes-municipio-calldetenes/1.0"
PAGE_SIZE = 10
MAX_PAGES = 1000


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    from datetime import datetime
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _norm(text: str) -> str:
    value = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value).split())


def _get_json(session: requests.Session, url: str) -> dict[str, Any]:
    response = session.get(url, timeout=35)
    response.raise_for_status()
    value = response.json()
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value


def _classifications(values: list[dict[str, Any]]) -> dict[str, str]:
    """Keep the source labels verbatim, without mapping them to editorial classes."""
    result: dict[str, str] = {}
    for row in values:
        concept = str(row.get("concepte") or "").strip()
        labels = [str(row.get(k)).strip() for k in ("categoria", "subcategoria") if row.get(k)]
        if concept and labels:
            result[concept] = " / ".join(labels)
    return result


def _detail_fields(session: requests.Session, item: dict[str, Any], ens: str) -> dict[str, Any]:
    notice_id = str(item.get("id_edicte") or "")
    if not notice_id:
        raise ValueError("e-Tauler record has no id_edicte")
    detail_url = f"{API}/edictes/{notice_id}?ens={ens}&locale=ca"
    detail: dict[str, Any] = {}
    detail_unavailable: str | None = None
    try:
        detail = _get_json(session, detail_url)
    except requests.HTTPError as exc:
        # Retired notices can disappear from the public detail view while their
        # signed publication evidence remains available from the same AOC service.
        detail_unavailable = f"HTTP {exc.response.status_code}" if exc.response is not None else "unavailable"
    files: list[dict[str, str]] = []
    for doc in detail.get("adjunts", []) or []:
        uuid = str(doc.get("uuidDocument") or "")
        if not uuid:
            continue
        info_url = f"{API}/documents/{uuid}/info?ens={ens}"
        try:
            info = _get_json(session, info_url)
            if info.get("url"):
                files.append({"url": str(info["url"]), "titulo": str(doc.get("nom") or doc.get("titol") or "")})
        except Exception:
            # A missing attachment URL is a partial capture, signalled by caller.
            raise
    evidence_url = f"{API}/edictes/{notice_id}/evidencia?ens={ens}"
    evidence = session.get(evidence_url, timeout=35)
    evidence.raise_for_status()
    root = ET.fromstring(evidence.content)
    params = {node.attrib.get("nom", ""): (node.text or "").strip()
              for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "Parametre"}
    if params.get("FITXER") and not files:
        # Evidence attests to a file, but the API may not expose it as a downloadable attachment.
        files.append({"titulo": params["FITXER"], "url": evidence_url})
    return {
        "expediente": params.get("EXPEDIENT") or None,
        "archivo": params.get("FITXER") or None,
        "adjuntos": files,
        "url_evidencia": evidence_url,
        "url_detalle": f"https://tauler.seu-e.cat/detall?idEns={ens}&idEdicte={notice_id}",
        "detalle_no_disponible": detail_unavailable,
    }


def parse_etauler_record(item: dict[str, Any], metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    """Convert one public e-Tauler list record to the capture schema."""
    notice_id = str(item.get("id_edicte") or "")
    if not notice_id:
        raise ValueError("Missing e-Tauler notice id")
    classifications = item.get("classificacions") or []
    source_url = f"https://tauler.seu-e.cat/detall?idEns=803700000&idEdicte={notice_id}"
    return {
        "id": f"calldetenes-etauler-{notice_id}",
        "origen": "aoc_etauler",
        "documento_id": notice_id,
        "url": source_url,
        "url_fuente": BOARD,
        "titulo": str(item.get("titol") or "").strip(),
        "descripcion": str(item.get("descripcio") or "").strip() or None,
        "fecha_publicacion": _iso(item.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada")),
        "categoria": _classifications(classifications),
        "clasificaciones_originales": classifications,
        "estado_fuente": list(item.get("tags") or []),
        **(metadata or {}),
    }


class _ArchiveParser(HTMLParser):
    """Kept for deterministic basic test fixtures; production parsing uses BS4."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._parts = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href:
            self.links.append((" ".join("".join(self._parts).split()), self._href))
            self._href = None


def parse_archive_page(source_html: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(source_html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor.get("href", ""))
        title = anchor.get_text(" ", strip=True)
        if not title or not href.startswith("https://www.calldetenes.cat/ajuntament/18-tauler-danuncis/"):
            continue
        if not href.split("?", 1)[0].endswith(".html"):
            continue
        key = hashlib.sha256(href.split("?", 1)[0].encode()).hexdigest()[:20]
        rows.setdefault(key, {
            "id": f"calldetenes-municipal-archive-{key}",
            "origen": "municipal_archive",
            "documento_id": None,
            "url": href.split("?", 1)[0],
            "url_fuente": page_url,
            "titulo": title,
            "descripcion": None,
            "fecha_publicacion": None,
            "fecha_fin": None,
            "categoria": None,
            "adjuntos": [],
        })
    return list(rows.values())


def _archive_detail(session: requests.Session, record: dict[str, Any]) -> dict[str, Any]:
    response = session.get(record["url"], timeout=35)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    content = soup.select_one("#readspeakerPage") or soup.select_one(".article.responsiveHeight") or soup.select_one("main") or soup
    description = content.get_text(" ", strip=True)
    description = re.split(r"\s+Facebook\s+X\s+", description, maxsplit=1)[0].strip()
    doc_links: list[dict[str, str]] = []
    for anchor in soup.select("a[href]"):
        href = urljoin(record["url"], anchor["href"])
        if ".pdf" in href.lower() or "/media/" in href.lower() or "/documents/" in href.lower():
            doc_links.append({"titulo": anchor.get_text(" ", strip=True), "url": href})
    record["descripcion"] = description or None
    record["adjuntos"] = doc_links
    return record


def _fetch_aoc(session: requests.Session, ens: str, *, enrich: bool = True) -> tuple[list[dict[str, Any]], int, bool]:
    raw_rows: dict[str, dict[str, Any]] = {}
    first_url = f"{API}/edictes?page=0&ens={ens}&locale=ca"
    first = _get_json(session, first_url)
    total = int(first.get("totalEdictes") or 0)
    if total < 0:
        raise ValueError("Negative e-Tauler total")
    expected_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    pages = min(expected_pages, MAX_PAGES)
    truncated = expected_pages > MAX_PAGES
    for page in range(pages):
        try:
            data = first if page == 0 else _get_json(session, f"{API}/edictes?page={page}&ens={ens}&locale=ca")
        except Exception:
            truncated = True
            break
        items = data.get("edictes")
        if not isinstance(items, list):
            return list(rows.values()), page, True
        if page < expected_pages - 1 and not items:
            return list(rows.values()), page + 1, True
        for item in items:
            if not isinstance(item, dict) or not item.get("id_edicte"):
                truncated = True
                continue
            key = str(item["id_edicte"])
            if key in raw_rows:
                continue
            raw_rows[key] = item
    rows: dict[str, dict[str, Any]] = {}
    if enrich:
        # Per-notice metadata is held by separate official detail endpoints. Bound
        # concurrency so the full public archive remains practical to refresh.
        def enrich_one(item: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
            client = requests.Session()
            client.headers.update({"User-Agent": USER_AGENT})
            try:
                return str(item["id_edicte"]), _detail_fields(client, item, ens)
            except Exception:
                return str(item["id_edicte"]), None

        metadata: dict[str, dict[str, Any] | None] = {}
        with ThreadPoolExecutor(max_workers=10) as pool:
            futures = [pool.submit(enrich_one, item) for item in raw_rows.values()]
            for future in as_completed(futures):
                key, value = future.result()
                metadata[key] = value
        for key, item in raw_rows.items():
            meta = metadata.get(key)
            if meta is None:
                truncated = True
                meta = {"metadata_error": "detail/evidence/attachment endpoint failed"}
            rows[key] = parse_etauler_record(item, meta)
    else:
        rows = {key: parse_etauler_record(item) for key, item in raw_rows.items()}
    if len(rows) < total:
        truncated = True
    return list(rows.values()), pages, truncated


def _fetch_archive(session: requests.Session) -> tuple[list[dict[str, Any]], int, bool]:
    rows: dict[str, dict[str, Any]] = {}
    seen_page_keys: set[str] = set()
    page = 1
    truncated = False
    while page <= MAX_PAGES:
        page_url = ARCHIVE if page == 1 else f"{ARCHIVE}?pag={page}"
        response = session.get(page_url, timeout=35)
        response.raise_for_status()
        page_rows = parse_archive_page(response.text, page_url)
        page_key = hashlib.sha256("|".join(row["id"] for row in page_rows).encode()).hexdigest()
        if page_key in seen_page_keys:
            truncated = True
            break
        seen_page_keys.add(page_key)
        for row in page_rows:
            rows.setdefault(row["id"], row)
        soup = BeautifulSoup(response.text, "html.parser")
        next_exists = any(a.get_text(" ", strip=True) in {str(page + 1), "Següent", "Següent »"}
                          and a.get("href") for a in soup.select("a[href]"))
        if not next_exists:
            # The municipality publishes numbered pages; absence of the next link is its terminal signal.
            break
        page += 1
    else:
        truncated = True
    for row in rows.values():
        try:
            _archive_detail(session, row)
        except Exception:
            truncated = True
            row["metadata_error"] = "municipal archive detail page failed"
    return list(rows.values()), min(page, MAX_PAGES), truncated


def _merge_sources(aoc: list[dict[str, Any]], archive: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output = list(aoc)
    by_title_date: dict[tuple[str, str | None], dict[str, Any]] = {
        (_norm(row.get("titulo", "")), row.get("fecha_publicacion")): row for row in output
    }
    for row in archive:
        match = by_title_date.get((_norm(row.get("titulo", "")), None))
        if match is not None:
            match["fuentes_adicionales"] = sorted(set(match.get("fuentes_adicionales", []) + [row["url_fuente"], row["url"]]))
            match["adjuntos"] = list({doc["url"]: doc for doc in match.get("adjuntos", []) + row.get("adjuntos", []) if doc.get("url")}.values())
            if not match.get("descripcion") and row.get("descripcion"):
                match["descripcion"] = row["descripcion"]
        else:
            output.append(row)
            by_title_date[(_norm(row.get("titulo", "")), None)] = row
    return output


class CalldetenesAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.calldetenes.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        ens = "803700000"
        try:
            aoc, aoc_pages, aoc_partial = _fetch_aoc(session, ens)
        except Exception:
            aoc, aoc_pages, aoc_partial = [], 0, True
        try:
            archive, archive_pages, archive_partial = _fetch_archive(session)
        except Exception:
            archive, archive_pages, archive_partial = [], 0, True
        rows = _merge_sources(aoc, archive)
        return BoardResult(board_url=board_url, anuncios=rows,
                           clicks=aoc_pages + archive_pages,
                           truncated=aoc_partial or archive_partial)

    @staticmethod
    def parse_projects(source_html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(source_html, "html.parser")
        titles = [a.get_text(" ", strip=True) for a in soup.select("a[href]")
                  if "/aprovacio-inicial-poum.html" in a.get("href", "")]
        documents = [{"titulo": a.get_text(" ", strip=True), "url": urljoin(PLANNING, a["href"])}
                     for a in soup.select("a[href]")
                     if "/media/repository/documents_oficials/POUM/aprovacio_inicial_POUM/" in a.get("href", "")]
        if not titles or not documents:
            raise ValueError("Official Calldetenes POUM page no longer exposes the verified initial-approval plan")
        return [{
            "id": "calldetenes-plan-poum-inicial",
            "municipio": MUNICIPALITY,
            "codigo_ine": INE,
            "titulo": "Aprovació inicial del POUM de Calldetenes",
            "tipo": "POUM",
            "fase": "aprovació inicial",
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING,
            "url_documento": documents[0]["url"],
            "documentos": documents,
            "source": "ayuntamiento",
            "origen": "planejament_municipal",
            "descripcion": "Documentació oficial del POUM en fase d'aprovació inicial, publicada al web municipal.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se ha verificado geometría de proyectos a partir del inventario documental municipal.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING, timeout=35, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = self.parse_projects(response.text)
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
