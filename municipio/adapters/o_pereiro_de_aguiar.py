"""Adapter for the official O Pereiro de Aguiar Gestiona notice board."""
from __future__ import annotations

import http.cookiejar
import hashlib
import html
import json
import os
import re
import unicodedata
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, build_opener, HTTPCookieProcessor

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_ARCHIVE = "https://pereiro.gal/resolucions-e-avisos/"
MONTHS = {
    "xaneiro": 1, "enero": 1, "febreiro": 2, "febrero": 2,
    "marzo": 3, "març": 3, "abril": 4, "maio": 5, "mayo": 5,
    "xuño": 6, "junio": 6, "xullo": 7, "julio": 7, "agosto": 8,
    "setembro": 9, "septiembre": 9, "outubro": 10, "octubre": 10,
    "novembro": 11, "noviembre": 11, "decembro": 12, "diciembre": 12,
}


def _date(value: str) -> str | None:
    match = re.search(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", value.lower())
    if not match or match[2] not in MONTHS:
        return None
    try:
        return date(int(match[3]), MONTHS[match[2]], int(match[1])).isoformat()
    except ValueError:
        return None


class _ArchiveParser(HTMLParser):
    """Extract every post card from the municipality's resolutions/notices archive."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.records: list[dict[str, Any]] = []
        self.current: dict[str, Any] | None = None
        self.capture: str | None = None
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = (attrs_dict.get("class") or "").split()
        if tag == "article" and any(token.startswith("post-") for token in classes):
            self.current = {"post_id": next((x[5:] for x in classes if x.startswith("post-")), None)}
        if self.current is None:
            return
        if tag == "h3" and "elementor-post__title" in classes:
            self.capture, self.parts = "title", []
        if tag == "a" and attrs_dict.get("href"):
            href = attrs_dict["href"] or ""
            if self.capture == "title":
                self.current["url"] = href
        if tag == "div" and "elementor-post__badge" in classes:
            self.capture, self.parts = "categoria", []
        if tag == "span" and "elementor-post-date" in classes:
            self.capture, self.parts = "date", []

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.capture == "title" and tag == "h3":
            self.current["titulo"] = " ".join("".join(self.parts).split())
            self.capture = None
        elif self.capture == "categoria" and tag == "div":
            self.current["categoria"] = " ".join("".join(self.parts).split())
            self.capture = None
        elif self.capture == "date" and tag == "span":
            self.current["fecha_publicacion"] = _date(" ".join("".join(self.parts).split()))
            self.capture = None
        if tag == "article" and self.current is not None:
            if self.current.get("url") and self.current.get("titulo"):
                self.records.append(self.current)
            self.current = None
            self.capture = None


def _key(title: str) -> str:
    value = unicodedata.normalize("NFKD", title.casefold())
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


def parse_municipal_archive(page: str) -> list[dict[str, Any]]:
    parser = _ArchiveParser()
    parser.feed(page)
    records = []
    seen = set()
    for source in parser.records:
        url = urljoin(MUNICIPAL_ARCHIVE, html.unescape(source["url"]))
        identity = source.get("post_id") or url
        record = {
            "id": "pereiro-web-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "web_municipal_resoluciones_avisos",
            "url": url,
            "url_listado": MUNICIPAL_ARCHIVE,
            "titulo": source["titulo"],
            "categoria": source.get("categoria"),
            "fecha_publicacion": source.get("fecha_publicacion"),
        }
        if url not in seen:
            seen.add(url)
            records.append(record)
    return records


class _PostContent(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.attachments: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        href = attrs_dict.get("href") or ""
        if tag == "a" and re.search(r"\.(?:pdf|docx?|odt|xlsx?|zip)(?:$|\?)", href, re.I):
            self.attachments.add(href)

    def handle_data(self, data: str) -> None:
        value = " ".join(data.split())
        if value:
            self.text.append(value)


def _rest_posts(page: dict[str, Any], card_by_url: dict[str, dict[str, Any]]) -> dict[str, Any]:
    content_html = (page.get("content") or {}).get("rendered") or ""
    content = _PostContent()
    content.feed(content_html)
    description = " ".join(content.text)
    title = html.unescape((page.get("title") or {}).get("rendered") or "").strip()
    url = str(page.get("link") or "")
    card = card_by_url.get(url, {})
    published = str(page.get("date") or "")
    exp = re.search(r"\bexpediente\s*(?:n[úu]m(?:ero)?\.?\s*)?[:№-]?\s*([\w./-]+)", description, re.I)
    procedure = re.search(r"\bproced(?:emento|imiento)\s*[:№-]\s*([^.;\n]+)", description, re.I)
    post_id = str(page.get("id") or url)
    result = {
        "id": "pereiro-web-" + hashlib.sha256(post_id.encode()).hexdigest()[:20],
        "fuente": "web_municipal_resoluciones_avisos",
        "url": url,
        "url_listado": MUNICIPAL_ARCHIVE,
        "titulo": title,
        "categoria": card.get("categoria"),
        "fecha_publicacion": published[:10] if re.match(r"\d{4}-\d{2}-\d{2}", published) else card.get("fecha_publicacion"),
        "descripcion": description or None,
        "adjuntos": sorted(urljoin(url, link) for link in content.attachments),
        "fuentes": ["web_municipal_resoluciones_avisos"],
    }
    if exp:
        result["expediente"] = exp.group(1).rstrip(".,;")
    if procedure:
        result["procedimiento"] = procedure.group(1).strip()
    return result


class OPereiroDeAguiarAdapter(AyuntamientoAdapter):
    """Use the shared, all-pages Gestiona board reader.

    ``evidence_dir`` is optional and is only used to retain the public HTML/XML
    responses from a capture when configured by a local research run.
    """

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://pereiro.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        evidence_dir = self.config.get("evidence_dir") or os.environ.get("MUNICIPIO_EVIDENCE_DIR")
        evidence = Path(evidence_dir) if evidence_dir else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)
        opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        page_number = 0

        def fetch(request):
            nonlocal page_number
            page_number += 1
            with opener.open(request, timeout=45) as response:
                raw = response.read(4_000_001)
                if len(raw) > 4_000_000:
                    raise ValueError(f"Oversized notice-board response: {request.full_url}")
                charset = response.headers.get_content_charset() or "utf-8"
                body = raw.decode(charset, errors="replace")
            if evidence:
                suffix = "xml" if "ajax-response" in body[:500].lower() else "html"
                (evidence / f"page-{page_number:03d}.{suffix}").write_text(body, encoding="utf-8")
            return body

        board_result = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)), fetch=fetch)
        # This is the municipality's dedicated official mirror/archive, not its
        # general news feed. Its current archive page exposes all cards at once.
        with opener.open(Request(MUNICIPAL_ARCHIVE, headers={"User-Agent": "homes-municipio-pereiro/1.0"}), timeout=45) as response:
            raw = response.read(4_000_001)
            if len(raw) > 4_000_000:
                raise ValueError(f"Oversized municipal notice archive: {MUNICIPAL_ARCHIVE}")
            page = raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
        if evidence:
            (evidence / "municipal-archive.html").write_text(page, encoding="utf-8")
        mirror_rows = parse_municipal_archive(page)
        if not mirror_rows:
            raise ValueError(f"Municipal notice archive exposed no posts: {MUNICIPAL_ARCHIVE}")

        archive_by_url = {row["url"]: row for row in mirror_rows}
        api_truncated = False
        mirror_pages = 1  # archive page itself
        try:
            category_url = "https://pereiro.gal/wp-json/wp/v2/categories?slug=resoluciones-bandos"
            with opener.open(Request(category_url, headers={"User-Agent": "homes-municipio-pereiro/1.0"}), timeout=45) as response:
                category_raw = response.read(1_000_001)
                categories = json.loads(category_raw.decode("utf-8"))
            mirror_pages += 1
            if evidence:
                (evidence / "municipal-archive-category.json").write_bytes(category_raw)
            if len(categories) != 1 or int(categories[0].get("count") or 0) != len(mirror_rows):
                raise ValueError("WordPress category count differs from the public archive listing")
            category_id = int(categories[0]["id"])
            per_page = 50
            pages = (len(mirror_rows) + per_page - 1) // per_page
            detailed_rows: list[dict[str, Any]] = []
            for page_no in range(1, pages + 1):
                api_url = (
                    "https://pereiro.gal/wp-json/wp/v2/posts?categories=" + str(category_id)
                    + f"&per_page={per_page}&page={page_no}"
                    + "&_fields=id,date,link,title,content,categories"
                )
                with opener.open(Request(api_url, headers={"User-Agent": "homes-municipio-pereiro/1.0"}), timeout=45) as response:
                    raw = response.read(4_000_001)
                    if len(raw) > 4_000_000:
                        raise ValueError(f"Oversized WordPress page {page_no}")
                    payload = json.loads(raw.decode("utf-8"))
                    total_pages = int(response.headers.get("X-WP-TotalPages", str(pages)))
                if total_pages != pages or not isinstance(payload, list) or not payload:
                    raise ValueError(f"Incomplete WordPress archive page {page_no}/{pages}")
                mirror_pages += 1
                if evidence:
                    (evidence / f"municipal-archive-api-{page_no:02d}.json").write_text(
                        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
                    )
                detailed_rows.extend(_rest_posts(item, archive_by_url) for item in payload)
            if len(detailed_rows) != len(mirror_rows):
                raise ValueError("WordPress archive API count differs from public card archive")
            mirror_rows = detailed_rows
        except Exception:
            # The public archive cards remain usable, but detail metadata could
            # not be checked completely, so the combined capture is partial.
            api_truncated = True

        # Keep a union and merge cross-postings by normalized title. The board
        # record retains its UUID identity and richer file/expediente metadata.
        for row in board_result.anuncios:
            row.setdefault("fuentes", ["gestiona"])
        by_title = {
            (_key(row.get("titulo", "")), row.get("fecha_publicacion")): row
            for row in board_result.anuncios
        }
        for mirror in mirror_rows:
            key = (_key(mirror["titulo"]), mirror.get("fecha_publicacion"))
            existing = by_title.get(key)
            if existing:
                existing["url_mirror"] = mirror["url"]
                existing["url_listado_mirror"] = MUNICIPAL_ARCHIVE
                existing["categoria_mirror"] = mirror.get("categoria")
                existing["fuentes"] = ["gestiona", "web_municipal_resoluciones_avisos"]
            else:
                mirror["fuentes"] = ["web_municipal_resoluciones_avisos"]
                board_result.anuncios.append(mirror)
        return BoardResult(
            board_url=board_url,
            anuncios=board_result.anuncios,
            clicks=board_result.clicks + mirror_pages,
            truncated=board_result.truncated or api_truncated,
        )

    # This municipality's current data contract is announcements only. The
    # verified PXOM documents are static planning references, not a project feed.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal project feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
