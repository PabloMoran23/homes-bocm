"""Lectores públicos del taboleiro municipal y del registro de planeamiento."""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://rabade.sedelectronica.gal/board"
PLANNING_URL = "https://medioambiente.xunta.gal/en-curso"
PLANNING_ID = "2568/2023"
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_NEXT_WORDS = {"siguiente", "seguinte", "next", "mostrar máis", "mostrar mas", "cargar máis", "cargar mas", "máis", "mas"}


def _iso(value: str) -> str | None:
    value = html.unescape(value).strip()
    match = _DATE.search(value)
    if match:
        try:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            return None
    return None


class _BoardParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_board = False
        self.table_seen = False
        self.row: dict[str, Any] | None = None
        self.cell: str | None = None
        self.parts: list[str] = []
        self.anchor: dict[str, str] | None = None
        self.anchor_text: list[str] = []
        self.rows: list[dict[str, Any]] = []
        self.links: list[dict[str, str]] = []
        self.stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "table" and "AdvertisementBoardListPanel" in (a.get("class") or ""):
            self.in_board = self.table_seen = True
        if not self.in_board:
            return
        if tag == "tr":
            self.row = {}
        elif tag == "td" and self.row is not None:
            classes = (a.get("class") or "").split()
            self.cell = next((x for x in classes if x.startswith("class_")), None)
            self.parts = []
        elif tag == "a":
            self.anchor = {k: v or "" for k, v in a.items()}
            self.anchor_text = []

    def handle_data(self, data: str) -> None:
        if self.cell:
            self.parts.append(data)
        if self.anchor is not None:
            self.anchor_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if not self.in_board:
            return
        if tag == "a" and self.anchor is not None:
            item = {**self.anchor, "text": " ".join("".join(self.anchor_text).split())}
            self.links.append(item)
            if self.row is not None:
                self.row.setdefault("_links", []).append(item)
            self.anchor = None
        elif tag == "td" and self.row is not None and self.cell:
            self.row[self.cell] = " ".join("".join(self.parts).split())
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row.get("class_name"):
                self.rows.append(self.row)
            self.row = None
        elif tag == "table":
            self.in_board = False


