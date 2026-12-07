"""Cercs municipal notice board and published planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://www.cercs.cat/ajuntament/tauler-danuncis/"
ETauler = "https://tauler.seu.cat/inici.do?idens=826870005"
POUM = "https://www.cercs.cat/ajuntament/normativa/poum"
USER_AGENT = "homes-municipio-cercs/1.0 (public municipal notice capture)"


class _BoardParser(HTMLParser):
    """Extract announcement article links, dates and their displayed summaries."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchors: list[tuple[str, str]] = []
        self.href = None
        self.parts: list[str] = []
        self.date = None
        self.records: list[dict[str, str]] = []
        self.current: dict[str, str] | None = None
        self.capture = False
        self.field: str | None = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and attrs.get('href'):
            self.href, self.parts = attrs['href'], []
        if tag == 'time':
            self.date = attrs.get('datetime')
        if tag == 'article' or (tag == 'li' and 'article-item' in attrs.get('class', '')):
            self.current = {}
        if tag == 'div' and self.current is not None:
            classes = attrs.get('class', '')
            if 'date' in classes:
                self.field = 'fecha'
            elif 'entradeta' in classes:
                self.field = 'descripcion'
        if tag == 'a' and self.current is not None and attrs.get('href'):
            self.href, self.parts = attrs['href'], []
            self.capture = True

    def handle_data(self, data):
        if self.href is not None:
            self.parts.append(data)
        if self.current is not None and self.capture:
            title = ' '.join(''.join(self.parts).split())
            if title:
                self.current['titulo'] = title
                self.current['url'] = self.href
        if self.current is not None and self.field:
            self.current[self.field] = (self.current.get(self.field, '') + ' ' + data).strip()

    def handle_endtag(self, tag):
        if tag == 'a' and self.href is not None:
            title = ' '.join(''.join(self.parts).split())
            if title:
                self.anchors.append((self.href, title))
            self.href, self.parts, self.capture = None, [], False
        if tag == 'div' and self.field:
            self.field = None
        if tag in ('article', 'li') and self.current is not None:
            self.records.append(self.current)
            self.current = None


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    raw = raw.strip()
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', raw)
        if not m:
            return None
        try:
            return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except ValueError:
            return None


def parse_notice_detail(source: str, url: str) -> dict[str, Any]:
    """Return explicitly published metadata and attached document URLs."""
    meta = re.search(r'<meta\s+name="description"[^>]*content="([^"]*)"', source, re.I)
    date_meta = re.search(r'<meta\s+name="date"[^>]*content="([^"]*)"', source, re.I)
    desc = re.sub(r'\s+', ' ', meta.group(1).replace('&nbsp;', ' ').replace('&amp;', '&')).strip() if meta else None
    exp = re.search(r'\b(?:EXPDT|EXPEDIENT(?:E)?)\.?\s*[:.]?\s*([0-9]{4}/[0-9]+(?:/[A-Z]+)?)', desc or '', re.I)
    files = []
    for href in re.findall(r'\bhref=["\']([^"\']+)["\']', source, re.I):
        absolute = urljoin(url, href.replace('&amp;', '&'))
        if urlparse(absolute).hostname == 'www.cercs.cat' and ('/media/' in absolute or re.search(r'\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)', absolute, re.I)):
            if absolute not in files:
                files.append(absolute)
    return {'descripcion': desc, 'fecha_publicacion': _iso_date(date_meta.group(1) if date_meta else None),
            'expediente': exp.group(1) if exp else None, 'adjuntos': files}


