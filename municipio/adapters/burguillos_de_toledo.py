"""Municipal notice capture: Gestiona e-sede plus the official bandos archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BANDOS_URL = "https://www.burguillosdetoledo.org/bandos/"
BOARD_URL = "https://burguillosdetoledo.sedelectronica.es/board/"
USER_AGENT = "homes-municipio-burguillos-de-toledo/1.0"


class _BandosParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []
        self._class = ""
        self._title_attr = ""
        self._date: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "article":
            self._class = "article"
        if tag == "time":
            self._date = attrs.get("datetime")
        if tag == "a" and attrs.get("href"):
            self._href, self._text = attrs["href"], []
            self._title_attr = attrs.get("title") or ""

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            title = " ".join(" ".join(self._text).split()) or self._title_attr
            if title:
                self.links.append((self._href, title, self._date or ""))
            self._href = None
            self._text = []
            self._title_attr = ""


def _get(url: str) -> str:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=30) as response:
        payload = response.read(2_000_001)
        if len(payload) > 2_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        return payload.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def parse_bandos_page(body: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    parser = _BandosParser()
    parser.feed(body)
    rows: dict[str, dict[str, Any]] = {}
    next_pages: list[str] = []
    for href, title, published in parser.links:
        absolute = urljoin(page_url, href)
        path = urlparse(absolute).path
        if re.search(r"/page/\d+/?$", path) or "next" in href.lower():
            if urlparse(absolute).netloc == urlparse(BANDOS_URL).netloc:
                next_pages.append(absolute)
            continue
        if urlparse(absolute).netloc != urlparse(BANDOS_URL).netloc or path.rstrip("/") in ("", "/bandos"):
            continue
        if path.rstrip("/") == "/bandos":
            continue
        if title.lower() in {"leer más", "leer mas", "saltar al contenido"}:
            # Resolve the card's post URL from the enclosing card in the second pass below.
            continue
        key = "burguillos-bando-" + hashlib.sha256(absolute.encode()).hexdigest()[:20]
        if "bando" in title.lower() or "campaña" in title.lower() or "votaciones" in title.lower() or path.count("/") >= 3:
            rows[key] = {
                "id": key, "fuente": "web_municipal_bandos", "sede": urlparse(absolute).netloc,
                "url": absolute, "titulo": title, "fecha_publicacion": published or None,
                "categoria": "Bando municipal"}
    # WordPress card titles link directly to each post; ignore generic nav links.
    return list(rows.values()), list(dict.fromkeys(next_pages))


class BurguillosDeToledoAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        official_board = read_board(board_url)
        rows = {row["id"]: row for row in official_board.anuncios}
        visited: set[str] = set()
        queue = [BANDOS_URL]
        truncated = official_board.truncated
        while queue:
            page = queue.pop(0)
            if page in visited:
                truncated = True
                continue
            visited.add(page)
            try:
                body = _get(page)
                parsed = _BandosParser()
                parsed.feed(body)
                # Collect article entries by extracting post links and their visible titles.
                for href, title, published in parsed.links:
                    absolute = urljoin(page, href)
                    u = urlparse(absolute)
                    if u.netloc != urlparse(BANDOS_URL).netloc:
                        continue
                    if re.search(r"/page/\d+/?$", u.path):
                        if absolute not in visited:
                            queue.append(absolute)
                        continue
                    if u.path.rstrip("/") == "/bandos" or title.lower() in {"leer más", "leer mas", "saltar al contenido"}:
                        continue
                    if len(u.path.strip("/").split("/")) < 2:
                        continue
                    identity = "burguillos-bando-" + hashlib.sha256(absolute.encode()).hexdigest()[:20]
                    if identity not in rows:
                        record = {"id": identity, "fuente": "web_municipal_bandos", "sede": u.netloc,
                                  "url": absolute, "titulo": title, "fecha_publicacion": published or None,
                                  "categoria": "Bando municipal"}
                        try:
                            detail = _get(absolute)
                            detail_parser = _BandosParser()
                            detail_parser.feed(detail)
                            if "<h1" in detail:
                                h1 = re.search(r'<h1[^>]*>(.*?)</h1>', detail, re.I | re.S)
                                if h1:
                                    record["titulo"] = re.sub(r"<[^>]+>", " ", h1.group(1)).strip()
                            desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)', detail, re.I)
                            if desc:
                                record["descripcion"] = desc.group(1)
                            attachments = re.findall(r'href=["\']([^"\']+\.pdf(?:\?[^"\']*)?)["\']', detail, re.I)
                            if attachments:
                                record["adjuntos"] = list(dict.fromkeys(urljoin(absolute, href) for href in attachments))
                        except Exception:
                            truncated = True
                        rows[identity] = record
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=official_board.clicks + max(0, len(visited)-1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public planning feed verified; the municipal Urbanismo archive exposes application forms, not published planning records."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public register of granted licences verified."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
