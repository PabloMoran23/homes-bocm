"""Initial public-participation planning notices in the municipal news API."""
import json
import re
import time
from datetime import datetime
from html import unescape
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter

IDENA_WFS = 'https://idena.navarra.es/ogc/wfs'
IDENA_LAYER = 'IDENA:INFOTU_Pol_PlanUrbMun'
IDENA_CMUNICIPIO = 60
SIUN_PREFIX = 'https://administracionelectronica.navarra.es/SIUN_Consulta/'


def _fold(value):
    text = unescape(str(value or ''))
    for src, dst in (('á','a'),('é','e'),('í','i'),('ó','o'),('ú','u'),
                     ('Á','a'),('É','e'),('Í','i'),('Ó','o'),('Ú','u'),
                     ('ñ','n'),('Ñ','n')):
        text = text.replace(src, dst)
    return text.casefold()


class BurladaAyuntamientoAdapter(AyuntamientoAdapter):
    API = 'https://www.burlada.es/wp-json/wp/v2/noticias'

    @staticmethod
    def parse_posts(posts):
        rows = []
        for post in posts:
            body = BeautifulSoup(post['content']['rendered'], 'html.parser')
            description = body.get_text(' ', strip=True)
            title = BeautifulSoup(post['title']['rendered'], 'html.parser').get_text(' ', strip=True)
            heading = body.find(['h1', 'h2'])
            if heading and len(title) < 35:
                title = heading.get_text(' ', strip=True)
            # Initial proceedings only, not meeting reminders, conclusions or
            # unrelated news that merely mention a plan in their body.
            if not re.search(r'plan especial|\bPEAU\b', title, re.I):
                continue
            if not re.search(r'se inicia el proceso de participaci[oó]n', description, re.I):
                continue
            documents = [{'titulo': a.get_text(' ', strip=True), 'url': urljoin(post['link'], a['href'])}
                         for a in body.select('a[href]') if re.search(r'\.pdf(?:\?|$)', a['href'], re.I)]
            if not documents:
                continue
            date = datetime.fromisoformat(post['date']).date().isoformat()
            rows.append({'id': f'burlada-proy-wp-{post["id"]}', 'municipio': 'Burlada / Burlata',
                         'titulo': title, 'descripcion': description, 'url': post['link'],
                         'descripcion_source_url': post['link'], 'tipo': 'plan_especial',
                         'fecha': date, 'fecha_publicacion': date, 'source': 'ayuntamiento',
                         'origen': 'anuncio_participacion_planeamiento', 'documentos': documents})
        return rows

    @staticmethod
    def parse_idena_feature(feature):
        """Plan general vigente en IDENA. BEGINLIFE no es la fecha de aprobación."""
        props = feature.get('properties') or {}
        try:
            code = int(props.get('CMUNICIPIO'))
        except (TypeError, ValueError):
            return None
        name = _fold(props.get('MUNICIPIO'))
        if code != IDENA_CMUNICIPIO or ('burlada' not in name and 'burlata' not in name):
            return None
        instrument = ' '.join(str(props.get('INSTRUMENT') or '').split())
        if 'plan general' not in _fold(instrument):
            return None
        url = str(props.get('URLSIUN') or '').strip()
        match = re.search(r'/instrumento/(\d+)', url)
        if not match or not url.startswith(SIUN_PREFIX):
            return None
        bon = str(props.get('URLBON') or '').strip()
        if bon and not bon.startswith(('https://', 'http://')):
            return None
        return {'id': f'burlada-proy-idena-{match.group(1)}', 'municipio': 'Burlada / Burlata',
                'codigo_ine': '31060', 'titulo': 'Plan General Municipal de Burlada / Burlata',
                'descripcion': instrument, 'url': url, 'tipo': 'plan general',
                'fecha': None, 'fecha_aprob': None, 'fecha_publicacion': None,
                'source': 'navarra_idena', 'origen': 'idena_plan_municipal',
                'instrumento': instrument, 'expediente': match.group(1),
                'url_fuente': IDENA_WFS, 'url_publicacion': bon or None}

    @staticmethod
    def _write(path, rows):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + '.tmp')
        temp.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8')
        temp.replace(path)
        return {'rows': len(rows), 'status': 'ok'}

    def _wordpress_rows(self):
        posts = []
        for page in range(1, 21):
            response = requests.get(self.API, params={'search': 'plan especial', 'per_page': 100, 'page': page},
                                    headers={'User-Agent': 'poc-bocm-burlada/1.0'}, timeout=25)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, list):
                raise ValueError('Municipal API did not return a list')
            posts.extend(data)
            pages = int(response.headers['X-WP-TotalPages'])
            if page >= pages:
                break
            time.sleep(0.35)
        else:
            raise ValueError('Municipal API pagination exceeded safety limit; refusing truncated snapshot')
        rows = self.parse_posts(posts)
        if not rows:
            raise ValueError('No initial planning notices found; review API and filters')
        return rows

    def _idena_rows(self):
        response = requests.get(IDENA_WFS, params={
            'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature',
            'typeNames': IDENA_LAYER, 'count': '5', 'outputFormat': 'application/json',
            'CQL_FILTER': f'CMUNICIPIO = {IDENA_CMUNICIPIO}',
        }, headers={'User-Agent': 'poc-bocm-burlada/1.0'}, timeout=40)
        response.raise_for_status()
        if len(response.content) > 2_000_000:
            raise ValueError('IDENA response exceeds size bound')
        features = response.json().get('features') or []
        rows = []
        for feature in features:
            row = self.parse_idena_feature(feature)
            if row:
                rows.append(row)
        rows = list({r['id']: r for r in rows}.values())
        if not rows:
            raise ValueError('IDENA no longer exposes the Burlada municipal plan')
        return rows

    def backfill_proyectos(self, out_jsonl):
        source = self.API
        try:
            rows = self._wordpress_rows()
        except requests.HTTPError:
            raise
        except (requests.Timeout, requests.ConnectionError, TimeoutError, OSError):
            rows = self._idena_rows()
            source = IDENA_WFS
        result = self._write(out_jsonl, rows)
        result['source'] = source
        return result

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
