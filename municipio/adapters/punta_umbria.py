"""Punta Umbría: current public planning folders in the municipal e-office.

Wicket links are read as data, never executed. Plain GET resolves folders to
stable UUID URLs; 'Mostrar más' returns XML containing new HTML rows.

When the municipal sede does not complete TLS or times out, the same refresh
reads the Junta de Andalucía SITUA catalogue of approved plans for INE 21060.
An HTTP error or a changed municipal inventory still fails closed.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

HOST = 'umbria.sedelectronica.es'
SOURCE = f'https://{HOST}/transparency/fd6042f5-c1a2-4aa0-af1b-92906ac0cb95/'
INSTRUMENT = re.compile(
    r'^(?:ESTUDIO DE DETALLE|PROYECTO DE URBANIZACIÓN|APROBACIÓN PROYECTO DE ACTUACIÓN|'
    r'ACTUACIÓN TRANSFORMACIÓN URBANÍSTICA|REORDENACIÓN PARCELAS)', re.I
)
INE = '21060'
SITUA_BASE = 'https://ws132.juntadeandalucia.es/situadifusion/pages/'
SITUA_SEARCH = SITUA_BASE + 'search.jsf'
SITUA_INVENTORY = SITUA_BASE + 'figuras.jsf'
SITUA_PROVINCIA = 'HUELVA'
SITUA_MUNICIPIO = 'PUNTA UMBRÍA'
SITUA_SCOPE = 'MUNICIPAL - Municipal PUNTA UMBRÍA'
SITUA_LIMITATIONS = [
    'La sede municipal no completó el TLS o agotó el timeout; el inventario es el catálogo SITUA de planes aprobados (INE 21060), no las carpetas municipales.',
    'La fecha de aprobación es la de la ficha SITUA, no el último acuerdo del expediente.',
    'Los enlaces de descarga son los que publica SITUA y pueden exigir la sesión del visor.',
]


def official_url(base, href):
    url = urljoin(base, href)
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.netloc != HOST:
        raise ValueError(f'Unexpected source URL: {url}')
    return url


def action_url(element, base):
    match = re.search(r"wicketAjaxGet\('([^']+)'", element.get('onclick', ''))
    if not match:
        raise ValueError('Missing Wicket navigation URL')
    return official_url(base, match[1])


def parse_page(text, base):
    """Parse full HTML or Wicket incremental components, preserving provenance."""
    if text.lstrip().startswith('<?xml'):
        root = ElementTree.fromstring(text)
        if root.tag != 'ajax-response':
            raise ValueError('Unexpected XML response')
        components = root.findall('component')
        if not components:
            raise ValueError('Missing pagination components')
        text = ''.join(c.text or '' for c in components)
    soup = BeautifulSoup(text, 'html.parser')
    entries = []
    for a in soup.select('td a.gIconLink'):
        title = a.get_text(' ', strip=True)
        if 'exp' in a.get('class', []):
            match = re.search(r'\s*\(\s*(\d+)\s*\)\s*$', title)
            if not match:
                raise ValueError('Folder lacks advertised document count')
            entries.append({'kind': 'folder', 'titulo': title[:match.start()].strip(),
                            'count': int(match[1]), 'url': action_url(a, base)})
        else:
            url = official_url(base, a.get('href', ''))
            if not re.fullmatch(r'/preview-document/[0-9a-f-]{36}', urlparse(url).path):
                raise ValueError('Unexpected document link')
            entries.append({'kind': 'document', 'titulo': title, 'url': url,
                            'descripcion_fuente': a.get('title', ''), 'inventory_url': base})
    buttons = [b for b in soup.select('button') if b.get_text(' ', strip=True) == 'Mostrar más'
               and not b.has_attr('disabled')]
    if len(buttons) > 1:
        raise ValueError('Ambiguous pagination')
    return entries, action_url(buttons[0], base) if buttons else None


def make_record(title, url, documents):
    if not documents:
        raise ValueError('Instrument without documents')
    return {
        'id': 'punta-umbria-plan-' + hashlib.sha256(url.encode()).hexdigest()[:20],
        'municipio': 'Punta Umbría', 'provincia': 'Huelva', 'codigo_ine': '21060',
        'titulo': title, 'tipo': 'instrumento o proyecto urbanístico',
        'url': url, 'inventory_url': SOURCE, 'source': 'ayuntamiento',
        'origen': 'inventario_planeamiento_municipal',
        'documentos': [{k: v for k, v in d.items() if k != 'kind'} for d in documents],
        'publication_ready': False, 'geometry_status': 'unavailable',
    }


def _hidden_fields(html):
    soup = BeautifulSoup(html, 'html.parser')
    form = soup.find('form')
    if not form or not form.select_one('input[name="javax.faces.ViewState"]'):
        raise ValueError('SITUA form/ViewState missing')
    fields = {item['name']: item.get('value', '') for item in form.select('input[type=hidden][name]')}
    return form, fields


def parse_situa_page(payload):
    """One DataTables page of approved plans. The caller must read every page."""
    total = int(payload['iTotalDisplayRecords'])
    rows = payload['aaData']
    if total < 1 or not isinstance(rows, list):
        raise ValueError('Invalid SITUA inventory page')
    parsed = []
    for cells in rows:
        if (len(cells) != 8 or cells[0].strip() != SITUA_PROVINCIA
                or cells[1].strip() != SITUA_MUNICIPIO):
            raise ValueError('Unexpected municipality or inventory schema')
        anchor = BeautifulSoup(cells[6], 'html.parser').select_one('a.docuPlan[name]')
        if not anchor or not re.fullmatch(r'\d+', str(anchor['name'])):
            raise ValueError('Missing instrument identifier')
        parsed.append({
            'source_id': str(anchor['name']),
            'figura': cells[2].strip(),
            'fecha_aprob': datetime.strptime(cells[3], '%d/%m/%y').date().isoformat(),
            'conforme_a': cells[4].strip(),
        })
    return total, parsed


def parse_situa_detail(html, instrument):
    soup = BeautifulSoup(html, 'html.parser')
    code = soup.select_one('input[name="codFigura"]')
    if not code or code.get('value') != instrument['source_id']:
        raise ValueError('Wrong instrument detail')
    fields = {}
    for label in soup.select('.area-filter-label'):
        value = label.find_parent('td').find_next_sibling('td')
        if value:
            fields[label.get_text(' ', strip=True).rstrip(':')] = value.get_text(' ', strip=True)
    if fields.get('Ámbito Territorial') != SITUA_SCOPE:
        raise ValueError('Detail territory mismatch')
    figure = fields.get('Figura', '')
    if not figure.startswith(instrument['figura'] + ' - '):
        raise ValueError('Detail figure mismatch')
    expected_date = datetime.fromisoformat(instrument['fecha_aprob']).strftime('%d/%m/%y')
    if fields.get('Fecha de Aprobación') != expected_date:
        raise ValueError('Detail approval date mismatch')
    script = next(
        (node.get_text() for node in soup.select('script') if re.search(r'\bvar\s+mapa\s*=', node.get_text())),
        '',
    )
    match = re.search(r'\bvar\s+mapa\s*=\s*', script)
    if not match:
        raise ValueError('Missing complete document map')
    entries, _ = json.JSONDecoder().raw_decode(script[match.end():].lstrip())
    documents = {}
    for entry in entries:
        anchor = BeautifulSoup(entry['enlace'], 'html.parser').select_one('a.descargaDoc[href]')
        if not anchor or not re.fullmatch(r'descargaDocumentos\.jsf\?doc=\d+', anchor['href']):
            raise ValueError('Unexpected document link')
        url = urljoin(SITUA_BASE, anchor['href'])
        document = documents.setdefault(url, {
            'titulo': entry['nombre'].strip(),
            'url': url,
            'grupos_fuente': [],
        })
        if entry['clave'] not in document['grupos_fuente']:
            document['grupos_fuente'].append(entry['clave'])
    if not documents:
        raise ValueError('Instrument without source documents')
    title = figure + ' — Punta Umbría'
    if fields.get('Objeto'):
        title += ' — ' + fields['Objeto']
    return {
        'id': 'punta-umbria-situa-' + instrument['source_id'],
        'municipio': 'Punta Umbría',
        'codigo_ine': INE,
        'provincia': 'Huelva',
        'titulo': title,
        'tipo': 'planeamiento_urbanistico',
        'fecha_aprob': instrument['fecha_aprob'],
        'fecha_aprob_alcance': 'fecha de la ficha SITUA, no último acuerdo ni vigencia consolidada',
        'estado_fuente': fields.get('Estado'),
        'conforme_a': instrument['conforme_a'],
        'url': SITUA_SEARCH,
        'inventory_url': SITUA_INVENTORY,
        'source_id': instrument['source_id'],
        'source': 'junta_de_andalucia',
        'origen': 'situa_planes_aprobados',
        'source_request': {'method': 'POST', 'url': SITUA_INVENTORY, 'codigos': INE},
        'documentos': list(documents.values()),
        'publication_ready': False,
        'geometry_status': 'unavailable',
        'coverage': 'situa_planes_aprobados',
        'limitations': SITUA_LIMITATIONS,
    }


class PuntaUmbriaAyuntamientoAdapter(AyuntamientoAdapter):
    def _get(self, session, url):
        response = session.get(url, timeout=40)
        response.raise_for_status()
        official_url(response.url, response.url)
        if self.config.get('evidence_dir'):
            directory = Path(self.config['evidence_dir'])
            directory.mkdir(parents=True, exist_ok=True)
            name = f'live-{len(self.captures):03}.html'
            (directory / name).write_text(response.text, encoding='utf-8')
            self.captures.append({'url': response.url, 'path': name})
        return response.text, response.url

    def _inventory(self, session, url):
        entries, seen, page, canonical = [], set(), url, None
        # A safety bound raises rather than silently returning partial coverage.
        for _ in range(100):
            text, base = self._get(session, page)
            if canonical is None:
                canonical = base
            chunk, next_url = parse_page(text, base)
            identities = {(e['kind'], e['url']) for e in chunk}
            if not chunk or len(identities) != len(chunk) or identities & seen:
                raise ValueError('Empty, repeated or duplicate inventory page')
            seen.update(identities)
            for entry in chunk:
                if entry['kind'] == 'document':
                    entry['inventory_url'] = canonical
            entries.extend(chunk)
            if not next_url:
                return entries, canonical
            page = next_url
        raise ValueError('Pagination exceeded safety bound; no output written')

    @staticmethod
    def _write(path, rows):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + '.tmp')
        temporary.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        temporary.replace(path)

    def backfill_proyectos(self, out_jsonl):
        try:
            return self._municipal_rows(out_jsonl)
        except requests.HTTPError:
            raise
        except (requests.ConnectionError, requests.Timeout) as exc:
            return self._situa_rows(out_jsonl, exc)

    def _municipal_rows(self, out_jsonl):
        self.captures = []
        with requests.Session() as session:
            session.headers['User-Agent'] = 'municipio-punta-umbria/1.0 (public planning inventory)'
            entries, _ = self._inventory(session, SOURCE)
            rows, modification = [], []
            for entry in entries:
                if entry['kind'] == 'folder':
                    # Always inspect all planning folders; fail on a new unreviewed type.
                    if not INSTRUMENT.match(entry['titulo']):
                        raise ValueError('Unreviewed planning folder: ' + entry['titulo'])
                    documents, canonical = self._inventory(session, entry['url'])
                    if any(d['kind'] != 'document' for d in documents):
                        raise ValueError('Nested planning folder requires review')
                    if len(documents) != entry['count']:
                        raise ValueError('Advertised document count mismatch: ' + entry['titulo'])
                    rows.append(make_record(entry['titulo'], canonical, documents))
                elif re.search(r'MODIFICACIÓN PUNTUAL\s+(?:N[º°.]?\s*)?16\b',
                               entry['titulo'] + ' ' + entry['descripcion_fuente'], re.I):
                    modification.append(entry)
                elif 'Servicios de Temporada de Playas 2023' not in entry['descripcion_fuente']:
                    raise ValueError('Unreviewed loose planning document: ' + entry['titulo'])
            if modification:
                # Canonical, stable document identity, independent of listing order.
                url = min(d['url'] for d in modification)
                rows.append(make_record('Modificación puntual nº 16 del PGOU', url, modification))
            if not rows:
                raise ValueError('No usable planning instruments')
        self._write(out_jsonl, rows)
        return {'count': len(rows), 'written': len(rows), 'coverage': 'current_planning_inventory_only',
                'source_urls': [SOURCE] + [r['url'] for r in rows], 'captures': self.captures,
                'publication_ready': False}

    def _situa_request(self, session, method, url, **kwargs):
        host = urlparse(SITUA_BASE).hostname
        if urlparse(url).hostname != host:
            raise ValueError('Unexpected SITUA host')
        response = session.request(method, url, timeout=40, **kwargs)
        response.raise_for_status()
        if urlparse(response.url).hostname != host:
            raise ValueError('Unexpected SITUA redirect')
        return response

    def _open_situa(self, session):
        initial = self._situa_request(session, 'GET', SITUA_SEARCH)
        form, data = _hidden_fields(initial.text)
        data.update({
            'municipiosseleccionados': INE,
            'munNomCod': json.dumps([{'id': INE, 'nombre': 'Punta Umbría'}], ensure_ascii=False),
            'radioButton': 'aprobado',
        })
        button = form.select_one('a[id$=":commandRedirige"]')
        if not button:
            raise ValueError('Missing SITUA search command')
        data[button['id']] = button['id']
        result = self._situa_request(session, 'POST', urljoin(SITUA_SEARCH, form['action']), data=data)
        _, fields = _hidden_fields(result.text)
        if fields.get('codigosMunicipios') != INE:
            raise ValueError('SITUA search lost municipality filter')
        return result

    def _situa_rows(self, out_jsonl, municipal_error):
        with requests.Session() as session:
            session.headers['User-Agent'] = 'municipio-punta-umbria/1.0 (public planning inventory)'
            result = self._open_situa(session)
            instruments = []
            expected = None
            while expected is None or len(instruments) < expected:
                offset = len(instruments)
                response = self._situa_request(
                    session, 'POST', SITUA_INVENTORY,
                    data={
                        'codigos': INE,
                        'iDisplayStart': offset,
                        'iDisplayLength': 8,
                        'sEcho': offset + 1,
                    },
                )
                total, page = parse_situa_page(response.json())
                if expected is not None and total != expected:
                    raise ValueError('Inventory changed during pagination')
                expected = total
                known = {item['source_id'] for item in instruments}
                if not page or any(item['source_id'] in known for item in page):
                    raise ValueError('Empty/repeated inventory page; refusing partial output')
                instruments.extend(page)
                if len({item['source_id'] for item in instruments}) != len(instruments) or len(instruments) > total:
                    raise ValueError('Inconsistent inventory totals/identifiers')
            rows = []
            for instrument in instruments:
                if rows:
                    result = self._open_situa(session)
                form, data = _hidden_fields(result.text)
                button = form.select_one('a[id$=":tipoPlaneamiento"]')
                if not button:
                    raise ValueError('Missing document command')
                data.update({'codFigura': instrument['source_id'], button['id']: button['id']})
                detail = self._situa_request(
                    session, 'POST', urljoin(SITUA_BASE, form['action']), data=data,
                )
                rows.append(parse_situa_detail(detail.text, instrument))
        if not rows:
            raise ValueError('SITUA no devolvió el planeamiento de Punta Umbría') from municipal_error
        self._write(out_jsonl, rows)
        return {
            'count': len(rows),
            'written': len(rows),
            'documents': sum(len(row['documentos']) for row in rows),
            'source_urls': [SITUA_SEARCH, SITUA_INVENTORY],
            'coverage': 'situa_planes_aprobados',
            'fallback': 'sede_tls',
            'municipal_error': f'{type(municipal_error).__name__}: {municipal_error}'[:300],
            'limitations': SITUA_LIMITATIONS,
            'publication_ready': False,
        }

    def update_proyectos(self, out_jsonl, state_path):
        # Full snapshot: the portal exposes no reliable modification cursor.
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        self._write(out_jsonl, [])
        return {'count': 0, 'disabled': True, 'reason': 'No verified public register of granted licences'}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
