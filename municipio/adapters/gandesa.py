"""Public notice capture for Gandesa's official municipal pages and e-Tauler."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu.cat/inici.do?idens=4306400000"
AVISOS_URL = "https://gandesa.cat/actualitat/avisos"
OFFICIAL_INFO_URL = "https://gandesa.cat/informacio-oficial"
TRANSPARENCIA_BOARD_URL = (
    "https://seu-e.cat/ca/web/gandesa/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
)

_MONTHS = {
    "gener": 1, "febrer": 2, "marc": 3, "abril": 4, "maig": 5,
    "juny": 6, "juliol": 7, "agost": 8, "setembre": 9,
    "octubre": 10, "novembre": 11, "desembre": 12,
}
_DATE = re.compile(
    r"\b(\d{1,2})\s+(?:(?:de\s+)|(?:d['’]\s*))?([a-zà-ÿ]+)\s+de\s+(\d{4})\b", re.I
)
_NEXT = {"següent", "seguent", "siguiente", "next", "›", ">"}


@dataclass
class _Node:
    tag: str
    attrs: dict[str, str]
    parent: "_Node | None"
    children: list[Any]

    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())


class _Tree(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("root", {}, None, [])
        self.stack = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = _Node(tag.lower(), {k.lower(): (v or "") for k, v in attrs}, self.stack[-1], [])
        self.stack[-1].children.append(node)
        if tag.lower() not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.stack[-1].children.append(data)


def _walk(node: _Node):
    for child in node.children:
        if isinstance(child, _Node):
            yield child
            yield from _walk(child)


def _text(node: _Node) -> str:
    parts: list[str] = []
    def visit(current: _Node) -> None:
        for child in current.children:
            if isinstance(child, _Node):
                visit(child)
            else:
                parts.append(child)
    visit(node)
    return " ".join(" ".join(parts).split())


def _date_in(text: str) -> str | None:
    match = _DATE.search(text.lower())
    if not match:
        return None
    month = _MONTHS.get(match.group(2).replace("ç", "c"))
    if month is None:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def _end_date_in(text: str) -> str | None:
    """Use a date only when the source explicitly marks it as an end date."""
    for match in re.finditer(r"\bfins\s+(?:al|a)\s+", text, re.I):
        value = _date_in(text[match.end():])
        if value:
            return value
    return None


def _parse_avisos_page(html: str, page_url: str) -> list[dict[str, Any]]:
    tree = _Tree()
    tree.feed(html)
    rows = []
    for node in _walk(tree.root):
        if node.tag != "li" or "avis" not in node.classes() or "id" not in node.attrs:
            continue
        descendants = list(_walk(node))
        title_node = next((item for item in descendants if item.tag == "h3"), None)
        if title_node is None:
            continue
        title = _text(title_node)
        if not title:
            continue
        category_node = next((item for item in descendants if "tag" in item.classes()), None)
        category = _text(category_node) if category_node else None
        paragraphs = [_text(item) for item in descendants if item.tag == "p" and _text(item)]
        description = "\n".join(text for text in paragraphs if text != category)
        end_date = next((d for text in paragraphs if (d := _end_date_in(text))), None)
        attachments = []
        for item in descendants:
            if item.tag != "a" or not item.attrs.get("href"):
                continue
            href = urljoin(page_url, item.attrs["href"])
            if urlparse(href).scheme in {"http", "https"} and "/fitxers/" in urlparse(href).path:
                attachments.append({"titulo": _text(item), "url": href})
        source_id = node.attrs["id"]
        rows.append({
            "id": "gandesa-aviso-" + hashlib.sha256(source_id.encode()).hexdigest()[:20],
            "fuente": "gandesa_avisos_municipals",
            "feed": "gandesa_avisos_municipals",
            "sede": "gandesa.cat",
            "documento_id": source_id,
            "url": page_url,
            "fuente_url": page_url,
            "titulo": title,
            "categoria": category,
            "descripcion": description or None,
            "fecha_publicacion": None,
            "fecha_fin": end_date,
            "adjuntos": attachments,
            "evidencia": {"aviso_id": source_id, "clases_html": sorted(node.classes())},
        })
    return rows


def _next_page(html: str, current_url: str) -> str | None:
    tree = _Tree()
    tree.feed(html)
    for node in _walk(tree.root):
        if node.tag != "a" or not node.attrs.get("href"):
            continue
        label = _text(node).lower()
        if node.attrs.get("rel", "").lower() == "next" or label in _NEXT:
            target = urljoin(current_url, node.attrs["href"])
            if urlparse(target).scheme in {"http", "https"}:
                return target
    return None


def _parse_board_page(html: str, page_url: str) -> list[dict[str, Any]]:
    """Parse server-rendered AOC notice records if that public format is exposed."""
    tree = _Tree()
    tree.feed(html)
    rows: list[dict[str, Any]] = []
    candidates = [n for n in _walk(tree.root) if n.tag in {"article", "tr"}]
    for node in candidates:
        descendants = list(_walk(node))
        links = [n for n in descendants if n.tag == "a" and n.attrs.get("href")]
        title_node = next((n for n in descendants if n.tag in {"h2", "h3"}), None)
        if title_node is None:
            title_node = next((n for n in links if _text(n)), None)
        if title_node is None or not _text(title_node):
            continue
        title = _text(title_node)
        href = urljoin(page_url, links[0].attrs["href"]) if links else page_url
        if not href.startswith(("http://", "https://")):
            continue
        identity = href.split("#", 1)[0]
        rows.append({
            "id": "gandesa-etauler-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "aoc_etaluer",
            "feed": "aoc_etaluer",
            "sede": "tauler.seu-e.cat",
            "documento_id": identity,
            "url": href,
            "fuente_url": page_url,
            "titulo": title,
            "descripcion": _text(node),
            "evidencia": {"registro_html": _text(node)},
        })
    return rows


def _fetch(url: str, timeout: int = 25) -> str:
    request = Request(url, headers={"User-Agent": "homes-municipio-gandesa/1.0"})
    with urlopen(request, timeout=timeout) as response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def _collect_pages(start_url: str, fetch: Callable[[str], str], parser: Callable[[str, str], list[dict[str, Any]]], max_pages: int = 100):
    rows: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    url: str | None = start_url
    incomplete = False
    while url:
        if url in visited or len(visited) >= max_pages:
            incomplete = True
            break
        visited.add(url)
        page = fetch(url)
        for row in parser(page, url):
            rows.setdefault(row["id"], row)
        url = _next_page(page, url)
    return list(rows.values()), visited, incomplete


class GandesaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://gandesa.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        try:
            board_rows, board_pages, board_incomplete = _collect_pages(
                board_url, _fetch, _parse_board_page, max_pages=60
            )
            clicks += max(0, len(board_pages) - 1)
            for row in board_rows:
                records.setdefault(row["id"], row)
            # The AOC shell currently returned here has no records and points at
            # missing JS/CSS bundles; a 200 response is not proof of an empty board.
            if not board_rows:
                truncated = True
            truncated = truncated or board_incomplete
        except Exception:
            truncated = True

        try:
            archive_rows, archive_pages, archive_incomplete = _collect_pages(
                AVISOS_URL, _fetch, _parse_avisos_page, max_pages=60
            )
            clicks += max(0, len(archive_pages) - 1)
            for row in archive_rows:
                records.setdefault(row["id"], row)
            truncated = truncated or archive_incomplete
            if not archive_pages:
                truncated = True
        except Exception:
            truncated = True

        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un feed municipal fiable de proyectos urbanísticos."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
