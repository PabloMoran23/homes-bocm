from __future__ import annotations
import hashlib
import json
import re
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, quote
from urllib.error import HTTPError, URLError
from http.cookiejar import CookieJar
from urllib.request import Request, build_opener, HTTPCookieProcessor
from municipio.adapters.portal import AyuntamientoAdapter

def clean(value):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', value)).split())

SOURCE = 'https://nigran.sedelectronica.gal/info.0'
NAME = 'Nigrán'
INE = '36035'
SLUG = 'nigran'
SIOTUGA_BASE = 'https://siotuga.xunta.gal/siotuga/'
SIOTUGA_INVENTORY = urljoin(SIOTUGA_BASE, 'inventario.php?inv=1&idconcello=36035')
SIOTUGA_QUERY = urljoin(SIOTUGA_BASE, 'assets/inventario/query_document.php')
PLANNING_CLASSES = (14, 13, 16, 18)
USER_AGENT = 'homes-municipal-research/1.0'

def record(title, key, **extra):
    return dict(id=SLUG+'-proy-'+hashlib.sha256(key.encode()).hexdigest()[:14],
                municipio=NAME, codigo_ine=INE, titulo=title, tipo='planeamiento',
                fecha=None, fecha_aprob=None, fecha_publicacion=None, url=SOURCE,
                source='ayuntamiento', lat=None, lon=None, geometry=None,
                publication_ready=False, **extra)

def parse_projects(html):
    from bs4 import BeautifulSoup
    rows = []
    seen = set()
    for a in BeautifulSoup(html, 'html.parser').select('a[href]'):
        title = a.get_text(' ', strip=True)
        if not title.startswith('Plan Xeral de Ordenación Municipal'):
            continue
        url = urljoin(SOURCE, a['href'])
        if url in seen:
            continue
        seen.add(url)
        rows.append(record(title, SOURCE+'#pxom', documentos=[{'titulo':title, 'url':url}],
            coverage='Current PXOM document folder linked by municipal electronic office'))
    if len(rows) > 1:
        raise ValueError('Multiple PXOM versions need explicit handling')
    return rows

def _site_unreachable(exc: BaseException) -> bool:
    if isinstance(exc, HTTPError):
        return False
    text = f'{type(exc).__name__} {exc}'.lower()
    return any(
        marker in text
        for marker in (
            'timed out',
            'timeout',
            'ssl',
            'eof',
            'connection',
            'unreachable',
            'name or service',
            'network is unreachable',
        )
    )

def parse_siotuga_inventory(payloads):
    """Normalize SIOTUGA's official planning inventories without date inference."""
    records = {}
    for instrument_class in PLANNING_CLASSES:
        for item in payloads.get(instrument_class, []):
            document_id = str(item.get('id') or '').strip()
            title = str(item.get('docnome') or item.get('figura') or '').strip()
            if not document_id or not title:
                continue
            key = f'siotuga-{INE}-{document_id}'
            records[key] = {
                'id': f'{SLUG}-proy-' + hashlib.sha256(key.encode()).hexdigest()[:14],
                'municipio': NAME,
                'codigo_ine': INE,
                'titulo': title,
                'tipo': str(item.get('figura') or 'planeamiento').strip(),
                'fecha': None,
                'fecha_aprob': item.get('fechaaddef') or None,
                'fecha_publicacion': item.get('fechadog') or None,
                'fecha_bop': item.get('fechabop') or None,
                'url': SIOTUGA_INVENTORY,
                'inventory_url': SIOTUGA_INVENTORY,
                'source': 'xunta_siotuga',
                'origen': 'inventario_planeamiento_siotuga',
                'documento_id': document_id,
                'clase_inventario': instrument_class,
                'lat': None,
                'lon': None,
                'geometry': None,
                'publication_ready': False,
                'geometry_status': 'unavailable',
            }
    rows = list(records.values())
    if not rows:
        raise ValueError('SIOTUGA no devolvió instrumentos de Nigrán')
    return rows

def fetch_siotuga_inventory():
    """Read the public SIOTUGA inventory endpoints for Nigrán."""
    import requests
    from bs4 import BeautifulSoup

    session = requests.Session()
    page = session.get(SIOTUGA_INVENTORY, timeout=40, headers={'User-Agent': USER_AGENT})
    page.raise_for_status()
    token_node = BeautifulSoup(page.content, 'html.parser').select_one('#token')
    if token_node is None or not token_node.get('value'):
        raise ValueError('SIOTUGA inventory page did not expose its public request token')
    token = str(token_node['value'])
    payloads = {}
    for instrument_class in PLANNING_CLASSES:
        response = session.post(
            SIOTUGA_QUERY,
            data={'id': INE, 'token': token, 'idclase': str(instrument_class)},
            timeout=40,
            headers={'User-Agent': USER_AGENT, 'Referer': SIOTUGA_INVENTORY},
        )
        response.raise_for_status()
        result = response.json()
        if result is None:
            payloads[instrument_class] = []
            continue
        if not isinstance(result, list):
            raise ValueError(f'SIOTUGA class {instrument_class} returned a non-list response')
        payloads[instrument_class] = result
    return parse_siotuga_inventory(payloads)

class NigranAyuntamientoAdapter(AyuntamientoAdapter):
    parse_projects = staticmethod(parse_projects)

    def _fetch_sede(self):
        req = Request(quote(SOURCE, safe=':/?=&%'), headers={'User-Agent': USER_AGENT})
        with build_opener(HTTPCookieProcessor(CookieJar())).open(req, timeout=30) as response:
            raw = response.read(3_000_001)
            if len(raw) > 3_000_000:
                raise ValueError('Municipal response too large')
            return raw.decode(response.headers.get_content_charset() or 'utf-8')

    def _proyectos_rows(self):
        try:
            html = self._fetch_sede()
        except (URLError, TimeoutError, OSError, HTTPError) as exc:
            if not _site_unreachable(exc):
                raise
            rows = fetch_siotuga_inventory()
            return rows, {
                'source': SIOTUGA_INVENTORY,
                'fallback': 'municipal_tls',
                'municipal_error': f'{type(exc).__name__}: {exc}'[:300],
                'coverage': (
                    'inventario SIOTUGA de planeamiento (INE 36035); '
                    'la sede municipal no completó TLS o agotó el timeout'
                ),
            }
        rows = parse_projects(html)
        if not rows:
            raise ValueError('No verified projects; source structure may have changed')
        return rows, {'source': SOURCE, 'publication_ready': False}

    def backfill_proyectos(self, out_jsonl: Path):
        rows, meta = self._proyectos_rows()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8')
        return {'status':'ok','rows':len(rows),'publication_ready':False, **meta}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status':'disabled','rows':0,'reason':'No verified granted licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