def parse_board_page(source: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one municipal board page; preserve every linked notice, any subject."""
    p = _BoardParser()
    p.feed(source)
    records: dict[str, dict[str, Any]] = {}
    # The Cercs CMS renders each notice as a standalone link with summary/date
    # outside the anchor. Article markup is used when present; links are fallback.
    candidates = p.records or [
        {'url': href, 'titulo': title} for href, title in p.anchors
        if urlparse(urljoin(page_url, href)).hostname == 'www.cercs.cat'
        and urlparse(urljoin(page_url, href)).path.startswith('/ajuntament/tauler-danuncis/')
        and urlparse(urljoin(page_url, href)).path.rstrip('/') != '/ajuntament/tauler-danuncis'
    ]
    for row in candidates:
        url = urljoin(page_url, row.get('url', ''))
        if urlparse(url).hostname != 'www.cercs.cat' or '/tauler-danuncis/' not in urlparse(url).path:
            continue
        title = ' '.join(row.get('titulo', '').split())
        if not title:
            continue
        key = 'cercs-notice-' + hashlib.sha256(url.encode()).hexdigest()[:20]
        records.setdefault(key, {'id': key, 'fuente': 'cercs_tauler', 'url': url,
                                 'titulo': title, 'fecha_publicacion': _iso_date(row.get('fecha')),
                                 'categoria': row.get('categoria'), 'procedimiento': row.get('procedimiento'),
                                 'expediente': row.get('expediente'), 'descripcion': row.get('descripcion'),
                                 'adjuntos': []})
    # Feed pages can expose a conventional next link. It is intentionally not
    # limited by result count or publication date.
    next_url = None
    for href, title in p.anchors:
        if title.lower() in {'següent', 'següent pàgina', 'next', '»', '›'} or 'rel="next"' in href.lower():
            next_url = urljoin(page_url, href)
            break
    return list(records.values()), next_url


class CercsAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug='cercs', config=None, base_url='https://www.cercs.cat'):
        super().__init__(slug, config, base_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        seen_pages: set[str] = set()
        rows: dict[str, dict[str, Any]] = {}
        current = board_url
        clicks = 0
        truncated = False
        while current:
            if current in seen_pages:
                truncated = True
                break
            seen_pages.add(current)
            try:
                req = Request(current, headers={'User-Agent': USER_AGENT})
                with urlopen(req, timeout=30) as resp:
                    body = resp.read(4_000_001)
                    if len(body) > 4_000_000:
                        truncated = True
                        break
                    html = body.decode(resp.headers.get_content_charset() or 'utf-8', errors='replace')
            except Exception:
                truncated = True
                break
            page_rows, next_page = parse_board_page(html, current)
            for row in page_rows:
                try:
                    with urlopen(Request(row['url'], headers={'User-Agent': USER_AGENT}), timeout=20) as detail_resp:
                        detail = detail_resp.read(2_000_001)
                        if len(detail) > 2_000_000:
                            truncated = True
                        else:
                            metadata = parse_notice_detail(detail.decode(detail_resp.headers.get_content_charset() or 'utf-8', errors='replace'), row['url'])
                            row.update({key: value for key, value in metadata.items() if value is not None and (value or key != 'adjuntos')})
                except Exception:
                    truncated = True
                rows.setdefault(row['id'], row)
            clicks += 1
            current = next_page
        # e-Tauler is the official AOC mirror linked from the municipal edict
        # page. It currently returns only a JavaScript shell to public readers;
        # the board remains useful but completeness cannot be certified.
        try:
            with urlopen(Request(ETauler, headers={'User-Agent': USER_AGENT}), timeout=20) as resp:
                mirror = resp.read(500_001).decode('utf-8', errors='replace')
            if 'idens=826870005' not in mirror and 'idEns=826870005' not in mirror:
                truncated = True
            if '<div id="root"></div>' in mirror or len(mirror) < 3000:
                truncated = True
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def parse_projects(source: str) -> list[dict[str, Any]]:
        p = _BoardParser()
        p.feed(source)
        links = [(href, title) for href, title in p.anchors if title and ('POUM' in title.upper() or 'DOCUMENT' in title.upper())]
        if not links:
            # The planning landing page itself remains a valid, named plan inventory.
            links = [(POUM, 'Documentació vigent del Pla d’Ordenació Urbanística Municipal (POUM)')]
        url = POUM
        return [{'id': 'cercs-plan-' + hashlib.sha256(url.encode()).hexdigest()[:16],
                 'municipio': 'Cercs', 'codigo_ine': '08268', 'titulo': links[0][1],
                 'tipo': 'POUM', 'fase': 'vigent', 'fecha': None, 'fecha_publicacion': None,
                 'url': POUM, 'url_documento': url, 'source': 'ayuntamiento',
                 'origen': 'planejament_municipal', 'publication_ready': False,
                 'geometry_status': 'No verified project geometry available'}]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        with urlopen(Request(POUM, headers={'User-Agent': USER_AGENT}), timeout=30) as response:
            source = response.read(2_000_001).decode(response.headers.get_content_charset() or 'utf-8', errors='replace')
        rows = self.parse_projects(source)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        return {'status': 'ok', 'rows': len(rows), 'source': POUM, 'publication_ready': False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No verified public licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
