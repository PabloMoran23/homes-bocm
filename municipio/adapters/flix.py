"""Flix official notice boards: Gestiona current board and AOC e-TAULER archive."""
from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qsl, urlencode, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ETAILER_BASE = "https://tauler.seu-e.cat"
ETAILER_LIST = f"{ETAILER_BASE}/api/edictes"
ETAILER_RSS = f"{ETAILER_BASE}/api/rss"
ETAILER_ENTITY = "4306070005"
ETAILER_DETAIL = f"{ETAILER_BASE}/detall"
ETAILER_MAX_PAGES = 100
USER_AGENT = "homes-municipio-flix/1.0"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
FLIX_WEB_LISTS = (
    ("https://www.flix.cat/ajuntament/informacio/tauler-danuncis/", "Tauler d'anuncis"),
    ("https://www.flix.cat/ajuntament/informacio/exposicio-publica/", "Exposició pública"),
    ("https://www.flix.cat/ajuntament/informacio/exposicio-publica-de-projectes/", "Exposició pública de projectes"),
    ("https://www.flix.cat/ajuntament/informacio/consultes-publiques-previes/", "Consultes públiques prèvies"),
    ("https://www.flix.cat/ajuntament/informacio/convocatories-de-seleccio-de-personal/", "Convocatòries de selecció de personal"),
    ("https://www.flix.cat/ajuntament/informacio/ajuts-i-subvencions/", "Ajuts i subvencions"),
)
WEB_USER_AGENT = "Mozilla/5.0 (compatible; homes-municipio-flix/1.0)"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    match = _DMY.fullmatch(text)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_etaluer_item(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one e-TAULER item, retaining only source-attested metadata."""
    detail = detail or {}
    raw_id = str(item.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not raw_id:
        raise ValueError("e-TAULER item has no id_edicte")
    title = str(item.get("titol") or detail.get("titol") or "").strip()
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    category = None
    procedure = None
    for row in classifications:
        if row.get("concepte") == "Matèries":
            category = row.get("categoria")
        elif row.get("concepte") == "Procedència":
            procedure = row.get("categoria")
    docs = detail.get("documents") or []
    attachments = []
    for doc in docs:
        for key in ("uuidEdicte", "uuidDiligencia"):
            value = doc.get(key)
            if value:
                attachments.append({
                    "id": value,
                    "url": f"{ETAILER_BASE}/api/documents/{value}/info?ens={ETAILER_ENTITY}",
                })
    for attachment in detail.get("adjunts") or []:
        attachment_id = attachment.get("uuidDocument") or attachment.get("id")
        if attachment_id:
            attachments.append({
                "id": str(attachment_id),
                "url": f"{ETAILER_BASE}/api/documents/{attachment_id}/info?ens={ETAILER_ENTITY}",
            })
    source_url = f"{ETAILER_DETAIL}?{urlencode({'idEns': ETAILER_ENTITY, 'idEdicte': raw_id})}"
    return {
        "id": f"etaluer-flix-{raw_id}",
        "fuente": "etaluer",
        "sede": ETAILER_BASE,
        "documento_id": raw_id,
        "url": source_url,
        "source_url": source_url,
        "titulo": title,
        "descripcion": item.get("descripcio") or detail.get("descripcio") or "",
        "fecha_publicacion": _iso(item.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada") or detail.get("data_retirada")),
        "expediente": raw_id,
        "categoria": category,
        "procedencia": procedure,
        "clasificaciones": classifications,
        "tags": item.get("tags") or detail.get("tags") or [],
        "adjuntos": attachments,
        "celdas": {},
    }


def parse_wordpress_list(page_html: str, page_url: str, category: str) -> list[dict[str, Any]]:
    """Parse all linked announcement headings from an official Flix list page."""
    soup = BeautifulSoup(page_html, "html.parser")
    content = soup.select_one(".post-content")
    if content is None:
        return []
    records: dict[str, dict[str, Any]] = {}
    for heading in content.select("h1, h2, h3, h4, h5, h6"):
        link = heading.find("a", href=True)
        title = heading.get_text(" ", strip=True)
        if link is None or not title:
            continue
        target = link["href"].strip()
        if not target.lower().startswith(("http://", "https://")):
            continue
        stable = hashlib.sha256(f"{page_url}|{target}".encode("utf-8")).hexdigest()[:20]
        is_document = bool(re.search(r"\.(pdf|docx?|xlsx?)(?:$|\?)", target, re.I))
        attachments = [{"url": target, "titulo": title}] if is_document else []
        records.setdefault(stable, {
            "id": f"flix-web-{stable}",
            "fuente": "flix_web",
            "sede": "www.flix.cat",
            "documento_id": stable,
            "url": target,
            "source_url": page_url,
            "titulo": title,
            "descripcion": "",
            "fecha_publicacion": None,
            "fecha_fin": None,
            "categoria": category,
            "procedencia": None,
            "adjuntos": attachments,
            "celdas": {},
        })
    return list(records.values())


def read_wordpress_lists() -> tuple[list[dict[str, Any]], int, bool]:
    """Read official municipal announcement and exposure-page archives."""
    rows: dict[str, dict[str, Any]] = {}
    visited = 0
    truncated = False
    for page_url, category in FLIX_WEB_LISTS:
        try:
            response = requests.get(
                page_url, timeout=30,
                headers={"User-Agent": WEB_USER_AGENT, "Accept": "text/html"},
            )
            visited += 1
            if response.status_code != 200:
                truncated = True
                continue
            page_rows = parse_wordpress_list(response.text, page_url, category)
            if not page_rows and category != "Tauler d'anuncis":
                truncated = True
            for row in page_rows:
                rows.setdefault(row["id"], row)
        except Exception:
            truncated = True
    return list(rows.values()), visited, truncated


def deduplicate_union(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate by source identity/URL or identical dated publication."""
    union: list[dict[str, Any]] = []
    seen: set[tuple[str, ...]] = set()
    for record in records:
        keys = []
        if record.get("id"):
            keys.append(("id", str(record["id"])))
        if record.get("url"):
            keys.append(("url", str(record["url"])))
        if record.get("documento_id"):
            keys.append(("documento_id", str(record["documento_id"])))
        title = re.sub(r"[^a-z0-9]+", " ", str(record.get("titulo") or "").lower()).strip()
        date = record.get("fecha_publicacion")
        if title and date:
            keys.append(("title_date", title, str(date)))
        if any(key in seen for key in keys):
            continue
        union.append(record)
        seen.update(keys)
    return union


def read_etaluer(
    *,
    list_url: str = ETAILER_LIST,
    entity_id: str = ETAILER_ENTITY,
    fetch_json: Callable[[str], dict[str, Any]] | None = None,
    max_pages: int = ETAILER_MAX_PAGES,
    include_rss: bool = True,
) -> BoardResult:
    """Read every page and each item's public detail, including archived items."""
    concurrent_details = fetch_json is None

    if fetch_json is None:
        def fetch_json(url: str) -> dict[str, Any]:
            response = requests.get(
                url, timeout=30,
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            )
            response.raise_for_status()
            value = response.json()
            if not isinstance(value, dict):
                raise ValueError("e-TAULER returned a non-object response")
            return value

    rows: dict[str, dict[str, Any]] = {}
    seen_page_ids: set[tuple[str, ...]] = set()
    total: int | None = None
    truncated = False
    pages = 0
    def read_details(entries: list[tuple[dict[str, Any], str]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        def one(entry: tuple[dict[str, Any], str]) -> tuple[dict[str, Any], dict[str, Any]]:
            item, detail_url = entry
            try:
                return item, fetch_json(detail_url)
            except Exception:
                return item, {}

        if concurrent_details:
            with ThreadPoolExecutor(max_workers=8) as pool:
                return list(pool.map(one, entries))
        return [one(entry) for entry in entries]

    for page in range(1, max_pages + 1):
        url = f"{list_url}?{urlencode({'page': page, 'ens': entity_id, 'locale': 'ca'})}"
        try:
            result = fetch_json(url)
        except Exception:
            truncated = True
            break
        items = result.get("edictes")
        if not isinstance(items, list):
            truncated = True
            break
        if total is None:
            try:
                total = int(result["totalEdictes"])
            except (KeyError, TypeError, ValueError):
                truncated = True
                break
        pages += 1
        page_ids = tuple(str(row.get("id_edicte") or "") for row in items)
        if not items or page_ids in seen_page_ids:
            truncated = len(rows) < total
            break
        seen_page_ids.add(page_ids)
        detail_requests = []
        for item in items:
            record_id = str(item.get("id_edicte") or "").strip()
            if not record_id:
                truncated = True
                continue
            detail_url = f"{list_url}/{record_id}?{urlencode({'ens': entity_id, 'locale': 'ca'})}"
            detail_requests.append((item, detail_url))
        for item, detail in read_details(detail_requests):
            if not detail:
                truncated = True
            try:
                record = parse_etaluer_item(item, detail)
            except ValueError:
                truncated = True
                continue
            rows.setdefault(record["id"], record)
        if len(rows) >= total:
            break
    else:
        truncated = total is None or len(rows) < total
    if total is not None and len(rows) < total:
        truncated = True
    archive = BoardResult(
        board_url=f"https://tauler.seu-e.cat/inici?idEns={entity_id}",
        anuncios=list(rows.values()),
        clicks=max(pages - 1, 0),
        truncated=truncated,
    )
    if not include_rss:
        return archive

    # e-TAULER's API list is the searchable archive (historic notices); the
    # official RSS endpoint separately exposes notices still in exhibition.
    active, rss_truncated, rss_pages = _read_active_rss(
        entity_id=entity_id,
        fetch_json=fetch_json,
        concurrent_details=concurrent_details,
    )
    union = {row["id"]: row for row in archive.anuncios}
    for row in active:
        union.setdefault(row["id"], row)
    return BoardResult(
        board_url=archive.board_url,
        anuncios=list(union.values()),
        clicks=archive.clicks + max(rss_pages - 1, 0),
        truncated=archive.truncated or rss_truncated,
    )


def _read_active_rss(
    *,
    entity_id: str,
    fetch_json: Callable[[str], dict[str, Any]],
    concurrent_details: bool,
) -> tuple[list[dict[str, Any]], bool, int]:
    def fetch_xml(url: str) -> bytes:
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/xml, text/xml"})
        response.raise_for_status()
        return response.content

    records: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    expected: int | None = None
    page_number = 1
    while page_number <= 100:
        url = f"{ETAILER_RSS}?{urlencode({'ens': entity_id, 'locale': 'ca', 'page': page_number})}"
        try:
            xml = fetch_xml(url)
            root = ElementTree.fromstring(xml)
        except Exception:
            return list(records.values()), True, pages
        channel = root.find("channel")
        if channel is None:
            return list(records.values()), True, pages
        if expected is None:
            total_node = channel.find("{http://a9.com/-/spec/opensearch/1.1/}totalResults")
            try:
                expected = int(total_node.text if total_node is not None else "")
            except (TypeError, ValueError):
                return list(records.values()), True, pages
        pages += 1
        items = channel.findall("item")
        parsed: list[tuple[str, dict[str, Any]]] = []
        for node in items:
            link = node.findtext("link") or ""
            query = dict(parse_qsl(urlparse(link).query))
            notice_id = query.get("idEdicte")
            if not notice_id:
                truncated = True
                continue
            pubdate = node.findtext("{http://purl.org/dc/elements/1.1/}date") or ""
            item = {
                "id_edicte": notice_id,
                "titol": node.findtext("title") or "",
                "descripcio": node.findtext("description") or "",
                "data_publicacio": pubdate[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", pubdate) else "",
                "tags": ["ACTIU"],
            }
            parsed.append((notice_id, item))
        detail_urls = [
            (item, f"{ETAILER_LIST}/{notice_id}?{urlencode({'ens': entity_id, 'locale': 'ca'})}")
            for notice_id, item in parsed
        ]

        def one_detail(entry: tuple[dict[str, Any], str]) -> tuple[dict[str, Any], dict[str, Any]]:
            item, detail_url = entry
            try:
                return item, fetch_json(detail_url)
            except Exception:
                return item, {}

        if concurrent_details:
            with ThreadPoolExecutor(max_workers=8) as pool:
                detailed = list(pool.map(one_detail, detail_urls))
        else:
            detailed = [one_detail(entry) for entry in detail_urls]
        for item, detail in detailed:
            if not detail:
                truncated = True
            try:
                record = parse_etaluer_item(item, detail)
            except ValueError:
                truncated = True
                continue
            records.setdefault(record["id"], record)
        if len(records) >= expected:
            break
        if not items:
            break
        page_number += 1
    if expected is None or len(records) < expected:
        truncated = True
    return list(records.values()), truncated, pages


class FlixAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str = "flix", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        gestiona = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        etal_url = str(self.config.get("etailer_url") or ETAILER_LIST)
        entity_id = str(self.config.get("etailer_ens") or ETAILER_ENTITY)
        etal = read_etaluer(list_url=etal_url, entity_id=entity_id)
        web_rows, web_pages, web_truncated = read_wordpress_lists()
        union = deduplicate_union([*gestiona.anuncios, *etal.anuncios, *web_rows])
        return BoardResult(
            board_url=board_url,
            anuncios=union,
            clicks=gestiona.clicks + etal.clicks + max(web_pages - 1, 0),
            truncated=gestiona.truncated or etal.truncated or web_truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise RuntimeError("Flix licencias disabled: no verified public grant register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise RuntimeError("Flix licencias disabled: no verified public grant register")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise RuntimeError("Flix projects disabled: no verified reliable planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise RuntimeError("Flix projects disabled: no verified reliable planning feed")
