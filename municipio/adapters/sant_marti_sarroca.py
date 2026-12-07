"""Municipal readers for Sant Martí Sarroca's AOC e-Tauler."""
from __future__ import annotations

import hashlib
import html
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "822700000"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=822700000"
MUNICIPAL_LIST_URL = "https://www.santmartisarroca.cat/ajuntament/informacio-oficial/bans-i-avisos/"
API_ROOT = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 25
MAX_PAGES = 100
MAX_ARCHIVE_PAGES = 100
USER_AGENT = "homes-municipio-sant-marti-sarroca/1.0"


def _date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _get(url: str, *, data: bytes | None = None, timeout: float = 35) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json, application/xml, text/xml"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urlopen(request, timeout=timeout) as response:
        body = response.read(2_000_001)
    if len(body) > 2_000_000:
        raise ValueError(f"Response exceeded 2 MB: {url}")
    return body


def _get_html(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urlopen(request, timeout=35) as response:
        body = response.read(2_000_001)
        charset = response.headers.get_content_charset() or "utf-8"
    if len(body) > 2_000_000:
        raise ValueError(f"Response exceeded 2 MB: {url}")
    return body.decode(charset, "replace")


class _NoticeArchiveParser(HTMLParser):
    """Extract every article card and the archive pagination from Bans i avisos."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, Any]] = []
        self.pages: set[int] = set()
        self.card: dict[str, Any] | None = None
        self.capture: str | None = None
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key: value or "" for key, value in attrs}
        classes = attrs_dict.get("class", "").split()
        page_match = re.search(r"[?&]pag=(\d+)", attrs_dict.get("href", ""))
        if page_match:
            self.pages.add(int(page_match.group(1)))
        if tag == "li" and "article-item" in classes:
            self.card = {"titulo": "", "fecha_publicacion": None, "descripcion": None, "url": None}
        if self.card is None:
            return
        if tag == "a" and attrs_dict.get("href") and not self.card["url"]:
            self.card["url"] = attrs_dict["href"]
        if (tag == "p" and "subtitle" in classes) or (tag == "div" and "date" in classes) or (tag == "div" and "entradeta" in classes):
            self.capture = "titulo" if "subtitle" in classes else "fecha_publicacion" if "date" in classes else "descripcion"
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.capture and tag in ("p", "div"):
            value = " ".join("".join(self.parts).split())
            if self.card is not None and value:
                self.card[self.capture] = value
            self.capture = None
            self.parts = []
        if tag == "li" and self.card is not None:
            self.card["titulo"] = html.unescape(self.card["titulo"] or "").strip()
            if self.card["url"] and self.card["titulo"]:
                self.cards.append(self.card)
            self.card = None


class _ArticleDetailParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.content_depth = 0
        self.parts: list[str] = []
        self.links: list[dict[str, str]] = []
        self.current_link: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {key: value or "" for key, value in attrs}
        if a.get("id") == "readspeakerPage":
            self.content_depth = 1
        elif self.content_depth:
            self.content_depth += 1
        if self.content_depth and tag == "a" and a.get("href"):
            self.current_link = {"url": a["href"], "label": ""}

    def handle_data(self, data: str) -> None:
        if self.content_depth and data.strip():
            value = " ".join(data.split())
            self.parts.append(value)
            if self.current_link is not None:
                self.current_link["label"] += value

    def handle_endtag(self, tag: str) -> None:
        if self.current_link is not None and tag == "a":
            href = self.current_link["url"]
            if re.search(r"\.(pdf|docx?|xlsx?|odt|ods|jpg|jpeg|png)(?:[?#]|$)", href, re.I) or "/media/" in href:
                self.links.append(self.current_link)
            self.current_link = None
        if self.content_depth:
            self.content_depth -= 1


def _archive_page_url(page: int) -> str:
    return MUNICIPAL_LIST_URL if page == 1 else f"{MUNICIPAL_LIST_URL}?pag={page}"


def _parse_archive(html_page: str) -> tuple[list[dict[str, Any]], set[int]]:
    parser = _NoticeArchiveParser()
    parser.feed(html_page)
    for row in parser.cards:
        row["url"] = html.unescape(row["url"])
        row["fecha_publicacion"] = _date(row["fecha_publicacion"])
        row["descripcion"] = row["descripcion"] or None
    return parser.cards, parser.pages


def _archive_records() -> tuple[list[dict[str, Any]], int, int, bool]:
    """Read every exposed page and public article in the municipal Bans i avisos archive."""
    records: dict[str, dict[str, Any]] = {}
    first_html = _get_html(_archive_page_url(1))
    first_rows, discovered = _parse_archive(first_html)
    page_numbers = {1, *discovered}
    max_page = max(page_numbers, default=1)
    truncated = max_page > MAX_ARCHIVE_PAGES
    max_page = min(max_page, MAX_ARCHIVE_PAGES)
    pages_visited = 1
    for page in range(2, max_page + 1):
        try:
            page_rows, _ = _parse_archive(_get_html(_archive_page_url(page)))
            pages_visited += 1
            if not page_rows:
                truncated = True
                break
            first_rows.extend(page_rows)
        except Exception:
            truncated = True
            break

    def enrich(card: dict[str, Any]) -> tuple[str, dict[str, Any], bool]:
        url = card["url"]
        try:
            parsed = _ArticleDetailParser()
            parsed.feed(_get_html(url))
            record = {
                "id": "santmartisarroca-web-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20],
                "fuente": "web_municipal_bans_avisos",
                "titulo": card["titulo"],
                "descripcion": " ".join(parsed.parts)[:12000] or card.get("descripcion"),
                "fecha_publicacion": card["fecha_publicacion"],
                "url": url,
                "board_url": MUNICIPAL_LIST_URL,
                "adjuntos": parsed.links,
            }
            return url, record, True
        except Exception:
            return url, {
                "id": "santmartisarroca-web-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20],
                "fuente": "web_municipal_bans_avisos",
                "titulo": card["titulo"], "descripcion": card.get("descripcion"),
                "fecha_publicacion": card["fecha_publicacion"], "url": url,
                "board_url": MUNICIPAL_LIST_URL, "adjuntos": [],
            }, False

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(enrich, card) for card in first_rows]
        for future in as_completed(futures):
            url, row, ok = future.result()
            records.setdefault(url, row)
            if not ok:
                truncated = True
    return list(records.values()), pages_visited, len(first_rows), truncated


def _api_json(url: str, *, data: dict[str, Any] | None = None) -> dict[str, Any]:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
    return json.loads(_get(url, data=body).decode("utf-8"))


def _evidence_fields(xml_data: bytes) -> dict[str, str]:
    """Extract only explicit expediente and filename fields from signed evidence."""
    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError:
        return {}
    fields: dict[str, str] = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "Parametre":
            continue
        name = node.attrib.get("nom", "").upper()
        value = (node.text or "").strip()
        if name == "EXPEDIENT" and value:
            fields["expediente"] = value
        elif name == "FITXER" and value:
            fields["file"] = value
    return fields


def _categories(detail: dict[str, Any]) -> str | None:
    values = []
    for item in detail.get("classificacions", []):
        parts = [item.get("concepte"), item.get("categoria"), item.get("subcategoria")]
        label = " / ".join(str(part).strip() for part in parts if part)
        if label:
            values.append(label)
    return "; ".join(dict.fromkeys(values)) or None


def _links(detail: dict[str, Any]) -> list[dict[str, str]]:
    links: list[dict[str, str]] = []
    for doc in detail.get("documents", []):
        for field in ("uuidEdicte", "uuidDiligencia"):
            uuid = doc.get(field)
            if uuid:
                links.append({
                    "label": "Edicte" if field == "uuidEdicte" else "Diligència",
                    "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
                })
    for attachment in detail.get("adjunts", []):
        uuid = attachment.get("uuid") or attachment.get("uuidDocument") or attachment.get("uuid_document")
        if uuid:
            links.append({
                "label": str(attachment.get("nom") or attachment.get("nomDocument") or "Adjunt"),
                "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
            })
        elif attachment.get("url"):
            links.append({"label": str(attachment.get("nom") or "Adjunt"), "url": str(attachment["url"])})
    return links


def parse_list_page(payload: dict[str, Any], board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-Tauler API page; useful for deterministic tests."""
    rows = []
    for item in payload.get("edictes", []):
        eid = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not eid or not title:
            continue
        rows.append({
            "id": f"etauler-{ENS_ID}-{eid}",
            "fuente": "aoc_etauler",
            "sede": ENS_ID,
            "documento_id": eid,
            "titulo": title,
            "descripcion": item.get("descripcio") or None,
            "fecha_publicacion": _date(item.get("data_publicacio")),
            "fecha_fin": _date(item.get("data_retirada")),
            "categoria": None,
            "url": f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={eid}",
            "board_url": board_url,
            "clasificaciones": item.get("classificacions") or [],
            "tags": item.get("tags") or [],
            "adjuntos": [],
        })
    return rows


class SantMartiSarrocaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.santmartisarroca.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Capture active and historical e-Tauler entries via its public API."""
        parsed_board = board_url or BOARD_URL
        query = urlencode({"page": 0, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "CA"})
        endpoint = f"{API_ROOT}/edictes?{query}"
        filter_body = {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}
        try:
            first = _api_json(endpoint, data=filter_body)
        except Exception as exc:
            raise RuntimeError(f"e-Tauler list request failed ({endpoint}): {type(exc).__name__}: {exc}") from exc
        if not isinstance(first.get("totalEdictes"), int) or "edictes" not in first:
            raise ValueError("e-Tauler response did not confirm a complete public list")
        total = first["totalEdictes"]
        expected_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        cap_pages = min(expected_pages, MAX_PAGES)
        combined: dict[str, dict[str, Any]] = {}
        errors = False
        pages_visited = 0
        for page in range(cap_pages):
            payload = first if page == 0 else None
            if payload is None:
                page_url = f"{API_ROOT}/edictes?" + urlencode({"page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "CA"})
                try:
                    payload = _api_json(page_url, data=filter_body)
                except Exception:
                    errors = True
                    break
            pages_visited += 1
            for row in parse_list_page(payload, parsed_board):
                combined.setdefault(row["id"], row)
            if len(payload.get("edictes", [])) == 0 and page * PAGE_SIZE < total:
                errors = True
                break

        # Details provide official category classifications and attachment identifiers.
        def enrich(row: dict[str, Any]) -> bool:
            detail_url = f"{API_ROOT}/edictes/{row['documento_id']}?" + urlencode({"ens": ENS_ID, "locale": "CA"})
            try:
                detail = _api_json(detail_url)
                row["descripcion"] = detail.get("descripcio") or row["descripcion"]
                row["categoria"] = _categories(detail)
                row["adjuntos"] = _links(detail)
                row["referencias"] = detail.get("referencies") or []
                row["esmena"] = detail.get("esmena") or {}
                row["esmenat"] = detail.get("esmenat") or {}
                evidence_url = f"{API_ROOT}/edictes/{row['documento_id']}/evidencia?ens={ENS_ID}"
                row["evidencia_url"] = evidence_url
                row.update(_evidence_fields(_get(evidence_url)))
                return True
            except Exception:
                return False

        # Bounded parallel reads keep archive captures practical while avoiding
        # an unbounded request burst against the public service.
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(enrich, row) for row in combined.values()]
            if not all(future.result() for future in as_completed(futures)):
                errors = True

        truncated = errors or expected_pages > MAX_PAGES or len(combined) < total
        try:
            municipal_rows, municipal_pages, _article_pages, municipal_truncated = _archive_records()
            truncated = truncated or municipal_truncated
        except Exception:
            municipal_rows, municipal_pages = [], 0
            truncated = True

        # Preserve every source ID; only collapse a cross-feed duplicate when
        # title and explicit publication date match the signed e-Tauler record.
        rows_by_notice = list(combined.values())
        etauler_signatures = {
            (re.sub(r"\s+", " ", str(row.get("titulo") or "").casefold()).strip(), row.get("fecha_publicacion"))
            for row in rows_by_notice
        }
        for row in municipal_rows:
            title = re.sub(r"\s+", " ", str(row.get("titulo") or "").casefold()).strip()
            signature = (title, row.get("fecha_publicacion"))
            if signature not in etauler_signatures:
                rows_by_notice.append(row)
        return BoardResult(
            board_url=parsed_board,
            anuncios=rows_by_notice,
            clicks=pages_visited + municipal_pages,
            truncated=truncated,
        )

    # Project/licence sources are configured independently from the announcement
    # reader; these methods satisfy the common adapter contract when disabled.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
