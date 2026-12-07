"""Public e-TAULER reader for Les Preses (Consorci AOC)."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any
import requests
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://tauler.seu-e.cat/inici?idEns=1713900000'
API = 'https://tauler.seu-e.cat/api/edictes'

class LesPresesAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config or {}, base_url or 'https://lespreses.cat')

    @staticmethod
    def parse_page(payload: dict[str, Any], board_url: str):
        data = payload.get('edictes', {})
        items = data.get('content', data.get('edictes', [])) if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise ValueError('e-TAULER response lacks edictes list')
        rows = []
        for item in items:
            if not isinstance(item, dict) or not item.get('id_edicte'):
                continue
            eid = str(item['id_edicte'])
            url = f'https://tauler.seu-e.cat/detall?idEns=1713900000&idEdicte={eid}'
            dates = item.get('dates') or {}
            categories = item.get('classificacions') or []
            category = ' / '.join(str(x.get(k)) for x in categories for k in ('categoria', 'subcategoria') if x.get(k)) or None
            rows.append({'id': 'les-preses-etauler-' + hashlib.sha256(eid.encode()).hexdigest()[:20],
                'fuente': 'etauler_aoc', 'documento_id': eid, 'url': url,
                'titulo': item.get('titol') or item.get('title') or '',
                'fecha_publicacion': item.get('dataPublicacioEfectiva') or item.get('data_publicacio'),
                'fecha_fin': dates.get('finsA') or item.get('data_retirada') or item.get('dataFi'), 'categoria': category,
                'descripcion': item.get('descripcio') or item.get('resum'),
                'expediente': item.get('referencia'), 'adjuntos': item.get('adjunts') or [],
                'procedimiento': item.get('procediment')})
        if isinstance(data, dict):
            count = data.get('totalEdictes', len(rows))
            pages = data.get('totalPages', (int(count) + 24) // 25)
        else:
            count = payload.get('totalEdictes', len(rows))
            pages = payload.get('totalPages', (int(count) + 24) // 25)
        return rows, int(pages)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {'User-Agent': 'homes-municipio-les-preses/1.0', 'Content-Type': 'application/json'}
        session.get(board_url, headers=headers, timeout=30).raise_for_status()
        rows, clicks, truncated = {}, 0, False
        # AOC e-TAULER exposes active (state=1) and historical (state=2)
        # publications in separate tabs. Capture both without subject filters.
        for state in ('1', '2'):
            visited, page = set(), 0
            while True:
                if page in visited:
                    truncated = True
                    break
                visited.add(page)
                params = {'page': page, 'size': 25, 'sort': 'dataPublicacioEfectiva,desc', 'ens': '1713900000', 'locale': 'ca'}
                filters = {'conceptes': [], 'cerca': '', 'destacat': None, 'state': state}
                response = session.post(API, params=params, json=filters, headers=headers, timeout=30)
                response.raise_for_status()
                batch, total = self.parse_page(response.json(), board_url)
                clicks += 1
                for row in batch:
                    rows.setdefault(row['id'], row)
                if page + 1 >= total:
                    break
                page += 1
                if page >= 100:
                    truncated = True
                    break
        return BoardResult(board_url, list(rows.values()), max(0, clicks - 2), truncated)

    def backfill_proyectos(self, out_jsonl):
        p = Path(out_jsonl); p.parent.mkdir(parents=True, exist_ok=True); p.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No reliable complete municipal planning feed verified.'}
    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
    def backfill_licencias(self, out_jsonl): return self.backfill_proyectos(out_jsonl)
    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)
