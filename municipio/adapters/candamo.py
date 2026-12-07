"""Lectura pública del tablón electrónico Sedipualb@ de Candamo."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://candamo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/'
RSS = urljoin(BOARD, 'tablon_rss.aspx')
HOST = 'candamo.sedelectronica.e-ayuntamiento.es'
DATE = re.compile(r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b')


def iso_date(value):
    m = DATE.search(value or '')
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError:
        return None


def _absolute(url, base):
    target = urljoin(base, url)
    p = urlparse(target)
    return target if p.scheme in ('http', 'https') else None


def parse_list_page(page, page_url):
    """Return notice links and an optional explicit next page from board HTML."""
    soup = BeautifulSoup(page, 'html.parser')
    rows = {}
    for a in soup.select('a[href*="anuncio.aspx?id="]'):
        href = _absolute(a['href'], page_url)
        if not href or urlparse(href).hostname != HOST:
            continue
        match = re.search(r'[?&]id=(\d+)', href)
        row = a.find_parent('tr')
        title = a.get_text(' ', strip=True) or (a.select_one('img').get('alt', '').strip() if a.select_one('img') else '')
        if not title:
            if row:
                # Sedipualb renders each notice as an icon-only link; its
                # title is the adjacent plain-text cell in the same row.
                cells = row.find_all(['td', 'th'])
                if cells:
                    title = cells[-1].get_text(' ', strip=True)
                if not title:
                    title = DATE.sub('', row.get_text(' ', strip=True)).strip(' -–')
        if match and title:
            date_text = row.get_text(' ', strip=True) if row else ''
            dates = [iso_date('/'.join(x)) for x in DATE.findall(date_text)]
            rows.setdefault(match.group(1), {'document_id': match.group(1), 'title': title, 'url': href,
                                               'fecha_publicacion': dates[0] if dates else None,
                                               'fecha_fin': dates[1] if len(dates) > 1 else None})
    nxt = None
    for a in soup.select('a[href]'):
        label = a.get_text(' ', strip=True).lower()
        if label in {'siguiente', '›', '»', 'next'}:
            target = _absolute(a['href'], page_url)
            if target and urlparse(target).hostname == HOST:
                nxt = target
                break
    return list(rows.values()), nxt


def parse_detail(page, url):
    soup = BeautifulSoup(page, 'html.parser')
    text = soup.get_text(' ', strip=True)
    title_node = soup.select_one('h2, .tituloAnuncio, .titulo-anuncio') or soup.select_one('#contenido h1, h1')
    title = title_node.get_text(' ', strip=True) if title_node else ''
    if not title:
        title = next((t for t in (a.get_text(' ', strip=True) for a in soup.select('a')) if t and t.lower() not in {'tablón de anuncios', 'anuncios publicados'}), '')
    dates = re.findall(r'(?:Expuesto actualmente desde el día|desde el día)\s*(\d{1,2}/\d{1,2}/\d{4})', text, re.I)
    pub = iso_date(dates[0]) if dates else None
    attachments = []
    for block in soup.select('.adjunto[data-clickable-url]'):
        href = _absolute(block.get('data-clickable-url', ''), url)
        if href and urlparse(href).hostname == HOST:
            download = block.select_one('a.adjunto-descargar[href]')
            attachments.append({'titulo': block.get_text(' ', strip=True), 'url': href,
                                'descarga_url': _absolute(download['href'], url) if download else None})
    document_id = re.search(r'[?&]id=(\d+)', url).group(1)
    code = re.search(r'Código de anuncio:\s*(\d+)', text, re.I)
    return {'document_id': document_id, 'titulo': title, 'fecha_publicacion': pub,
            'codigo_anuncio': code.group(1) if code else document_id,
            'adjuntos': attachments}


class CandamoAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url):
        if board_url.rstrip('/') != BOARD.rstrip('/'):
            raise ValueError(f'URL de tablón no reconocida: {board_url}')
        session = requests.Session()
        headers = {'User-Agent': 'homes-municipio-candamo/1.0'}
        pending = [board_url]
        visited, notices = set(), {}
        truncated = False
        while pending:
            url = pending.pop(0)
            if url in visited:
                truncated = True
                break
            if len(visited) >= 100:
                truncated = True
                break
            visited.add(url)
            response = session.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != HOST:
                raise ValueError('Redirección fuera de la sede oficial')
            links, nxt = parse_list_page(response.text, response.url)
            if not links:
                raise ValueError(f'El listado público no contiene anuncios reconocibles: {response.url}')
            for item in links:
                if item['document_id'] in notices:
                    continue
                detail = session.get(item['url'], headers=headers, timeout=30)
                detail.raise_for_status()
                if urlparse(detail.url).hostname != HOST:
                    truncated = True
                    continue
                metadata = parse_detail(detail.text, detail.url)
                title = metadata['titulo'] or item['title']
                identity = f'{HOST}|{metadata["document_id"]}'
                notices[metadata['document_id']] = {
                    'id': 'candamo-sedipualba-' + hashlib.sha256(identity.encode()).hexdigest()[:20],
                    'fuente': 'sedipualba-candamo', 'sede': HOST,
                    'documento_id': metadata['document_id'], 'url': item['url'],
                    'titulo': title, 'fecha_publicacion': metadata['fecha_publicacion'] or item['fecha_publicacion'],
                    'fecha_fin': item['fecha_fin'], 'expediente': None, 'categoria': None,
                    'descripcion': None, 'procedimiento': None,
                    'adjuntos': metadata['adjuntos'],
                }
            if nxt:
                if nxt in visited:
                    truncated = True
                    break
                pending.append(nxt)
        # The authority links a pre-2026-03-19 legacy archive, but its public
        # search endpoint exposes no enumerable publication list. Preserve the
        # current board capture while marking that historical gap.
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=max(0, len(visited)-1), truncated=True)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0}
    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No verified municipal planning inventory feed'}
    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
