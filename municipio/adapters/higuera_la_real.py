"""Public municipal announcement boards for Higuera la Real."""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_BOARD = "https://higueralareal.es/tablon.php?ini=0"
SEDE_BOARD = "https://higueralareal.sedelectronica.es/board/"
BASE = "https://higueralareal.es/"
_DATE_PREFIX = re.compile(r"^\s*(\d{2})-(\d{2})-(\d{4})\s*\.\s*(.*)$")
_DATE_TEXT = re.compile(r"\b(\d{1,2})\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(\d{4})\b", re.I)
_MONTH = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
          "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


class _Page(HTMLParser):
    """Extract notice/detail links, pagination and visible detail text."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str, str]] = []
        self._link: tuple[str, str, list[str]] | None = None
        self._tag_stack: list[str] = []
        self.text_parts: list[str] = []
        self.in_h3 = False
        self.h3_parts: list[str] = []
        self.attachments: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_d = dict(attrs)
        self._tag_stack.append(tag)
        if tag == "a":
            self._link = (attrs_d.get("href") or "", attrs_d.get("class") or "", [])
        if tag == "h3":
            self.in_h3, self.h3_parts = True, []
        if tag in ("br", "p", "div", "li", "h1", "h2", "h3"):
            self.text_parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.text_parts.append(data)
        if self._link is not None:
            self._link[2].append(data)
        if self.in_h3:
            self.h3_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._link is not None:
            href, css, parts = self._link
            self.links.append((href, _clean(" ".join(parts)), css))
            self._link = None
        if tag == "h3":
            self.in_h3 = False
        if tag in ("br", "p", "div", "li", "h1", "h2", "h3"):
            self.text_parts.append(" ")
        if self._tag_stack:
            self._tag_stack.pop()


class _PlanningRows(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.row: dict[str, Any] | None = None
        self.cell = False
        self.cell_text: list[str] = []
        self.href = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_d = dict(attrs)
        if tag == "tr" and (attrs_d.get("id") or "").startswith("figura_"):
            self.row = {"id": attrs_d["id"].removeprefix("figura_"), "cells": []}
        elif tag == "td" and self.row is not None:
            self.cell, self.cell_text = True, []
        elif tag == "a" and self.row is not None:
            self.href = attrs_d.get("href") or ""

    def handle_data(self, data: str) -> None:
        if self.cell:
            self.cell_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self.row is not None and self.cell:
            self.row["cells"].append(_clean(" ".join(self.cell_text)))
            self.cell = False
        elif tag == "tr" and self.row is not None:
            self.row["href"] = self.href
            self.rows.append(self.row)
            self.row, self.href = None, ""


def _pubdate(title: str) -> tuple[str | None, str]:
    match = _DATE_PREFIX.match(title)
    if not match:
        return None, _clean(title)
    day, month, year = (int(value) for value in match.groups()[:3])
    try:
        published = date(year, month, day).isoformat()
    except ValueError:
        return None, _clean(title)
    return published, _clean(match.group(4))


def parse_municipal_page(content: str, page_url: str, *, include_archive_end: bool = False) -> tuple[list[dict[str, Any]], list[str]]:
    parsed = _Page()
    parsed.feed(content)
    records: list[dict[str, Any]] = []
    for href, label, css in parsed.links:
        target = urljoin(page_url, html.unescape(href))
        parts = urlparse(target)
        if parts.hostname not in {"higueralareal.es", "www.higueralareal.es"} or parts.path.rstrip("/") != "/ver.php":
            continue
        query = parse_qs(parts.query)
        if not query.get("pag") or not re.fullmatch(r"\d+", query["pag"][0]):
            continue
        pub, title = _pubdate(label)
        # Tablón rows have an explicit date prefix; other site navigation links do not.
        if not title or pub is None:
            continue
        records.append({"url": target, "titulo": title, "fecha_publicacion": pub,
                        "fuente": "web_municipal_tablon", "pagina_lista": page_url,
                        "documento_id": query["pag"][0]})
    pages = []
    for href, label, css in parsed.links:
        if "page-link" not in css:
            continue
        label = _clean(label)
        # Walk numbered pages and their forward link. Back/first/last aliases
        # can use changing offsets and create pagination cycles on this site.
        is_last = label.casefold().startswith("última")
        if not re.fullmatch(r"\d+", label) and label.casefold() != "siguientes" and not (include_archive_end and is_last):
            continue
        target = urljoin(page_url, html.unescape(href))
        if urlparse(target).hostname in {"higueralareal.es", "www.higueralareal.es"} and urlparse(target).path == "/tablon.php":
            pages.append(target)
    return records, pages


def parse_detail(content: str, url: str) -> dict[str, Any]:
    parsed = _Page()
    parsed.feed(content)
    text = _clean(" ".join(parsed.text_parts))
    match = re.search(r"<div\s+id=['\"]agrandar['\"]\s*>.*?<h3[^>]*>.*?</h3>(.*?)<!--ContenidoFin-->", content, re.I | re.S)
    if match:
        block = match.group(1)
        detail = _Page()
        detail.feed(block)
        text = _clean(" ".join(detail.text_parts))
        attachments = []
        for href, label, _css in detail.links:
            target = urljoin(url, html.unescape(href))
            if urlparse(target).scheme in {"http", "https"}:
                attachments.append({"url": target, "titulo": label or None})
        # Image/document links are exposed in page markup; embedded images are retained as attachments too.
        for src in re.findall(r"<(?:img|iframe)[^>]+(?:src|href)=['\"]([^'\"]+)['\"]", block, re.I):
            attachments.append({"url": urljoin(url, html.unescape(src)), "titulo": None})
        return {"descripcion": text, "adjuntos": _unique_links(attachments)}
    return {"descripcion": text, "adjuntos": []}


def _unique_links(links: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for item in links:
        result.setdefault(item["url"], item)
    return list(result.values())


def _identity(rec: dict[str, Any]) -> str:
    title = re.sub(r"\W+", " ", str(rec.get("titulo") or "").casefold()).strip()
    date_value = rec.get("fecha_publicacion") or ""
    # Prefer the official document URL/identifier where present.
    document = rec.get("documento_id") or rec.get("url") or ""
    return hashlib.sha256(f"{title}|{date_value}|{document}".encode()).hexdigest()[:24]


def _cross_source_key(rec: dict[str, Any]) -> str:
    title = re.sub(r"\W+", " ", str(rec.get("titulo") or "").casefold()).strip()
    return f"{title}|{rec.get('fecha_publicacion') or ''}"


def _fetch(url: str, timeout: float = 30) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-higuera-la-real/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.geturl().split("/")[2] not in {"higueralareal.es", "www.higueralareal.es"}:
            raise ValueError(f"Unexpected municipal archive redirect: {response.geturl()}")
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"Municipal archive response too large: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def read_municipal_archive(
    board_url: str = MUNICIPAL_BOARD,
    *,
    fetch: Callable[[str], str] = _fetch,
    max_pages: int = 100,
    max_details: int = 1000,
) -> BoardResult:
    first_url = board_url
    queue = [first_url]
    seen_pages: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    truncated = False
    while queue:
        url = queue.pop(0)
        if url in seen_pages:
            continue
        if len(seen_pages) >= max_pages:
            truncated = True
            break
        try:
            content = fetch(url)
        except Exception:
            truncated = True
            continue
        seen_pages.add(url)
        rows, links = parse_municipal_page(content, url, include_archive_end=(url == first_url))
        # The site keeps emitting a forward link after its final result. An
        # empty result page is that branch's archive end marker; following it
        # creates an unbounded chain of empty offsets. Other queued numbered
        # pages may still contain rows, so continue with the queue.
        if not rows:
            continue
        for row in rows:
            records.setdefault(row["url"], row)
        for link in links:
            if link not in seen_pages and link not in queue:
                queue.append(link)
    if not seen_pages:
        raise RuntimeError(f"Municipal archive inaccessible: {first_url}")

    # Visit individual source pages to retain the full notice text and exposed files.
    for index, row in enumerate(list(records.values())):
        if index >= max_details:
            truncated = True
            break
        try:
            detail = fetch(row["url"])
            row.update(parse_detail(detail, row["url"]))
        except Exception:
            truncated = True
    return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(seen_pages) - 1), truncated=truncated)


def parse_planning_inventory(content: str) -> list[dict[str, Any]]:
    """Read all SITEX register rows whose territorial scope is this municipality."""
    parser = _PlanningRows()
    parser.feed(content)
    result = []
    for row in parser.rows:
        cells = row["cells"]
        if len(cells) < 5 or cells[3].casefold() != "higuera la real":
            continue
        try:
            day, month, year = (int(part) for part in cells[1].split("/"))
            registered = date(year, month, day).isoformat()
        except (ValueError, TypeError):
            registered = None
        url = urljoin("https://sitex.juntaex.es", row.get("href") or f"/SITEX/planeamiento?ptofigura={row['id']}")
        identity = row.get("id") or cells[0]
        result.append({
            "id": "higuera-la-real-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:18],
            "municipio": "Higuera la Real", "codigo_ine": "06067",
            "titulo": f"Instrumento de planeamiento {cells[2]} — {cells[0]}",
            "tipo": cells[2], "expediente": cells[0], "estado": cells[4],
            "fecha": None, "fecha_registro": registered,
            "url": url, "source_url": "https://sitex.juntaex.es/SITEX/ptofiguras/ripu",
            "source": "SITEX Junta de Extremadura", "origen": "registro_instrumentos_planeamiento",
            "publication_ready": False, "geometry_status": "No se extrae geometría de este registro",
            "lat": None, "lon": None, "geometry": None,
        })
    return result


class HigueraLaRealAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://higueralareal.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The formal Gestiona board and the municipal site's dedicated, paginated
        # archive are complementary official mirrors. Union and de-duplicate them.
        results = [read_board(SEDE_BOARD, delay_s=float(self.config.get("request_delay_s", 0.1))),
                   read_municipal_archive(MUNICIPAL_BOARD)]
        merged: dict[str, dict[str, Any]] = {}
        by_title_date: dict[str, str] = {}
        for result in results:
            for source_row in result.anuncios:
                row = dict(source_row)
                key = _cross_source_key(row)
                existing_id = by_title_date.get(key)
                if existing_id:
                    existing = merged[existing_id]
                    urls = set(existing.get("source_urls", [existing.get("url")]))
                    urls.add(row.get("url"))
                    existing["source_urls"] = sorted(x for x in urls if x)
                    for field in ("descripcion", "adjuntos", "expediente", "procedimiento", "categoria", "fecha_fin"):
                        if not existing.get(field) and row.get(field):
                            existing[field] = row[field]
                    continue
                row["id"] = "higuera-la-real-anuncio-" + _identity(row)
                row["source_urls"] = [row["url"]] if row.get("url") else []
                by_title_date[key] = row["id"]
                merged[row["id"]] = row
        return BoardResult(board_url=board_url or SEDE_BOARD, anuncios=list(merged.values()),
                           clicks=sum(result.clicks for result in results),
                           truncated=any(result.truncated for result in results))

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        url = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
        request = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-higuera-la-real/1.0"})
        with urllib.request.urlopen(request, timeout=45) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SITEX planning register exceeds bounded response size")
            rows = parse_planning_inventory(body.decode(response.headers.get_content_charset() or "utf-8", "replace"))
        if not rows:
            raise ValueError("SITEX no longer exposes Higuera la Real planning rows")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
