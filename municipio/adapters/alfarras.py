"""Public notice and planning-document reader for Ajuntament d'Alfarràs."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://ajuntamentalfarras.eadministracio.cat/board/"
ARCHIVE = "https://ajuntamentalfarras.cat/edictes-i-anuncis/"
PLANNING = "https://ajuntamentalfarras.cat/urbanisme/"
ETAULER_RSS = "https://tauler.seu-e.cat/api/rss?ens=2501380001&locale=ca&page={page}"
ETAULER_API = "https://tauler.seu-e.cat/api"
USER_AGENT = "homes-municipio-alfarras/1.0"
TIMEOUT = 30


def _http_text(url: str) -> str:
    response = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    if urlparse(response.url).hostname != urlparse(url).hostname:
        raise ValueError(f"Unexpected redirect for official source {url}")
    return response.text


def _http_json(url: str) -> dict[str, Any]:
    response = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    response.raise_for_status()
    if urlparse(response.url).hostname != urlparse(url).hostname:
        raise ValueError(f"Unexpected redirect for official source {url}")
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Unexpected JSON object from {url}")
    return payload


def _iso_dmy(value: str | None) -> str | None:
    if not value:
        return None
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_etauler_rss(xml: str) -> tuple[int, list[str]]:
    """Return the reported total and public notice IDs in one RSS page."""
    root = ElementTree.fromstring(xml)
    total_node = root.find(".//{http://a9.com/-/spec/opensearch/1.1/}totalResults")
    if total_node is None or root.find(".//channel") is None:
        raise ValueError("The e-TAULER RSS response does not confirm its result count")
    total = int(total_node.text or "0")
    ids: list[str] = []
    for item in root.findall(".//item"):
        link = item.findtext("link") or item.findtext("guid") or ""
        match = re.search(r"[?&]idEdicte=(\d+)", link)
        if match:
            ids.append(match.group(1))
    return total, ids


def read_etauler(fetch_text=_http_text, fetch_json=_http_json) -> tuple[list[dict[str, Any]], int, bool]:
    """Read the AOC e-TAULER RSS archive and available detail metadata."""
    records: dict[str, dict[str, Any]] = {}
    page = 1
    expected_total = None
    truncated = False
    pages = 0
    seen_ids: set[str] = set()
    while expected_total is None or len(records) < expected_total:
        feed_url = ETAULER_RSS.format(page=page)
        try:
            total, identifiers = parse_etauler_rss(fetch_text(feed_url))
        except Exception:
            truncated = True
            break
        pages += 1
        if expected_total is None:
            expected_total = total
        if not identifiers:
            if len(records) < expected_total:
                truncated = True
            break
        new_identifiers = [identifier for identifier in identifiers if identifier not in seen_ids]
        if not new_identifiers:
            truncated = True
            break
        seen_ids.update(new_identifiers)
        for identifier in new_identifiers:
            key = f"alfarras-etauler-{identifier}"
            if key in records:
                continue
            detail_url = f"https://tauler.seu-e.cat/detall?idEns=2501380001&idEdicte={identifier}"
            api_url = f"{ETAULER_API}/edictes/{identifier}?ens=2501380001&locale=ca"
            try:
                detail = fetch_json(api_url)
                classifications = detail.get("classificacions") or []
                category = "; ".join(
                    " / ".join(str(part) for part in (entry.get("concepte"), entry.get("categoria"), entry.get("subcategoria")) if part)
                    for entry in classifications
                )
                attachments = []
                for index, document in enumerate(detail.get("documents") or [], start=1):
                    document_id = document.get("uuidEdicte")
                    if not document_id:
                        continue
                    resolver = f"{ETAULER_API}/documents/{document_id}/info?ens=2501380001"
                    # The resolver is stable; its response supplies a short-lived download URL.
                    attachments.append({"titulo": f"Document {index}", "url": resolver, "documento_id": document_id})
                row = {
                    "id": key,
                    "fuente": "etauler_aoc",
                    "sede": "tauler.seu-e.cat",
                    "documento_id": identifier,
                    "url": detail_url,
                    "url_detalle_api": api_url,
                    "titulo": detail.get("titol") or identifier,
                    "descripcion": detail.get("descripcio"),
                    "categoria": category or None,
                    "fecha_publicacion": _iso_dmy(detail.get("data_publicacio")),
                    "fecha_fin": _iso_dmy(detail.get("data_retirada")),
                    "estado": detail.get("tags"),
                    "adjuntos": attachments,
                }
                records[key] = row
            except Exception:
                truncated = True
        if len(records) >= expected_total:
            break
        page += 1
        if page > 100:
            truncated = True
            break
    if expected_total is None:
        truncated = True
    return list(records.values()), pages, truncated


def parse_archive(html: str, page_url: str = ARCHIVE) -> list[dict[str, Any]]:
    """Parse every document linked from the town's dedicated Edictes archive."""
    soup = BeautifulSoup(html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for listing in soup.select(".znList"):
        for anchor in listing.select("a[href]"):
            document_url = urljoin(page_url, anchor["href"])
            parsed = urlparse(document_url)
            if parsed.hostname != "ajuntamentalfarras.cat" or not parsed.path.startswith("/wp-content/uploads/"):
                continue
            title = anchor.get_text(" ", strip=True)
            if not title:
                continue
            key = "alfarras-archive-" + hashlib.sha256(document_url.encode("utf-8")).hexdigest()[:20]
            rows.setdefault(key, {
                "id": key,
                "fuente": "archivo_municipal_alfarras",
                "sede": "ajuntamentalfarras.cat",
                "url": page_url,
                "url_documento": document_url,
                "titulo": title,
                "adjuntos": [{"titulo": title, "url": document_url}],
            })
    if not rows:
        raise ValueError("The Alfarràs official Edictes archive exposed no municipal document links")
    return list(rows.values())


def parse_planning(html: str, page_url: str = PLANNING) -> list[dict[str, Any]]:
    """Represent each named instrument and preserve its listed documents."""
    soup = BeautifulSoup(html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for listing in soup.select(".znList"):
        heading_node = listing.find_previous_sibling()
        heading = heading_node.get_text(" ", strip=True) if heading_node else ""
        date_match = re.search(r"Data de publicació\s+(\d{2})/(\d{2})/(\d{4})", heading, re.I)
        published = None
        if date_match:
            day, month, year = (int(part) for part in date_match.groups())
            try:
                published = date(year, month, day).isoformat()
            except ValueError:
                published = None
        instrument_title = re.sub(
            r"\s*\|?\s*\(?\s*Data de publicació\s+\d{2}/\d{2}/\d{4}\s*\)?",
            "", heading, flags=re.I,
        ).strip(" |()")
        documents = []
        for anchor in listing.select("a[href]"):
            document_url = urljoin(page_url, anchor["href"])
            parsed = urlparse(document_url)
            if parsed.hostname != "ajuntamentalfarras.cat" or not parsed.path.startswith("/wp-content/uploads/"):
                continue
            document_title = anchor.get_text(" ", strip=True)
            if not document_title:
                continue
            documents.append({"titulo": document_title, "url": document_url})
        if documents:
            title = instrument_title or documents[0]["titulo"]
            identity = "|".join(document["url"] for document in documents)
            key = "alfarras-plan-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
            rows.setdefault(key, {
                "id": key,
                "municipio": "Alfarràs",
                "codigo_ine": "25013",
                "titulo": title,
                "tipo": "documento de planeamiento urbanístico municipal",
                **({"fecha_publicacion": published} if published else {}),
                "url": page_url,
                "url_documento": documents[0]["url"] if len(documents) == 1 else None,
                "documentos": documents,
                "source": "ayuntamiento",
                "origen": "inventario_planeamiento_municipal",
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "No se verificó geometría asociada a estos documentos",
            })
    if not rows:
        raise ValueError("The Alfarràs urban-planning page exposed no municipal document links")
    return list(rows.values())


def _notice_key(row: dict[str, Any]) -> tuple[str, str] | None:
    title = row.get("descripcion") or row.get("titulo") or ""
    title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii").lower()
    title = re.sub(r"\b(publicacio|publicat|published)\b", " ", title)
    title = re.sub(r"[^a-z0-9]+", " ", title).strip()
    published = row.get("fecha_publicacion")
    return (title, str(published)) if title and published else None


def merge_notice_sources(sources: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Union source rows, merging exact same-title, same-publication duplicates."""
    merged: dict[str, dict[str, Any]] = {}
    by_notice: dict[tuple[str, str], str] = {}
    by_document: dict[str, str] = {}
    for source_rows in sources:
        for original in source_rows:
            row = dict(original)
            row.setdefault("origen_fuente", row.get("fuente"))
            identity = row.get("url_documento")
            key = _notice_key(row)
            existing_id = by_document.get(identity) if identity else None
            if existing_id is None and key:
                existing_id = by_notice.get(key)
            if existing_id is None:
                merged[row["id"]] = row
                if identity:
                    by_document[identity] = row["id"]
                if key:
                    by_notice[key] = row["id"]
                continue
            existing = merged[existing_id]
            existing.setdefault("mirror_ids", []).append(row["id"])
            existing.setdefault("mirror_urls", []).append(row.get("url"))
            existing.setdefault("mirror_sources", []).append(row.get("origen_fuente"))
            existing["mirror_ids"] = list(dict.fromkeys(existing["mirror_ids"]))
            existing["mirror_urls"] = list(dict.fromkeys(existing["mirror_urls"]))
            existing["mirror_sources"] = list(dict.fromkeys(existing["mirror_sources"]))
            for field in ("categoria", "procedimiento", "fecha_fin", "descripcion"):
                if not existing.get(field) and row.get(field):
                    existing[field] = row[field]
            if row.get("adjuntos"):
                existing["adjuntos"] = list({
                    (attachment.get("url"), attachment.get("documento_id")): attachment
                    for attachment in [*(existing.get("adjuntos") or []), *row["adjuntos"]]
                }.values())
            if identity:
                by_document[identity] = existing_id
    return list(merged.values())


class AlfarrasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ajuntamentalfarras.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the complete live Gestiona board with the municipal document archive."""
        source_rows: list[list[dict[str, Any]]] = []
        clicks = 0
        truncated = False
        errors: list[str] = []
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            source_rows.append(board.anuncios)
            clicks += board.clicks
            truncated = truncated or board.truncated
        except Exception as exc:  # an archive source can still supply usable records
            errors.append(f"Gestiona: {type(exc).__name__}: {exc}")
            truncated = True
        try:
            archive = parse_archive(_http_text(ARCHIVE))
            source_rows.append(archive)
        except Exception as exc:  # preserve any available board rows and flag the gap
            errors.append(f"archivo municipal: {type(exc).__name__}: {exc}")
            truncated = True
        etauler, etauler_pages, etauler_truncated = read_etauler()
        source_rows.append(etauler)
        clicks += max(etauler_pages - 1, 0)
        truncated = truncated or etauler_truncated
        announcements = merge_notice_sources(source_rows)
        if not announcements:
            raise RuntimeError("No se pudieron leer anuncios públicos: " + "; ".join(errors))
        return BoardResult(board_url=board_url, anuncios=announcements, clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_planning(_http_text(PLANNING))
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"disabled": True, "reason": "No se verificó un registro público fiable de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
