"""Official Cárcar notice board and published municipal planning instruments."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://sedeelectronica.carcar.es/tablondeanuncios/default.aspx'
ARCHIVE = BOARD + '?pub=false'
PLANNING = 'https://www.carcar.es/general/plan-general-municipal/'
INE = '31066'
USER_AGENT = 'homes-municipio-carcar/1.0 (public read-only municipal capture)'
_MAX_PAGES = 100


def _iso_dmy(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), '%d/%m/%Y').date().isoformat()
    except ValueError:
        return None


def _date_range(text: str) -> tuple[str | None, str | None]:
    found = re.findall(r'\b(\d{1,2}/\d{1,2}/\d{4})\b', text)
    return (_iso_dmy(found[0]) if found else None,
            _iso_dmy(found[1]) if len(found) > 1 else None)


def parse_listing(page: str, page_url: str) -> tuple[list[dict[str, Any]], int]:
    """Parse one official current/archive listing and return rows and page count."""
    soup = BeautifulSoup(page, 'html.parser')
    rows = []
    for tr in soup.select('table tr'):
        link = tr.select_one('a[href*="anuncio.aspx?id="]')
        cells = tr.find_all('td', recursive=False)
        if not link or len(cells) < 3:
            continue
        detail_url = urljoin(page_url, link['href'])
        match = re.search(r'[?&]id=(\d+)', detail_url)
        title = ' '.join((link.get('title') or '').replace('Haga clic aquí para ver el anuncio', '').split())
        if not title:
            title = ' '.join(cells[2].get_text(' ', strip=True).split())
        if not match or not title:
            continue
        published, end = _date_range(cells[1].get_text(' ', strip=True))
        rows.append({
            'id': f'carcar-sedipualba-{match.group(1)}',
            'fuente': 'sedipualba',
            'documento_id': match.group(1),
            'url': detail_url,
            'titulo': title,
            'fecha_publicacion': published,
            'fecha_fin': end,
        })
    selector = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
    page_count = len(selector.select('option')) if selector else 1
    return rows, max(page_count, 1)


def _postback_fields(page: str, page_index: int) -> dict[str, str]:
    soup = BeautifulSoup(page, 'html.parser')
    fields: dict[str, str] = {}
    for item in soup.select('input[type="hidden"][name]'):
        fields[item['name']] = item.get('value', '')
    for select in soup.select('select[name]'):
        selected = select.select_one('option[selected]') or select.select_one('option')
        if selected:
            fields[select['name']] = selected.get('value', '')
    target = 'ctl00$ctl00$cphM$cph$ddlPaginaAnuncios'
    fields[target] = str(page_index)
    fields['__EVENTTARGET'] = target
    fields['__EVENTARGUMENT'] = ''
    return fields


def _detail_metadata(session: requests.Session, rec: dict[str, Any]) -> dict[str, Any]:
    response = session.get(rec['url'], timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    text = ' '.join(soup.get_text(' ', strip=True).split())
    links = []
    for anchor in soup.select('a[href*="documento.aspx"]'):
        href = urljoin(rec['url'], anchor['href'])
        if urlparse(href).hostname == 'sedeelectronica.carcar.es':
            links.append({'titulo': 'Documento del anuncio', 'url': href})
    result: dict[str, Any] = {'adjuntos': links}
    # The detail page exposes the publication timestamp independently of the
    # exposure interval. Keep it as a timestamp and don't use crawl time.
    seal = re.search(r'Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4}\s+\d{1,2}:\d{2})', text, re.I)
    if seal:
        day, time = seal.group(1).split()
        result['fecha_sello_publicacion'] = _iso_dmy(day)
        result['hora_sello_publicacion'] = time
    code = re.search(r'(?:Código|C[oó]digo) de anuncio:\s*(\d+)', text, re.I)
    if code:
        result['codigo_anuncio'] = code.group(1)
    expediente = re.search(r'(?:Expediente|Referencia)\s*:?\s*([A-Z0-9][A-Z0-9./_-]+)', text, re.I)
    if expediente:
        result['expediente'] = expediente.group(1)
    return result


def parse_planning(html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, 'html.parser')
    text = ' '.join(soup.get_text(' ', strip=True).split())
    if 'Plan General Municipal del año 2018' not in text or '55E/2018' not in text:
        raise ValueError('Cárcar official planning page no longer identifies its approved PGM')
    docs = []
    for a in soup.select('a[href]'):
        url = urljoin(PLANNING, a['href'])
        if urlparse(url).hostname == 'www.carcar.es' and urlparse(url).path.lower().endswith('.pdf'):
            docs.append({'titulo': ' '.join(a.get_text(' ', strip=True).split()) or 'Documento del Plan General Municipal', 'url': url})
    return [{
        'id': 'carcar-pgm-2018', 'municipio': 'Cárcar', 'codigo_ine': INE,
        'titulo': 'Plan General Municipal de Cárcar', 'tipo': 'Plan General Municipal',
        'fase': 'aprobación definitiva', 'fecha': None, 'fecha_aprob': '2018-05-10',
        'fecha_publicacion': None, 'url': PLANNING, 'url_documento': docs[0]['url'] if docs else PLANNING,
        'documentos': docs, 'source': 'ayuntamiento', 'origen': 'planeamiento_municipal',
        'descripcion': 'Plan General Municipal aprobado definitivamente mediante O.F. 55E/2018, de 10 de mayo.',
        'lat': None, 'lon': None, 'geometry': None, 'publication_ready': False,
        'geometry_status': 'No verified project geometry available from the municipal planning page',
    }]


class CarcarAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ''):
        super().__init__(slug, config, base_url or 'https://www.carcar.es')
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The current board and the openly exposed publication-certificate archive
        # are both municipal lists; union them by Sedipualba's stable notice ID.
        by_id: dict[str, dict[str, Any]] = {}
        visited_pages = 0
        truncated = False
        for list_url in (board_url, ARCHIVE):
            try:
                response = self.session.get(list_url, timeout=30)
                response.raise_for_status()
                page = response.text
                first, page_count = parse_listing(page, list_url)
                if not first:
                    visible = BeautifulSoup(page, 'html.parser').get_text(' ', strip=True).lower()
                    confirmed_empty = any(marker in visible for marker in ('no hay anuncios', 'no se han encontrado anuncios', 'no existen anuncios'))
                    if not confirmed_empty:
                        truncated = True
                list_seen = {rec['id'] for rec in first}
                for rec in first:
                    by_id.setdefault(rec['id'], rec)
                visited_pages += 1
                if page_count > _MAX_PAGES:
                    page_count = _MAX_PAGES
                    truncated = True
                for index in range(1, page_count):
                    try:
                        page_response = self.session.post(
                            list_url, data=_postback_fields(page, index), timeout=30,
                            headers={'Referer': list_url},
                        )
                        page_response.raise_for_status()
                        page = page_response.text
                        found, discovered_pages = parse_listing(page, list_url)
                        page_ids = {rec['id'] for rec in found}
                        if not found or page_ids.issubset(list_seen):
                            truncated = True
                            break
                        list_seen.update(page_ids)
                        for rec in found:
                            by_id.setdefault(rec['id'], rec)
                        visited_pages += 1
                        if discovered_pages < page_count:
                            truncated = True
                            break
                    except requests.RequestException:
                        truncated = True
                        break
            except requests.RequestException:
                truncated = True
                continue

        # Detail pages carry the board's publication stamp and its attachment
        # endpoints. A failed detail is a coverage gap, but doesn't discard rows.
        for rec in by_id.values():
            try:
                rec.update(_detail_metadata(self.session, rec))
            except requests.RequestException:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=visited_pages, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
        return {'status': 'ok', 'rows': len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = self.session.get(PLANNING, timeout=30)
        response.raise_for_status()
        return self._write(out_jsonl, parse_planning(response.text))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {'status': 'disabled', 'reason': 'No public register of granted licences verified'}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
