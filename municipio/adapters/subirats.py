"""Public Subirats notices from the AOC e-TAULER and municipal notice mirror."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=827320002"
API = "https://tauler.seu-e.cat/api"
ENS = "827320002"
MUNICIPAL_INFO = "https://subirats.cat/expedients-informacio-publica/"
USER_AGENT = "homes-municipio-subirats/1.0"
PAGE_SIZE = 25


def _request(url: str, *, data: bytes | None = None) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if data is not None:
        headers.update({"Content-Type": "application/json", "Origin": "https://tauler.seu-e.cat",
                        "Referer": BOARD_URL})
    req = Request(url, data=data, headers=headers)
    with urlopen(req, timeout=40) as response:
        body = response.read(5_000_001)
    if len(body) > 5_000_000:
        raise ValueError(f"Resposta excessiva: {url}")
    return body


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _detail_url(edicte_id: str) -> str:
    return f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={edicte_id}"


def _category(source: dict[str, Any]) -> str | None:
    # Keep every original classification (matter, provenance and document type).
    parts = []
    for item in source.get("classificacions") or []:
        value = " / ".join(str(item[k]).strip() for k in ("concepte", "categoria", "subcategoria")
                           if item.get(k))
        if value and value not in parts:
            parts.append(value)
    return "; ".join(parts) or None


def parse_tauler_page(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-TAULER page, retaining active and historic notices."""
    rows = []
    for source in payload.get("edictes", []):
        edicte_id = str(source.get("id_edicte") or "").strip()
        title = str(source.get("titol") or "").strip()
        if not edicte_id or not title:
            continue
        rows.append({
            "id": f"subirats-etauler-{edicte_id}", "fuente": "etauler-subirats",
            "documento_id": edicte_id, "url": _detail_url(edicte_id), "titulo": title,
            "descripcion": str(source.get("descripcio") or "").strip() or None,
            "fecha_publicacion": _iso(source.get("data_publicacio")),
            "fecha_fin": _iso(source.get("data_retirada")),
            "categoria": _category(source), "estado": ",".join(source.get("tags") or []),
            "procedimiento": None, "expediente": None, "adjuntos": [],
        })
    return rows


class _InfoPage(HTMLParser):
    """Extract announcement links from the municipality's public information list."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, Any]] = []
        self.stack: list[dict[str, Any]] = []
        self.anchor: dict[str, Any] | None = None
        self.strong: list[str] | None = None
        self.current_title = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag in ("article", "li"):
            card = {"text": [], "links": [], "title": self.current_title}
            self.stack.append(card)
        if tag == "strong":
            self.strong = []
        if tag == "a" and self.stack:
            self.anchor = {"href": attrs.get("href", ""), "text": []}

    def handle_data(self, data: str) -> None:
        for card in self.stack:
            card["text"].append(data)
        if self.anchor is not None:
            self.anchor["text"].append(data)
        if self.strong is not None:
            self.strong.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.anchor is not None:
            if self.stack:
                self.stack[-1]["links"].append(self.anchor)
            self.anchor = None
        if tag == "strong" and self.strong is not None:
            self.current_title = " ".join("".join(self.strong).split())
            self.strong = None
        if tag in ("article", "li") and self.stack:
            self.cards.append(self.stack.pop())


def parse_municipal_info_page(page: str) -> list[dict[str, Any]]:
    """Normalize BOPB edicts linked from Subirats' dedicated public-information page."""
    parser = _InfoPage()
    parser.feed(page)
    output = []
    seen: set[str] = set()
    for card in parser.cards:
        text = " ".join(" ".join(card["text"]).split())
        link = next((a for a in card["links"] if "bop.diba.cat/anunci/" in a["href"]), None)
        if not link:
            continue
        href = link["href"].replace("http://", "https://", 1)
        match = re.search(r"/anunci/(\d+)", href)
        identity = match.group(1) if match else hashlib.sha256(href.encode()).hexdigest()[:20]
        if identity in seen:
            continue
        seen.add(identity)
        link_text = " ".join(link["text"]).strip()
        title = card.get("title") or text.replace(link_text, "").strip(" |–—-:") or link_text or "Edicte municipal"
        date_match = re.search(r"\((\d{2}/\d{2}/\d{4})\)", link_text)
        output.append({
            "id": f"subirats-info-publica-{identity}", "fuente": "subirats-info-publica",
            "documento_id": identity, "url": MUNICIPAL_INFO, "titulo": title,
            "descripcion": None,
            "fecha_publicacion": _iso(date_match.group(1)) if date_match else None,
            "fecha_fin": None, "categoria": "Expedients en informació pública",
            "expediente": None, "procedimiento": None,
            "adjuntos": [
                {"titulo": "Edicte BOPB", "url": href},
                *[{
                    "titulo": " ".join(a["text"]).strip() or "Document municipal",
                    "url": a["href"].replace("http://", "https://", 1),
                } for a in card["links"] if a is not link and a.get("href", "").startswith(("http://", "https://"))],
            ],
        })
    return output


def _read_json(url: str, *, data: bytes | None = None) -> dict[str, Any]:
    return json.loads(_request(url, data=data).decode("utf-8"))


class SubiratsAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://subirats.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        by_id: dict[str, dict[str, Any]] = {}
        page = 0
        total_pages: int | None = None
        truncated = False
        pages_visited = 0
        # State 0 is the public "all" view; states 1 and 2 separately expose
        # active and historic notices. This preserves the complete archive.
        while total_pages is None or page < total_pages:
            query = urlencode({"page": page, "size": PAGE_SIZE,
                               "sort": "dataPublicacioEfectiva,desc", "ens": ENS, "locale": "ca"})
            payload = _read_json(f"{API}/edictes?{query}", data=b'{"conceptes":[],"cerca":"","destacat":null,"state":"0"}')
            pages_visited += 1
            if payload.get("currentPage") != page:
                truncated = True
                break
            rows = parse_tauler_page(payload)
            for row in rows:
                by_id.setdefault(row["id"], row)
            reported_pages = payload.get("totalPages")
            if not isinstance(reported_pages, int) or reported_pages < 1:
                # Empty archives can be complete only when the source explicitly reports zero.
                if payload.get("totalEdictes") == 0 and not rows:
                    total_pages = 0
                    break
                truncated = True
                break
            total_pages = reported_pages
            if page < total_pages - 1 and not rows:
                truncated = True
                break
            page += 1

        # This is a dedicated municipal list which links to its notices in BOPB.
        # It is separate from the general provincial gazette and is unioned by ID.
        try:
            req = Request(MUNICIPAL_INFO, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
            with urlopen(req, timeout=40) as response:
                body = response.read(5_000_001)
                if len(body) > 5_000_000:
                    raise ValueError("Respuesta excesiva: expedients en informació pública")
                page_html = body.decode(response.headers.get_content_charset() or "utf-8")
            for row in parse_municipal_info_page(page_html):
                by_id.setdefault(row["id"], row)
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=pages_visited, truncated=truncated)

    # There is no verified municipal license feed in this adapter.
    @staticmethod
    def _empty(path) -> dict[str, Any]:
        from pathlib import Path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl, state_path): return self._empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl, state_path): return self._empty(out_jsonl)
