"""Public Tarancón planning inventory; no licence or current-validity inference."""
from __future__ import annotations

import hashlib
import io
import json
import re
import unicodedata
import uuid
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SOURCE = 'https://tarancon.sedelectronica.es/transparency/b2c2d540-4140-4c21-adfa-3e98cbf24323/'
HOST = 'tarancon.sedelectronica.es'
LAYER = 'https://geoservicios.castillalamancha.es/arcgis/rest/services/Vector/Planeamiento_Municipal/MapServer/0'
ARCHIVE = 'https://ficheroscomunes.castillalamancha.es/planeamiento/CUENCA/16203_TARANCON.zip'
INE = '16203'
QUERY = {'where': f"COD_INE='{INE}'", 'f': 'json'}
JCCM_LIMITATIONS = [
    'Cobertura parcial: depósito autonómico de planeamiento general; no el inventario municipal de la sede.',
    'El ZIP puede omitir tomos o modificaciones no remitidos a la Junta; las carpetas plantilla no se tratan como instrumentos.',
    'FECHA_APRO es la fecha de catálogo; FECHA_ACTU es una actualización del catálogo, no publicación ni acuerdo.',
    'Sin geometría verificada del instrumento.',
]


def _norm(value):
    return ' '.join(unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower().split())


def _page(html):
    soup = BeautifulSoup(html, 'html.parser')
    content = soup.select_one('#content')
    if content is None or 'NORMATIVA URBANÍSTICA' not in content.get_text(' ', strip=True):
        raise ValueError('Missing Tarancón urban-planning inventory')
    # The verified inventory has no pager. Fail explicitly if that changes;
    # the advertised child counts are checked separately below.
    if content.select('[rel~=next], .pagination, .paginator, .paginador'):
        raise ValueError('Unexpected pagination: inventory coverage requires review')
    return content


def _folders(content):
    folders = {}
    for a in content.select('a.exp'):
        label = a.get_text(' ', strip=True)
        match = re.fullmatch(r'(.+?)\s*\(\s*(\d+)\s*\)', label)
        callback = re.search(r"wicketAjaxGet\('([^']+)'", a.get('onclick', ''))
        if not match or not callback:
            raise ValueError('Unrecognized inventory folder/count/callback')
        name = match[1].strip()
        if name in folders:
            raise ValueError('Duplicate inventory folder')
        folders[name] = (int(match[2]), callback[1])
    return folders


def _documents(content):
    docs = {}
    for a in content.select('a[href*="/preview-document/"]'):
        target = urljoin(SOURCE, a['href'])
        if urlparse(target).hostname != HOST:
            raise ValueError('Unexpected document host')
        docs[target] = {'titulo': a.get_text(' ', strip=True), 'url': target,
                        'descripcion_fuente': a.get('title') or None}
    return list(docs.values())


def _publication(title):
    match = re.search(r'\b(BOP|DOCM)\s+(\d{4})(\d{2})(\d{2})\b', title)
    if not match:
        return None
    return date(int(match[2]), int(match[3]), int(match[4])).isoformat()


