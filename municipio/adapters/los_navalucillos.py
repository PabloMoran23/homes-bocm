"""Public Sedipualba notice board and its published-notice archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://losnavalucillos.sedipualba.es/tablondeanuncios/'
CURRENT_URL = BOARD
ARCHIVE_URL = BOARD + 'default.aspx?pub=false'
HOST = 'losnavalucillos.sedipualba.es'


def _date(value: str) -> str | None:
    m = re.search(r'(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)', value)
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError:
        return None


def parse_list(html: str, list_url: str) -> list[dict]:
    soup = BeautifulSoup(html, 'html.parser')
    table = soup.select_one('table.gridview')
    if table is None:
        if 'no se han encontrado anuncios' in soup.get_text(' ', strip=True).lower():
            return []
        raise ValueError(f'No se encontró la lista oficial del tablón: {list_url}')
    found = {}
    for tr in table.select('tr'):
        a = tr.select_one('a[href*="anuncio.aspx?id="]')
        if not a:
            continue
        url = urljoin(list_url, a['href'])
        parts = urlparse(url)
        if parts.hostname != HOST or not parts.path.endswith('/tablondeanuncios/anuncio.aspx'):
            continue
        m = re.search(r'(?:^|&)id=(\d+)', parts.query)
        title = a.get_text(' ', strip=True) or (a.select_one('img').get('alt', '') if a.select_one('img') else '')
        if not m or not title:
            continue
        cells = [c.get_text(' ', strip=True) for c in tr.select('td')]
        date_text = cells[1] if len(cells) > 1 else (cells[0] if cells else '')
        dates = re.findall(r'\d{1,2}/\d{1,2}/\d{4}', date_text)
        published = _date(dates[0]) if dates else None
        end = _date(dates[1]) if len(dates) > 1 else None
        key = 'sedipualba-los-navalucillos-' + m.group(1)
        found[key] = {
            'id': key, 'fuente': 'sedipualba', 'sede': HOST, 'documento_id': m.group(1),
            'url': url, 'titulo': title, 'fecha_publicacion': published, 'fecha_fin': end,
            'lista_origen': list_url,
        }
    return list(found.values())


def parse_detail(html: str, record: dict) -> dict:
    soup = BeautifulSoup(html, 'html.parser')
    text = soup.get_text(' ', strip=True)
    code = re.search(r'Código de anuncio:\s*(\w+)', text, re.I)
    if code:
        record['expediente'] = code.group(1)
    for label, key in [('Expuesto actualmente', 'fecha_publicacion'), ('Expuesto anteriormente', 'fecha_publicacion')]:
        m = re.search(label + r' desde el día\s*(\d{1,2}/\d{1,2}/\d{4})(?:\s*al\s*(\d{1,2}/\d{1,2}/\d{4}))?', text, re.I)
        if m:
            record['fecha_publicacion'] = _date(m[1])
            if m[2]:
                record['fecha_fin'] = _date(m[2])
            break
    attachments = []
    for a in soup.select('a[href]'):
        href = urljoin(record['url'], a['href'])
        p = urlparse(href)
        if p.hostname == HOST and p.path.endswith('/tablondeanuncios/documento.aspx'):
            attachments.append({'titulo': a.get_text(' ', strip=True) or 'Documento del anuncio', 'url': href})
    record['adjuntos'] = attachments
    # The source exposes no category/procedure labels on its public notice detail.
    return record


class LosNavalucillosAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip('/') != BOARD.rstrip('/'):
            raise ValueError(f'URL del tablón no reconocida: {board_url}')
        session = requests.Session()
        session.headers.update({'User-Agent': 'homes-municipio-los-navalucillos/1.0'})
        rows = {}
        clicks = 0
        truncated = False
        response = session.get(CURRENT_URL, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname != HOST:
            raise ValueError(f'Redirección fuera de la sede oficial: {response.url}')
        for row in parse_list(response.text, CURRENT_URL):
            rows.setdefault(row['id'], row)

        # Sedipualba exposes a year filter on the retired/published archive.
        # Read every year offered by the live page so older notices are not
        # hidden behind the default “all years” selection.
        archive = session.get(ARCHIVE_URL, timeout=30)
        archive.raise_for_status()
        if urlparse(archive.url).hostname != HOST:
            raise ValueError(f'Redirección fuera de la sede oficial: {archive.url}')
        archive_soup = BeautifulSoup(archive.text, 'html.parser')
        year_select = archive_soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlAño"]')
        years = [o.get('value') for o in year_select.select('option') if (o.get('value') or '').isdigit()] if year_select else []
        archive_pages = [archive.text]
        hidden = {x.get('name'): x.get('value', '') for x in archive_soup.select('input[type="hidden"]') if x.get('name')}
        if years and hidden:
            for year in years:
                data = dict(hidden)
                data.update({'ctl00$ctl00$cphM$cph$ddlArea': '',
                             'ctl00$ctl00$cphM$cph$ddlAño': year,
                             'ctl00$ctl00$cphM$cph$btnBuscar': 'Buscar'})
                try:
                    page = session.post(ARCHIVE_URL, data=data, timeout=30)
                    page.raise_for_status()
                    if urlparse(page.url).hostname != HOST:
                        raise ValueError(f'Redirección fuera de la sede oficial: {page.url}')
                    archive_pages.append(page.text)
                except (requests.RequestException, ValueError):
                    truncated = True
        for page_html in archive_pages:
            for row in parse_list(page_html, ARCHIVE_URL):
                rows.setdefault(row['id'], row)
        for row in rows.values():
            response = session.get(row['url'], timeout=30)
            try:
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    raise ValueError(f'Redirección fuera de la sede oficial: {response.url}')
                parse_detail(response.text, row)
                clicks += 1
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write_empty(out_jsonl, 'No se verificó un inventario municipal independiente y estructurado de planeamiento; los avisos de urbanismo quedan capturados por el tablón.')
    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
    def backfill_licencias(self, out_jsonl: Path):
        return self._write_empty(out_jsonl, 'No se verificó un registro público de licencias.')
    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_empty(path: Path, reason: str):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); path.write_text('', encoding='utf-8')
        return {'count': 0, 'disabled': True, 'reason': reason}
