"""Ayerbe Sedipualba public notice board (current and paginated archive)."""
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
from municipio.gestiona_board import BoardResult

CURRENT = 'https://ayerbe.sedipualba.es/tablondeanuncios/default.aspx'
ARCHIVE = CURRENT + '?pub=false'
HOST = 'ayerbe.sedipualba.es'


def _iso(value: str) -> str | None:
    m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', value or '')
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError:
        return None


def parse_listing(document: str, page_url: str) -> tuple[list[dict[str, Any]], list[int]]:
    soup = BeautifulSoup(document, 'html.parser')
    rows = []
    for link in soup.select('a[href*="/tablondeanuncios/anuncio.aspx?id="]'):
        target = urljoin(page_url, link.get('href', ''))
        parsed = urlparse(target)
        m = re.search(r'(?:^|&)id=(\d+)', parsed.query)
        if parsed.hostname != HOST or not m:
            continue
        row = link.find_parent('tr')
        if not row:
            continue
        cells = row.find_all('td')
        title = cells[2].get_text(' ', strip=True) if len(cells) > 2 else link.get_text(' ', strip=True)
        if not title:
            img = link.find('img')
            title = (img.get('alt') or '').strip() if img else ''
        date_text = cells[1].get_text(' ', strip=True) if len(cells) > 1 else ''
        dates = re.findall(r'\d{1,2}/\d{1,2}/\d{4}', date_text)
        source_id = m[1]
        rows.append({
            'id': f'ayerbe-sedipualba-{source_id}', 'fuente': 'sedipualba',
            'sede': HOST, 'documento_id': source_id, 'url': target,
            'url_fuente': page_url, 'titulo': title,
            'fecha_publicacion': _iso(dates[0]) if dates else None,
            'fecha_fin': _iso(dates[1]) if len(dates) > 1 else None,
        })
    pages = []
    selector = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
    if selector:
        for option in selector.select('option'):
            try:
                pages.append(int(option.get('value', '')))
            except ValueError:
                continue
    return rows, pages


class AyerbeAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads every current notice and every page of the official archive."""

    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://ayerbe.sedipualba.es/')
        self.session = requests.Session()

    @staticmethod
    def _post_page(session: requests.Session, url: str, page: int, html: str) -> str:
        soup = BeautifulSoup(html, 'html.parser')
        data = {}
        for item in soup.select('input[name]'):
            if item.get('type') in ('hidden', 'submit'):
                data[item['name']] = item.get('value', '')
        data.update({
            '__EVENTTARGET': 'ctl00$ctl00$cphM$cph$ddlPaginaAnuncios',
            '__EVENTARGUMENT': '',
            'ctl00$ctl00$cphM$cph$ddlPaginaAnuncios': str(page),
        })
        response = session.post(url, data=data, timeout=30, headers={'User-Agent': 'homes-municipio-ayerbe/1.0'})
        response.raise_for_status()
        if urlparse(response.url).hostname != HOST:
            raise ValueError('Unexpected archive pagination redirect')
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = self.session
        headers = {'User-Agent': 'homes-municipio-ayerbe/1.0'}
        seen: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        sources = [board_url, ARCHIVE]
        for source in dict.fromkeys(sources):
            response = session.get(source, timeout=30, headers=headers)
            response.raise_for_status()
            if urlparse(response.url).hostname != HOST:
                raise ValueError('Unexpected notice board redirect')
            page_rows, pages = parse_listing(response.text, response.url)
            if not page_rows:
                raise ValueError(f'No recognizable notice rows at {source}')
            for row in page_rows:
                seen.setdefault(row['id'], row)
            if source.split('?', 1)[0] == ARCHIVE.split('?', 1)[0] and 'pub=false' in source:
                expected = sorted(set(pages))
                if expected and expected[0] != 0:
                    truncated = True
                visited_page_ids: set[frozenset[str]] = set()
                first_page_ids = frozenset(row['id'] for row in page_rows)
                if first_page_ids:
                    visited_page_ids.add(first_page_ids)
                for page in expected:
                    if page == 0:
                        continue
                    try:
                        body = self._post_page(session, source, page, response.text)
                    except (requests.RequestException, ValueError):
                        truncated = True
                        break
                    clicks += 1
                    rows, _ = parse_listing(body, source)
                    if not rows:
                        truncated = True
                        break
                    page_ids = frozenset(row['id'] for row in rows)
                    if page_ids in visited_page_ids:
                        # The server returned the prior page despite the selector
                        # postback; do not claim a complete archive snapshot.
                        truncated = True
                        break
                    visited_page_ids.add(page_ids)
                    for row in rows:
                        seen.setdefault(row['id'], row)
                # The selector documents the complete page set. Guard the known cap.
                if len(expected) > 50:
                    truncated = True
        # Fetch details for source-provided category/procedure/descriptions and attachments.
        for row in list(seen.values()):
            try:
                detail = session.get(row['url'], timeout=30, headers=headers)
                detail.raise_for_status()
                soup = BeautifulSoup(detail.text, 'html.parser')
                text = soup.get_text(' ', strip=True)
                code = re.search(r'Código de anuncio:\s*(\w+)', text, re.I)
                if code:
                    row['documento_id'] = code[1]
                match = re.search(r'Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})', text, re.I)
                if match:
                    row['fecha_publicacion'] = _iso(match[1])
                docs = []
                for a in soup.select('a[href]'):
                    href = urljoin(row['url'], a['href'])
                    if urlparse(href).hostname == HOST and href != row['url']:
                        label = a.get_text(' ', strip=True)
                        if label and ('document' in label.lower() or 'descarg' in label.lower()):
                            docs.append({'titulo': label, 'url': href})
                if docs:
                    row['adjuntos'] = docs
                row['descripcion'] = text
            except requests.RequestException:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(seen.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text('', encoding='utf-8')
        return {'rows': 0, 'disabled': True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text('', encoding='utf-8')
        return {'rows': 0, 'disabled': True, 'reason': 'No verified municipal planning inventory'}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
