"""Altafulla municipal records: Gestiona board and transparency planning list."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = 'https://altafulla.eadministracio.cat/board/'
PLANNING = 'https://seu-e.cat/ca/web/altafulla/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic'
RPuc = 'http://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43012'


def parse_planning(html: str) -> list[dict]:
    soup = BeautifulSoup(html, 'html.parser')
    records = {}
    for a in soup.select('a[href]'):
        title = a.get_text(' ', strip=True)
        href = urljoin(PLANNING, a['href'])
        if '/documents/2264907/' not in href or not title:
            continue
        key = 'altafulla-plan-' + hashlib.sha256(href.encode()).hexdigest()[:18]
        records.setdefault(key, {'id': key, 'municipio': 'Altafulla', 'codigo_ine': '43012',
            'titulo': title, 'tipo': 'planeamiento urbanístico', 'fecha': None,
            'fecha_publicacion': None, 'url': href, 'inventory_url': PLANNING,
            'source': 'seu-e.cat', 'origen': 'planejament_municipal',
            'publication_ready': False, 'geometry_status': 'unavailable'})
    if not records:
        raise ValueError('Altafulla planning inventory has no verifiable municipal documents')
    return list(records.values())


class AltafullaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://altafulla.cat')

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The official board is Gestiona; use the shared session-aware pager.
        return read_board(board_url, delay_s=float(self.config.get('request_delay_s', 0.4)))

    @staticmethod
    def _write(path, rows):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        return {'status': 'ok', 'rows': len(rows), 'publication_ready': False}

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(PLANNING, timeout=30, headers={'User-Agent': 'homes-municipio-altafulla/1.0'})
        response.raise_for_status()
        rows = parse_planning(response.text)
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        result = self._write(out_jsonl, [])
        result.update(status='disabled', reason='No verified public licence register')
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