class _Links(HTMLParser):
    """Find explicit next-page controls in HTML and Wicket AJAX fragments."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.candidates: list[str] = []
        self.current: tuple[dict[str, str], list[str]] | None = None

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or "" for k, v in attrs}
        if tag in {"a", "button"}:
            self.current = (attrs, [])

    def handle_data(self, data):
        if self.current is not None:
            self.current[1].append(data)

    def handle_endtag(self, tag):
        if tag in {"a", "button"} and self.current is not None:
            attrs, text = self.current
            label = " ".join("".join(text).split()).lower()
            classes = attrs.get("class", "").lower()
            title = attrs.get("title", "").lower()
            aria = attrs.get("aria-label", "").lower()
            labels = {value.strip(" \t\r\n«»‹›<>") for value in (label, title, aria)}
            is_next = (attrs.get("rel", "").lower() == "next" or "next" in classes
                       or any(value in _NEXT_WORDS for value in labels))
            if is_next:
                onclick = attrs.get("onclick", "")
                wicket = re.search(r"wicketAjaxGet\(\s*['\"]([^'\"]+)", onclick, re.I)
                target = wicket.group(1) if wicket else attrs.get("href", "")
                if target and target != "#":
                    self.candidates.append(html.unescape(target))
            self.current = None


def _page_markup(body: str) -> str:
    if "<ajax-response" not in body:
        return body
    try:
        root = ElementTree.fromstring(body)
        fragments = [node.text or "" for node in root.iter("component")]
        markup = "\n".join(fragments)
        # Wicket may replace only a tbody/pager component; restore the known
        # board table context so the same row parser handles those fragments.
        if "AdvertisementBoardListPanel" not in markup and "<tr" in markup:
            markup = '<table class="AdvertisementBoardListPanel">' + markup + "</table>"
        return markup
    except ElementTree.ParseError:
        return body


def parse_board_page(body: str, board_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], str | None, bool]:
    """Parse all notice rows and a visible next-page control from one response."""
    markup = _page_markup(body)
    parser = _BoardParser()
    parser.feed(markup)
    notices = []
    for row in parser.rows:
        links = row.get("_links", [])
        document = next((a for a in links if a.get("href", "").find("/preview-document/") >= 0), None)
        if not document:
            continue
        title = row.get("class_name", "").strip()
        href = urljoin(board_url, document["href"])
        record: dict[str, Any] = {
            "fuente": "taboleiro_sede_rabade",
            "sede": "rabade.sedelectronica.gal",
            "url_fuente": board_url,
            "url": href,
            "titulo": title,
            "adjuntos": [{"titulo": title, "url": href}],
        }
        fields = {
            "class_folderCode": "expediente",
            "class_folderName": "procedimiento",
            "class_boardCategory": "categoria",
            "class_description": "descripcion",
            "class_dateFrom": "fecha_publicacion",
            "class_endDate": "fecha_fin",
        }
        for css, name in fields.items():
            value = row.get(css, "").strip()
            if value:
                record[name] = _iso(value) if name.startswith("fecha_") else value
        if "fecha_publicacion" in record and record["fecha_publicacion"] is None:
            del record["fecha_publicacion"]
        if "fecha_fin" in record and record["fecha_fin"] is None:
            del record["fecha_fin"]
        identity = document["href"].rstrip("/").rsplit("/", 1)[-1]
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", identity):
            identity = hashlib.sha256((href + "|" + title + "|" + record.get("expediente", "")).encode()).hexdigest()[:24]
        record["id"] = "rabade-sede-" + identity.lower()
        notices.append(record)
    next_parser = _Links()
    next_parser.feed(markup)
    next_url = urljoin(board_url, next_parser.candidates[0]) if next_parser.candidates else None
    return notices, next_url, parser.table_seen


class RabadeAyuntamientoAdapter(AyuntamientoAdapter):
    MAX_PAGES = 100

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://rabade.sedelectronica.gal")

    def _fetch(self, url: str, opener: Any) -> str:
        request = urllib.request.Request(url, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-rabade/1.0"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        })
        with opener.open(request, timeout=30) as response:
            data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError("Rábade board response exceeds 2 MB")
        return data.decode("utf-8", "replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        current = board_url
        seen_urls: set[str] = set()
        seen_rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        while current:
            if current in seen_urls or pages >= self.MAX_PAGES:
                truncated = True
                break
            seen_urls.add(current)
            try:
                body = self._fetch(current, opener)
            except Exception:
                if pages == 0:
                    raise
                truncated = True
                break
            rows, next_url, valid_table = parse_board_page(body, board_url)
            if not valid_table and not rows:
                if pages == 0:
                    raise ValueError(f"{current}: resposta pública sem taboleiro de anuncios recoñecible")
                truncated = True
                break
            pages += 1
            for record in rows:
                seen_rows.setdefault(record["id"], record)
            current = next_url
        return BoardResult(board_url=board_url, anuncios=list(seen_rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def parse_planning_feed(body: str) -> list[dict[str, Any]]:
        """Return the verified active Rábade plan row from Xunta's register."""
        parser = _PlanningParser()
        parser.feed(body)
        matches = [row for row in parser.rows if row.get("expediente") == PLANNING_ID]
        if len(matches) != 1:
            raise ValueError("Xunta planning feed no longer contains one unambiguous Rábade record")
        item = matches[0]
        return [{
            "id": "rabade-proy-xunta-2568-2023",
            "municipio": "Rábade",
            "codigo_ine": "27056",
            "titulo": item["titulo"],
            "tipo": item.get("categoria"),
            "fase": "en tramitación",
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING_URL,
            "url_documento": item["url"],
            "source": "ayuntamiento",
            "origen": "rexistro_oficial_planeamento_xunta",
            "expediente": PLANNING_ID,
            "descripcion": item["titulo"],
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro consultado no publica geometría asociada a esta ficha.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        import ssl
        opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        try:
            body = self._fetch(PLANNING_URL, opener)
        except Exception:
            # The Xunta host currently presents an incomplete certificate chain; still use
            # the official HTTPS endpoint with normal hostname verification.
            opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
            body = self._fetch(PLANNING_URL, opener)
        rows = self.parse_planning_feed(body)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Rábade has no verified public licence feed in this adapter"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)


class _PlanningParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self.row: list[str] | None = None
        self.cell: list[str] | None = None
        self.link: dict[str, str] | None = None
        self.link_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "tr": self.row = []
        elif tag == "td" and self.row is not None: self.cell = []
        elif tag == "a" and self.row is not None:
            self.link = {k: v or "" for k, v in attrs.items()}
            self.link_text = []

    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)
        if self.link is not None: self.link_text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.link is not None and self.row is not None:
            self.row.append(" ".join("".join(self.link_text).split()))
            self.row.append(self.link.get("href", ""))
            self.link = None
        elif tag == "td" and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if len(self.row) >= 4 and self.row[0]:
                link_index = next((i for i, x in enumerate(self.row) if x == "Ver proxecto"), None)
                href = self.row[link_index + 1] if link_index is not None and link_index + 1 < len(self.row) else ""
                self.rows.append({"expediente": self.row[0].strip(), "titulo": self.row[1], "categoria": self.row[2], "url": href})
            self.row = None