def parse_inventory(root_html: str, folder_pages: dict[str, str]):
    """Parse a complete snapshot, including every advertised child document."""
    root = _page(root_html)
    folders = _folders(root)
    if set(folders) != {'Modificaciones Puntuales a las Normas Subsidiarias', 'Estudios de Detalle'}:
        raise ValueError('Planning inventory folder structure changed')
    if set(folders) != set(folder_pages):
        raise ValueError('Incomplete inventory folders')
    groups = {}
    for section, content in [('root', root)] + [(name, _page(html)) for name, html in folder_pages.items()]:
        documents = _documents(content)
        if section != 'root':
            if _folders(content):
                raise ValueError('Unexpected nested folders; coverage requires review')
            if len(documents) != folders[section][0]:
                raise ValueError('Advertised folder document count does not match extraction')
        for doc in documents:
            title = doc['titulo']
            if re.fullmatch(r'Tomo\s+[IVX]+:\s*NORMAS SUBSIDIARIAS DE TARANCÓN', title, re.I):
                instrument = 'Normas Subsidiarias de Tarancón'
                kind = 'Normas Subsidiarias'
            elif re.match(r'^URB (MP|ED)\b', title):
                instrument = re.sub(r'\s+(?:(?:BOP|DOCM)\s+\d{8}|memoria|planos)\s*$', '', title, flags=re.I)
                kind = 'Modificación puntual' if title.startswith('URB MP') else 'Estudio de detalle'
            elif section == 'root':
                # Heritage guide and archaeological inventory are not plans.
                continue
            else:
                raise ValueError('Unrecognized document in planning folder')
            doc['fecha_publicacion'] = _publication(title)
            doc['fecha_publicacion_procedencia'] = 'Etiqueta del inventario (BOP/DOCM)' if doc['fecha_publicacion'] else None
            approval = re.search(r'Acuerdo del Pleno, de fecha (\d{2})/(\d{2})/(\d{4}), por el que se aprueba definitivamente', doc['descripcion_fuente'] or '')
            doc['fecha_acuerdo'] = date(int(approval[3]), int(approval[2]), int(approval[1])).isoformat() if approval else None
            doc['inventory_url'] = SOURCE
            doc['seccion'] = section
            key = _norm(instrument)
            group = groups.setdefault(key, {'titulo': instrument, 'tipo': kind, 'documentos': []})
            if not any(d['url'] == doc['url'] for d in group['documentos']):
                group['documentos'].append(doc)
    if not groups or not any(g['tipo'] == 'Normas Subsidiarias' for g in groups.values()):
        raise ValueError('Missing named planning instruments')
    rows = []
    for key, group in sorted(groups.items()):
        publications = {d['fecha_publicacion'] for d in group['documentos'] if d['fecha_publicacion']}
        agreements = {d['fecha_acuerdo'] for d in group['documentos'] if d['fecha_acuerdo']}
        agreement = next(iter(agreements)) if len(agreements) == 1 else None
        rows.append({
            'id': 'tarancon-plan-' + hashlib.sha256(key.encode()).hexdigest()[:16],
            'municipio': 'Tarancón', 'provincia': 'Cuenca', 'codigo_ine': '16203',
            **group, 'source': 'ayuntamiento', 'origen': 'inventario_planeamiento',
            'source_entity_type': 'documento',
            'url': SOURCE, 'url_documento': group['documentos'][0]['url'],
            'fecha': None,
            'fecha_publicacion': next(iter(publications)) if len(publications) == 1 else None,
            'fecha_acuerdo': agreement, 'fecha_aprob': agreement,
            'fase': 'aprobación definitiva' if agreement else None,
            'lat': None, 'lon': None, 'geometry': None,
            'geometry_status': 'unavailable', 'publication_ready': False,
            'coverage': 'Inventario documental parcial; no acredita vigencia actual ni ejecución',
        })
    return rows


def _site_unreachable(exc: BaseException) -> bool:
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


