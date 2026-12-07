"""Alcarràs official notice board (Gestiona) and planning links."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from urllib.parse import urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = 'https://alcarras.eadministracio.cat/board/'
PLANNING = 'https://seu-e.cat/ca/web/alcarras/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic'


class AlcarrasAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get('request_delay_s') or 0.4))

    def _planning(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipal transparency page points to the Generalitat's legally
        # authoritative RPUC records. Preserve each explicitly exposed record.
        from bs4 import BeautifulSoup
        request = Request(PLANNING, headers={'User-Agent': 'homes-municipio-alcarras/1.0'})
        with urlopen(request, timeout=30) as response:
            html = response.read(2_000_001)
            if len(html) > 2_000_000:
                raise ValueError('Planning page exceeds bounded response size')
            soup = BeautifulSoup(html, 'html.parser')
            rows = {}
            for anchor in soup.select('a[href]'):
                href = anchor['href']
                title = anchor.get_text(' ', strip=True)
                parsed = urlparse(href)
                if parsed.hostname not in {'dtes.gencat.cat'} or not parsed.path.startswith('/rpucportal/'):
                    continue
                if href.startswith('http://'):
                    href = 'https://' + href[len('http://'):]
                key = 'alcarras-plan-' + hashlib.sha256(href.encode()).hexdigest()[:16]
                rows[key] = {'id': key, 'municipio': 'Alcarràs', 'codigo_ine': '25011', 'titulo': title or 'Planejament urbanístic d’Alcarràs', 'tipo': 'planejament urbanístic', 'url': PLANNING, 'url_documento': href, 'source': 'Generalitat de Catalunya (RPUC)', 'origen': 'planejament_municipal', 'fecha': None, 'publication_ready': False, 'geometry_status': 'No s’atribueix geometria a partir del registre documental'}
        if not rows:
            raise ValueError('Municipal planning page no longer exposes RPUC links')
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows.values()), encoding='utf-8')
        return {'status': 'ok', 'rows': len(rows), 'source': PLANNING, 'publication_ready': False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._planning(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._planning(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No verified public licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
