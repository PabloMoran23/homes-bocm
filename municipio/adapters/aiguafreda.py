"""Aiguafreda official notices and current municipal planning records."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

OTHER_NOTICES = "https://www.aiguafreda.cat/ajuntament/altres-anuncis"
POUM_PAGE = "https://www.aiguafreda.cat/ajuntament/normativa/poum?lang=ca"
MAX_PAGES = 100


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.href = None
        self.text = []
        self.links = []
        self.in_text = False
        self.texts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.href = attrs.get("href")
            self.text = []
        if tag in ("p", "h1", "h2", "h3", "li"):
            self.in_text = True

    def handle_data(self, data):
        if self.href is not None:
            self.text.append(data)
        if self.in_text:
            self.texts.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href is not None:
            self.links.append((self.href, " ".join("".join(self.text).split())))
            self.href = None
        if tag in ("p", "h1", "h2", "h3", "li"):
            self.in_text = False


def _fetch(url: str) -> str:
    req = Request(url, headers={"User-Agent": "homes-municipio-aiguafreda/1.0"})
    with urlopen(req, timeout=30) as response:
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError(f"Aiguafreda response exceeds 2 MB: {url}")
        return data.decode(response.headers.get_content_charset() or "utf-8", "replace")


def parse_other_notice_page(html: str, page_url: str = OTHER_NOTICES) -> tuple[list[dict], list[str]]:
    """Return notice-detail links and explicit paging URLs from an official page."""
    parsed = _Links()
    parsed.feed(html)
    base_path = urlparse(page_url).path.rstrip("/") + "/"
    rows = {}
    next_pages = []
    for href, title in parsed.links:
        if not href:
            continue
        url = urljoin(page_url, href)
        path = urlparse(url).path
        if urlparse(url).netloc == urlparse(page_url).netloc and path.startswith(base_path) and path != base_path:
            if title:
                canonical = url.split("?", 1)[0].rstrip("/")
                key = canonical.rsplit("/", 1)[-1]
                rows.setdefault(key, {
                    "id": "aiguafreda-web-" + hashlib.sha256(canonical.encode()).hexdigest()[:20],
                    "fuente": "web_municipal_altres_anuncis", "url": canonical,
                    "titulo": title,
                })
        if title.strip().lower() in {"següent", "siguiente", "next", "més anuncis", "veure més"}:
            next_pages.append(url)
    return list(rows.values()), next_pages


def _read_other_notices(start_url: str = OTHER_NOTICES) -> tuple[list[dict], int, bool]:
    pending = [start_url]
    visited = set()
    rows = {}
    truncated = False
    while pending and len(visited) < MAX_PAGES:
        url = pending.pop(0)
        if url in visited:
            truncated = True
            continue
        visited.add(url)
        try:
            page = _fetch(url)
        except Exception:
            truncated = True
            continue
        found, next_pages = parse_other_notice_page(page, url)
        for rec in found:
            # Preserve the source link and any attachments exposed on its detail page.
            try:
                detail = _fetch(rec["url"])
            except Exception:
                truncated = True
                rows.setdefault(rec["id"], rec)
                continue
            soup = BeautifulSoup(detail, "html.parser")
            body = soup.select_one(".html-content") or soup.body or soup
            links = []
            for anchor in body.select("a[href]"):
                href = anchor.get("href", "")
                target = urljoin(rec["url"], href)
                path = urlparse(target).path.lower()
                if urlparse(target).scheme in ("http", "https") and ("/media/" in path or path.endswith((".pdf", ".doc", ".docx", ".odt"))):
                    links.append({"titulo": anchor.get_text(" ", strip=True) or None, "url": target})
            paragraphs = " ".join(body.stripped_strings)
            if paragraphs:
                rec["descripcion"] = paragraphs[:12000]
            published = re.search(r"publicat el\s+(\d{1,2})\.(\d{1,2})\.(\d{4})", paragraphs, re.I)
            if published:
                try:
                    rec["fecha_publicacion"] = date(int(published[3]), int(published[2]), int(published[1])).isoformat()
                except ValueError:
                    pass
            if links:
                rec["adjuntos"] = links
            rows.setdefault(rec["id"], rec)
        pending.extend(u for u in next_pages if u not in visited)
    if pending:
        truncated = True
    return list(rows.values()), len(visited), truncated


def parse_planning(html: str) -> list[dict]:
    """Extract distinct, named current POUM modification dossiers and BOP dates."""
    soup = BeautifulSoup(html, "html.parser")
    heading = next((h for h in soup.find_all(("h1", "h2", "h3"))
                    if "EXPEDIENTS EN TRÀMIT" in h.get_text(" ", strip=True).upper()), None)
    if heading is None:
        raise ValueError("Aiguafreda POUM page does not expose its in-process planning list")
    section = heading.find_parent("div", class_="html-content") or heading.parent
    children = [child for child in section.children if getattr(child, "name", None)]
    try:
        start = children.index(heading)
    except ValueError:
        start = next((i for i, child in enumerate(children) if child is heading), 0)
    blocks = children[start + 1:]
    records = []
    current = None
    for block in blocks:
        if block.name in ("h1", "h2", "h3"):
            break
        text = " ".join(block.stripped_strings)
        if block.name == "p" and re.match(r"MODIFICACI[ÓO] PUNTUAL DEL PLA D'ORDENACI[ÓO] URBAN[ÍI]STICA MUNICIPAL", text, re.I):
            if current:
                records.append(current)
            current = {"titulo": text, "descripcion": [text], "documentos": []}
        elif current and text:
            current["descripcion"].append(text)
            for anchor in block.select("a[href]"):
                current["documentos"].append({
                    "titulo": anchor.get_text(" ", strip=True) or None,
                    "url": urljoin(POUM_PAGE, anchor["href"]),
                })
    if current:
        records.append(current)
    if not records:
        raise ValueError("Aiguafreda POUM page contains no named planning dossiers")
    rows = []
    for record in records:
        title = record["titulo"]
        excerpt = " ".join(record["descripcion"])
        date_match = re.search(r"(?:BOPB\s*)(\d{2})\.(\d{2})\.(\d{4})", excerpt, re.I)
        published = None
        if date_match:
            try:
                published = date(int(date_match[3]), int(date_match[2]), int(date_match[1])).isoformat()
            except ValueError:
                pass
        title_key = hashlib.sha256(title.lower().encode()).hexdigest()[:16]
        rows.append({
            "id": "aiguafreda-proy-" + title_key,
            "municipio": "Aiguafreda", "codigo_ine": "08014",
            "titulo": title, "tipo": "modificacion_planeamiento_urbanistico",
            "fecha": None, "fecha_publicacion": published,
            "url": POUM_PAGE, "source": "ayuntamiento",
            "origen": "expedients_en_tramit_poum", "descripcion": excerpt,
            "documentos": record["documentos"], "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "No se verificó geometría asociada al expediente",
        })
    return rows


class AiguafredaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.aiguafreda.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The main eAdministració board uses the shared Gestiona session/AJAX reader.
        try:
            board = read_board(board_url)
            board_rows = board.anuncios
            board_clicks = board.clicks
            board_truncated = board.truncated
        except Exception:
            board_rows = []
            board_clicks = 0
            board_truncated = True
        other, _pages_visited, other_truncated = _read_other_notices()
        all_rows = []
        seen = set()
        for rec in board_rows:
            rec = {**rec, "lista_url": board_url, "lista_origen": "tauler_gestio"}
            identity = (" ".join(str(rec.get("titulo") or "").casefold().split()), rec.get("fecha_publicacion"))
            all_rows.append(rec)
            seen.add(identity)
        for rec in other:
            rec = {**rec, "lista_url": OTHER_NOTICES, "lista_origen": "altres_anuncis"}
            identity = (" ".join(str(rec.get("titulo") or "").casefold().split()), rec.get("fecha_publicacion"))
            if identity not in seen:
                all_rows.append(rec)
                seen.add(identity)
        return BoardResult(board_url=board_url, anuncios=all_rows,
                           clicks=board_clicks, truncated=board_truncated or other_truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, parse_planning(_fetch(POUM_PAGE)))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        result = self._write(out_jsonl, [])
        result.update(status="disabled", reason="No verified public licence-grant register")
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
