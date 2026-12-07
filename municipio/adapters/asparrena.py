"""Anonymous reader for Asparrena's dedicated Álava UdalEgoitza notice board."""
from __future__ import annotations

import hashlib
import ast
import html
import json
import re
from datetime import datetime
from urllib.parse import urljoin

import requests

from municipio.gestiona_board import BoardResult
from municipio.adapters.portal import AyuntamientoAdapter

BOARD = 'https://udalenegoitza.araba.eus/asparrena/web/tablonEdictos.do?opcion=0&entidad=ASPARRENA&idioma=1'
PORTAL = 'https://udalenegoitza.araba.eus/asparrena/'


def _iso(value):
    try:
        return datetime.strptime(value.strip(), '%d/%m/%Y %H:%M').date().isoformat()
    except (ValueError, AttributeError):
        return None


def parse_page(page: str, board_url: str = BOARD) -> list[dict]:
    """Parse the portal's listaJS entries, preserving source metadata and docs."""
    # The portal emits each notice as a JS array with stable public id, reference,
    # title, publication/withdrawal timestamps, office, and expediente.
    pattern = re.compile(r"listaJS\[(?:\d+|j)\]\s*=\s*\[(.*?)\]\s*;", re.S)
    rows = {}
    for match in pattern.finditer(page):
        try:
            payload = re.sub(r'//\s*\d+', '', match.group(1)).replace('\\/', '/')
            vals = ast.literal_eval('[' + payload + ']')
        except (ValueError, SyntaxError, TypeError):
            continue
        if len(vals) < 12 or not vals[0] or not vals[4]:
            continue
        next_entry = pattern.search(page, match.end())
        detail = page[match.end():next_entry.start() if next_entry else len(page)]
        docids = re.findall(r'onclick=\\?"verDoc\((\d+)\);?\\?"[^>]*>(.*?)</a>', detail, re.S)
        attachments = [{'titulo': json.loads('\"' + re.sub(r'<[^>]+>', '', html.unescape(t)).replace('\"', '\\\"') + '\"').strip(),
                        'url': urljoin(PORTAL, 'web/tablonEdictos.do?opcion=6&entidad=ASPARRENA&idioma=1&idDoc=' + d)}
                       for d, t in docids]
        ident = str(vals[0])
        title = html.unescape(str(vals[4])).strip()
        url = board_url
        rows[ident] = {
            'id': 'asparrena-edictos-' + hashlib.sha256(ident.encode()).hexdigest()[:20],
            'fuente': 'udalenegoitza_araba', 'documento_id': ident, 'url': url,
            'titulo': title, 'fecha_publicacion': _iso(vals[6]), 'fecha_fin': _iso(vals[7]),
            'expediente': str(vals[11] or '').strip(), 'procedencia': str(vals[9] or '').strip(),
            'categoria': str(vals[2] or '').strip(), 'descripcion': html.unescape(str(vals[5] or '')).strip(),
            'adjuntos': attachments,
        }
    return list(rows.values())


class AsparrenaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        response = session.get(board_url, timeout=30, headers={'User-Agent': 'homes-municipio-asparrena/1.0'})
        response.raise_for_status()
        # The public portal runs its search on load. Blank dates request the full
        # board archive; pages are advanced via the public page parameter.
        action = urljoin(response.url, '/asparrena/web/tablonEdictos.do?entidad=ASPARRENA&idioma=1')
        # The portal's response renders the complete search result in one page;
        # it contains no next-page control. Keep the date filters empty to ask
        # for the exposed archive rather than the UI's default rolling window.
        payload = {'opcion':'5','idDoc':'','tip_pub':'','procedencia':'','fechaDesde':'','fechaHasta':'','desc':'','referencia':''}
        current = session.post(action, data=payload, timeout=30, headers={'User-Agent':'homes-municipio-asparrena/1.0'})
        current.raise_for_status()
        rows = parse_page(current.content.decode(current.encoding or 'ISO-8859-15', errors='replace'), board_url)
        truncated = False
        return BoardResult(board_url=board_url, anuncios=rows, clicks=0, truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        return {'rows':0,'disabled':True}
    def update_licencias(self, out_jsonl,state_path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl): return {'rows':0,'source':'https://www.asparrena.eus/servicios-municipales/urbanismo'}
    def update_proyectos(self, out_jsonl,state_path): return self.backfill_proyectos(out_jsonl)
