"""Public e-TAULER and official RPUC references for El Pla del Penedès."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = 'https://tauler.seu-e.cat/inici?idEns=816400000'
API_URL = 'https://tauler.seu-e.cat/api/edictes'
PAGE_SIZE = 200
DETAIL_URL = 'https://tauler.seu-e.cat/detall?idEns=816400000&idEdicte='
PLANNING_URL = 'https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/'


def _iso(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def parse_page(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for item in payload.get('edictes', []):
        doc_id = str(item.get('id_edicte') or '').strip()
        if not doc_id:
            continue
        cats = item.get('classificacions') or []
        categories = [c for c in cats if c.get('concepte') != 'Procedència']
        procedures = [c for c in cats if c.get('concepte') == 'Procedència']
        row = {
            'id': f'el-pla-del-penedes-etauler-{doc_id}',
            'fuente': 'etauler', 'documento_id': doc_id,
            'url': DETAIL_URL + doc_id,
            'titulo': item.get('titol') or '',
            'descripcion': item.get('descripcio') or '',
            'fecha_publicacion': _iso(item.get('data_publicacio')),
            'fecha_fin': _iso(item.get('data_retirada')),
            'categoria': '; '.join(' / '.join(str(c.get(k)) for k in ('concepte','categoria','subcategoria') if c.get(k)) for c in categories) or None,
            'procedimiento': '; '.join(' / '.join(str(c.get(k)) for k in ('categoria','subcategoria') if c.get(k)) for c in procedures) or None,
            'estado': ', '.join(item.get('tags') or []) or None,
        }
        rows.append(row)
    return rows


class ElPlaDelPenedesAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://www.elpladelpenedes.cat')
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'homes-municipio-el-pla-del-penedes/1.0'})

    def read_anuncios(self, board_url: str) -> BoardResult:
        if 'idEns=816400000' not in board_url:
            raise ValueError('Unexpected e-TAULER board identifier')
        first = self.session.get(API_URL, params={'ens': '816400000', 'page': 0, 'size': PAGE_SIZE}, timeout=30)
        first.raise_for_status()
        payload = first.json()
        total_pages = int(payload.get('totalPages', 0))
        if not isinstance(payload.get('edictes'), list) or total_pages < 1:
            raise ValueError('e-TAULER response lacks a verifiable page count')
        all_payloads = [payload]
        truncated = total_pages > 1000
        for page in range(1, min(total_pages, 1000)):
            response = self.session.get(API_URL, params={'ens': '816400000', 'page': page, 'size': PAGE_SIZE}, timeout=30)
            response.raise_for_status()
            part = response.json()
            if int(part.get('currentPage', page)) != page or not isinstance(part.get('edictes'), list):
                truncated = True
                break
            all_payloads.append(part)
        rows = {}
        for part in all_payloads:
            for row in parse_page(part):
                rows.setdefault(row['id'], row)
        if len(all_payloads) != total_pages:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, len(all_payloads)-1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        return {'status':'ok', 'rows':len(rows), 'publication_ready':False}

    def backfill_proyectos(self, out_jsonl: Path):
        # The Generalitat RPUC is the official, complete source for in-force plans;
        # this municipal entry links its query interface without inventing a plan date.
        key = hashlib.sha256((PLANNING_URL + '|08164').encode()).hexdigest()[:16]
        row = {'id':'el-pla-del-penedes-rpuc-' + key, 'municipio':'El Pla del Penedès',
               'codigo_ine':'08164', 'titulo':'Planejament urbanístic vigent d’El Pla del Penedès',
               'tipo':'inventario_planeamiento', 'url':PLANNING_URL,
               'source':'Generalitat de Catalunya', 'origen':'RPUC', 'fecha':None,
               'publication_ready':False, 'geometry_status':'No geometry captured from the RPUC query page'}
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        result = self._write(out_jsonl, [])
        return {**result, 'disabled':True, 'reason':'No verified public municipal licence feed'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
