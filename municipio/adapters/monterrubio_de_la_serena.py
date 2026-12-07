"""Public notice capture for Monterrubio de la Serena's official portals."""
from __future__ import annotations

import hashlib
import html
import re
import time
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_BOARD = "https://monterrubiodelaserena.es/tablon.php"
BOP_MUNICIPAL_LIST = "https://monterrubiodelaserena.es/bop.php"
MUNICIPAL_ATOM = "https://monterrubiodelaserena.es/atomtablon.php"
USER_AGENT = "homes-municipio-monterrubio-de-la-serena/1.0"
_DATE = re.compile(r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?!\d)")
_BOP_DATE = re.compile(r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{2})(?!\d)")
_BOP_ID = re.compile(r"\[(\d+/\d{4})\]")


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text)
    if match:
        day, month, year = (int(value) for value in match.groups())
    else:
        match = _BOP_DATE.search(text)
        if not match:
            return None
        day, month, year = (int(value) for value in match.groups())
        year += 2000 if year < 70 else 1900
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _stable_id(source: str, identity: str) -> str:
    token = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]
    return f"monterrubio-{source}-{token}"


def parse_municipal_page(page: str, page_url: str = MUNICIPAL_BOARD) -> tuple[list[dict[str, Any]], list[str]]:
    """Return every notice in a municipal archive page and discovered next pages."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for anchor in soup.select('a[href*="ver.php?pag="]'):
        href = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(href)
        if parsed.hostname != "monterrubiodelaserena.es":
            continue
        query = parse_qs(parsed.query)
        doc_id = (query.get("pag") or [""])[0]
        text = anchor.get_text(" ", strip=True)
        if not doc_id or not text:
            continue
        title = re.sub(r"^\d{1,2}[-/.]\d{1,2}[-/.]\d{4}\s*[.·-]*\s*", "", text).strip()
        rows.append({
            "id": _stable_id("web-tablon", doc_id),
            "fuente": "web_tablon_monterrubio",
            "documento_id": doc_id,
            "url": href,
            "source_url": href,
            "titulo": title or text,
            "fecha_publicacion": _iso_date(text),
        })

    pages: list[str] = []
    for anchor in soup.select('a[href*="tablon.php"]'):
        href = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(href)
        if parsed.hostname == "monterrubiodelaserena.es" and parsed.path.endswith("/tablon.php"):
            pages.append(href)
    return rows, pages


def parse_bop_page(page: str, page_url: str = BOP_MUNICIPAL_LIST) -> list[dict[str, Any]]:
    """Parse the municipality-specific BOP list (not the general provincial feed)."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for anchor in soup.select('a[href*="/bop/ventana_anuncio.php"]'):
        href = urljoin(page_url, anchor.get("href", ""))
        if urlparse(href).hostname != "www.dip-badajoz.es":
            continue
        text = anchor.get_text(" ", strip=True)
        ref = _BOP_ID.search(text)
        if not text or not ref:
            continue
        title = text[ref.end():].strip(" .–-\n")
        params = parse_qs(urlparse(href).query)
        requested = (params.get("FechaSolicitada") or [""])[0]
        published = None
        if re.fullmatch(r"\d{8,12}", requested):
            try:
                published = date(int(requested[:4]), int(requested[4:6]), int(requested[6:8])).isoformat()
            except ValueError:
                pass
        rows.append({
            "id": _stable_id("municipal-bop", ref.group(1)),
            "fuente": "bop_municipal_monterrubio",
            "documento_id": ref.group(1),
            "url": href,
            "source_url": href,
            "titulo": title or text,
            "fecha_publicacion": _iso_date(text) or published,
            "expediente": ref.group(1),
        })
    return rows