def _jccm_date(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('Invalid ArcGIS date')
    return datetime.fromtimestamp(value / 1000, timezone.utc).date().isoformat()


def parse_jccm_inventory(payload: dict[str, Any], count: int) -> list[dict[str, Any]]:
    if 'error' in payload or payload.get('exceededTransferLimit'):
        raise ValueError('ArcGIS error or truncated inventory')
    features = payload.get('features')
    if not isinstance(features, list) or len(features) != count or count != 1:
        raise ValueError('Expected exactly one complete Tarancón general-plan inventory entry; review changed inventory')
    attributes = features[0]['attributes']
    if (attributes.get('COD_INE'), attributes.get('COD_PROV'), attributes.get('MUNICIPIO')) != (INE, '16', 'Tarancón'):
        raise ValueError('Wrong municipality/province')
    if (attributes.get('PLAN_'), attributes.get('NOM_PLAN'), attributes.get('DISPONIBLE'), attributes.get('DESCARGA')) != (
            'NNSS-B', 'Normas Subsidiarias tipo b', 'SI', ARCHIVE):
        raise ValueError('General plan or document location changed; review source')
    return [{
        'id': 'tarancon-proy-16203-nnss-b',
        'municipio': 'Tarancón',
        'provincia': 'Cuenca',
        'codigo_ine': INE,
        'titulo': 'Normas Subsidiarias tipo b de Tarancón',
        'tipo': 'Normas Subsidiarias',
        'fase': None,
        'fecha': None,
        'fecha_publicacion': None,
        'fecha_acuerdo': None,
        'fecha_aprob': _jccm_date(attributes.get('FECHA_APRO')),
        'fecha_actualizacion_catalogo': _jccm_date(attributes.get('FECHA_ACTU')),
        'url': LAYER + '/query?' + requests.compat.urlencode({**QUERY, 'outFields': '*', 'returnGeometry': 'false'}),
        'url_documento': ARCHIVE,
        'source': 'jccm',
        'origen': 'deposito_regional_planeamiento_municipal',
        'source_entity_type': 'documento',
        'descripcion': 'Instrumento general del catálogo JCCM. El archivo agrupa la documentación remitida; no implica aprobación nueva.',
        'source_attributes': attributes,
        'lat': None, 'lon': None, 'geometry': None,
        'geometry_status': 'unavailable',
        'publication_ready': False,
        'coverage': 'Depósito autonómico de planeamiento general; no acredita vigencia actual ni ejecución',
        'limitations': JCCM_LIMITATIONS,
    }]


def parse_jccm_archive(content: bytes) -> list[dict[str, str]]:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        members = [member for member in archive.infolist() if not member.is_dir()]
        documents = []
        for member in members:
            name = member.filename
            if (not name.startswith('16203_TARANCON/') or '..' in name.split('/')
                    or not name.lower().endswith('.pdf')):
                raise ValueError('Unexpected planning archive contents')
            # Template folders such as AAAA-MM-DD are catalogue scaffolding, not instruments.
            if any(part.startswith('AAAA-MM-DD') for part in name.split('/')):
                continue
            documents.append({
                'titulo': name.rsplit('/', 1)[-1],
                'url': ARCHIVE,
                'archivo_interno': name,
                'contenedor': 'zip',
            })
        if not documents:
            raise ValueError('Planning archive has no municipal PDF documents')
        if len({document['archivo_interno'] for document in documents}) != len(documents):
            raise ValueError('Duplicate archive members')
        return documents


class TaranconAyuntamientoAdapter(AyuntamientoAdapter):
    def _get(self, session, url, capture):
        if urlparse(url).hostname != HOST:
            raise ValueError('Unexpected source host')
        response = session.get(url, timeout=45)
        response.raise_for_status()
        if urlparse(response.url).hostname != HOST:
            raise ValueError('Unexpected source redirect')
        if self.config.get('capture_dir'):
            path = Path(self.config['capture_dir'])
            path.mkdir(parents=True, exist_ok=True)
            (path / capture).write_text(response.text, encoding='utf-8')
        return response.text

    def _municipal_rows(self):
        with requests.Session() as session:
            session.headers['User-Agent'] = 'municipio-tarancon/1.0 (public planning inventory)'
            # A cache-busting public GET creates a fresh anonymous Wicket session;
            # cached callback tokens from a different session return empty pages.
            def root(capture):
                return self._get(session, SOURCE + '?snapshot=' + uuid.uuid4().hex, capture)

            html = root('inventory-root.html')
            folders = _folders(_page(html))
            pages = {}
            for index, name in enumerate(folders):
                fresh = _folders(_page(root(f'inventory-root-{index}.html')))
                if {k: v[0] for k, v in fresh.items()} != {k: v[0] for k, v in folders.items()}:
                    raise ValueError('Inventory changed during extraction')
                # The public folder callback also serves a full HTML page without
                # AJAX headers. Never persist its ephemeral URL as document identity.
                pages[name] = self._get(session, urljoin(SOURCE, fresh[name][1]), f'inventory-folder-{index}.html')
            return parse_inventory(html, pages)

    def _fetch_jccm(self, url, params=None, limit=2_000_000):
        with requests.get(url, params=params, stream=True, timeout=(15, 60),
                          headers={'User-Agent': self.config.get('user_agent', 'municipio-tarancon/1.0')}) as response:
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(url).hostname:
                raise ValueError('Unexpected JCCM redirect')
            content = bytearray()
            for chunk in response.iter_content(65536):
                content.extend(chunk)
                if len(content) > limit:
                    raise ValueError('Source exceeds response limit; no partial output accepted')
            body = bytes(content)
        if self.config.get('capture_dir'):
            path = Path(self.config['capture_dir'])
            path.mkdir(parents=True, exist_ok=True)
            name = ('jccm-archive.zip' if url == ARCHIVE else
                    'jccm-count.json' if params and params.get('returnCountOnly') else 'jccm-inventory.json')
            (path / name).write_bytes(body)
        return body

    def _jccm_rows(self):
        count_payload = json.loads(self._fetch_jccm(LAYER + '/query', {**QUERY, 'returnCountOnly': 'true'}))
        if 'error' in count_payload or type(count_payload.get('count')) is not int:
            raise ValueError('ArcGIS count unavailable')
        payload = json.loads(self._fetch_jccm(LAYER + '/query', {**QUERY, 'outFields': '*', 'returnGeometry': 'false'}))
        rows = parse_jccm_inventory(payload, count_payload['count'])
        content = self._fetch_jccm(ARCHIVE, limit=20_000_000)
        rows[0]['documentos'] = parse_jccm_archive(content)
        rows[0]['archivo_sha256'] = hashlib.sha256(content).hexdigest()
        return rows

    def backfill_proyectos(self, out_jsonl: Path):
        try:
            rows = self._municipal_rows()
            meta = {'status': 'ok', 'rows': len(rows), 'source_urls': [SOURCE],
                    'documents': sum(len(r['documentos']) for r in rows), 'publication_ready': False}
        except requests.HTTPError:
            raise
        except (requests.RequestException, TimeoutError, OSError) as exc:
            if not _site_unreachable(exc):
                raise
            rows = self._jccm_rows()
            if not rows:
                raise ValueError('JCCM no devolvió el planeamiento de Tarancón') from exc
            meta = {
                'status': 'ok',
                'rows': len(rows),
                'source_urls': [LAYER, ARCHIVE],
                'fallback': 'municipal_tls',
                'municipal_error': f'{type(exc).__name__}: {exc}'[:300],
                'coverage': (
                    'depósito JCCM de planeamiento (INE 16203); '
                    'la sede municipal no completó TLS o agotó el timeout'
                ),
                'documents': sum(len(r['documentos']) for r in rows),
                'publication_ready': False,
            }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        meta['rows'] = len(rows)
        return meta

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No verified public granted-licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
