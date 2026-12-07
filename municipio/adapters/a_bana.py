"""Public notice board and verified planning inventory for A Baña."""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.concellodabana.gal/sxc/gl/informacion/tablon/index.html"
SIOTUGA = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
PXOM = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/ABANA/documents/0054no001.pdf"
USER_AGENT = "homes-municipio-a-bana/1.0"
DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
EXP = re.compile(r"\bEXP(?:EDIENTE)?\s*[:.]?\s*([A-Z0-9][A-Z0-9./_-]+)", re.I)


@dataclass
class _Node:
    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list[Any] = field(default_factory=list)

    def text(self) -> str:
        value = " ".join(child.text() if isinstance(child, _Node) else child for child in self.children)
        return re.sub(r"\s+", " ", value).strip()

    def descendants(self, tag: str | None = None):
        for child in self.children:
            if isinstance(child, _Node):
                if tag is None or child.tag == tag:
                    yield child
                yield from child.descendants(tag)

    def has_class(self, cls: str) -> bool:
        return cls in self.attrs.get("class", "").split()


class _Tree(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _Node("root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = _Node(tag.lower(), {k.lower(): (v or "") for k, v in attrs})
        self.stack[-1].children.append(node)
        if tag.lower() not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        for pos in range(len(self.stack) - 1, 0, -1):
            if self.stack[pos].tag == tag:
                del self.stack[pos:]
                break

    def handle_data(self, data):
        if data.strip():
            self.stack[-1].children.append(data)


def _tree(html: str) -> _Node:
    parser = _Tree()
    parser.feed(html)
    return parser.root


def _iso(value: str) -> str | None:
    match = DMY.search(value)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_listing(html: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], list[str]]:
    """Return every notice row on a board page and its advertised page links."""
    root = _tree(html)
    rows = []
    for node in root.descendants("div"):
        if not node.has_class("noticia"):
            continue
        link = next((a for a in node.descendants("a") if "/informacion/tablon/" in a.attrs.get("href", "")), None)
        if link is None:
            continue
        category = link.text()
        paras = [p.text() for p in node.descendants("p") if p.text()]
        published = next((_iso(x) for x in paras if _iso(x)), None)
        title = next((x for x in paras if _iso(x) is None), "")
        url = urljoin(page_url, link.attrs["href"])
        rows.append({"url": url, "categoria": category or None, "titulo": title, "fecha_publicacion": published})

    pages = []
    for node in root.descendants("a"):
        href = node.attrs.get("href", "")
        if re.search(r"[?&]page=\d+", href):
            pages.append(urljoin(page_url, href))
    # Keep pagination URLs only: notice paths never carry a page parameter.
    pages = list(dict.fromkeys(u for u in pages if "/informacion/tablon/index.html?" in u))
    return rows, pages


def _notice_metadata(html: str, summary: dict[str, Any]) -> dict[str, Any]:
    root = _tree(html)
    headings = [n.text() for n in root.descendants("h2") if n.text()]
    title = next((n.text() for n in root.descendants("p") if n.has_class("top40") and n.text()), summary["titulo"])
    article = next((n for n in root.descendants("div") if n.has_class("article")), None)
    description = article.text() if article else None
    document_text = description or ""
    exp_match = EXP.search(document_text)
    attachments = []
    if article:
        for anchor in article.descendants("a"):
            href = anchor.attrs.get("href", "")
            if href and "/export/sites/" in href:
                attachments.append({"titulo": anchor.text(), "url": urljoin(summary["url"], href)})
    return {
        "titulo": title,
        "categoria": headings[0] if headings else summary.get("categoria"),
        "fecha_publicacion": summary.get("fecha_publicacion") or next((_iso(n.text()) for n in root.descendants("div") if _iso(n.text())), None),
        "expediente": exp_match.group(1).rstrip(".,;") if exp_match else None,
        "descripcion": description,
        "adjuntos": attachments,
    }


class ABanaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.concellodabana.gal")

    def _fetch(self, url: str) -> str:
        fetch: Callable[[str], str] | None = self.config.get("fetch")
        if fetch:
            return fetch(url)
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=35) as response:
            body = response.read(3_000_001)
            if len(body) > 3_000_000:
                raise ValueError(f"oversized response: {url}")
            return body.decode(response.headers.get_content_charset() or "utf-8", "replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        delay = float(self.config.get("request_delay_s", 0.1))
        sleep: Callable[[float], None] = self.config.get("sleep", time.sleep)
        max_pages = int(self.config.get("max_board_pages", 100))
        first = self._fetch(board_url)
        summaries, page_links = parse_listing(first, board_url)
        if not summaries:
            raise ValueError(f"No se reconocieron anuncios en el tablón oficial: {board_url}")
        pages = [board_url]
        # Follow the links exposed by the board. The live board exposes pages 1–10
        # (100 most recent); it has no unfiltered archive endpoint.
        for link in page_links:
            if re.search(r"[?&]page=1(?:&|$)", link):
                continue  # page 1 is the already-read canonical first page
            if link not in pages:
                pages.append(link)
        truncated = len(pages) > max_pages
        pages = pages[:max_pages]
        by_url = {r["url"]: r for r in summaries}
        visited_pages = {pages[0]}
        for page_url in pages[1:]:
            try:
                if delay:
                    sleep(delay)
                page_rows, _ = parse_listing(self._fetch(page_url), page_url)
                visited_pages.add(page_url)
                if not page_rows:
                    truncated = True
                    continue
                for row in page_rows:
                    by_url.setdefault(row["url"], row)
            except Exception:
                truncated = True

        records = []
        for summary in by_url.values():
            try:
                if delay:
                    sleep(delay)
                meta = _notice_metadata(self._fetch(summary["url"]), summary)
            except Exception:
                truncated = True
                meta = {k: summary.get(k) for k in ("titulo", "categoria", "fecha_publicacion")}
                meta.update({"expediente": None, "descripcion": None, "adjuntos": []})
            identity = summary["url"]
            records.append({
                "id": "abana-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
                "fuente": "sede_municipal_a_bana",
                "url": summary["url"],
                "titulo": meta.get("titulo") or summary["titulo"],
                "fecha_publicacion": meta.get("fecha_publicacion"),
                "fecha_fin": None,
                "expediente": meta.get("expediente"),
                "categoria": meta.get("categoria") or summary.get("categoria"),
                "descripcion": meta.get("descripcion"),
                "procedimiento": None,
                "adjuntos": meta.get("adjuntos", []),
            })

        # The board says it only shows the 100 newest entries. Its search form can
        # locate records by query/date, but there is no complete unfiltered archive.
        if len(records) >= 100:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=records, clicks=max(0, len(visited_pages) - 1), truncated=truncated)

    @staticmethod
    def parse_anuncios_page(html: str, page_url: str = BOARD):
        return parse_listing(html, page_url)

    def _plan_records(self) -> list[dict[str, Any]]:
        # SIOTUGA's municipal inventory identifies the current general plan and
        # offers a WMS link; its document inventory is linked from the same feed.
        return [{
            "id": "abana-pxom-15007-2003-06-26",
            "municipio": "A Baña", "codigo_ine": "15007", "titulo": "Plan general de ordenación municipal de A Baña",
            "tipo": "Plan general de ordenación municipal", "fase": "vigente según SIOTUGA",
            "fecha": None, "fecha_aprob": "2003-06-26", "fecha_publicacion": None,
            "url": SIOTUGA, "url_documento": PXOM, "source": "xunta_siotuga",
            "origen": "planeamiento_municipal", "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "SIOTUGA publica un servicio WMS; no se ha verificado geometría de expediente individual.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._plan_records()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SIOTUGA, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
