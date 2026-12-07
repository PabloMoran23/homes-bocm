"""Official planning archive adapter for La Pola de Gordón; notices use shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLAU = ('https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do'
        '?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=114')
PLAI = ('https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do'
        '?bInfoPublica=S&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=114')
BASE = 'https://servicios.jcyl.es'


def _iso(value: str) -> str | None:
    try:
        return datetime.strptime(value.strip(), '%d/%m/%Y').date().isoformat()
    except (ValueError, TypeError):
        return None


def parse_planning(html: str, url: str, *, public: bool = False) -> list[dict]:
    """Parse the municipality-specific official planning list; reject changed/mismatched pages."""
    soup = BeautifulSoup(html, 'html.parser')
    text = soup.get_text(' ', strip=True)
    if 'Código INE: 24114' not in text or 'POLA DE GORDÓN (LA)' not in text:
        raise ValueError('JCYL planning page does not identify municipality 24114')
    table = next((t for t in soup.select('table') if 'Instrumento' in t.get_text(' ', strip=True)
                  and 'Fecha de publicación' in t.get_text(' ', strip=True)), None)
    if table is None:
        raise ValueError('JCYL planning listing table not found')
    rows = {}
    for tr in table.select('tr'):
        cells = [c.get_text(' ', strip=True) for c in tr.find_all(['td', 'th'])]
        if len(cells) < 5 or cells[0] == 'Libro' or not cells[4]:
            continue
        libro, instrument, pub, agreement, title = cells[:5]
        record_id = 'lapolagordon-plan-' + hashlib.sha256(f'{public}|{libro}|{instrument}|{title}'.encode()).hexdigest()[:18]
        rows[record_id] = {
            'id': record_id, 'municipio': 'La Pola de Gordón', 'codigo_ine': '24114',
            'titulo': title, 'tipo': instrument, 'libro': libro,
            'fecha_publicacion': _iso(pub), 'fecha_acuerdo': _iso(agreement),
            'url': url, 'source': 'jcyl', 'origen': 'archivo_planeamiento_publico' if public else 'archivo_planeamiento_vigente',
            'publication_ready': False, 'geometry_status': 'unavailable',
        }
    if not rows:
        raise ValueError('No planning records found in verified municipality listing')
    return list(rows.values())


class LaPolaDeGordonAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://aytolapoladegordon.sedelectronica.es')

    def backfill_proyectos(self, out_jsonl: Path):
        results = []
        for url, public in ((PLAU, False), (PLAI, True)):
            response = requests.get(url, timeout=30, headers={'User-Agent': self.config.get('user_agent', 'homes-municipio-la-pola-de-gordon/1.0')})
            response.raise_for_status()
            if urlparse(response.url).hostname != 'servicios.jcyl.es':
                raise ValueError('Unexpected redirect from official JCYL planning archive')
            results.extend(parse_planning(response.text, url, public=public))
        rows = list({row['id']: row for row in results}.values())
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
        return {'status': 'ok', 'rows': len(rows), 'sources': [PLAU, PLAI], 'publication_ready': False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No verified public municipal licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
