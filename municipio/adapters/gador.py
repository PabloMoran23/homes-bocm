"""Publicador municipal de Gádor en el Tablón de la Diputación de Almería."""
from __future__ import annotations

import hashlib
import html
import re
import urllib.request
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ACTIVE_URL = (
    "https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/"
    "VporEntidadCategoria?OpenView&ExpandView&Count=5000&"
    "RestrictToCategory=Ayuntamiento+de+Gador&id=04047"
)
ARCHIVE_URL = (
    "https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/"
    "VporEntidadCategoria?OpenView&Count=5000&"
    "RestrictToCategory=Ayuntamiento+de+Gador&id=04047"
)
MAX_LIST_PAGES = 100
MAX_NOTICES = 5000
MAX_BODY = 2_000_000
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_OPEN_DOC = re.compile(r"\?OpenDocument(?:&|$)", re.I)


def _iso_dmy(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    try:
        return date(*(int(part) for part in (match[3], match[2], match[1]))).isoformat()
    except ValueError:
        return None


class _ListParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.documents: list[tuple[str, str]] = []
        self.next_page: str | None = None
        self._anchor: dict[str, str] | None = None
        self._anchor_text: list[str] = []
        self._next_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        classes = attr.get("class", "").split()
        if tag == "td" and "domino-view-nav-next" in classes:
            self._next_depth += 1
        if tag == "a":
            href = attr.get("href") or ""
            if _OPEN_DOC.search(href):
                self._anchor = {"href": href}
                self._anchor_text = []
            elif self._next_depth and href:
                self.next_page = href

    def handle_data(self, data: str) -> None:
        if self._anchor is not None:
            self._anchor_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None:
            self.documents.append((self._anchor["href"], " ".join("".join(self._anchor_text).split())))
            self._anchor = None
            self._anchor_text = []
        if tag == "td" and self._next_depth:
            self._next_depth -= 1


class _NoticeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.links: list[tuple[str, str, bool]] = []
        self._in_attachment_table = 0
        self._in_p = False
        self._title_parts: list[str] = []
        self._anchor: str | None = None
        self._anchor_parts: list[str] = []
        self.title_line = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if tag == "table" and attr.get("id") == "attachments":
            self._in_attachment_table += 1
        if tag == "p":
            self._in_p = True
            self._title_parts = []
        if tag == "a":
            self._anchor = attr.get("href") or ""
            self._anchor_parts = []

    def handle_data(self, data: str) -> None:
        clean = " ".join(data.split())
        if clean:
            self.text.append(clean)
            if self._in_p:
                self._title_parts.append(clean)
            if self._anchor is not None:
                self._anchor_parts.append(clean)

    def handle_endtag(self, tag: str) -> None:
        if tag == "p" and self._title_parts and not self.title_line:
            line = " ".join(self._title_parts).strip()
            if " - " in line:
                self.title_line = line
        if tag == "p":
            self._in_p = False
        if tag == "a" and self._anchor is not None:
            label = " ".join(self._anchor_parts).strip()
            if self._anchor:
                self.links.append((self._anchor, label, bool(self._in_attachment_table)))
            self._anchor = None
            self._anchor_parts = []
        if tag == "table" and self._in_attachment_table:
            self._in_attachment_table -= 1


def parse_notice(page: str, document_url: str, *, fallback_title: str = "") -> dict[str, Any]:
    """Extract source metadata from one official Domino notice page."""
    # The source puts its title in an unclosed <p> before the attachment table;
    # match that published category/procedure line before normalizing the page.
    heading = re.search(r"<p\b[^>]*>\s*<b\b[^>]*>\s*<font\b[^>]*>(.*?)</font>", page, re.I | re.S)
    title_markup = heading.group(1) if heading else ""
    title_line = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", title_markup))).strip()
    clean_page = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", page, flags=re.I | re.S)
    parser = _NoticeParser()
    parser.feed(clean_page)
    text = " ".join(parser.text)
    published_match = re.search(r"Publicado:\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    modified_match = re.search(r"Modificado:\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    mentioned_dates = []
    seen_dates: set[tuple[str, str]] = set()
    for match in _DMY.finditer(text):
        iso = _iso_dmy(match.group(0))
        context = " ".join(text[max(0, match.start() - 70):min(len(text), match.end() + 50)].split())
        key = (iso or "", context)
        if iso and key not in seen_dates:
            seen_dates.add(key)
            mentioned_dates.append({"fecha": iso, "texto": context})
    parts = [part.strip() for part in (title_line or parser.title_line).split(" - ") if part.strip()]
    # Source heading convention: categoría - procedimiento - título.
    category = parts[0] if len(parts) > 2 else None
    procedure = parts[1] if len(parts) > 2 else None
    title = " - ".join(parts[2:]) if len(parts) > 2 else (fallback_title or parser.title_line)
    if not title:
        title = fallback_title or "Anuncio municipal de Gádor"
    attachments_by_url: dict[str, str] = {}
    for href, label, is_attachment in parser.links:
        if is_attachment:
            target = urljoin(document_url, html.unescape(href))
            old_label = attachments_by_url.get(target, "")
            if label and label != "[descargar]" or not old_label:
                attachments_by_url[target] = label
    title_id = urlparse(document_url).path.rsplit("/", 1)[-1].lower()
    rec: dict[str, Any] = {
        "id": "dipalme-gador-" + hashlib.sha256(title_id.encode()).hexdigest()[:24],
        "fuente": "dipalme_tablon_municipal",
        "sede": "Ayuntamiento de Gádor",
        "url": document_url,
        "titulo": title,
        "fecha_publicacion": _iso_dmy(published_match.group(1)) if published_match else None,
        "fecha_modificacion": _iso_dmy(modified_match.group(1)) if modified_match else None,
        "fechas_mencionadas": mentioned_dates,
        "expediente": None,
        "categoria": category,
        "procedimiento": procedure,
        "descripcion": None,
        "adjuntos": [{"nombre": label or None, "url": target} for target, label in attachments_by_url.items()],
    }
    exp = re.search(r"(?:Expediente|Referencia)\s*[:#]\s*([\w./-]+)", text, re.I)
    if exp:
        rec["expediente"] = exp.group(1)
    # Preserve the source text after the title when it contains a description;
    # omit boilerplate and attachment names from the description field.
    if title_line or parser.title_line:
        after = text.split(title_line or parser.title_line, 1)[-1]
        after = re.sub(r"(?:Adjunto\s+Tamaño\s+Descargar).*", "", after, flags=re.I)
        after = re.sub(r"Publicado:\s*\d{1,2}/\d{1,2}/\d{4}.*?Modificado:\s*\d{1,2}/\d{1,2}/\d{4}", "", after, flags=re.I)
        desc = " ".join(after.split()).strip(" -:|")
        if desc:
            rec["descripcion"] = desc[:10000]
    return rec


def _parse_listing(page: str) -> tuple[list[tuple[str, str]], str | None]:
    parser = _ListParser()
    parser.feed(page)
    return parser.documents, parser.next_page


def _fetch(url: str, *, timeout: float = 30, user_agent: str = "homes-municipio-gador/1.0") -> str:
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read(MAX_BODY + 1)
        if len(data) > MAX_BODY:
            raise ValueError(f"respuesta supera {MAX_BODY} bytes: {url}")
        return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def _read_sources(
    board_url: str,
    fetch: Callable[[str], str],
    *,
    max_pages: int = MAX_LIST_PAGES,
    max_notices: int = MAX_NOTICES,
    include_archive: bool = True,
) -> BoardResult:
    active_url = board_url or ACTIVE_URL
    urls = [("activos", active_url)]
    if include_archive:
        urls.append(("historico", ARCHIVE_URL))
    rows: dict[str, dict[str, Any]] = {}
    documents_seen: set[str] = set()
    pages_seen: set[str] = set()
    clicks = 0
    truncated = False
    for _kind, list_url in urls:
        next_url: str | None = list_url
        list_pages = 0
        while next_url:
            absolute = urljoin(list_url, html.unescape(next_url))
            if absolute in pages_seen or list_pages >= max_pages:
                truncated = True
                break
            pages_seen.add(absolute)
            list_pages += 1
            try:
                page = fetch(absolute)
            except Exception:
                truncated = True
                break
            clicks += 1
            if "Request Rejected" in page or "Sede Electrónica Indeterminada" in page:
                truncated = True
                break
            documents, next_href = _parse_listing(page)
            if not documents:
                # Empty listings are complete only when Domino returned its real
                # view shell rather than an interstitial or unrelated page.
                if "domino-view" not in page.lower() and "domino-viewentry" not in page.lower():
                    truncated = True
                    break
                next_url = urljoin(absolute, html.unescape(next_href)) if next_href else None
                continue
            for href, fallback_title in documents:
                doc_url = urljoin(absolute, html.unescape(href))
                if doc_url in documents_seen:
                    continue
                documents_seen.add(doc_url)
                if len(rows) >= max_notices:
                    truncated = True
                    break
                try:
                    detail = fetch(doc_url)
                    clicks += 1
                    rec = parse_notice(detail, doc_url, fallback_title=fallback_title)
                    rows.setdefault(rec["id"], rec)
                except Exception:
                    truncated = True
            if len(rows) >= max_notices:
                break
            next_url = urljoin(absolute, html.unescape(next_href)) if next_href else None
        if truncated and _kind == "activos":
            # Keep trying the archive only when the active list was readable; a
            # failed active source already represents a blocked board.
            if not rows:
                break
    return BoardResult(board_url=active_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)


class GadorAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.gador.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return _read_sources(board_url, lambda url: _fetch(url, user_agent=self.config.get("user_agent", "homes-municipio-gador/1.0")))

    def _empty(self, path: Path) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Gádor no dispone de un feed verificado para esta sección"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
