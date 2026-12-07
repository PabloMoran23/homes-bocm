"""Public Sedipualba notice board reader for Tavernes de la Valldigna."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SETTINGS = {
    'slug': 'tavernes-de-la-valldigna', 'nombre': 'Tavernes de la Valldigna',
    'ine': '46238', 'province': 'Valencia', 'region': 'comunidad-valenciana',
    'board': 'https://tavernesdevalldigna.sede.dival.es/tablondeanuncios/default.aspx',
    'rss': 'https://tavernesdevalldigna.sede.dival.es/tablondeanuncios/tablon_rss.aspx',
}
_DATE = re.compile(r'(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)')


def iso_date(value: str) -> str | None:
    match = _DATE.search(value or '')
    if not match:
        return None
    try:
        return datetime(*(int(x) for x in reversed(match.groups()))).date().isoformat()
    except ValueError:
        return None


def parse_rss(xml: str) -> list[dict]:
    root = ElementTree.fromstring(xml)
    rows = []
    for item in root.findall('.//item'):
        title = (item.findtext('title') or '').strip()
        url = (item.findtext('link') or '').strip()
        if not title or not url:
            continue
        doc_id = (urlparse(url).query and dict(x.split('=', 1) for x in urlparse(url).query.split('&') if '=' in x).get('id')) or ''
        key = 'sedipualba-tavernes-' + (doc_id or hashlib.sha256(url.encode()).hexdigest()[:20])
        pub = item.findtext('pubDate') or ''
        try:
            date = datetime.strptime(pub, '%a, %d %b %Y %H:%M:%S %Z').date().isoformat()
        except ValueError:
            date = None
        rows.append({'id': key, 'fuente': 'sedipualba', 'documento_id': doc_id or None,
                     'titulo': title, 'url': url, 'fecha_publicacion': date,
                     'adjuntos': []})
    return rows


def parse_board_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(page, 'html.parser')
    rows = []
    for anchor in soup.select('a[href*="anuncio.aspx?id="]'):
        title = anchor.get_text(' ', strip=True)
        if not title:
            image = anchor.find('img', alt=True)
            title = image.get('alt', '').strip() if image else ''
        if not title:
            title = anchor.get('title', '').strip()
        url = urljoin(page_url, anchor.get('href', ''))
        if not title or urlparse(url).hostname != urlparse(page_url).hostname:
            continue
        doc_id = re.search(r'[?&]id=(\d+)', url)
        identity = doc_id.group(1) if doc_id else url
        key = 'sedipualba-tavernes-' + (identity if doc_id else hashlib.sha256(url.encode()).hexdigest()[:20])
        # The publication and end dates are printed together in the table row.
        row = anchor.find_parent('tr')
        dates = _DATE.findall(row.get_text(' ', strip=True)) if row else []
        rowdata = {'id': key, 'fuente': 'sedipualba', 'documento_id': identity if doc_id else None,
                   'titulo': title, 'url': url, 'adjuntos': []}
        if dates:
            rowdata['fecha_publicacion'] = iso_date('/'.join(dates[0]))
        if len(dates) > 1:
            rowdata['fecha_fin'] = iso_date('/'.join(dates[1]))
        rows.append(rowdata)
    next_link = None
    for anchor in soup.select('a[href]'):
        label = (anchor.get_text(' ', strip=True) + ' ' + anchor.get('aria-label', '')).lower()
        if any(term in label for term in ('siguiente', 'next', '»', '›')):
            next_link = urljoin(page_url, anchor['href'])
            break
    return rows, next_link


def parse_detail(page: str, record: dict, page_url: str) -> dict:
    soup = BeautifulSoup(page, 'html.parser')
    for anchor in soup.select('a[href]'):
        href = urljoin(page_url, unescape(anchor['href']))
        label = anchor.get_text(' ', strip=True) or anchor.get('title', '').strip()
        if (urlparse(href).hostname == urlparse(page_url).hostname
                and ('documento.aspx' in href.lower() or any(ext in href.lower() for ext in ('.pdf', '.doc', '.xls', '.odt')))):
            record.setdefault('adjuntos', []).append({'titulo': label or record['titulo'], 'url': href})
    # Preserve order while removing duplicate links exposed in the detail page.
    unique = {item['url']: item for item in record.get('adjuntos', [])}
    record['adjuntos'] = list(unique.values())
    return record


class TavernesDeLaValldignaAdapter(AyuntamientoAdapter):
    def __init__(self, slug='tavernes-de-la-valldigna', config=None, base_url=''):
        super().__init__(slug, config, base_url or SETTINGS['board'])

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers['User-Agent'] = 'homes-municipio-anuncios/1.0'
        anuncios: dict[str, dict] = {}
        visited: set[str] = set()
        truncated = False
        url: str | None = board_url
        while url and url not in visited:
            visited.add(url)
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(board_url).hostname:
                raise ValueError('Unexpected notice board redirect')
            rows, url = parse_board_page(response.text, response.url)
            for row in rows:
                anuncios.setdefault(row['id'], row)
        if url:
            truncated = True
        rss_url = urljoin(board_url, 'tablon_rss.aspx')
        try:
            response = session.get(rss_url, timeout=30)
            response.raise_for_status()
            rss = parse_rss(response.text)
            for row in rss:
                anuncios.setdefault(row['id'], row)
            # RSS.NET serves a short recent feed; a full-sized feed signals a cap.
            if len(rss) >= 25:
                truncated = True
        except Exception:
            truncated = True
        # The detail pages expose announcement documents that are not in the list.
        for record in anuncios.values():
            try:
                detail = session.get(record['url'], timeout=30)
                detail.raise_for_status()
                if urlparse(detail.url).hostname != urlparse(board_url).hostname:
                    raise ValueError('Unexpected notice detail redirect')
                parse_detail(detail.text, record, detail.url)
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(anuncios.values()),
                           clicks=max(0, len(visited) - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).write_text('', encoding='utf-8')
        return {'count': 0, 'disabled': True, 'reason': 'No verified official planning feed'}

    update_proyectos = backfill_proyectos

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).write_text('', encoding='utf-8')
        return {'count': 0, 'disabled': True, 'reason': 'No verified public licence register'}

    update_licencias = backfill_licencias
