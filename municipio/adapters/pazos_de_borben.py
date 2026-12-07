"""Public notice board reader for Pazos de Borbén's Xestiona Galician sede."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class PazosDeBorbenAdapter(AyuntamientoAdapter):
    """Reads every row in the public board, including Wicket "Máis" pages."""

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _rows(markup: str, board_url: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(markup, 'html.parser')
        rows = []
        host = urlparse(board_url).netloc.lower()
        for tr in soup.select('tr'):
            cells = {td.get('class', [''])[0]: td for td in tr.select(':scope > td[class]')}
            title_cell = cells.get('class_name')
            title_link = title_cell.select_one('a[href]') if title_cell else None
            title = (title_link.get('title') or title_link.get_text(' ', strip=True)) if title_link else ''
            if not title:
                continue
            doc_url = urljoin(board_url, title_link.get('href', ''))
            match = re.search(r'/preview-document/([0-9a-f-]{36})', doc_url, re.I)
            if match is None or urlparse(doc_url).netloc.lower() != host:
                continue
            def value(name: str) -> str | None:
                cell = cells.get(name)
                text = cell.get_text(' ', strip=True) if cell else ''
                return text or None
            raw_date = value('class_dateFrom')
            published = None
            if raw_date:
                try:
                    published = datetime.strptime(raw_date, '%d/%m/%Y').date().isoformat()
                except ValueError:
                    pass
            document_id = match.group(1).lower()
            rows.append({
                'id': 'pazos-de-borben-' + hashlib.sha256(f'{host}|{document_id}'.encode()).hexdigest()[:20],
                'fuente': 'pazos-de-borben-sede', 'sede': host,
                'documento_id': document_id, 'url': doc_url, 'titulo': title,
                'expediente': value('class_folderCode'),
                'procedimiento': value('class_folderName'),
                'categoria': value('class_boardCategory'),
                'descripcion': value('class_description'),
                'fecha_publicacion': published, 'fecha_fin': None,
                'adjuntos': [{'titulo': title, 'url': doc_url}],
            })
        return rows

    @staticmethod
    def _next(markup: str) -> str | None:
        soup = BeautifulSoup(markup, 'html.parser')
        button = soup.select_one('.more_results button[onclick]')
        if not button:
            return None
        match = re.search(r'wicketAjaxGet\(\s*[\'"]([^\'"]+)', button.get('onclick', ''))
        return match.group(1) if match else None

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {'User-Agent': 'homes-municipio-anuncios/1.0'}
        response = session.get(board_url, headers=headers, timeout=40)
        response.raise_for_status()
        markup = response.text
        rows: dict[str, dict[str, Any]] = {}
        for row in self._rows(markup, board_url):
            rows.setdefault(row['id'], row)
        if not rows:
            raise ValueError(f'{board_url}: respuesta sin filas verificables del tablón')
        clicks = 0
        truncated = False
        seen: set[str] = set()
        while (relative := self._next(markup)) is not None:
            if clicks >= 60 or relative in seen:
                truncated = True
                break
            seen.add(relative)
            try:
                page = session.get(urljoin(board_url, relative), headers={
                    **headers, 'Wicket-Ajax': 'true',
                    'Wicket-Ajax-BaseURL': urlparse(board_url).path.lstrip('/') or 'board',
                    'Accept': 'text/xml',
                }, timeout=40)
                page.raise_for_status()
                body = page.text
                clicks += 1
                try:
                    root = ElementTree.fromstring(body)
                    components = [node.text or '' for node in root.findall('component')]
                    next_markup = '\n'.join(components)
                except ElementTree.ParseError:
                    next_markup = body
                    truncated = True
                page_rows = self._rows(next_markup, board_url)
                new_count = 0
                for row in page_rows:
                    if row['id'] not in rows:
                        new_count += 1
                        rows[row['id']] = row
                next_relative = self._next(next_markup)
                if not page_rows or (new_count == 0 and next_relative == relative):
                    truncated = True
                    break
                markup = next_markup
                if not next_relative:
                    break
            except requests.RequestException:
                truncated = True
                break
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)
