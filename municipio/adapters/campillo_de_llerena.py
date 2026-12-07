"""Capture the official Campillo de Llerena notice boards and municipal BOP archive."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SEDE_BOARD = 'https://campillodellerena.sedelectronica.es/board/'
MUNICIPAL_BOARD = 'https://campillodellerena.es/atomtablon.php'
BOP_ARCHIVE = 'https://campillodellerena.es/bop.php'


def _get(url: str) -> str:
    req = Request(url, headers={'User-Agent': 'homes-municipio-campillo-de-llerena/1.0'})
    with urlopen(req, timeout=35) as response:
        data = response.read(3_000_001)
        if len(data) > 3_000_000:
            raise ValueError(f'Respuesta excede 3 MB: {url}')
        return data.decode(response.headers.get_content_charset() or 'utf-8', 'replace')


class _BOPParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self.current: dict[str, str] | None = None
        self.pending_text = ''
        self.in_link = False
        self.next_url: str | None = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a':
            href = attrs.get('href', '')
            if attrs.get('rel') == 'next' or 'siguiente' in attrs.get('aria-label', '').lower():
                self.next_url = href
            if 'dip-badajoz.es/bop/ventana_anuncio.php' in href:
                date_match = re.search(r'(\d{2}-\d{2}-\d{2})\s*$', self.pending_text)
                prefix = (date_match.group(1) + ' ') if date_match else ''
                self.current = {'text': attrs.get('title') or prefix, 'url': href,
                                'title_attr': attrs.get('title', ''),
                                'source_date': date_match.group(1) if date_match else ''}
                self.pending_text = ''
                self.in_link = True

    def handle_data(self, data):
        if self.current is not None and self.in_link:
            if not self.current['title_attr']:
                self.current['text'] += data
        else:
            self.pending_text = (self.pending_text + data)[-100:]

    def handle_endtag(self, tag):
        if tag == 'a':
            self.in_link = False
            if self.current is not None:
                self.current['text'] = ' '.join(self.current['text'].split())
                self.rows.append(self.current)
                self.current = None


def parse_bop_page(page: str, page_url: str = BOP_ARCHIVE) -> tuple[list[dict[str, Any]], str | None]:
    parser = _BOPParser()
    parser.feed(page)
    results = []
    for row in parser.rows:
        title = row['text']
        date_match = re.match(r'(\d{2})-(\d{2})-(\d{2})\s*(.*)', row.get('source_date') or title)
        published = None
        if date_match:
            d, m, yy, dated_title = date_match.groups()
            published = date(2000 + int(yy), int(m), int(d)).isoformat()
            if not row.get('source_date'):
                title = dated_title
        url = urljoin(page_url, row['url'])
        file_match = re.search(r'\[(\d+/\d{4})\]', title)
        identity = re.search(r'id_anuncio=(\d+)', url)
        results.append({
            'id': 'campillo-llerena-bop-' + (identity.group(1) if identity else hashlib.sha256(url.encode()).hexdigest()[:20]),
            'fuente': 'bop_badajoz_municipal_archive', 'sede': 'campillodellerena.es',
            'url': url, 'url_fuente': BOP_ARCHIVE, 'titulo': title.strip(),
            'fecha_publicacion': published, 'expediente': file_match.group(1) if file_match else None,
            'categoria': None, 'descripcion': None, 'procedimiento': None,
            'adjuntos': [],
        })
    next_url = urljoin(page_url, parser.next_url) if parser.next_url else None
    return results, next_url


def parse_atom(page: str) -> list[dict[str, Any]]:
    root = ElementTree.fromstring(page)
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    results = []
    for entry in root.findall('a:entry', ns):
        title = ' '.join(entry.findtext('a:title', default='', namespaces=ns).split())
        link = next((x.get('href') for x in entry.findall('a:link', ns) if x.get('rel') == 'alternate'), None)
        if not title or not link:
            continue
        updated = entry.findtext('a:updated', namespaces=ns)
        published = updated[:10] if updated and re.fullmatch(r'\d{4}-\d{2}-\d{2}T.*', updated) else None
        eid = entry.findtext('a:id', namespaces=ns) or link
        results.append({'id': 'campillo-llerena-atom-' + hashlib.sha256(eid.encode()).hexdigest()[:20],
                        'fuente': 'municipal_atom_tablon', 'sede': 'campillodellerena.es',
                        'url': link, 'url_fuente': MUNICIPAL_BOARD, 'titulo': title,
                        'fecha_publicacion': published, 'categoria': None, 'expediente': None,
                        'descripcion': None, 'procedimiento': None, 'adjuntos': []})
    return results


def read_bop_archive(fetch=_get, first_url: str = BOP_ARCHIVE, max_pages: int = 50) -> tuple[list[dict[str, Any]], bool, int]:
    rows: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    url = first_url
    truncated = False
    for _ in range(max_pages):
        if url in visited:
            truncated = True
            break
        visited.add(url)
        try:
            page_rows, following = parse_bop_page(fetch(url), url)
        except Exception:
            truncated = True
            break
        for row in page_rows:
            rows.setdefault(row['id'], row)
        if not following:
            break
        url = following
    else:
        truncated = True
    return list(rows.values()), truncated, len(visited)


class CampilloDeLlerenaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://campillodellerena.sedelectronica.es')

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Shared Gestiona pagination plus the town site's dedicated Atom board and
        # its municipality-filtered BOP archive. Dedupe on stable source IDs.
        result = read_board(board_url, delay_s=0.4)
        rows = list(result.anuncios)
        bop_rows, bop_truncated, _ = read_bop_archive()
        rows.extend(bop_rows)
        truncated = result.truncated or bop_truncated
        try:
            rows.extend(parse_atom(_get(MUNICIPAL_BOARD)))
        except Exception:
            truncated = True
        unique = {row['id']: row for row in rows}
        return BoardResult(board_url=board_url, anuncios=list(unique.values()), clicks=result.clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, 'licencias')

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, 'licencias')

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, 'proyectos')

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, 'proyectos')

    @staticmethod
    def _disabled(path: Path, kind: str) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': f'No verified public {kind} feed'}
