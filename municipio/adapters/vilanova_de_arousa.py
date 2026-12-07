"""Vilanova de Arousa official notice board and SIOTUGA planning record."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = 'https://vilanovadearousa.sedelectronica.gal/board/'
PLANNING_URL = 'https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES'
USER_AGENT = 'homes-municipio-vilanova-de-arousa/1.0'


def parse_planning(html: str) -> list[dict[str, Any]]:
    """Return the explicitly identified general instrument in SIOTUGA."""
    soup = BeautifulSoup(html, 'html.parser')
    table = next((t for t in soup.select('table')
                  if [h.get_text(' ', strip=True) for h in t.select('thead th')][:4]
                  == ['INE', 'Concello', 'Figura', 'Data aprobación']), None)
    if table is None:
        raise ValueError('SIOTUGA table with approval-date headings not found')
    matching = []
    for row in table.select('tbody tr'):
        cells = [cell.get_text(' ', strip=True) for cell in row.select('td')]
        if len(cells) >= 5 and cells[0] == '36061' and cells[1] == 'Vilanova de Arousa':
            matching.append(cells)
    if len(matching) != 1:
        raise ValueError(f'Expected one SIOTUGA row for INE 36061; got {len(matching)}')
    ine, name, instrument, approval, adaptation = matching[0][:5]
    if not instrument or not approval:
        raise ValueError('SIOTUGA row lacks an instrument or explicit approval date')
    key = 'vilanova-de-arousa-plan-' + hashlib.sha256(
        f'{ine}|{instrument}|{approval}'.encode()).hexdigest()[:16]
    return [{
        'id': key,
        'municipio': name,
        'codigo_ine': ine,
        'titulo': instrument,
        'tipo': 'planeamiento general',
        'fecha_aprob': approval,
        'estado_adaptacion': adaptation,
        'url': PLANNING_URL,
        'source': 'Xunta de Galicia — SIOTUGA',
        'origen': 'planeamiento_general_vigente',
        'publication_ready': False,
        'geometry_status': 'No verified project geometry available from this source',
        'lat': None,
        'lon': None,
        'geometry': None,
    }]


class VilanovaDeArousaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ''):
        super().__init__(slug, config, base_url or 'https://vilanovadearousa.sedelectronica.gal')

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={'User-Agent': self.config.get('user_agent', USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError('SIOTUGA response exceeds bounded response size')
            rows = parse_planning(body.decode(response.headers.get_content_charset() or 'utf-8'))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
        return {'status': 'ok', 'rows': len(rows), 'source': PLANNING_URL, 'publication_ready': False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No verified public municipal licence register'}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)
