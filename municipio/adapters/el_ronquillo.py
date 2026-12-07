"""Public readers for El Ronquillo's official notices and PBOM inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://sede.elronquillo.es/tablon-1.0/do/entradaPublica?ine=41083'
PBOM = 'https://elronquillo.nuevoplan.es/'
PBOM_DOCUMENTS = 'https://elronquillo.nuevoplan.es/documentos/'
USER_AGENT = 'homes-municipio-el-ronquillo/1.0'
_DATE = re.compile(r'^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2})(?::(\d{2}))?)?$')


def _iso(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    day, month, year = (int(x) for x in match.group(1, 2, 3))
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_board_page(document: str, page_url: str = BOARD) -> list[dict[str, Any]]:
    """Parse all rows from one official tablon page, without subject filters."""
    soup = BeautifulSoup(document, 'html.parser')
    table = soup.select_one('table#row')
    if table is None:
        raise ValueError('Official board page does not contain table#row')
    records = []
    for tr in table.select('tbody tr'):
        cells = [td.get_text(' ', strip=True) for td in tr.find_all('td', recursive=False)]
        if len(cells) < 11:
            continue
        ine, reference, category, attachment_path, permanent, title, source, pub_raw, _, _, expiry_raw = cells[:11]
        if ine != '41083' or not reference.strip() or not title.strip():
            continue
        attachment = urljoin(page_url, attachment_path.strip()) if attachment_path.strip() else None
        doc_id = f'{ine}-{reference.strip()}'
        stable = hashlib.sha256(f'elronquillo|{doc_id}'.encode()).hexdigest()[:20]
        rec: dict[str, Any] = {
            'id': f'elronquillo-tablon-{stable}',
            'fuente': 'tablon_electronico_el_ronquillo',
            'sede': 'sede.elronquillo.es',
            'referencia': reference.strip(),
            'titulo': title.strip(),
            'categoria': category.strip() or None,
            'origen': source.strip() or None,
            'fecha_publicacion': _iso(pub_raw),
            'fecha_fin': _iso(expiry_raw),
            'url': attachment or page_url,
            'url_tablero': BOARD,
            'adjuntos': ([{'titulo': title.strip(), 'url': attachment}] if attachment else []),
        }
        if permanent.strip():
            rec['url_permanente'] = urljoin(page_url, permanent.strip())
        records.append(rec)
    return records


def _pagination_links(document: str, current_url: str) -> list[str]:
    soup = BeautifulSoup(document, 'html.parser')
    table = soup.select_one('table#row')
    if not table:
        return []
    parent = table.parent
    # Displaytag implementations may put page links next to the table or in
    # its immediate wrapper; honor explicit public links only.
    scope = parent.parent if parent and parent.parent else soup
    urls = []
    for a in scope.select('a[href]'):
        label = a.get_text(' ', strip=True).lower()
        href = urljoin(current_url, a['href'])
        if label in {'>', '>>', 'siguiente', 'next', '»'} and urlparse(href).hostname == 'sede.elronquillo.es':
            if href not in urls:
                urls.append(href)
    return urls


def parse_pbom(html: str, documents_html: str = '') -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, 'html.parser')
    text = soup.get_text(' ', strip=True)
    if 'Actualmente nos encontramos en la Fase' not in text or 'Plan Básico de Ordenación Municipal' not in text:
        raise ValueError('Official PBOM page no longer describes the municipal plan and its phase')
    documents = {}
    doc_soup = BeautifulSoup(documents_html, 'html.parser') if documents_html else soup
    for a in doc_soup.select('a[href]'):
        href = urljoin(PBOM_DOCUMENTS if documents_html else PBOM, a['href'])
        path = urlparse(href).path
        if urlparse(href).hostname != urlparse(PBOM).hostname or not re.search(r'\.(?:pdf|docx?)$', path, re.I):
            continue
        filename = path.rsplit('/', 1)[-1]
        label = a.get_text(' ', strip=True) or filename
        documents.setdefault(href, {'titulo': label, 'url': href})
    return [{
        'id': 'elronquillo-pbom-' + hashlib.sha256(PBOM.encode()).hexdigest()[:16],
        'municipio': 'El Ronquillo', 'codigo_ine': '41083',
        'titulo': 'Plan Básico de Ordenación Municipal (PBOM) de El Ronquillo',
        'tipo': 'PBOM', 'fase': 'redacción, fase 3', 'fecha': None,
        'url': PBOM, 'source': 'ayuntamiento', 'origen': 'inventario_municipal_planeamiento',
        'documentos': list(documents.values()), 'publication_ready': False,
        'geometry_status': 'No verified project geometry available from this source',
    }]


class ElRonquilloAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://www.elronquillo.es')

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({'User-Agent': USER_AGENT})
        pending = [board_url]
        seen_pages: set[str] = set()
        by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        pages = 0
        while pending:
            url = pending.pop(0)
            if url in seen_pages:
                truncated = True
                break
            seen_pages.add(url)
            pages += 1
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != 'sede.elronquillo.es':
                    raise ValueError(f'Unexpected board redirect: {response.url}')
                document = response.content.decode(response.encoding or 'ISO-8859-1', errors='replace')
                rows = parse_board_page(document, response.url)
            except Exception:
                truncated = True
                break
            for row in rows:
                by_id.setdefault(row['id'], row)
            links = _pagination_links(document, response.url)
            for link in links:
                if link in seen_pages or link in pending:
                    truncated = True
                elif len(seen_pages) + len(pending) >= 100:
                    truncated = True
                else:
                    pending.append(link)
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        return {'rows': len(rows), 'status': 'ok'}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PBOM, timeout=30, headers={'User-Agent': USER_AGENT})
        response.raise_for_status()
        documents = requests.get(PBOM_DOCUMENTS, timeout=30, headers={'User-Agent': USER_AGENT})
        documents.raise_for_status()
        rows = parse_pbom(response.text, documents.text)
        return {**self._write(out_jsonl, rows), 'publication_ready': False, 'source': PBOM}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), 'disabled': True, 'reason': 'No verified public licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