def parse_atom_feed(feed: str) -> list[dict[str, Any]]:
    """Parse the official Atom mirror; its id carries the original publication date."""
    root = ElementTree.fromstring(html.unescape(feed))
    namespace = {"a": "http://www.w3.org/2005/Atom"}
    rows: list[dict[str, Any]] = []
    for entry in root.findall("a:entry", namespace):
        published_id = entry.findtext("a:id", default="", namespaces=namespace)
        match = re.search(r"tag:[^,]+,(\d{4}-\d{2}-\d{2}):(\d+)$", published_id)
        if not match:
            continue
        doc_id, published = match.group(2), match.group(1)
        title = entry.findtext("a:title", default="", namespaces=namespace).strip()
        link = entry.find("a:link[@rel='alternate']", namespace)
        href = urljoin(MUNICIPAL_ATOM, link.get("href", "")) if link is not None else f"https://monterrubiodelaserena.es/ver.php?pag={doc_id}"
        content = entry.find("a:content", namespace)
        content_html = content.text or "" if content is not None else ""
        content_soup = BeautifulSoup(content_html, "html.parser")
        attachments: dict[str, dict[str, str]] = {}
        for anchor in content_soup.select("a[href]"):
            attachment_url = urljoin(href, anchor.get("href", ""))
            if urlparse(attachment_url).scheme in {"http", "https"}:
                path = urlparse(attachment_url).path.lower()
                if any(path.endswith(ext) for ext in (".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".zip")):
                    attachments.setdefault(attachment_url, {"titulo": anchor.get_text(" ", strip=True) or Path(path).name, "url": attachment_url})
        for image in content_soup.select("img[src]"):
            image_url = urljoin(href, image["src"])
            if urlparse(image_url).scheme in {"http", "https"}:
                attachments.setdefault(image_url, {"titulo": image.get("alt", "") or Path(urlparse(image_url).path).name, "url": image_url})
        description = re.sub(r"\s+", " ", content_soup.get_text(" ", strip=True))
        rows.append({
            "id": _stable_id("web-tablon", doc_id),
            "fuente": "web_atom_monterrubio",
            "documento_id": doc_id,
            "url": href,
            "source_url": MUNICIPAL_ATOM,
            "titulo": title,
            "fecha_publicacion": published,
            "descripcion": description or None,
            "adjuntos": list(attachments.values()),
        })
    return rows


def parse_detail_page(page: str, source_url: str) -> dict[str, Any]:
    """Extract public description and direct attachment links when present."""
    soup = BeautifulSoup(page, "html.parser")
    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(source_url, anchor.get("href", ""))
        if urlparse(href).scheme not in {"http", "https"}:
            continue
        path = urlparse(href).path.lower()
        if any(path.endswith(ext) for ext in (".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".zip")):
            attachments.setdefault(href, {"titulo": anchor.get_text(" ", strip=True) or Path(path).name, "url": href})
    # Keep the detail's body text as published description, omitting navigation/footer.
    for node in soup.select("header, nav, footer, script, style, form"):
        node.decompose()
    content = soup.select_one("main, #contenido, .contenido, .bloque_principal") or soup.body or soup
    description = re.sub(r"\s+", " ", content.get_text(" ", strip=True))
    denied = bool(re.search(r"acceso denegado|access denied|error403", description, re.I))
    return {
        "descripcion": None if denied else (description or None),
        "adjuntos": [] if denied else list(attachments.values()),
        "inaccessible": denied,
    }


class MonterrubioDeLaSerenaAyuntamientoAdapter(AyuntamientoAdapter):
    """Union of the municipal archive, its municipal BOP panel and Gestiona board."""

    def _get(self, session: requests.Session, url: str) -> str:
        time.sleep(0.35)
        response = session.get(url, timeout=12)
        response.raise_for_status()
        response.encoding = response.apparent_encoding or response.encoding
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        records: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        truncated = False
        try:
            first = self._get(session, MUNICIPAL_BOARD)
            _, linked_pages = parse_municipal_page(first, MUNICIPAL_BOARD)
        except requests.RequestException:
            return BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
        # The site exposes a numbered last-page link with an offset (currently 72,
        # page 9). Use the bounded offset sequence; its moving “Siguientes” link
        # otherwise generates unbounded offsets on malformed/empty responses.
        offsets = [0]
        last_offsets = []
        for href in linked_pages:
            params = parse_qs(urlparse(href).query)
            if params.get("pag"):
                try:
                    last_offsets.append(int((params.get("ini") or ["0"])[0]))
                except ValueError:
                    pass
        if last_offsets:
            last_offset = max(last_offsets)
            offsets = list(range(0, last_offset + 1, 10))
            if last_offset not in offsets:
                offsets.append(last_offset)
        elif linked_pages:
            for href in linked_pages:
                try:
                    offset = int((parse_qs(urlparse(href).query).get("ini") or ["0"])[0])
                    if offset not in offsets and len(offsets) < 60:
                        offsets.append(offset)
                except ValueError:
                    continue
        page_urls = [board_url]
        base = urlparse(MUNICIPAL_BOARD)
        for offset in offsets[1:]:
            page_urls.append(urlunparse((base.scheme, base.netloc, base.path, "", urlencode({"ini": offset}), "")))
        for page_url in page_urls:
            parsed_url = urlparse(page_url)
            offset = (parse_qs(parsed_url.query).get("ini") or ["0"])[0]
            page_key = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}?ini={offset}"
            if page_key in visited:
                continue
            visited.add(page_key)
            try:
                page = first if page_url == board_url else self._get(session, page_url)
            except requests.RequestException:
                truncated = True
                continue
            rows, linked_pages = parse_municipal_page(page, page_url)
            if not rows:
                # The root is a known listing. Empty/changed pages cannot prove archive completion.
                truncated = True
            for row in rows:
                records.setdefault(row["id"], row)

        try:
            bop_page = self._get(session, BOP_MUNICIPAL_LIST)
            bop_rows = parse_bop_page(bop_page)
            if not bop_rows:
                truncated = True
            for row in bop_rows:
                records.setdefault(row["id"], row)
        except requests.RequestException:
            truncated = True

        try:
            atom_feed = self._get(session, MUNICIPAL_ATOM)
            for row in parse_atom_feed(atom_feed):
                prior = records.get(row["id"])
                if prior:
                    prior["descripcion"] = row.get("descripcion") or prior.get("descripcion")
                    prior["adjuntos"] = row.get("adjuntos") or prior.get("adjuntos") or []
                    prior.setdefault("urls_fuente", [prior["source_url"]])
                    if row["url"] not in prior["urls_fuente"]:
                        prior["urls_fuente"].append(row["url"])
                else:
                    records[row["id"]] = row
        except (requests.RequestException, ElementTree.ParseError):
            truncated = True

        # The municipal notice links resolve to a Diputación access denied page
        # on public GET (verified during this capture); don't store that response
        # as notice text. Keep the official detail URL and mark this metadata gap.
        truncated = True

        # A BOP item mirrored in the municipal board is one notice; retain both official URLs.
        by_title_date: dict[tuple[str, str | None], dict[str, Any]] = {}
        for row in records.values():
            title_key = re.sub(r"\W+", " ", row.get("titulo", "").casefold()).strip()
            key = (title_key, row.get("fecha_publicacion"))
            prior = by_title_date.get(key)
            if prior and title_key:
                prior.setdefault("urls_fuente", [prior["source_url"]])
                prior["urls_fuente"].append(row["source_url"])
                prior.setdefault("fuentes_adicionales", []).append(row["fuente"])
                if row.get("adjuntos"):
                    prior.setdefault("adjuntos", []).extend(row["adjuntos"])
            else:
                row.setdefault("urls_fuente", [row["source_url"]])
                by_title_date[key] = row
        records = {row["id"]: row for row in by_title_date.values()}

        clicks = max(0, len(visited) - 1)
        try:
            gestiona = read_board(board_url, delay_s=0)
            truncated = truncated or gestiona.truncated
            for row in gestiona.anuncios:
                row = {**row, "fuente": "gestiona", "source_url": GESTIONA_BOARD}
                records.setdefault(row["id"], row)
            clicks += gestiona.clicks
        except Exception:
            truncated = True

        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"rows": 0, "status": "ok"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
