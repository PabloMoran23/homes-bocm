"""Works announcements, or the Generalitat planning register when the town site is down.

www.guardamardelsegura.es accepts TCP and does not finish TLS. The refresh then
reads the official RAIP directory for INE 03076 instead of failing closed.
"""
from __future__ import annotations

from datetime import datetime
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import time
import unicodedata
from urllib.parse import unquote, urlencode, urljoin, urlparse, urlsplit
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

BASE = 'https://www.guardamardelsegura.es'
API = BASE + '/wp-json/wp/v2/posts'
INVENTORY = (
    'https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/'
    '2%20ALICANTE/03076%20GUARDAMAR%20DEL%20SEGURA/'
)
INSTRUMENT = re.compile(r'^(03076-\d+)\s+(.+)$')
SORT_QUERY = re.compile(r'^C=[NMSD];O=[AD]$')
MUNICIPAL_MARKER = '03076 GUARDAMAR DEL SEGURA'


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1
        if tag in ('p', 'br', 'div', 'li'):
            self.parts.append(' ')

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip = max(0, self.skip - 1)
        if tag in ('p', 'div', 'li'):
            self.parts.append(' ')

    def handle_data(self, value):
        if not self.skip:
            self.parts.append(value)


def plain(value):
    parser = _Text()
    parser.feed(str(value))
    return re.sub(r'\s+', ' ', unescape(''.join(parser.parts))).strip()


class _Anchors(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self._href = None
        self._text = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self._href = dict(attrs).get('href')
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self._href is not None:
            self.links.append((self._href, ' '.join(''.join(self._text).split())))
            self._href = None
            self._text = []


def parse_directory(html, url):
    """Immediate Apache-index children of one Guardamar register page."""
    match = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.I | re.S)
    heading = plain(match.group(1)) if match else ''
    if MUNICIPAL_MARKER not in heading or 'id="indexlist"' not in html:
        raise ValueError(f'Not a Guardamar del Segura directory inventory: {url}')
    parser = _Anchors()
    parser.feed(html)
    entries = {}
    for href, label in parser.links:
        if not href or href.startswith(('#', '?', '../')):
            query = urlsplit(href or '').query
            if query and not SORT_QUERY.fullmatch(query):
                raise ValueError(f'Unexpected pagination/query at {url}')
            continue
        query = urlsplit(href).query
        if query and not SORT_QUERY.fullmatch(query):
            raise ValueError(f'Unexpected pagination/query at {url}')
        target = urljoin(url, href)
        parts = urlsplit(target)
        relative = target[len(url):] if target.startswith(url) else ''
        decoded = unquote(parts.path)
        if (parts.scheme != 'https' or parts.hostname != 'mediambient.gva.es'
                or not target.startswith(INVENTORY) or parts.query or parts.fragment
                or not relative or '/' in relative.rstrip('/')
                or any(piece in ('.', '..') for piece in decoded.split('/'))):
            raise ValueError(f'Out-of-scope directory entry: {target}')
        name = unquote(relative).rstrip('/')
        if name.lower() == 'thumbs.db':
            continue
        if not (target.endswith('/') or name.lower().endswith('.pdf')):
            raise ValueError(f'Unsupported inventory entry: {target}')
        title = label.rstrip('/').strip()
        current = entries.get(target)
        if current is None or len(title) > len(current['titulo']):
            entries[target] = {'titulo': title, 'url': target}
    if not entries:
        raise ValueError(f'Empty or changed directory: {url}')
    return list(entries.values())


def collect_planning(fetch):
    """Group every PDF under its RAIP instrument. No partial snapshot."""
    queue = [(INVENTORY, None, None)]
    seen = set()
    instruments = {}
    while queue:
        url, instrument_id, section = queue.pop(0)
        if url in seen:
            continue
        if len(seen) >= 120:
            raise ValueError('Inventory exceeded safety bound; no partial output')
        seen.add(url)
        for entry in parse_directory(fetch(url), url):
            target, title = entry['url'], entry['titulo']
            if target.endswith('/'):
                match = INSTRUMENT.fullmatch(title)
                child_id, child_section = instrument_id, title
                if match:
                    if instrument_id or match.group(1) in instruments:
                        raise ValueError('Duplicate or nested instrument identifier')
                    child_id, child_section = match.group(1), None
                    instruments[child_id] = {
                        'id': f'guardamar-del-segura-plan-{child_id}',
                        'registro_autonomico_id': child_id,
                        'municipio': 'Guardamar del Segura', 'codigo_ine': '03076',
                        'provincia': 'Alicante', 'titulo': title,
                        'tipo': 'instrumento de planeamiento urbanístico',
                        'url': target, 'inventory_url': INVENTORY,
                        'source': 'ayuntamiento',
                        'origen': 'registro_autonomico_planeamiento_gva',
                        'document_publisher': 'Generalitat Valenciana',
                        'documentos': [],
                        'fecha_publicacion': None, 'fecha_acuerdo': None, 'fecha_aprob': None,
                        'lat': None, 'lon': None, 'geometry': None,
                        'geometry_status': 'unavailable', 'publication_ready': False,
                        'coverage': 'inventario documental del registro autonómico; sin verificación de vigencia ni fechas',
                    }
                queue.append((target, child_id, child_section))
            else:
                if instrument_id is None:
                    raise ValueError(f'Document outside an identified instrument: {target}')
                instruments[instrument_id]['documentos'].append({**entry, 'seccion': section, 'source_url': url})
    if not instruments or any(not row['documentos'] for row in instruments.values()):
        raise ValueError('No complete instrument/document groups found')
    rows = sorted(instruments.values(), key=lambda row: row['id'])
    for row in rows:
        row['documentos'].sort(key=lambda doc: doc['url'])
    return rows, sorted(seen)


