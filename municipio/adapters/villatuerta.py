"""Read the public Villatuerta Sedipualb@ notice board and its archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = 'https://sedeelectronica.villatuerta.es/tablondeanuncios/'
BOARD = BASE + 'default.aspx'
ARCHIVE = BOARD + '?pub=false'
RSS = BASE + 'tablon_rss.aspx'
HOST = 'sedeelectronica.villatuerta.es'
_DATE = re.compile(r'(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)')


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.in_link = False
        self.link_href = ''
        self.link_text: list[str] = []
        self.text: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {'script', 'style'}:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag == 'a':
            self.in_link, self.link_href, self.link_text = True, attrs.get('href', ''), []

    def handle_data(self, data):
        if self.skip_depth:
            return
        self.text.append(data)
        if self.in_link:
            self.link_text.append(data)

    def handle_endtag(self, tag):
        if tag in {'script', 'style'} and self.skip_depth:
            self.skip_depth -= 1
            return
        if self.skip_depth:
            return
        if tag == 'a' and self.in_link:
            self.links.append((' '.join(' '.join(self.link_text).split()), self.link_href))
            self.in_link = False


def _iso(s: str) -> str | None:
    m = _DATE.search(s)
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError:
        return None


def parse_listing(page: str, source_url: str = BOARD) -> list[dict[str, Any]]:
    """Parse one listing page, retaining every row and its source category."""
    parser = _Page(); parser.feed(page)
    soup_rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', page, re.I | re.S)
    records = []
    for row in soup_rows:
        m = re.search(r'href=["\']([^"\']*anuncio\.aspx\?id=(\d+)[^"\']*)', row, re.I)
        if not m:
            continue
        text = re.sub(r'<[^>]+>', ' ', row)
        from html import unescape
        text = ' '.join(unescape(text).split())
        title_m = re.search(r'<img\b[^>]*\balt=["\']([^"\']+)', row, re.I)
        title = ' '.join(unescape(title_m.group(1)).split()) if title_m else text
        dates = [_iso(x.group(0)) for x in _DATE.finditer(text)]
        url = urljoin(source_url, unescape(m.group(1)))
        ident = m.group(2)
        records.append({'id': f'villatuerta-sedipualba-{ident}', 'fuente': 'sedipualba',
                        'documento_id': ident, 'url': url, 'titulo': title,
                        'fecha_publicacion': dates[0] if dates else None,
                        'fecha_fin': dates[1] if len(dates) > 1 else None})
    return records


def _detail(rec: dict[str, Any], page: str) -> None:
    from html import unescape
    p = _Page(); p.feed(page)
    body = ' '.join(unescape(' '.join(p.text)).split())
    # Keep the source's full text as description and expose all official attachments.
    rec['descripcion'] = body[:12000]
    attachments = []
    titles = re.findall(r'class=["\'][^"\']*adjunto-titulo[^"\']*["\'][^>]*>(.*?)</div>', page, re.I | re.S)
    hrefs = re.findall(r'href=["\']([^"\']*documento\.aspx\?[^"\']*)', page, re.I)
    for i, href in enumerate(hrefs):
        raw_title = re.sub(r'<[^>]+>', ' ', titles[i]) if i < len(titles) else ''
        attachments.append({'titulo': ' '.join(unescape(raw_title).split()) or 'Documento adjunto',
                            'url': urljoin(rec['url'], unescape(href))})
    rec['adjuntos'] = attachments
    rec['categoria'] = None
    rec['procedimiento'] = None


class VillatuertaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://sedeelectronica.villatuerta.es')

    @staticmethod
    def parse_listing(page: str, source_url: str = BOARD):
        return parse_listing(page, source_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = urlopen
        def fetch(url):
            req = Request(url, headers={'User-Agent': 'homes-municipio-villatuerta/1.0'})
            with opener(req, timeout=30) as r:
                if r.status != 200: raise OSError(f'HTTP {r.status}: {url}')
                return r.read(5_000_001).decode(r.headers.get_content_charset() or 'utf-8', 'replace')
        urls = [board_url, ARCHIVE]
        found: dict[str, dict[str, Any]] = {}
        truncated = False
        for listing_url in dict.fromkeys(urls):
            page = fetch(listing_url)
            rows = parse_listing(page, listing_url)
            # The archive endpoint returns a fixed 30-row window and exposes no
            # public next-page control; a full window means older history may exist.
            if listing_url == ARCHIVE and len(rows) >= 30:
                truncated = True
            for row in rows:
                found.setdefault(row['id'], row)
        for row in found.values():
            _detail(row, fetch(row['url']))
        return BoardResult(board_url=board_url, anuncios=list(found.values()), clicks=0, truncated=truncated)

    def _empty(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0}
    def backfill_licencias(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)

