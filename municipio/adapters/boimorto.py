"""Lectores públicos del tablón y del inventario de planeamiento de Boimorto."""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.boimorto.es/sxc/es/informacion/tablon/index.html"
PLANNING_URL = "https://concellodeboimorto.es/es/documentos/34"
USER_AGENT = "homes-municipio-boimorto/1.0"


class _Elements(HTMLParser):
    """Small DOM-like collector for selected HTML nodes, without parser deps."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[dict[str, Any]] = []
        self.nodes: list[dict[str, Any]] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        node = {"tag": tag, "attrs": attrs, "text": "", "children": []}
        if self.stack:
            self.stack[-1]["children"].append(node)
        self.stack.append(node)
        self.nodes.append(node)
        if tag in {"br", "img", "input", "hr", "meta", "link"}:
            self.stack.pop()

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.stack:
            for node in self.stack:
                node["text"] += " " + data + " "


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(s or "")).strip()


def _date(value: str) -> str | None:
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", value or "")
    if not m:
        return None
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None


def parse_listing(document: str, page_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all result cards, with category/date/title and official detail URL."""
    dom = _Elements()
    dom.feed(document)
    rows = []
    for node in dom.nodes:
        if node["tag"] != "div" or "noticia" not in node["attrs"].get("class", "").split():
            continue
        links = [n for n in node["children"] if n["tag"] == "h3"]
        link = next((x for x in dom.nodes if x["tag"] == "a" and x in (links[0]["children"] if links else [])), None)
        # h3 is nested directly under the card, with the linked original category.
        if link is None and links:
            link = next((n for n in links[0]["children"] if n["tag"] == "a"), None)
        if not links or not link or not link["attrs"].get("href"):
            continue
        category = _norm(link["text"])
        full = _norm(node["text"])
        published = _date(full)
        title = full
        if category:
            title = re.sub(r"^" + re.escape(category) + r"\s*", "", title, flags=re.I)
        if published:
            title = re.sub(r"\b\d{1,2}/\d{1,2}/\d{4}\b", "", title, count=1).strip()
        detail = urljoin(page_url, html.unescape(link["attrs"]["href"]))
        rows.append({"url": detail, "titulo": title, "categoria": category,
                     "fecha_publicacion": published})
    # Cards may have nested .noticia elements; keep one record per detail link.
    unique = {}
    for row in rows:
        unique.setdefault(row["url"], row)
    return list(unique.values())


def parse_detail(document: str, detail_url: str, record: dict[str, Any]) -> dict[str, Any]:
    dom = _Elements()
    dom.feed(document)
    fields = dict(record)
    # Prefer the notice's article text; the page heading carries its source category.
    article = next((n for n in dom.nodes if n["tag"] == "div" and "article" in n["attrs"].get("class", "").split()), None)
    if article:
        description = _norm(article["text"])
        if description:
            fields["descripcion"] = description
        exp = re.search(r"\b(?:EXPEDIENTE|EXP)\s*[:.]?\s*([A-Z0-9][A-Z0-9/._-]+)", description, re.I)
        if exp:
            fields["expediente"] = exp.group(1).rstrip(".,;")
    attachments = []
    for n in dom.nodes:
        if n["tag"] != "a" or not n["attrs"].get("href"):
            continue
        href = urljoin(detail_url, html.unescape(n["attrs"]["href"]))
        label = _norm(n["text"])
        if "/export/sites/boimorto/recursos/downloads/Tablon/" in urllib.parse.unquote(href):
            attachments.append({"titulo": label, "url": href})
    if attachments:
        fields["adjuntos"] = attachments
    return fields


def parse_pagination(document: str, page_url: str) -> list[str]:
    """Return the official result-page links in the board's pagination control."""
    match = re.search(r'<div\b[^>]*\bid=["\']pagination["\'][^>]*>(.*?)</nav>', document, re.I | re.S)
    if not match:
        return []
    links = []
    for href in re.findall(r'<a\b[^>]*\bhref=["\']([^"\']+)["\']', match.group(1), re.I):
        target = urljoin(page_url, html.unescape(href))
        if urlparse(target).hostname == urlparse(page_url).hostname:
            links.append(target)
    return list(dict.fromkeys(links))


