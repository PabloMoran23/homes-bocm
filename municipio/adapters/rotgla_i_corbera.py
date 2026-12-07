"""Public Sedipualb@ notice board and archive for Rotglà i Corberà."""
from __future__ import annotations

import hashlib
import html
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

HOST = 'https://rotglaicorbera.sede.dival.es'
BOARD = HOST + '/tablondeanuncios/'
ARCHIVE = HOST + '/tablondeanuncios/default.aspx?pub=false'
UA = 'homes-municipio-rotgla-i-corbera/1.0'
_DATE_RANGE = re.compile(r'(\d{1,2})/(\d{1,2})/(\d{4})(?:\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4}))?')


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


class _Page(HTMLParser):
    """Extract public list rows, links, hidden form state, and archive controls."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.row: dict[str, Any] | None = None
        self.cell = False
        self.cell_text: list[str] = []
        self.cell_link: str | None = None
        self.controls: dict[str, str] = {}
        self.years: list[str] = []
        self.pages: list[str] = []
        self.select: str | None = None
        self.option: dict[str, str] | None = None
        self.option_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'input' and a.get('type') == 'hidden':
            self.controls[a.get('name', '')] = a.get('value', '')
        if tag == 'select': self.select = a.get('name')
        if tag == 'option' and self.select:
            self.option = a
            self.option_text = []
        if tag == 'tr' and 'anuncio' not in (a.get('class') or '').lower():
            self.row = {'cells': [], 'link': None}
        if tag == 'td' and self.row is not None:
            self.cell, self.cell_text, self.cell_link = True, [], None
        if tag == 'a' and self.row is not None and self.cell:
            self.cell_link = a.get('href')

    def handle_data(self, data):
        if self.cell: self.cell_text.append(data)
        if self.option is not None: self.option_text.append(data)

    def handle_endtag(self, tag):
        if tag == 'option' and self.option is not None:
            value = self.option.get('value', '')
            text = ' '.join(''.join(self.option_text).split())
            if self.select and 'Año' in self.select and value: self.years.append(value)
            if self.select and 'PaginaAnuncios' in self.select and value: self.pages.append(value)
            self.option, self.option_text = None, []
        if tag == 'select': self.select = None
        if tag == 'td' and self.cell and self.row is not None:
            value = ' '.join(''.join(self.cell_text).split())
            self.row['cells'].append(value)
            if self.cell_link: self.row['link'] = self.cell_link
            self.cell = False
        if tag == 'tr' and self.row is not None:
            if self.row['link'] and len(self.row['cells']) >= 2:
                self.rows.append(self.row)
            self.row = None


class _Detail(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.attachments: list[dict[str, str]] = []
        self.paragraphs: list[str] = []
        self.text: list[str] = []
        self.in_p = False
        self.p: list[str] = []
        self.href: str | None = None
        self.link_text: list[str] = []
        self.links: list[tuple[str, str]] = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'p': self.in_p, self.p = True, []
        if tag == 'a': self.href, self.link_text = a.get('href'), []
    def handle_data(self, data):
        value = ' '.join(data.split())
        if value:
            self.text.append(value)
            if self.in_p: self.p.append(value)
            if self.href: self.link_text.append(value)
    def handle_endtag(self, tag):
        if tag == 'p' and self.in_p:
            value = ' '.join(self.p).strip()
            if value: self.paragraphs.append(value)
            self.in_p = False
        if tag == 'a' and self.href:
            self.links.append((self.href, ' '.join(self.link_text).strip()))
            self.href = None


def parse_notice_detail(source: str, record: dict[str, Any]) -> dict[str, Any]:
    parsed = _Detail(); parsed.feed(source)
    files = [{'titulo': title, 'url': urljoin(record['url'], href)}
             for href, title in parsed.links if 'documento.aspx' in href and title]
    # Sedipualb places each attachment label in a sibling div rather than
    # inside its download anchor.
    for match in re.finditer(r'<div[^>]*class="[^"]*adjunto-titulo[^"]*"[^>]*>(.*?)</div>.*?<a[^>]*href="([^"]*documento\.aspx[^"]*)"', source, re.I | re.S):
        label = ' '.join(re.sub(r'<[^>]+>', ' ', html.unescape(match.group(1))).split())
        href = html.unescape(match.group(2))
        item = {'titulo': label, 'url': urljoin(record['url'], href)}
        if label:
            files = [existing for existing in files if existing.get('url') != item['url']]
            if item not in files: files.append(item)
    if files: record['adjuntos'] = files
    # Keep only meaningful body copy; the detail's header repeats its title.
    description = [p for p in parsed.paragraphs if p and p != record.get('titulo')]
    if description: record['descripcion'] = '\n'.join(description)
    seal = re.search(r'(\d{1,2}/\d{1,2}/\d{4})\s+\d{1,2}:\d{2}', ' '.join(parsed.text))
    if seal:
        record['fecha_documento'] = _iso(*seal.group(1).split('/')[0:2], seal.group(1).split('/')[2])
    return record


def parse_notice_list(source: str, page_url: str = BOARD) -> list[dict[str, Any]]:
    parsed = _Page(); parsed.feed(source)
    out = []
    for row in parsed.rows:
        title = next((v for v in reversed(row['cells']) if v), '')
        link = urljoin(page_url, row['link'])
        dates = _DATE_RANGE.search(' '.join(row['cells']))
        start = end = None
        if dates:
            start = _iso(*dates.group(1, 2, 3))
            if dates.group(4): end = _iso(*dates.group(4, 5, 6))
        if not title or not urlparse(link).path.endswith('anuncio.aspx'):
            continue
        notice_id = re.search(r'[?&]id=(\d+)', link)
        identity = notice_id.group(1) if notice_id else link
        out.append({'id': 'sedipualba-rotgla-' + hashlib.sha256(identity.encode()).hexdigest()[:20],
                    'fuente': 'sedipualba_rotgla', 'documento_id': identity,
                    'url': link, 'titulo': title, 'fecha_publicacion': start,
                    'fecha_fin': end, 'celdas': row['cells']})
    return out


class RotglaICorberaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or HOST)

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The exposed public archive supports year and page dropdowns through
        # standard ASP.NET postbacks. Iterate every listed year and page.
        import http.cookiejar
        import urllib.request
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        visited: set[tuple[str, str]] = set()
        records: dict[str, dict[str, Any]] = {}
        pages_count = 0
        truncated = False

        def fetch(url: str, data: bytes | None = None) -> str:
            req = Request(url, data=data, headers={'User-Agent': UA, 'Content-Type': 'application/x-www-form-urlencoded'})
            with opener.open(req, timeout=40) as response:
                body = response.read(4_000_001)
                if len(body) > 4_000_000: raise ValueError('Sedipualb@ response exceeds 4 MB')
                return body.decode(response.headers.get_content_charset() or 'utf-8', 'replace')

        def query(year: str | None, page: str | None) -> tuple[str, _Page]:
            current_url = ARCHIVE
            source = fetch(current_url)
            state = _Page(); state.feed(source)
            targets = []
            if year is not None: targets.append(('ctl00$ctl00$cphM$cph$ddlAño', year))
            if page is not None: targets.append(('ctl00$ctl00$cphM$cph$ddlPaginaAnuncios', page))
            for target, value in targets:
                form = dict(state.controls)
                form['__EVENTTARGET'] = target; form['__EVENTARGUMENT'] = ''; form[target] = value
                source = fetch(ARCHIVE, urlencode(form).encode())
                state = _Page(); state.feed(source)
            return source, state

        # Current notices, including every page exposed by the active board.
        src = fetch(BOARD)
        current = _Page(); current.feed(src)
        active_rows = parse_notice_list(src, BOARD)
        for rec in active_rows: records[rec['id']] = rec
        pages_count += 1
        # Archive page exposes the available years; “all years” is itself
        # capped to a page, so visit each year and every pagination value.
        archive, initial = query(None, None)
        years = initial.years
        if not years:
            truncated = True
        for year in years:
            src, state = query(year, None)
            page_values = state.pages or ['0']
            for page in page_values:
                key = (year, page)
                if key in visited:
                    truncated = True; continue
                visited.add(key)
                if page != (state.pages[0] if state.pages else '0'):
                    src, state = query(year, page)
                rows = parse_notice_list(src, ARCHIVE)
                pages_count += 1
                for rec in rows: records[rec['id']] = rec
        # Detail pages expose attachment labels/URLs and the official seal
        # timestamp. Preserve each successful row if an individual detail fails.
        for rec in list(records.values()):
            try:
                parse_notice_detail(fetch(rec['url']), rec)
            except Exception:  # noqa: BLE001 - mark a genuine coverage gap below
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=pages_count - 1, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No verified public licence feed'}
    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No reliable machine-readable planning feed was verified'}
    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return self.backfill_proyectos(out_jsonl)
