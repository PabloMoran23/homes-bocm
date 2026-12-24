"""Official current planning inventory, without inferred dates or geometry.

The inventory moved from three Drupal pages under /content/ to the tabs on
/servicios/urbanismo. Licence forms elsewhere on that page are not planning
documents. A new tab or an unexpected link fails closed. The host sometimes
answers with a short wait page ("One moment, please...") that reloads itself;
that interstitial is retried and is not treated as a tab change.
"""
from __future__ import annotations
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter

SETTINGS = {
    'slug': 'el-astillero', 'nombre': 'El Astillero', 'ine': '39008',
    'url': 'https://www.astillero.es/servicios/urbanismo',
}
PLAN_TITLE = 'Revisión de las Normas Subsidiarias de Planeamiento Municipal de Astillero'
TABS = (
    'seccion-planos',
    'seccion-normativa-urbanistica',
    'seccion-anexos',
    'seccion-memoria',
    'seccion-ordenanzas',
)
DOCUMENT_TABS = TABS[1:]
USER_AGENT = 'Mozilla/5.0 (compatible; municipal-inventory/1.0)'
FETCH_ATTEMPTS = 4
INTERSTITIAL_WAIT_S = 5.5


def _planning_document(url, page_host):
    parsed = urlparse(url)
    if parsed.scheme not in {'http', 'https'} or parsed.fragment:
        return False
    if (parsed.hostname == page_host and parsed.path.startswith('/sites/default/files/')
            and parsed.path.lower().endswith('.pdf')):
        return True
    query = parse_qs(parsed.query)
    return (parsed.hostname == 'boc.cantabria.es' and parsed.path == '/boces/verAnuncioAction.do'
            and list(query) == ['idAnuBlob'] and query['idAnuBlob'][0].isdigit())


def is_interstitial(html):
    text = html or ''
    return 'One moment, please...' in text and 'data-filtro' not in text


def fetch_inventory(session=None):
    getter = session.get if session is not None else requests.get
    last_interstitial = False
    for attempt in range(1, FETCH_ATTEMPTS + 1):
        response = getter(
            SETTINGS['url'], timeout=30,
            headers={'User-Agent': USER_AGENT},
        )
        response.raise_for_status()
        final = urlparse(response.url)
        expected = urlparse(SETTINGS['url'])
        if final.hostname != expected.hostname or final.path.rstrip('/') != expected.path.rstrip('/'):
            raise ValueError('Unexpected inventory redirect')
        if is_interstitial(response.text):
            last_interstitial = True
            if attempt < FETCH_ATTEMPTS:
                time.sleep(INTERSTITIAL_WAIT_S)
                continue
            raise ValueError('Municipal inventory interstitial')
        return response
    if last_interstitial:
        raise ValueError('Municipal inventory interstitial')
    raise ValueError('Municipal inventory missing')


def parse_inventory(html, url):
    soup = BeautifulSoup(html, 'html.parser')
    buttons = [button.get('data-filtro') for button in soup.select('nav.tabs-nav button[data-filtro]')]
    if buttons != list(TABS):
        raise ValueError('Planning tabs changed')
    page_host = urlparse(url).hostname
    planos = soup.select('.seccion-planos')
    if len(planos) != 1 or not planos[0].select('img, a[href]'):
        raise ValueError('Planos section missing')
    documents = {}
    for tab in TABS:
        blocks = soup.select('.' + tab)
        if not blocks:
            raise ValueError(f'Missing planning section: {tab}')
        found = 0
        for anchor in (a for block in blocks for a in block.select('a[href]')):
            target = urljoin(url, anchor['href'])
            if not _planning_document(target, page_host):
                raise ValueError(f'Unexpected planning link: {target}')
            title = anchor.get_text(' ', strip=True)
            if not title:
                raise ValueError(f'Untitled planning document: {target}')
            documents[target] = {'titulo': title, 'url': target, 'pagina_inventario': url}
            found += 1
        if tab in DOCUMENT_TABS and found == 0:
            raise ValueError(f'No planning documents in {tab}')
    if not documents:
        raise ValueError('Empty planning inventory')
    return list(documents.values())


def build_record(documents):
    return {'id': 'el-astillero-plan-' + hashlib.sha256(PLAN_TITLE.encode()).hexdigest()[:16],
            'municipio': SETTINGS['nombre'], 'codigo_ine': SETTINGS['ine'],
            'titulo': PLAN_TITLE, 'tipo': 'instrumento de planeamiento',
            'url': SETTINGS['url'], 'source': 'ayuntamiento', 'origen': 'inventario_planeamiento',
            'documentos': list({doc['url']: doc for doc in documents}.values()),
            'publication_ready': False, 'geometry_status': 'unavailable'}


class ElAstilleroAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path):
        response = fetch_inventory()
        rows = [build_record(parse_inventory(response.text, response.url))]
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
        return {'count': len(rows), 'written': len(rows), 'publication_ready': False, 'coverage': 'current_document_inventory'}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text('', encoding='utf-8')
        return {'count': 0, 'disabled': True, 'reason': 'No verified public licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
