"""Siruela municipal announcement sources.

The current official board is the municipality's Gestiona sede. The former
official municipal website, hosted by Diputación de Badajoz, still exposes a
legacy notice list and detail pages; both sources are combined here.
"""
from __future__ import annotations

import hashlib
import html
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_BOARD = "https://siruela.es/tablon.php"
MUNICIPAL_BOP = "https://siruela.es/bop.php"
USER_AGENT = "homes-municipio-siruela/1.0"


class _LegacyList(HTMLParser):
    """Extract every notice link exposed by the legacy official list."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_link = False
        self.href = ""
        self.title = ""
        self.date_text = ""
        self.in_date = False
        self.rows: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "a" and "abrirModal" in (attrs.get("class") or ""):
            self.in_link = True
            self.href = attrs.get("href") or ""
            self.title = ""
            self.date_text = ""
        if self.in_link and tag == "span" and "opacity-25" in (attrs.get("class") or ""):
            self.in_date = True

    def handle_data(self, data: str) -> None:
        if self.in_link:
            if self.in_date:
                self.date_text += data
            else:
                self.title += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "span" and self.in_date:
            self.in_date = False
        elif tag == "a" and self.in_link:
            title = " ".join(self.title.split()).lstrip(". ")
            match = re.fullmatch(r"(\d{2})-(\d{2})-(\d{4})", self.date_text.strip())
            published = None
            if match:
                try:
                    published = date(int(match[3]), int(match[2]), int(match[1])).isoformat()
                except ValueError:
                    pass
            if title and self.href:
                self.rows.append({"href": self.href, "titulo": title, "fecha_publicacion": published or ""})
            self.in_link = False


def _read_url(url: str, *, fetch: Callable[[str], str] | None = None) -> str:
    if fetch:
        return fetch(url)
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"Siruela legacy response exceeds 2 MB: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def parse_legacy_list(page: str, board_url: str = LEGACY_BOARD) -> list[dict[str, Any]]:
    parser = _LegacyList()
    parser.feed(page)
    records: list[dict[str, Any]] = []
    for row in parser.rows:
        url = urljoin(board_url, html.unescape(row["href"]))
        doc_id = re.search(r"[?&]pag=(\d+)", url)
        identity = doc_id.group(1) if doc_id else url
        record: dict[str, Any] = {
            "id": "siruela-legacy-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "web_municipal_tablon",
            "sede": "siruela.es",
            "documento_id": doc_id.group(1) if doc_id else None,
            "url": url,
            "url_tablero": board_url,
            "titulo": row["titulo"],
            "fecha_publicacion": row["fecha_publicacion"] or None,
        }
        records.append(record)
    return records


class _BopList(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.link: dict[str, str] | None = None
        self.rows: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        href = attrs.get("href") or ""
        if tag == "a" and "dip-badajoz.es/bop/ventana_anuncio.php" in href:
            self.link = {"href": href, "title": attrs.get("title") or "", "text": ""}

    def handle_data(self, data: str) -> None:
        if self.link is not None:
            self.link["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.link is not None:
            href = html.unescape(self.link["href"])
            doc_id = re.search(r"[?&]id_anuncio=(\d+)", href)
            date_match = re.search(r"FechaSolicitada=(\d{4})(\d{2})(\d{2})", href)
            title = " ".join((self.link["title"] or self.link["text"]).split())
            reference = re.search(r"\[([^]]+)\]", title)
            if doc_id:
                self.rows.append({"id": doc_id[1], "url": href, "titulo": title,
                                  "referencia": reference[1] if reference else "",
                                  "fecha_publicacion": (f"{date_match[1]}-{date_match[2]}-{date_match[3]}"
                                                        if date_match else "")})
            self.link = None


def parse_municipal_bop(page: str) -> list[dict[str, Any]]:
    parser = _BopList()
    parser.feed(page)
    return [{
        "id": "siruela-bop-" + row["id"],
        "fuente": "bop_municipal",
        "sede": "siruela.es / Diputación de Badajoz",
        "documento_id": row["id"],
        "url": row["url"],
        "url_tablero": MUNICIPAL_BOP,
        "titulo": row["titulo"],
        "referencia": row["referencia"] or None,
        "fecha_publicacion": row["fecha_publicacion"] or None,
    } for row in parser.rows]


class SiruelaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://siruela.es")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch_legacy: Callable[[str], str] | None = None,
        gestiona_reader: Callable[..., BoardResult] = read_board,
    ) -> BoardResult:
        """Union the complete live Gestiona board and exposed legacy list."""
        primary = gestiona_reader(board_url, insecure_ssl=self.config.get("insecure_ssl") is True,
                                  delay_s=float(self.config.get("request_delay_s") or 0.4))
        records = {record["id"]: {**record, "fuente_original": record.get("fuente", "gestiona")}
                   for record in primary.anuncios}
        truncated = primary.truncated
        try:
            legacy_html = _read_url(LEGACY_BOARD, fetch=fetch_legacy)
            legacy = parse_legacy_list(legacy_html)
            # The page exposes title/date search controls but no public paging
            # or archive endpoint; its single default result is not a proven
            # complete historical board snapshot.
            truncated = True
        except Exception:
            legacy = []
            truncated = True
        for record in legacy:
            records.setdefault(record["id"], {**record, "fuente_original": "web_municipal_tablon"})
        try:
            bop_html = _read_url(MUNICIPAL_BOP, fetch=fetch_legacy)
            bop = parse_municipal_bop(bop_html)
            # The municipal page exposes its latest 20 records without a next
            # page/archive control. Keep them, and mark older coverage partial.
            if len(bop) >= 20:
                truncated = True
        except Exception:
            bop = []
            truncated = True
        for record in bop:
            records.setdefault(record["id"], {**record, "fuente_original": "bop_municipal"})
        return BoardResult(board_url=board_url, anuncios=list(records.values()),
                           clicks=primary.clicks, truncated=truncated)

    # This municipality has no verified public planning feed or licence register.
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
