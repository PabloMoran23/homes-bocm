"""Berga's official POUM document inventory; one instrument, many documents."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.onboarding_snapshot import reviewed_records

LANDING = 'https://ajberga.cat/pla-dordenacio-urbanistica-municipal-de-berga-poum'
SOURCE = 'https://ajberga.cat/media/import/poum/poum/index.htm'
TITLE = "Pla d'Ordenació Urbanística Municipal de Berga (POUM)"
MUNICIPIO = 'Berga'
INE = '08022'
RPUC_SEARCH = 'https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica'
RPUC_DETAIL = 'https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/'
LIMITATIONS = [
    'Partial coverage: municipal base POUM archive only; later amendments and other projects are not inventoried.',
    'PDF links retained as components of one plan, not separate approved projects; individual PDF availability is not checked by the adapter.',
    'DOGC date is publication, not agreement or approval; agreement and approval dates are not extracted from PDFs.',
    'No verified geometry or coordinates; no granted-licence register extracted.',
]


def parse_projects(html: str) -> list[dict]:
    soup = BeautifulSoup(html, 'html.parser')
    text = ' '.join(soup.get_text(' ', strip=True).split())
    if "PLA D'ORDENACIÓ URBANÍSTICA MUNICIPAL DE BERGA" not in text.upper():
        raise ValueError('Missing Berga plan heading')
    # This archive is a single HTML inventory. Fail on new navigation/continuations
    # instead of silently ignoring a newly paginated or restructured inventory.
    if soup.select('[rel~=next], iframe, frame, form'):
        raise ValueError('Unexpected continuation or interactive inventory')
    documents = {}
    publication_dates = set()
    approval_documents = []
    for anchor in soup.select('a[href]'):
        href = anchor['href'].strip()
        if href.startswith('#'):
            continue
        target = urljoin(SOURCE, href)
        parsed = urlsplit(target)
        if (parsed.scheme != 'https' or parsed.netloc != 'ajberga.cat'
                or not parsed.path.startswith('/media/import/poum/poum/')
                or not parsed.path.lower().endswith('.pdf') or parsed.query or parsed.fragment):
            raise ValueError(f'Unexpected archive link; review coverage: {target}')
        label = ' '.join(anchor.get_text(' ', strip=True).split())
        row = anchor.find_parent('tr')
        context = ' '.join(row.get_text(' ', strip=True).split()) if row else label
        documents.setdefault(target, {
            'url': target, 'titulo': label or parsed.path.rsplit('/', 1)[-1],
            'contexto_fuente': context, 'inventory_url': SOURCE,
        })
        if 'APROVACIÓ DEFINITIVA' in label.upper() and 'DOGC' in label.upper():
            approval_documents.append(target)
            match = re.search(r'DOGC\s+(\d+)\s*-\s*(\d{2}/\d{2}/\d{4})', label, re.I)
            if match:
                publication_dates.add(datetime.strptime(match[2], '%d/%m/%Y').date().isoformat())
    paths = [urlsplit(u).path for u in documents]
    if not approval_documents or not all(any('/' + part + '/' in p for p in paths)
                                         for part in ('memoria', 'normes', 'planols', 'fitxes')):
        raise ValueError('Incomplete POUM inventory: missing approval notice or document sections')
    if len(set(approval_documents)) != 1 or len(publication_dates) > 1:
        raise ValueError('Ambiguous POUM publication notices')
    return [{
        'id': 'berga-poum-' + hashlib.sha256(SOURCE.encode()).hexdigest()[:16],
        'municipio': 'Berga', 'provincia': 'Barcelona', 'codigo_ine': '08022',
        'titulo': TITLE, 'tipo': 'POUM', 'fase': 'aprobación definitiva',
        'fecha': None, 'fecha_publicacion': next(iter(publication_dates), None),
        'fecha_acuerdo': None, 'fecha_aprob': None,
        'url': LANDING, 'inventory_url': SOURCE, 'url_documento': approval_documents[0],
        'documentos': list(documents.values()),
        'source': 'ayuntamiento', 'origen': 'inventario_documental_poum',
        'descripcion': 'Inventario municipal del POUM: memoria, fichas, normas y planos; documentos agrupados en un único instrumento.',
        'date_provenance': {'fecha_publicacion': {'url': SOURCE, 'label': 'DOGC publication notice'}},
        'lat': None, 'lon': None, 'geometry': None, 'publication_ready': False,
        'geometry_status': 'unavailable', 'coverage': 'base_poum_document_inventory',
        'limitations': LIMITATIONS.copy(),
    }]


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
        if str(row.get('municipi') or '').strip() != MUNICIPIO:
            continue
        code = str(row['codi'])
        title = str(row.get('tema') or row.get('instrumentca') or 'Instrument de planejament urbanístic')
        out.append({
            'id': f'berga-rpuc-{code}',
            'municipio': MUNICIPIO,
            'provincia': 'Barcelona',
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
        raise ValueError('RPUC no devolvió instrumentos de Berga')
    return out


class BergaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://ajberga.cat')

    def _fetch(self, url: str, name: str) -> tuple[str, dict]:
        with requests.get(url, timeout=30, stream=True, headers={
            'User-Agent': self.config.get('user_agent', 'municipio-berga/1.0'),
        }) as response:
            response.raise_for_status()
            if response.url != url or 'text/html' not in response.headers.get('Content-Type', '').lower():
                raise ValueError('Unexpected official source redirect or content type')
            data = bytearray()
            for chunk in response.iter_content(65536):
                data.extend(chunk)
                if len(data) > 2_000_000:
                    raise ValueError('Inventory exceeds response size limit; extraction aborted')
            raw = bytes(data)
            # Legacy archive explicitly declares ISO-8859-1 in its HTML.
            encoding = 'iso-8859-1' if b'charset=iso-8859-1' in raw.lower() else 'utf-8'
            capture = self.config.get('evidence_dir')
            if capture:
                directory = Path(capture)
                directory.mkdir(parents=True, exist_ok=True)
                (directory / name).write_bytes(raw)
            return raw.decode(encoding), {
                'url': url, 'sha256': hashlib.sha256(raw).hexdigest(),
                'retrieved_at': datetime.now(timezone.utc).isoformat(),
                'capture': name if capture else None,
            }

    def _municipal_rows(self) -> tuple[list[dict], dict]:
        landing, landing_provenance = self._fetch(LANDING, 'poum-landing-live.html')
        links = BeautifulSoup(landing, 'html.parser').select('a[href]')
        if SOURCE not in {urljoin(LANDING, a['href']) for a in links}:
            raise ValueError('Official POUM landing page no longer links the archive')
        html, provenance = self._fetch(SOURCE, 'poum-index-live.html')
        rows = parse_projects(html)
        for row in rows:
            row['source_provenance'] = [landing_provenance, provenance]
        return rows, {
            'status': 'ok', 'rows': len(rows), 'source_urls': [LANDING, SOURCE],
            'documents': len(rows[0]['documentos']), 'publication_ready': False,
            'limitations': LIMITATIONS.copy(),
        }

    def _fetch_rpuc(self) -> dict[str, Any]:
        response = requests.get(
            RPUC_SEARCH,
            params={
                'municipi': INE,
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

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        try:
            rows, meta = self._municipal_rows()
        except requests.HTTPError:
            raise
        except (requests.RequestException, TimeoutError, OSError) as exc:
            if not _site_unreachable(exc):
                raise
            rows = reviewed_records(Path('proyectos.jsonl'), self._rpuc_rows())
            if not rows:
                raise ValueError('RPUC no devolvió instrumentos revisados de Berga') from exc
            meta = {
                'status': 'ok',
                'rows': len(rows),
                'source': RPUC_SEARCH,
                'fallback': 'municipal_tls',
                'municipal_error': f'{type(exc).__name__}: {exc}'[:300],
                'coverage': (
                    'registro RPUC de planeamiento (INE 08022); '
                    'el ayuntamiento no completó TLS'
                ),
                'publication_ready': False,
            }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        meta['rows'] = len(rows)
        return meta

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        # Complete single-instrument snapshot; no timestamp cursor or page cap.
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No verified granted-licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
