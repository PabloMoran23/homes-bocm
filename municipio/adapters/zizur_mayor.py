"""Zizur Mayor's published planning document inventories; no licence inference."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.geometry import geometry_bbox, geometry_centroid

BASE = 'https://www.zizurmayor.es'
INVENTORY = BASE + '/plan-municipal/'
EXPOSURE = BASE + '/ayuntamiento/exposicion-publica-de-normativas/'
WFS_URL = 'https://idena.navarra.es/ogc/wfs'
WFS_LAYER = 'IDENA:INFOTU_Pol_PlanUrbMun'
WFS_FILTER = 'CMUNICIPIO = 907'
IDENA_HOSTS = {
    'administracionelectronica.navarra.es', 'www.navarra.es', 'bon.navarra.es', 'idena.navarra.es',
}
IDENA_NOTE = (
    'Municipal inventory unreachable; the row is the current Plan Municipal published by IDENA/SIUN, '
    'not the document-by-document inventory.'
)
MONTHS = dict(zip(('enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre').split(), range(1, 13)))
LIMITATIONS = [
    'Partial coverage: published Plan Municipal/Ardoi inventory and the new PUM exposure only; no complete municipal project or licence register.',
    'Some historical graphical documents are available only at municipal offices. Linked files are retained, not interpreted as separate projects.',
    'BON dates are publication dates; only the explicit PUM plenary session supplies an agreement date. Upload paths and text-refundido years are not approval dates.',
    'No verified vector geometry or coordinates. Current exposure page does not establish that the consultation period remains open.',
    'Document URLs are preserved from the inventory; continuing availability of every historical attachment is not guaranteed.',
]


def _text(node):
    return ' '.join(node.get_text(' ', strip=True).split())


def _content(html):
    soup = BeautifulSoup(html, 'html.parser')
    for a in soup.select('a[href]'):
        if (set(a.get('rel', [])) & {'next'} or
                re.fullmatch(r'siguiente|next|hurrengoa|[»›]', _text(a), re.I) or
                a.find_parent(class_=re.compile(r'pagination|paginacion|nav-links', re.I))):
            if a['href'] not in ('', '#'):
                raise ValueError('Pagination detected: review traversal before accepting partial output')
    content = soup.select_one('main .contenido.content')
    if content is None:
        raise ValueError('Missing official inventory content')
    return content


def _doc(a, source):
    target = urljoin(source, a['href'])
    parsed = urlparse(target)
    if parsed.scheme not in {'https', 'http'} or parsed.hostname not in {'www.zizurmayor.es', 'www.navarra.es', 'bon.navarra.es'}:
        raise ValueError('Unexpected planning document URL: ' + target)
    return {'titulo': _text(a), 'url': target, 'source_url': source}


def _row(title, key, source):
    return {'id': 'zizur-mayor-plan-' + hashlib.sha256(key.encode()).hexdigest()[:16],
            'municipio': 'Zizur Mayor / Zizur Nagusia', 'codigo_ine': '31907',
            'provincia': 'Navarra', 'titulo': title, 'tipo': 'planeamiento_urbanistico',
            'url': source, 'inventory_url': source, 'source': 'ayuntamiento',
            'origen': 'inventario_documental_planeamiento', 'documentos': [],
            'geometry_status': 'unavailable', 'publication_ready': False}


def _spanish_date(text):
    m = re.search(r'(\d{1,2}) de (\w+) de (\d{4})', text, re.I)
    if not m:
        raise ValueError('Missing explicit Spanish date: ' + text)
    return date(int(m[3]), MONTHS[m[2].lower()], int(m[1])).isoformat()


def parse_inventory(html, source=INVENTORY):
    content = _content(html)
    content = content.select_one('.mt-3') or content
    rows, by_key = [], {}
    current = None
    headings = {'PLAN MUNICIPAL:': 'Plan Municipal de Zizur Mayor / Zizur Nagusia',
                'PLAN PARCIAL DEL SECTOR ARDOI:': 'Plan Parcial del Sector Ardoi'}
    seen_headings = set()
    for node in content.find_all(['p', 'li']):
        if node.name == 'p':
            label = _text(node).upper()
            if label in headings:
                seen_headings.add(label)
                current = _row(headings[label], label, source)
                rows.append(current)
            continue
        # Nested modifications have their own li; do not attach their docs/dates to the parent.
        links = [a for a in node.select('a[href]') if a.find_parent('li') is node]
        if not links:
            continue
        title = _text(links[0])
        if re.match(r'^Modificaci[oó]n\b', title, re.I):
            first = _doc(links[0], source)
            key = first['url']
            current_mod = by_key.get(key)
            if current_mod is None:
                current_mod = _row(title, key, source)
                current_mod['url'] = key
                rows.append(current_mod)
                by_key[key] = current_mod
            own = BeautifulSoup(str(node), 'html.parser').li
            for nested in own.find_all(['ul', 'ol']):
                nested.decompose()
            own_text = _text(own)
            match = re.search(r'Publicad[ao] en el BON.*', own_text, re.I)
            if match:
                current_mod['fecha_publicacion'] = _spanish_date(match[0])
                current_mod['fecha_publicacion_fuente'] = match[0]
            target = current_mod
        else:
            target = current
            if target is None:
                raise ValueError('Document outside a recognised planning instrument')
        for a in links:
            doc = _doc(a, source)
            if doc['url'] not in {d['url'] for d in target['documentos']}:
                target['documentos'].append(doc)
    if seen_headings != set(headings) or any(not row['documentos'] for row in rows):
        raise ValueError('Incomplete planning inventory')
    return rows


def _wfs_url():
    params = {
        'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature',
        'typeNames': WFS_LAYER, 'count': '2', 'outputFormat': 'application/json',
        'srsName': 'EPSG:4326', 'CQL_FILTER': WFS_FILTER,
    }
    return WFS_URL + '?' + urlencode(params)


def _navarra_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in {'https', 'http'} or parsed.hostname not in IDENA_HOSTS:
        raise ValueError('Unexpected IDENA document URL: ' + url)
    return url


def _navarra_polygon(geom):
    if not isinstance(geom, dict) or geom.get('type') != 'MultiPolygon':
        return False
    bbox = geometry_bbox(geom)
    if not bbox:
        return False
    min_lng, min_lat, max_lng, max_lat = bbox
    return (-2.6 <= min_lng <= max_lng <= -0.6) and (41.9 <= min_lat <= max_lat <= 43.4)


def parse_idena(payload, source=None):
    """One current municipal plan from IDENA. BEGINLIFE is the dataset stamp, not an approval date."""
    source = source or _wfs_url()
    features = payload.get('features') or []
    if len(features) != 1:
        raise ValueError('IDENA inventory no longer exposes exactly one Zizur Mayor plan')
    feat = features[0]
    props = feat.get('properties') or {}
    municipio = str(props.get('MUNICIPIO') or '')
    if props.get('CMUNICIPIO') != 907 or 'Zizur' not in municipio:
        raise ValueError('IDENA feature is not Zizur Mayor')
    instrument = str(props.get('INSTRUMENT') or '').strip()
    siun = str(props.get('URLSIUN') or '').strip()
    bon = str(props.get('URLBON') or '').strip()
    feature_id = props.get('FEATURE')
    if not instrument or not siun or not isinstance(feature_id, int):
        raise ValueError('IDENA plan lacks its instrument name, SIUN URL or feature id')
    _navarra_url(siun)
    row = _row(instrument + ' — ' + municipio, 'idena:' + str(feature_id), source)
    row['url'] = siun
    row['origen'] = 'idena_wfs'
    row['source'] = 'navarra_idena'
    docs = [{'titulo': 'Ficha SIUN del instrumento vigente', 'url': siun, 'source_url': source}]
    if bon:
        _navarra_url(bon)
        docs.append({'titulo': 'Publicación en el BON', 'url': bon, 'source_url': source})
    row['documentos'] = docs
    geom = feat.get('geometry')
    if _navarra_polygon(geom):
        row['geom_geojson'] = geom
        row['geometry_crs'] = 'EPSG:4326'
        row['geometry_source'] = 'idena_wfs'
        row['geometry_source_url'] = source
        row['coord_source'] = 'portal_geometry_centroid'
        row['coordinates_crs'] = 'EPSG:4326'
        centroid = geometry_centroid(geom)
        if centroid:
            row['lat'], row['lon'] = centroid
    return [row]


def parse_exposure(html, source=EXPOSURE):
    content = _content(html)
    headings = [p for p in content.select('p') if p.select_one('strong') and
                re.match(r'^Aprobación inicial del Plan Urbanístico Municipal', _text(p))]
    if len(headings) != 1:
        raise ValueError('PUM exposure heading missing or ambiguous')
    block = headings[0].parent
    text = _text(block)
    agreement = re.search(r'por acuerdo adoptado por el Pleno en sesión de fecha ([^.]+)', text)
    if not agreement:
        raise ValueError('PUM explicit agreement provenance missing')
    row = _row(_text(headings[0]), 'PUM-aprobacion-inicial', source)
    row.update(fase='aprobacion_inicial', fecha_acuerdo=_spanish_date(agreement[1]),
               fecha_acuerdo_fuente=agreement[0])
    for a in block.select('a[href]'):
        doc = _doc(a, source)
        if not urlparse(doc['url']).path.lower().endswith('.pdf'):
            raise ValueError('Unexpected PUM annex format')
        if doc['url'] not in {d['url'] for d in row['documentos']}:
            row['documentos'].append(doc)
    if not row['documentos']:
        raise ValueError('PUM exposure has no documents')
    return [row]


class ZizurMayorAyuntamientoAdapter(AyuntamientoAdapter):
    def _fetch(self, url):
        response = requests.get(url, timeout=40, headers={'User-Agent': 'MunicipalPlanningInventory/1.0'})
        response.raise_for_status()
        if urlparse(response.url).hostname != 'www.zizurmayor.es':
            raise ValueError('Unexpected inventory redirect')
        if self.config.get('capture_dir'):
            capture = Path(self.config['capture_dir'])
            capture.mkdir(parents=True, exist_ok=True)
            name = urlparse(url).path.strip('/').replace('/', '-')
            (capture / (name + '.html')).write_text(response.text, encoding='utf-8')
        return response.text

    def _fetch_idena(self):
        response = requests.get(
            _wfs_url(), timeout=40, headers={'User-Agent': 'MunicipalPlanningInventory/1.0'},
        )
        response.raise_for_status()
        return response.json()

    @staticmethod
    def _write(out_jsonl, rows):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_suffix(output.suffix + '.tmp')
        temporary.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        temporary.replace(output)
        return {'count': len(rows), 'written': len(rows)}

    def backfill_proyectos(self, out_jsonl):
        rows = []
        network = []
        for url, parser in ((INVENTORY, parse_inventory), (EXPOSURE, parse_exposure)):
            try:
                rows.extend(parser(self._fetch(url)))
            except (requests.Timeout, requests.ConnectionError) as exc:
                network.append(exc)
        used_idena = False
        if not rows:
            if not network:
                raise ValueError('Incomplete planning inventory')
            rows = parse_idena(self._fetch_idena())
            used_idena = True
        result = self._write(out_jsonl, rows)
        limitations = list(LIMITATIONS)
        source_urls = [INVENTORY, EXPOSURE]
        coverage = 'published_planning_document_inventories'
        if used_idena:
            limitations.append(IDENA_NOTE)
            source_urls = [_wfs_url()]
            coverage = 'idena_plan_municipal_vigente'
        return {**result, 'source_urls': source_urls, 'limitations': limitations,
                'coverage': coverage, 'publication_ready': False}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        return {**self._write(out_jsonl, []), 'disabled': True}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