def normalized(value):
    return unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower()


# Both an actual intervention and a concrete asset are required in the headline.
INTERVENTION = re.compile(r'\b(obras?|asfaltado|reconstruccion|restitucion|restauracion|reforma|rehabilitacion|renovacion|renovad[ao]s?|mejora[sn]?|modernizacion|construccion|remodelacion|pavimentacion|transformar)\b')
ASSET = re.compile(r'\b(calle|calles|avenida|biblioteca|polideportivo|pabellon|colegio|escuela|plaza|carretera|saneamiento|alcantarillado|amas de casa|instalaciones deportivas|pisos de repesa|parque infantil|gamonal|silos|almacen municipal|centro ocupacional|complejo deportivo|castillo|casa-museo)\b')
NOISE = re.compile(r'\b(exige[n]?|piden|pide|reclama[n]?|solicita[n]?|exposicion|teatro|pintura|certamen|ayudas|subvenciones|convoca|comision de seguimiento)\b')


def record(post):
    title = plain(post.get('title', {}).get('rendered', ''))
    text = normalized(title)
    if not INTERVENTION.search(text) or not ASSET.search(text) or NOISE.search(text):
        return None
    link = post.get('link', '')
    parsed = urlparse(link)
    if parsed.scheme != 'https' or parsed.hostname != 'www.guardamardelsegura.es' or parsed.path.strip('/') == '':
        return None
    description = plain(post.get('content', {}).get('rendered', ''))
    if not description or not post.get('id'):
        return None
    result = {
        'id': f'guardamar-del-segura-noticia-{int(post["id"])}',
        'municipio': 'Guardamar del Segura', 'codigo_ine': '03076',
        'titulo': title, 'descripcion': description,
        'tipo': 'actuación de obra pública', 'source': 'ayuntamiento',
        'origen': 'comunicado_municipal', 'url': link,
        'source_api_url': API + '/' + str(int(post['id'])),
        'publication_ready': False,
        'geometry_status': 'unavailable',
    }
    date = post.get('date', '')
    try:
        result['fecha_publicacion'] = datetime.fromisoformat(date).date().isoformat()
    except (TypeError, ValueError):
        pass
    return result


class GuardamarDelSeguraAyuntamientoAdapter(AyuntamientoAdapter):
    def _fetch(self, page):
        params = urlencode({'search': 'obras', 'per_page': 100, 'page': page, 'orderby': 'date', 'order': 'desc'})
        req = Request(API + '?' + params, headers={'User-Agent': 'Mozilla/5.0 (compatible; municipio-guardamar-del-segura/1.0)', 'Accept': 'application/json'})
        with urlopen(req, timeout=20) as response:
            if urlparse(response.url).hostname != 'www.guardamardelsegura.es':
                raise ValueError('Unexpected API redirect')
            payload = json.load(response)
            if not isinstance(payload, list):
                raise ValueError('Unexpected WordPress response')
            return payload, int(response.headers.get('X-WP-TotalPages', '1'))

    def _collect(self):
        max_pages = int(self.config.get('max_pages', 5))
        if not 1 <= max_pages <= 20:
            raise ValueError('max_pages must be between 1 and 20')
        result, scanned, total_pages = {}, 0, 1
        for page in range(1, max_pages + 1):
            if page > 1:
                time.sleep(0.5)
            posts, total_pages = self._fetch(page)
            scanned += 1
            for post in posts:
                item = record(post)
                if item:
                    result[item['id']] = item
            if page >= total_pages:
                break
        if total_pages > scanned:
            raise RuntimeError(f'Pagination cap reached: {scanned}/{total_pages}; increase max_pages after review')
        if not result:
            raise RuntimeError('No concrete works announcements extracted; source review required')
        return list(result.values()), {'pages_scanned': scanned, 'total_pages': total_pages, 'truncated': total_pages > scanned}

    def _fetch_inventory(self, url):
        if not url.startswith(INVENTORY):
            raise ValueError(f'Inventory fetch outside Guardamar register: {url}')
        req = Request(url, headers={'User-Agent': 'homes-municipio-guardamar-del-segura/1.0', 'Accept': 'text/html'})
        with urlopen(req, timeout=45) as response:
            final = urlsplit(response.url)
            if final.hostname != 'mediambient.gva.es' or unquote(final.path) != unquote(urlsplit(url).path):
                raise ValueError(f'Unexpected inventory redirect: {response.url}')
            data = response.read(2_000_001)
            if len(data) > 2_000_000:
                raise ValueError(f'Inventory page exceeds bounded response size: {url}')
            try:
                return data.decode('utf-8')
            except UnicodeDecodeError:
                return data.decode('iso-8859-1')

    def _write(self, out_jsonl, rows):
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')

    def backfill_proyectos(self, out_jsonl: Path):
        try:
            rows, stats = self._collect()
        except (OSError, ValueError) as exc:
            if isinstance(exc, ValueError) and str(exc).startswith('max_pages'):
                raise
            rows, pages = collect_planning(self._fetch_inventory)
            self._write(out_jsonl, rows)
            return {
                'count': len(rows), 'written': len(rows), 'publication_ready': False,
                'source': INVENTORY, 'pages': pages,
                'documents': sum(len(row['documentos']) for row in rows),
                'municipal_error': f'{type(exc).__name__}: {exc}'[:300],
                'coverage': 'registro autonómico de planeamiento; el ayuntamiento no respondió con el catálogo de noticias',
            }
        self._write(out_jsonl, rows)
        return {'count': len(rows), 'written': len(rows), 'publication_ready': False, **stats}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        # Snapshot refresh is idempotent by official post ID; no invented cutoff.
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'count': 0, 'written': 0, 'disabled': True, 'reason': 'No verified public register of actual licences'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
