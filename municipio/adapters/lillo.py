"""Fuentes oficiales de planeamiento de Lillo; anuncios leídos por Gestiona compartido."""
from __future__ import annotations

import hashlib
import html as html_lib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://www.aytodelillo.es/areas-y-servicios/urbanismo/urbanismo-e-infraestructuras-publicas"
AVISOS_URL = "https://www.aytodelillo.es/ayuntamiento/avisos"
USER_AGENT = "homes-municipio-lillo/1.0"
MONTHS = {name: index for index, name in enumerate(
    ("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre").split(), 1
)}


def _strip(value: str) -> str:
    return " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", value)).split())


def _iso_spanish(value: str) -> str | None:
    match = re.search(r"(\d{1,2})\s+([A-Za-záéíóúñ]+)\s+(\d{4})", value.lower())
    if not match or match.group(2) not in MONTHS:
        return None
    from datetime import date
    try:
        return date(int(match.group(3)), MONTHS[match.group(2)], int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_avisos_page(page: str, page_url: str = AVISOS_URL) -> tuple[list[dict], str | None]:
    """Parse the full official Joomla Avisos list page, with its exposed next link."""
    records = []
    for row in re.findall(r"<tr\b[^>]*class=[\"'][^\"']*cat-list-row[^\"']*[\"'][^>]*>.*?</tr>", page, re.I | re.S):
        title_cell = re.search(r"<td\b[^>]*class=[\"'][^\"']*list-title[^\"']*[\"'][^>]*>(.*?)</td>", row, re.I | re.S)
        date_cell = re.search(r"<td\b[^>]*class=[\"'][^\"']*list-date[^\"']*[\"'][^>]*>(.*?)</td>", row, re.I | re.S)
        link = re.search(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", title_cell.group(1), re.I | re.S) if title_cell else None
        if not link:
            continue
        url = urljoin(page_url, html_lib.unescape(link.group(1)))
        if urlparse(url).hostname not in {"www.aytodelillo.es", "aytodelillo.es"}:
            continue
        records.append({
            "titulo": _strip(link.group(2)),
            "url": url,
            "fecha_publicacion": _iso_spanish(_strip(date_cell.group(1))) if date_cell else None,
        })
    next_url = None
    for anchor in re.finditer(r"<a\b([^>]*)>(.*?)</a>", page, re.I | re.S):
        attrs, text = anchor.group(1), _strip(anchor.group(2)).lower()
        href = re.search(r"href=[\"']([^\"']+)[\"']", attrs, re.I)
        if href and (re.search(r"rel=[\"']next[\"']", attrs, re.I) or text in {"siguiente", "›", "»", "next"}):
            next_url = urljoin(page_url, html_lib.unescape(href.group(1)))
            break
    return records, next_url


class _ArticleBody(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.parts: list[str] = []
        self.attachments: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if self.depth == 0 and tag == "div" and attrs.get("itemprop") == "articleBody":
            self.depth = 1
        elif self.depth:
            if tag == "div":
                self.depth += 1
            if tag == "a" and attrs.get("href"):
                self.attachments.append(attrs["href"])

    def handle_endtag(self, tag):
        if self.depth:
            if tag == "div":
                self.depth -= 1
            elif tag in {"p", "br", "li", "h2", "h3"}:
                self.parts.append(" ")

    def handle_data(self, data):
        if self.depth:
            self.parts.append(data)


class _Planning(HTMLParser):
    """Collect downloadable rows following the official Normas Subsidiarias heading."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_heading = False
        self.in_table = False
        self.in_row = False
        self.in_cell = False
        self.heading_seen = False
        self.cell = ""
        self.cells: list[str] = []
        self.row: list[str] = []
        self.documents: list[dict[str, str]] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("h3", "h4", "h5"):
            self.in_heading = True
        elif tag == "table" and not self.heading_seen:
            self.in_table = True
        elif tag == "tr" and self.in_table:
            self.in_row, self.row = True, []
        elif tag in ("td", "th") and self.in_row:
            self.in_cell, self.cell = True, ""
        elif tag == "a" and self.in_cell:
            href = attrs.get("href", "")
            if href:
                self.link = href

    def handle_data(self, data):
        if self.in_heading and "normas subsidiarias de lillo" in data.lower():
            self.heading_seen = True
        if self.in_cell:
            self.cell += data

    def handle_endtag(self, tag):
        if tag in ("h3", "h4", "h5"):
            self.in_heading = False
        elif tag in ("td", "th") and self.in_cell:
            self.row.append(" ".join(self.cell.split()))
            self.in_cell = False
            self.cell = ""
        elif tag == "tr" and self.in_row:
            if self.heading_seen and len(self.row) >= 2:
                title, label = self.row[0], self.row[1]
                # The corresponding link is supplied by the row's anchor in a
                # separate pass to keep this parser's text collection simple.
                if title and title.lower() != "título":
                    self.documents.append({"titulo": title, "label": label})
            self.in_row = False
        elif tag == "table" and self.in_table:
            self.in_table = False


def parse_planning(html: str, source_url: str = PLANNING_URL) -> list[dict]:
    """Return the published municipal planning instrument and its official PDFs."""
    # Parse complete table rows with a small HTML parser so only links in the
    # planning inventory, rather than unrelated site navigation, are retained.
    parser = _Planning()
    parser.feed(html)
    if not parser.heading_seen:
        raise ValueError("Lillo planning heading is missing")
    table_match = re.search(
        r"<h[3-5][^>]*>.*?Normas\s+subsidiarias\s+de\s+Lillo.*?</h[3-5]>\s*(<table\b.*?</table>)",
        html, re.I | re.S,
    )
    if not table_match:
        raise ValueError("Lillo planning document inventory is missing")
    table = table_match.group(1)
    documents = []
    for row in re.findall(r"<tr\b.*?</tr>", table, re.I | re.S):
        cells = re.findall(r"<(?:td|th)\b[^>]*>(.*?)</(?:td|th)>", row, re.I | re.S)
        if len(cells) < 2:
            continue
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", cells[0])).strip()
        hrefs = re.findall(r"href=[\"']([^\"']+)[\"']", cells[1], re.I)
        if not title or title.lower() == "título" or not hrefs:
            continue
        target = urljoin(source_url, hrefs[0])
        if urlparse(target).scheme != "https" or urlparse(target).hostname not in {"aytodelillo.es", "www.aytodelillo.es"}:
            continue
        documents.append({"titulo": title, "url": target})
    if not documents:
        raise ValueError("No official Lillo planning documents found")
    instrument_url = source_url
    stable = hashlib.sha256(instrument_url.encode()).hexdigest()[:16]
    return [{
        "id": f"lillo-plan-{stable}",
        "municipio": "Lillo",
        "codigo_ine": "45084",
        "titulo": "Normas Subsidiarias de Lillo",
        "tipo": "instrumento de planeamiento urbanístico",
        "url": source_url,
        "url_documentos": [d["url"] for d in documents],
        "documentos": documents,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_municipal",
        "fecha": None,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se ofrece geometría estructurada vinculada al instrumento",
    }]


class LilloAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://aytodelillo.sedelectronica.es")

    @staticmethod
    def _fetch(url: str) -> tuple[str, str]:
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname not in {"www.aytodelillo.es", "aytodelillo.es"}:
                raise ValueError("Unexpected Lillo Avisos redirect")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Lillo Avisos response exceeds limit")
            return body.decode(response.headers.get_content_charset() or "utf-8"), response.geturl()

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the Gestiona board and all pages/articles in the municipal Avisos list."""
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        by_id = {row["id"]: row for row in board.anuncios}
        visited: set[str] = set()
        page_url: str | None = AVISOS_URL
        notice_truncated = False
        while page_url and len(visited) < 100:
            if page_url in visited:
                notice_truncated = True
                break
            visited.add(page_url)
            try:
                page, final_url = self._fetch(page_url)
            except Exception:
                notice_truncated = True
                break
            parsed, next_url = parse_avisos_page(page, final_url)
            for item in parsed:
                canonical = item["url"]
                uid = "lillo-aviso-" + hashlib.sha256(canonical.encode()).hexdigest()[:20]
                record = {
                    "id": uid,
                    "fuente": "web_avisos_municipales",
                    "sede": "www.aytodelillo.es",
                    "url": canonical,
                    "url_fuente": AVISOS_URL,
                    "titulo": item["titulo"],
                    "fecha_publicacion": item["fecha_publicacion"],
                    "categoria": "Avisos",
                }
                try:
                    detail, _ = self._fetch(canonical)
                    body = _ArticleBody()
                    body.feed(detail)
                    description = " ".join("".join(body.parts).split())
                    if description:
                        record["descripcion"] = description
                    attachments = []
                    for href in body.attachments:
                        target = urljoin(canonical, html_lib.unescape(href))
                        if urlparse(target).scheme in {"http", "https"} and target not in attachments:
                            attachments.append(target)
                    if attachments:
                        record["adjuntos"] = attachments
                except Exception:
                    notice_truncated = True
                by_id.setdefault(uid, record)
            page_url = next_url
        if page_url:
            notice_truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks + max(0, len(visited) - 1),
            truncated=board.truncated or notice_truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(PLANNING_URL, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname not in {"aytodelillo.es", "www.aytodelillo.es"}:
                raise ValueError("Unexpected Lillo planning redirect")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Lillo planning source exceeds response limit")
            rows = parse_planning(body.decode(response.headers.get_content_charset() or "utf-8"), PLANNING_URL)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
