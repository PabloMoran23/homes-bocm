"""Lectura pública del tablón electrónico Sedipualb@ de Illas."""
from __future__ import annotations

import re
import urllib.request
from datetime import date
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://illas.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx'
ARCHIVE = BOARD + '?pub=false'


def _iso(text: str) -> str | None:
    m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', text or '')
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.row = None
        self.cell = None
        self.parts = []
        self.href = None
        self.anchor = False
        self.cells = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'tr' and 'gridview' not in a.get('class', ''):
            self.row, self.cells = True, []
        elif self.row and tag in ('td', 'th'):
            self.cell, self.parts = tag, []
        elif self.row and tag == 'a' and a.get('href', '').find('anuncio.aspx?id=') >= 0:
            self.href = a['href']
            self.anchor = True

    def handle_data(self, data):
        if self.row and self.cell:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == 'a':
            self.anchor = False
        if tag in ('td', 'th') and self.cell:
            self.cells.append(' '.join(''.join(self.parts).split()))
            self.cell = None
        if tag == 'tr' and self.row:
            if self.href and len(self.cells) >= 2:
                self.rows.append({'cells': self.cells[:], 'href': self.href})
            self.row, self.href = None, None


def parse_board(html: str, board_url: str = BOARD) -> list[dict[str, Any]]:
    parsed = _Rows()
    parsed.feed(html)
    result = []
    for r in parsed.rows:
        cells = r['cells']
        title = cells[-1]
        if not title or title.lower() == 'anuncio':
            continue
        link = urljoin(board_url, r['href'])
        m = re.search(r'[?&]id=(\d+)', link)
        if not m:
            continue
        dates = re.findall(r'\d{1,2}/\d{1,2}/\d{4}', ' '.join(cells[:-1]))
        pub, end = (_iso(dates[0]) if dates else None), (_iso(dates[1]) if len(dates) > 1 else None)
        result.append({'id': 'illas-sedipualba-' + m.group(1), 'fuente': 'sedipualba', 'documento_id': m.group(1),
                       'url': link, 'titulo': title, 'fecha_publicacion': pub, 'fecha_fin': end,
                       'categoria': None, 'procedimiento': None, 'expediente': None, 'descripcion': None,
                       'adjuntos': []})
    return result


def union_pages(pages: list[tuple[str, str]]) -> list[dict[str, Any]]:
    """Deduplica páginas/listados conservando el primer registro oficial."""
    found = {}
    for url, body in pages:
        for rec in parse_board(body, url):
            found.setdefault(rec['id'], rec)
    return list(found.values())


class IllasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://illas.sedelectronica.e-ayuntamiento.es')

    def read_anuncios(self, board_url: str) -> BoardResult:
        urls = [board_url, ARCHIVE]
        pages, truncated, clicks = [], False, 0
        for url in urls:
            req = urllib.request.Request(url, headers={'User-Agent': 'homes-municipio-illas/1.0'})
            with urllib.request.urlopen(req, timeout=45) as response:
                body = response.read(8_000_001)
                if len(body) > 8_000_000:
                    truncated = True
                pages.append((url, body[:8_000_000].decode(response.headers.get_content_charset() or 'utf-8', 'replace')))
            clicks += 1
            # The expired-notice archive exposes a year and page selector. This
            # bounded first page is captured; mark the snapshot incomplete until
            # every ASP.NET postback page is traversed by a future reader revision.
            if url == ARCHIVE and 'ddlPaginaAnuncios' in pages[-1][1]:
                options = re.findall(r'<option[^>]*value=["\']([^"\']+)["\']', pages[-1][1])
                if len(options) > 1:
                    truncated = True
        anuncios = union_pages(pages)
        # details pages carry the authoritative category/procedure and document links;
        # list-level capture remains useful even where detail pages are unpublished.
        for rec in anuncios:
            try:
                with urllib.request.urlopen(urllib.request.Request(rec['url'], headers={'User-Agent':'homes-municipio-illas/1.0'}), timeout=30) as resp:
                    detail = resp.read(1_000_000).decode(resp.headers.get_content_charset() or 'utf-8', 'replace')
                parsed = _Rows()
                # Preserve published metadata where the detail uses labelled fields.
                txt = ' '.join(re.sub(r'<[^>]+>', ' ', detail).split())
                rec['descripcion'] = None
                for label, key in [('Categoría', 'categoria'), ('Procedimiento', 'procedimiento'), ('Expediente', 'expediente')]:
                    m = re.search(label + r'\s*:?[\s]+([^|]{1,180})', txt, re.I)
                    if m: rec[key] = m.group(1).strip()
                rec['adjuntos'] = sorted(set(urljoin(rec['url'], x) for x in re.findall(r'href=["\']([^"\']+\.(?:pdf|docx?|odt)(?:\?[^"\']*)?)["\']', detail, re.I)))
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=anuncios, clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text('', encoding='utf-8')
        return {'status':'disabled','rows':0,'reason':'No se ha verificado un registro público de licencias'}
    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl):
        import json
        source = 'https://www54.asturias.es/rpgur/action/publico/gestionConsulta?idInstrumento=1886&method=retrieve'
        row = {
            'id': 'illas-rpgur-C-0158-07', 'municipio': 'Illas', 'codigo_ine': '33030',
            'titulo': 'Plan General de Ordenación de Illas - vigente', 'tipo': 'PGOU',
            'fase': 'vigente', 'fecha': None, 'fecha_publicacion': '2009-05-05',
            'fecha_aprob': '2008-04-09', 'url': 'https://www.ayto-illas.es/normativa-urbanistica',
            'url_documento': source, 'source': 'ayuntamiento', 'origen': 'rpgur_asturias',
            'expediente': 'C-0158/07', 'otros_expedientes': ['OT-205/04', 'C-0687/96', 'OT-256/02'],
            'descripcion': 'Instrumento municipal vigente. Publicación BOPA del texto refundido: 2009-05-05. Registro de Planeamiento y Gestión Urbanística del Principado de Asturias.',
            'lat': None, 'lon': None, 'geometry': None, 'publication_ready': False,
            'geometry_status': 'No verified project geometry available from this source',
        }
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(row, ensure_ascii=False) + '\n', encoding='utf-8')
        return {'status':'ok','rows':1,'source':source,'publication_ready':False}
    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
