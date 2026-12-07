"""Capture of Medina de las Torres' official notice board surfaces."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://accede.dip-badajoz.es/portal/tablonVirtual.do?subseccion=TAB_EDIC&opc_id=175&pes_cod=9&ent_id=53&idioma=1'
NEWS = 'https://medinadelastorres.com/tablon-de-anuncios/'
UA = 'Mozilla/5.0 (compatible; homes-municipio-medina/1.0)'


def _iso(text: str) -> str | None:
    m = re.search(r'(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)', text or '')
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError:
        return None


def parse_board(html: str, url: str = BOARD) -> list[dict]:
    soup = BeautifulSoup(html, 'html.parser')
    rows = {}
    for tr in soup.select('table tr'):
        cells = [c.get_text(' ', strip=True) for c in tr.select('td')]
        link = tr.select_one('a[href*="expId="]')
        if not link or len(cells) < 6:
            continue
        title = link.get_text(' ', strip=True)
        target = urljoin(url, link['href'])
        match = re.search(r'[?&]expId=(\d+)', target)
        if not title or not match:
            continue
        # Table columns: year, code, original type/category, title, created, published, state.
        category = cells[2] if len(cells) > 2 else ''
        created = _iso(cells[4]) if len(cells) > 4 else None
        published = _iso(cells[5]) if len(cells) > 5 else None
        record_id = 'medina-dipbadajoz-edict-' + match[1]
        rows[record_id] = {'id': record_id, 'url': target, 'fuente_url': url,
            'titulo': title, 'fecha_creacion': created, 'fecha_publicacion': published,
            'expediente': cells[0] + '/' + cells[1], 'categoria': category,
            'procedimiento': category, 'descripcion': '', 'adjuntos': []}
    return list(rows.values())


def parse_news_page(html: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(html, 'html.parser')
    rows = {}
    # WordPress posts in the dedicated municipal notice archive.
    for article in soup.select('article'):
        a = article.select_one('h2 a[href], h3 a[href], .entry-title a[href]')
        if not a:
            continue
        title = a.get_text(' ', strip=True)
        target = urljoin(page_url, a['href'])
        date_el = article.select_one('time[datetime], .fusion-date, .entry-date')
        date = None
        if date_el:
            date = (date_el.get('datetime') or '')[:10] or _iso(date_el.get_text(' ', strip=True))
        ident = 'medina-web-' + hashlib.sha256(target.split('#')[0].encode()).hexdigest()[:20]
        desc = article.select_one('.post-content, .entry-content')
        rows[ident] = {'id': ident, 'url': target, 'fuente_url': page_url,
            'titulo': title, 'fecha_publicacion': date, 'categoria': '', 'procedimiento': '',
            'descripcion': desc.get_text(' ', strip=True) if desc else '', 'adjuntos': []}
    next_a = soup.select_one('a.next, a[rel="next"]')
    if not next_a:
        next_a = next((a for a in soup.select('a[href]') if a.get_text(' ', strip=True).lower() in {'siguiente', 'next'}), None)
    return list(rows.values()), urljoin(page_url, next_a['href']) if next_a and next_a.get('href') else None


def collect_news(first_url: str, fetch) -> tuple[list[dict], int, bool]:
    rows, seen, pages, truncated = {}, set(), 0, False
    url = first_url
    while url:
        if url in seen:
            truncated = True
            break
        seen.add(url)
        try:
            html = fetch(url)
        except Exception:
            truncated = True
            break
        page_rows, next_url = parse_news_page(html, url)
        pages += 1
        for row in page_rows:
            rows.setdefault(row['id'], row)
        url = next_url
    return list(rows.values()), pages, truncated


class MedinaDeLasTorresAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers['User-Agent'] = UA
        # Diputación's dedicated entity board is authoritative; municipal archive
        # contains additional administrative and service notices.
        response = session.get(board_url, timeout=40)
        response.raise_for_status()
        if urlparse(response.url).hostname != 'accede.dip-badajoz.es':
            raise ValueError('Unexpected redirect from official entity board')
        board_rows = parse_board(response.content.decode(response.encoding or 'latin1', errors='replace'), response.url)
        if not board_rows:
            raise ValueError('Official board returned no recognizable edict rows')
        news_rows, pages, truncated = collect_news(NEWS, lambda u: (lambda r: (r.raise_for_status(), r.text)[1])(session.get(u, timeout=40)))
        merged = {r['id']: r for r in board_rows}
        # Deduplicate mirror postings by normalized title and explicit publication date.
        keys = {(re.sub(r'\W+', '', r['titulo'].lower()), r.get('fecha_publicacion')) for r in merged.values()}
        for row in news_rows:
            key = (re.sub(r'\W+', '', row['titulo'].lower()), row.get('fecha_publicacion'))
            if key not in keys:
                merged[row['id']] = row
                keys.add(key)
        return BoardResult(board_url=board_url, anuncios=list(merged.values()), clicks=max(0, pages - 1), truncated=truncated)

    def _empty(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text('', encoding='utf-8')
        return {'count': 0, 'disabled': True}

    def backfill_licencias(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
