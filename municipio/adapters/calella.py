from __future__ import annotations
import hashlib
import json
import re
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.onboarding_snapshot import reviewed_records

def clean(value):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', value)).split())

SOURCE = 'https://www.calella.cat/ajuntament-seu-electronica/informacio-oficial/normativa/urbanisme/obra-publica'
NAME = 'Calella'
INE = '08035'
SLUG = 'calella'
RPUC_SEARCH = 'https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica'
RPUC_DETAIL = 'https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/'

def record(title, key, **extra):
    return dict(id=SLUG+'-proy-'+hashlib.sha256(key.encode()).hexdigest()[:14],
                municipio=NAME, codigo_ine=INE, titulo=title, tipo='planeamiento',
                fecha=None, fecha_aprob=None, fecha_publicacion=None, url=SOURCE,
                source='ayuntamiento', lat=None, lon=None, geometry=None,
                publication_ready=False, **extra)


def parse_projects(html):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, 'html.parser')
    rows = []
    for item in soup.select('li.article-item'):
        a = item.select_one('a[href]')
        if not a:
            continue
        url = urljoin(SOURCE, a['href'])
        if not url.startswith(SOURCE+'/') or not url.endswith('.html'):
            continue
        title = a.get_text(' ',strip=True)
        if not title:
            continue
        desc = item.select_one('.entradeta')
        row = record(title,url,origen='catalogo_obra_publica',descripcion=desc.get_text(' ',strip=True) if desc else None)
        row['url'] = url
        row['tipo'] = 'obra pública'
        # Listing periods are exposure windows, not approval/publication dates.
        rows.append(row)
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


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M:%S'):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(raw[:10]).date().isoformat()
    except ValueError:
        return None


def parse_rpuc_planning(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get('llistat')
    if not isinstance(rows, list) or not isinstance(payload.get('totals'), int):
        raise ValueError('respuesta RPUC sin llistat municipal')
    if len(rows) < int(payload['totals']):
        raise ValueError('la página RPUC retornada está incompleta')
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict) or not row.get('codi'):
            continue
        if str(row.get('municipi') or '').strip() != NAME:
            continue
        code = str(row['codi'])
        title = str(row.get('tema') or row.get('instrumentca') or 'Instrument de planejament urbanístic')
        out.append({
            'id': f'{SLUG}-rpuc-{code}',
            'municipio': NAME,
            'codigo_ine': INE,
            'titulo': title[:500],
            'tipo': row.get('instrumentca') or 'planeamiento',
            'fecha': _iso_date(row.get('data')),
            'fecha_aprob': _iso_date(row.get('dataAprovacio')),
            'fecha_publicacion': _iso_date(row.get('dataPublicacio')),
            'expediente': row.get('nomComplet'),
            'url': RPUC_DETAIL + code,
            'url_documento': RPUC_DETAIL + code,
            'source': 'RPUC - Generalitat de Catalunya',
            'origen': 'planejament_municipal',
            'estado_vigencia': row.get('vigencia'),
            'lat': None,
            'lon': None,
            'geometry': None,
            'publication_ready': False,
        })
    if not out:
        raise ValueError('RPUC no devolvió instrumentos de Calella')
    return out


class CalellaAyuntamientoAdapter(AyuntamientoAdapter):
    parse_projects = staticmethod(parse_projects)

    def _fetch_html(self, url: str) -> str:
        req = Request(url, headers={'User-Agent':'homes-municipal-research/1.0'})
        with urlopen(req,timeout=25) as response:
            raw = response.read(3_000_001)
            if len(raw)>3_000_000:
                raise ValueError('Municipal response too large')
            return raw.decode(response.headers.get_content_charset() or 'utf-8')

    def _municipal_rows(self):
        import time
        from bs4 import BeautifulSoup
        rows = []
        pending = [SOURCE]
        visited = set()
        while pending:
            url = pending.pop(0)
            if url in visited:
                continue
            if len(visited) >= 20:
                raise ValueError('Catalogue pagination exceeds 20-page safety bound')
            visited.add(url)
            html = self._fetch_html(url)
            rows.extend(parse_projects(html))
            for a in BeautifulSoup(html, 'html.parser').select('a[href]'):
                next_url = urljoin(SOURCE, a['href'])
                if re.fullmatch(re.escape(SOURCE)+r'\?pag=\d+', next_url) and next_url not in visited:
                    pending.append(next_url)
            time.sleep(0.15)
        rows = list({row['id']:row for row in rows}.values())
        if not rows:
            raise ValueError('No verified projects; source structure may have changed')
        return rows

    def _fetch_rpuc(self) -> dict[str, Any]:
        params = urlencode({
            'municipi': INE,
            'idioma': 'ca',
            'firstRecord': 0,
            'rpp': 1000,
            'sortDirection': 'desc',
        })
        req = Request(
            f'{RPUC_SEARCH}?{params}',
            headers={
                'User-Agent': self.config.get('user_agent', 'homes-municipal-research/1.0'),
                'Accept': 'application/json',
            },
        )
        with urlopen(req, timeout=45) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError('respuesta RPUC demasiado grande')
        payload = json.loads(raw.decode('utf-8'))
        if not isinstance(payload, dict):
            raise ValueError('respuesta RPUC inesperada')
        return payload

    def _rpuc_rows(self) -> list[dict[str, Any]]:
        return parse_rpuc_planning(self._fetch_rpuc())

    def backfill_proyectos(self, out_jsonl: Path):
        try:
            rows = self._municipal_rows()
            meta = {'status':'ok','rows':len(rows),'source':SOURCE,'publication_ready':False}
        except HTTPError:
            raise
        except (URLError, TimeoutError, OSError) as exc:
            if not _site_unreachable(exc):
                raise
            rows = reviewed_records(Path('proyectos.jsonl'), self._rpuc_rows())
            if not rows:
                raise ValueError('RPUC no devolvió instrumentos revisados de Calella') from exc
            meta = {
                'status': 'ok',
                'rows': len(rows),
                'source': RPUC_SEARCH,
                'fallback': 'municipal_tls',
                'municipal_error': f'{type(exc).__name__}: {exc}'[:300],
                'coverage': (
                    'registro RPUC de planeamiento (INE 08035); '
                    'el ayuntamiento no completó TLS'
                ),
                'publication_ready': False,
            }
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8')
        meta['rows'] = len(rows)
        return meta

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status':'disabled','rows':0,'reason':'No verified granted licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
