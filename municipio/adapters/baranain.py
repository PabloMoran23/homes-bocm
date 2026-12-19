from __future__ import annotations
import hashlib
import json
import re
from datetime import date
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urljoin, quote
import urllib.error
from http.cookiejar import CookieJar
from urllib.request import Request, urlopen, build_opener, HTTPCookieProcessor
from municipio.adapters.portal import AyuntamientoAdapter

def clean(value):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', value)).split())

SOURCE = 'https://www.baranain.es/wp-json/wp/v2/posts?search=plan%20especial&per_page=100'
IDENA_WFS = 'https://idena.navarra.es/ogc/wfs'
IDENA_LAYER = 'IDENA:INFOTU_Pol_PlanUrbMun'
IDENA_CMUNICIPIO = 901
NAME = 'Barañáin / Barañain'
INE = '31901'
SLUG = 'baranain'

def record(title, key, **extra):
    return dict(id=SLUG+'-proy-'+hashlib.sha256(key.encode()).hexdigest()[:14],
                municipio=NAME, codigo_ine=INE, titulo=title, tipo='planeamiento',
                fecha=None, fecha_aprob=None, fecha_publicacion=None, url=SOURCE,
                source='ayuntamiento', lat=None, lon=None, geometry=None,
                publication_ready=False, **extra)


def parse_projects(data):
    rows=[]
    for item in data:
        title=clean(item.get('title',{}).get('rendered',''))
        if 'plan especial de actuación urbana' not in title.lower():
            continue
        url=item.get('link','')
        if not url.startswith('https://www.baranain.es/'):
            continue
        row=record(title,str(item['id']),descripcion=clean(item.get('content',{}).get('rendered','')),origen='participacion_planeamiento')
        row['url']=url
        row['tipo']='plan especial'
        value=item.get('date','')[:10]
        row['fecha_publicacion']=date.fromisoformat(value).isoformat() if value else None
        rows.append(row)
    return rows

def _fold(value):
    text = unescape(str(value or ''))
    text = text.replace('á','a').replace('é','e').replace('í','i').replace('ó','o').replace('ú','u')
    text = text.replace('Á','a').replace('É','e').replace('Í','i').replace('Ó','o').replace('Ú','u')
    text = text.replace('ñ','n').replace('Ñ','n')
    return text.casefold()

def parse_idena_feature(feature):
    """Plan general vigente en IDENA. FEATURE no identifica el municipio."""
    props = feature.get('properties') or {}
    try:
        code = int(props.get('CMUNICIPIO'))
    except (TypeError, ValueError):
        return None
    if code != IDENA_CMUNICIPIO or 'baranain' not in _fold(props.get('MUNICIPIO')):
        return None
    instrument = clean(str(props.get('INSTRUMENT') or ''))
    if 'plan general' not in _fold(instrument):
        return None
    url = str(props.get('URLSIUN') or '').strip()
    match = re.search(r'/instrumento/(\d+)', url)
    if not match or not url.startswith('https://administracionelectronica.navarra.es/SIUN_Consulta/'):
        return None
    bon = str(props.get('URLBON') or '').strip()
    if bon and not bon.startswith(('https://', 'http://')):
        return None
    row = record(
        'Plan General de Ordenación Urbana de Barañáin / Barañain',
        'idena-'+match.group(1),
        origen='idena_plan_municipal',
        instrumento=instrument,
        expediente=match.group(1),
        url_fuente=IDENA_WFS,
        url_publicacion=bon or None,
    )
    row['tipo'] = 'plan general'
    row['url'] = url
    row['source'] = 'navarra_idena'
    return row

class BaranainAyuntamientoAdapter(AyuntamientoAdapter):
    parse_projects = staticmethod(parse_projects)

    def _wordpress_rows(self):
        rows=[]
        page=1
        total=1
        while page <= total:
            req=Request(SOURCE+'&page='+str(page),headers={'User-Agent':'homes-municipal-research/1.0'})
            with urlopen(req,timeout=25) as response:
                total=int(response.headers.get('X-WP-TotalPages','1'))
                if total>10:
                    raise ValueError('WP coverage exceeds 10-page safety bound')
                raw=response.read(6_000_001)
                if len(raw)>6_000_000:
                    raise ValueError('WP response exceeds size bound')
                rows.extend(parse_projects(json.loads(raw)))
            page+=1
        rows=list({r['id']:r for r in rows}.values())
        if not rows:
            raise ValueError('No verified projects; source structure may have changed')
        return rows

    def _idena_rows(self):
        params=urlencode({
            'service':'WFS','version':'2.0.0','request':'GetFeature',
            'typeNames':IDENA_LAYER,'count':'5','outputFormat':'application/json',
            'CQL_FILTER':'CMUNICIPIO = '+str(IDENA_CMUNICIPIO),
        })
        req=Request(IDENA_WFS+'?'+params,headers={'User-Agent':'homes-municipal-research/1.0'})
        with urlopen(req,timeout=40) as response:
            raw=response.read(2_000_001)
        if len(raw)>2_000_000:
            raise ValueError('IDENA response exceeds size bound')
        features=json.loads(raw).get('features') or []
        rows=[]
        for feature in features:
            row=parse_idena_feature(feature)
            if row:
                rows.append(row)
        rows=list({r['id']:r for r in rows}.values())
        if not rows:
            raise ValueError('IDENA no longer exposes the Barañáin municipal plan')
        return rows

    def backfill_proyectos(self, out_jsonl: Path):
        source=SOURCE
        try:
            rows=self._wordpress_rows()
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError, OSError):
            rows=self._idena_rows()
            source=IDENA_WFS
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8')
        return {'status':'ok','rows':len(rows),'source':source,'publication_ready':False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status':'disabled','rows':0,'reason':'No verified granted licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
