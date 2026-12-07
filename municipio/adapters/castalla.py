"""Capture the official Castalla e-sede notice index without subject filters."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse, parse_qs

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://carpeta.castalla.org/eAdmin/Tablon.do?action=verAnuncios'
PLANNING = 'https://www.castalla.org/servicios/urbanismo/modificaciones-del-planeamiento-urbanistico/'
HOST = 'carpeta.castalla.org'
DATE = re.compile(r'(\d{1,2})/(\d{1,2})/(\d{4})')
DETAIL = re.compile(r'action=verAnuncio&id=([A-Za-z0-9]+)')


def _iso(value: str) -> str | None:
    match = DATE.search(value)
    if not match:
        return None
    try:
        d, m, y = map(int, match.groups())
        return datetime(y, m, d).date().isoformat()
    except ValueError:
        return None


def parse_board_page(source: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(source, 'html.parser')
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href*="action=verAnuncio&id="]'):
        match = DETAIL.search(link['href'])
        row = link.find_parent('tr')
        if not match or not row:
            continue
        doc_id = match.group(1).upper()
        cells = row.find_all('td', recursive=False)
        if len(cells) < 3:
            continue
        title = cells[1].get_text(' ', strip=True)
        period = cells[2].get_text(' ', strip=True)
        dates = DATE.findall(period)
        detail_url = urljoin(page_url, link['href'])
        if urlparse(detail_url).hostname != HOST:
            continue
        table = row.find_parent('table')
        category = ''
        if table and table.get('id'):
            heading = table.find_previous(['h2', 'h3', 'h4'])
            category = heading.get_text(' ', strip=True) if heading else ''
        rows[doc_id] = {
            'id': 'castalla-tablon-' + doc_id.lower(), 'fuente': 'castalla_tablon',
            'documento_id': doc_id, 'url': detail_url, 'titulo': title,
            'fecha_publicacion': _iso('/'.join(dates[0])) if dates else None,
            'fecha_fin': _iso('/'.join(dates[1])) if len(dates) > 1 else None,
            'categoria': category or None, 'descripcion': None, 'procedimiento': None,
        }
    next_pages = []
    for a in soup.select('a[href]'):
        text = a.get_text(' ', strip=True).lower()
        rel = ' '.join(a.get('rel', [])).lower()
        if text in {'siguiente', 'next', '»', '›'} or 'next' in rel:
            target = urljoin(page_url, a['href'])
            if urlparse(target).hostname == HOST and target not in next_pages:
                next_pages.append(target)
    return list(rows.values()), next_pages


class CastallaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST:
            raise ValueError('Unexpected notice-board host')
        session = requests.Session()
        pending = [board_url]
        visited: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        while pending:
            url = pending.pop(0)
            if url in visited:
                truncated = True
                continue
            visited.add(url)
            try:
                response = session.get(url, timeout=40, headers={'User-Agent': 'homes-municipio-castalla/1.0'})
                response.raise_for_status()
            except requests.RequestException:
                if len(visited) == 1:
                    raise
                truncated = True
                break
            if urlparse(response.url).hostname != HOST:
                raise ValueError('Notice-board redirected outside official host')
            page_rows, next_pages = parse_board_page(response.text, response.url)
            if not page_rows and not records:
                raise ValueError('Official board page exposed no notice records')
            for record in page_rows:
                records.setdefault(record['id'], record)
            pending.extend(p for p in next_pages if p not in visited and p not in pending)
            if len(visited) >= 100 and pending:
                truncated = True
                break
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(visited)-1), truncated=truncated)

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
        return {'status': 'ok', 'rows': len(rows), 'publication_ready': False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING, timeout=40, headers={'User-Agent': 'homes-municipio-castalla/1.0'})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        rows = []
        for heading in soup.find_all(['h2', 'h3', 'h4']):
            title = heading.get_text(' ', strip=True)
            if not re.search(r'(?:MODIFICACI[ÓO]N|PLAN ESPECIAL|PLAN GENERAL)', title, re.I):
                continue
            key = hashlib.sha256((PLANNING + title).encode()).hexdigest()[:16]
            rows.append({'id': 'castalla-plan-' + key, 'municipio': 'Castalla', 'codigo_ine': '03053',
                         'titulo': title, 'tipo': 'planeamiento_urbanistico', 'url': PLANNING,
                         'source': 'ayuntamiento', 'origen': 'inventario_planeamiento',
                         'publication_ready': False, 'geometry_status': 'unavailable'})
        return self._write(Path(out_jsonl), rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
