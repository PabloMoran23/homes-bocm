"""Capture the official Belorado e-board and the municipal site's notice archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE = 'https://www.aytobelorado.org/anuncios'
BOARD = 'https://belorado.sedelectronica.es/board/'


class _ArchiveParser(HTMLParser):
    """Extract Drupal archive cards and the available pager links."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.pages = set()
        self.current_link = None
        self.current_text = []
        self.current_date = None
        self.in_time = False
        self.time_value = None
        self.card_links = []
        self.card_dates = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href'):
            href = a['href']
            m = re.search(r'(?:\?|&)page=(\d+)', href)
            if m:
                self.pages.add(int(m.group(1)))
            if '/noticias/' in href:
                self.current_link = href
                self.current_text = []
        if tag == 'time':
            self.in_time = True
            self.time_value = a.get('datetime', '')

    def handle_data(self, data):
        if self.current_link is not None:
            self.current_text.append(data)

    def handle_endtag(self, tag):
        if tag == 'time' and self.in_time:
            self.card_dates.append(self.time_value)
            self.in_time = False
        if tag == 'a' and self.current_link is not None:
            title = ' '.join(' '.join(self.current_text).split())
            if title and title.casefold() not in {'leer más', 'leer mas'}:
                self.card_links.append((self.current_link, title))
            self.current_link = None


def _get(url: str) -> str:
    req = Request(url, headers={'User-Agent': 'homes-municipio-belorado/1.0'})
    with urlopen(req, timeout=30) as response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f'Belorado source exceeds bounded response size: {url}')
        return body.decode(response.headers.get_content_charset() or 'utf-8', 'replace')


def parse_archive_page(source_url: str, markup: str):
    p = _ArchiveParser()
    p.feed(markup)
    rows = []
    for i, (href, title) in enumerate(p.card_links):
        canonical = urljoin(source_url, href).replace('http://www.aytobelorado.org/', 'https://www.aytobelorado.org/')
        if urlparse(canonical).hostname not in {'www.aytobelorado.org', 'aytobelorado.org'}:
            continue
        rawdate = p.card_dates[i] if i < len(p.card_dates) else ''
        parsed = rawdate[:10] if re.match(r'^\d{4}-\d\d-\d\d', rawdate) else None
        ident = hashlib.sha256(canonical.encode()).hexdigest()[:20]
        rows.append({'id': 'belorado-web-' + ident, 'fuente': 'ayuntamiento', 'url': canonical,
                     'titulo': title, 'fecha_publicacion': parsed})
    return rows, p.pages


def read_archive(fetch=_get):
    by_id = {}
    visited = set()
    page = 0
    while True:
        url = ARCHIVE if page == 0 else f'{ARCHIVE}?page={page}'
        if url in visited:
            raise ValueError(f'Belorado archive pagination loop at {url}')
        visited.add(url)
        rows, pages = parse_archive_page(url, fetch(url))
        for row in rows:
            by_id.setdefault(row['id'], row)
        max_page = max(pages, default=page)
        if page >= max_page:
            return list(by_id.values()), len(visited)
        page += 1


class BeloradoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://www.aytobelorado.org')

    def read_anuncios(self, board_url: str) -> BoardResult:
        official_board = read_board(board_url, delay_s=0)
        by_id = {r['id']: r for r in official_board.anuncios}
        truncated = official_board.truncated
        # Visit every page exposed by the archive pager, including pages beyond
        # Drupal's bounded visible window.
        archive_rows, archive_pages = read_archive()
        for row in archive_rows:
            by_id.setdefault(row['id'], row)
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=official_board.clicks + max(0, archive_pages-1),
                           truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No reliable public planning feed verified'}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
