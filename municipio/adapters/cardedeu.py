"""Official current planning inventory, without inferred dates or geometry."""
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
from municipio.onboarding_snapshot import reviewed_records

SETTINGS = {'slug': 'cardedeu', 'nombre': 'Cardedeu', 'ine': '08046', 'province': 'Barcelona', 'region': 'catalunya', 'cls': 'CardedeuAyuntamientoAdapter', 'url': 'https://www.cardedeu.cat/temes/planejament-i-gestio-urbanistica/poum-pla-dordenacio-urbanistica-municipal-de-cardedeu', 'content': 'main', 'mode': 'links'}
RPUC_SEARCH = 'https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica'
RPUC_DETAIL = 'https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/'


def parse_inventory(html, url):
    soup = BeautifulSoup(html, 'html.parser')
    groups = []
    if SETTINGS['mode'] == 'links':
        content = soup.select_one('main')
        if content is None:
            raise ValueError('Inventory selector missing')
        for a in content.select('a[href]'):
            target = urljoin(url, a['href'])
            if urlparse(target).hostname == 'dtes.gencat.cat' and re.search(r'/detallExpedient/\d+', target):
                container = a.find_parent('li')
                title = container.get_text(' ', strip=True) if container else a.get_text(' ', strip=True)
                title = title.replace(target, '').strip(' -:')
                if title:
                    groups.append((title, target, []))
    elif SETTINGS['mode'] == 'documents':
        for a in soup.select('a[href]'):
            target = urljoin(url, a['href'])
            title = a.get_text(' ', strip=True)
            if urlparse(target).hostname == urlparse(url).hostname and '/documents/' in urlparse(target).path and re.match(r'plan (?:director|de movilidad)', title, re.I):
                groups.append((title.removesuffix('.pdf'), target, [{'titulo': title, 'url': target}]))
    else:
        for table in soup.select('table'):
            headers = [th.get_text(' ', strip=True) for th in table.select('thead th')]
            if 'Número expedient' not in headers or 'Tema' not in headers:
                continue
            for tr in table.select('tbody tr'):
                cells = tr.find_all('td', recursive=False)
                if len(cells) != len(headers):
                    raise ValueError('Unexpected planning table layout')
                fields = dict(zip(headers, cells))
                title = fields['Tema'].get_text(' ', strip=True)
                links = fields['Enllaç'].select('a[href]')
                if not title or not links:
                    continue
                target = urljoin(url, links[0]['href'])
                if urlparse(target).hostname != 'dtes.gencat.cat' or '/detallExpedient/' not in target:
                    continue
                documents = [{'titulo': a.get_text(' ', strip=True), 'url': urljoin(url, a['href'])} for a in fields['Documents'].select('a[href]') if urlparse(urljoin(url, a['href'])).hostname == urlparse(url).hostname]
                groups.append((title, target, documents))
    records = {}
    for title, target, documents in groups:
        if not title:
            continue
        key = SETTINGS['slug'] + '-plan-' + hashlib.sha256(target.encode()).hexdigest()[:16]
        records[key] = {'id': key, 'municipio': SETTINGS['nombre'], 'codigo_ine': SETTINGS['ine'],
                        'titulo': title, 'tipo': 'instrumento de planeamiento', 'url': target,
                        'inventory_url': url, 'source': 'ayuntamiento', 'origen': 'inventario_planeamiento',
                        'documentos': documents, 'publication_ready': False, 'geometry_status': 'unavailable'}
    if not records:
        raise ValueError('No named planning entries found')
    return list(records.values())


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
        if str(row.get('municipi') or '').strip() != SETTINGS['nombre']:
            continue
        code = str(row['codi'])
        title = str(row.get('tema') or row.get('instrumentca') or 'Instrument de planejament urbanístic')
        out.append({
            'id': f"{SETTINGS['slug']}-rpuc-{code}",
            'municipio': SETTINGS['nombre'],
            'codigo_ine': SETTINGS['ine'],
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
        raise ValueError('RPUC no devolvió instrumentos de Cardedeu')
    return out


class CardedeuAyuntamientoAdapter(AyuntamientoAdapter):
    def _municipal_rows(self):
        response = requests.get(SETTINGS['url'], timeout=30, headers={'User-Agent': 'Mozilla/5.0 (compatible; municipal-inventory/1.0)'})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(SETTINGS['url']).hostname:
            raise ValueError('Unexpected inventory redirect')
        return parse_inventory(response.text, response.url)

    def _fetch_rpuc(self) -> dict[str, Any]:
        response = requests.get(
            RPUC_SEARCH,
            params={
                'municipi': SETTINGS['ine'],
                'idioma': 'ca',
                'firstRecord': 0,
                'rpp': 1000,
                'sortDirection': 'desc',
            },
            timeout=45,
            headers={
                'User-Agent': self.config.get('user_agent', 'homes-municipal-research/1.0'),
                'Accept': 'application/json',
            },
        )
        response.raise_for_status()
        if len(response.content) > 2_000_000:
            raise ValueError('respuesta RPUC demasiado grande')
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError('respuesta RPUC inesperada')
        return payload

    def _rpuc_rows(self) -> list[dict[str, Any]]:
        return parse_rpuc_planning(self._fetch_rpuc())

    def backfill_proyectos(self, out_jsonl: Path):
        try:
            rows = self._municipal_rows()
            meta = {'count': len(rows), 'written': len(rows), 'publication_ready': False, 'coverage': 'current_document_inventory'}
        except requests.HTTPError:
            raise
        except (requests.RequestException, TimeoutError, OSError) as exc:
            if not _site_unreachable(exc):
                raise
            rows = reviewed_records(Path('proyectos.jsonl'), self._rpuc_rows())
            if not rows:
                raise ValueError('RPUC no devolvió instrumentos revisados de Cardedeu') from exc
            meta = {
                'status': 'ok',
                'rows': len(rows),
                'source': RPUC_SEARCH,
                'fallback': 'municipal_tls',
                'municipal_error': f'{type(exc).__name__}: {exc}'[:300],
                'coverage': (
                    'registro RPUC de planeamiento (INE 08046); '
                    'el ayuntamiento no completó TLS'
                ),
                'publication_ready': False,
            }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
        meta['count'] = len(rows)
        meta['written'] = len(rows)
        meta['rows'] = len(rows)
        return meta

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text('', encoding='utf-8')
        return {'count': 0, 'disabled': True, 'reason': 'No verified public licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
