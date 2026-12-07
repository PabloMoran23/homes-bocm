"""Puebla de Obando official notice boards and planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = 'https://puebladeobando.sedelectronica.es/board/'
ARCHIVE = 'https://www.puebladeobando.es/tablon.php?ini=0'
PLAN = 'https://www.puebladeobando.es/ver.php?pag=160'
HEADERS = {'User-Agent': 'homes-municipio-puebla-de-obando/1.0'}


def _iso_dmy(text):
    match = re.search(r'(?<!\d)(\d{1,2})-(\d{1,2})-(\d{4})(?!\d)', text or '')
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_archive_page(source, html):
    soup = BeautifulSoup(html, 'html.parser')
    rows = []
    for a in soup.select('ul.link-list a[href*="ver.php?pag="]'):
        title = a.select_one('span[style]')
        title_text = (title or a).get_text(' ', strip=True)
        title_text = re.sub(r'\s+', ' ', title_text).strip()
        if not title_text:
            continue
        href = urljoin(source, a['href'])
        pag = parse_qs(urlparse(href).query).get('pag', [''])[0]
        stamp = _iso_dmy(a.get('title', '') + ' ' + a.get_text(' ', strip=True))
        key = 'puebla-de-obando-web-' + hashlib.sha256(f'{pag}|{href}'.encode()).hexdigest()[:20]
        rows.append({'id': key, 'fuente': 'tablon_municipal_web', 'url': href,
                     'titulo': title_text, 'fecha_publicacion': stamp,
                     'documento_id': pag or None})
    next_pages = []
    for a in soup.select('a[title^="Ir a la página"][href*="tablon.php?ini="]'):
        target = urljoin(source, a['href'])
        if urlparse(target).hostname in {'www.puebladeobando.es', 'puebladeobando.es'}:
            next_pages.append(target)
    return rows, next_pages


def enrich_archive_notice(row, html, page_url):
    soup = BeautifulSoup(html, 'html.parser')
    text = re.sub(r'\s+', ' ', soup.get_text(' ', strip=True))
    attachments = []
    for a in soup.select('a[href]'):
        href = urljoin(page_url, a['href'])
        if urlparse(href).hostname in {'www.puebladeobando.es', 'puebladeobando.es'} and re.search(r'\.(pdf|docx?|xlsx?|odt|zip)(?:$|\?)', urlparse(href).path, re.I):
            attachments.append({'titulo': a.get_text(' ', strip=True), 'url': href})
    if attachments:
        row['adjuntos'] = attachments
    description = re.search(r'Descripci[oó]n:\s*(.*?)(?:\s+(?:Documento|Fecha de Alta):|$)', text, re.I)
    if description:
        row['descripcion'] = description.group(1).strip()
    date_match = re.search(r'Fecha de Alta:\s*(\d{1,2})/(\d{1,2})/(\d{4})', text, re.I)
    if date_match:
        try:
            row['fecha_publicacion'] = date(int(date_match[3]), int(date_match[2]), int(date_match[1])).isoformat()
        except ValueError:
            pass
    return row


class PueblaDeObandoAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        official = read_board(board_url, delay_s=float(self.config.get('request_delay_s', .4)),
                              insecure_ssl=self.config.get('insecure_ssl') is True)
        by_id = {r['id']: r for r in official.anuncios}
        visited, pending = set(), [ARCHIVE]
        pages = 0
        truncated = official.truncated
        while pending:
            url = pending.pop(0)
            if url in visited:
                continue
            visited.add(url)
            try:
                response = requests.get(url, timeout=30, headers=HEADERS)
                response.raise_for_status()
                if urlparse(response.url).hostname not in {'www.puebladeobando.es', 'puebladeobando.es'}:
                    raise ValueError('unexpected archive redirect')
                rows, links = parse_archive_page(response.url, response.text)
                if not rows:
                    raise ValueError('municipal archive page has no recognizable notice rows')
                for row in rows:
                    try:
                        detail = requests.get(row['url'], timeout=30, headers=HEADERS)
                        detail.raise_for_status()
                        if urlparse(detail.url).hostname not in {'www.puebladeobando.es', 'puebladeobando.es'}:
                            raise ValueError('unexpected municipal notice detail redirect')
                        enrich_archive_notice(row, detail.text, detail.url)
                    except Exception:
                        truncated = True
                    by_id.setdefault(row['id'], row)
                pages += 1
                for link in links:
                    if link not in visited and link not in pending and link != url:
                        pending.append(link)
            except Exception:
                truncated = True
                break
            if pages >= 20 and pending:
                truncated = True
                break
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=official.clicks + pages, truncated=truncated)

    @staticmethod
    def parse_plan(html):
        soup = BeautifulSoup(html, 'html.parser')
        text = soup.get_text(' ', strip=True)
        if 'PLAN GENERAL MUNICIPAL DE PUEBLA DE OBANDO' not in text.upper():
            raise ValueError('official municipal plan page no longer identifies the PGM')
        docs = []
        for a in soup.select('a[href]'):
            href = urljoin(PLAN, a['href'])
            label = a.get_text(' ', strip=True)
            if label and urlparse(href).scheme in {'http', 'https'} and urlparse(href).hostname not in {'www.puebladeobando.es', 'puebladeobando.es'}:
                docs.append({'titulo': label, 'url': href})
        return {'id': 'puebla-de-obando-pgm-' + hashlib.sha256(PLAN.encode()).hexdigest()[:16],
                'municipio': 'Puebla de Obando', 'codigo_ine': '06107',
                'titulo': 'Plan General Municipal de Puebla de Obando', 'tipo': 'Plan General Municipal',
                'url': PLAN, 'source': 'ayuntamiento', 'origen': 'planeamiento_municipal',
                'documentos': docs, 'publication_ready': False,
                'geometry_status': 'No verified geometry exposed by this page'}

    def backfill_proyectos(self, out_jsonl: Path):
        r = requests.get(PLAN, timeout=30, headers=HEADERS); r.raise_for_status()
        rows = [self.parse_plan(r.text)]
        out_jsonl = Path(out_jsonl); out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in rows), encoding='utf-8')
        return {'status': 'ok', 'rows': len(rows), 'source': PLAN, 'publication_ready': False}

    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
    def backfill_licencias(self, out_jsonl):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No public reliable licence register verified'}
    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)