def parse_planning_inventory(document: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Read the municipality's own PGOM document list, retaining its linked pages."""
    dom = _Elements()
    dom.feed(document)
    rows = []
    def descendants(node):
        for child in node["children"]:
            yield child
            yield from descendants(child)

    pgom_tables = []
    for table in (n for n in dom.nodes if n["tag"] == "table"):
        captions = [n for n in descendants(table) if n["tag"] == "caption"]
        if any(_norm(n["text"]).casefold() == "pgom" for n in captions):
            pgom_tables.append(table)
    for n in (child for table in pgom_tables for child in descendants(table)):
        if n["tag"] != "a" or not n["attrs"].get("href"):
            continue
        href = urljoin(page_url, html.unescape(n["attrs"]["href"]))
        title = _norm(n["text"])
        if urlparse(href).hostname != "concellodeboimorto.es" or not href.startswith("https://concellodeboimorto.es/es/"):
            continue
        if not title or title.lower() == "ver detalles":
            continue
        key = "boimorto-pgom-" + hashlib.sha256(href.encode()).hexdigest()[:20]
        rows.append({"id": key, "municipio": "Boimorto", "codigo_ine": "15010",
                     "titulo": title, "tipo": "inventario municipal del PGOM",
                     "url": href, "inventory_url": page_url, "source": "ayuntamiento",
                     "origen": "inventario_planeamiento", "publication_ready": False,
                     "geometry_status": "unavailable"})
    unique = {r["url"]: r for r in rows}
    if not unique:
        raise ValueError("El inventario municipal del PGOM no contiene enlaces de documentos")
    return list(unique.values())


class BoimortoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.request_delay_s = float(self.config.get("request_delay_s", 0.1))

    def _fetch(self, request: urllib.request.Request) -> str:
        with urllib.request.urlopen(request, timeout=40) as response:
            return response.read().decode("utf-8", "replace")

    def read_anuncios(
        self, board_url: str, *, fetch: Callable[[urllib.request.Request], str] | None = None,
        years: list[int] | None = None, detail: bool = True,
    ) -> BoardResult:
        fetch = fetch or self._fetch
        if urlparse(board_url).hostname != "sede.boimorto.es":
            raise ValueError(f"Host de tablón inesperado: {board_url}")
        current_year = date.today().year
        years = years or list(range(2010, current_year + 1))
        records: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        for year in years:
            data = urllib.parse.urlencode({"query": "", "search": "search",
                                          "startDate": f"01/01/{year}",
                                          "endDate": f"31/12/{year}"}).encode()
            req = urllib.request.Request(board_url, data=data, headers={
                "User-Agent": USER_AGENT, "Content-Type": "application/x-www-form-urlencoded"})
            try:
                source_html = fetch(req)
                pages += 1
                pending = [(source_html, board_url)]
                seen_page_urls = {board_url}
                page_count = 0
                while pending:
                    page_html, page_url = pending.pop(0)
                    page_count += 1
                    listing = parse_listing(page_html, page_url)
                    if not listing and "resultados encontrados" not in _norm(page_html).lower():
                        truncated = True
                    for item in listing:
                        key = item["url"]
                        if key not in records:
                            records[key] = item
                    for next_url in parse_pagination(page_html, page_url):
                        if next_url in seen_page_urls:
                            continue
                        seen_page_urls.add(next_url)
                        if page_count >= 60:
                            truncated = True
                            continue
                        pending.append(("", next_url))
                    # Fetch added pagination links in order. A repeated link or cap
                    # cannot be mistaken for a complete board.
                    if pending and not pending[0][0]:
                        _, next_url = pending.pop(0)
                        if next_url in seen_page_urls:
                            try:
                                time.sleep(self.request_delay_s)
                                page_req = urllib.request.Request(next_url, headers={"User-Agent": USER_AGENT})
                                page_html = fetch(page_req)
                                pages += 1
                                pending.insert(0, (page_html, next_url))
                            except Exception:
                                truncated = True
                # `seen_page_urls` starts with the archive URL to stop self-links.
            except Exception:
                truncated = True
                continue
        if detail:
            for item in records.values():
                try:
                    if self.request_delay_s:
                        time.sleep(self.request_delay_s)
                    req = urllib.request.Request(item["url"], headers={"User-Agent": USER_AGENT})
                    item.update(parse_detail(fetch(req), item["url"], item))
                    pages += 1
                except Exception:
                    truncated = True
        announcements = []
        for item in records.values():
            path = urlparse(item["url"]).path
            stable = "boimorto-tablon-" + hashlib.sha256(path.encode()).hexdigest()[:24]
            announcements.append({"id": stable, "fuente": "sede_boimorto", "url": item["url"],
                                  "fuente_url": board_url, **item})
        return BoardResult(board_url=board_url, anuncios=announcements,
                           clicks=max(0, pages - 1), truncated=truncated)

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        req = urllib.request.Request(PLANNING_URL, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=40) as response:
            if urlparse(response.url).hostname != "concellodeboimorto.es":
                raise ValueError("Redirección inesperada del inventario PGOM")
            body = response.read().decode("utf-8", "replace")
        rows = parse_planning_inventory(body, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_PGOM_document_inventory"}

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
