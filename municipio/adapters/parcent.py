"""Public municipal edict archive reader for Parcent."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ARCHIVE = 'https://www.parcent.es/category/edicto/'
HOST = 'www.parcent.es'
MONTHS = {'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4, 'mayo': 5,
          'junio': 6, 'julio': 7, 'agosto': 8, 'septiembre': 9,
          'octubre': 10, 'noviembre': 11, 'diciembre': 12}
DATE = re.compile(r'^(?:(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})|(\w+)\s+(\d{1,2}),\s*(\d{4}))$', re.I)


def _iso(value: str) -> str | None:
    match = DATE.match(value.strip())
    if not match:
        return None
    day, month, year = (match[1], match[2], match[3]) if match[1] else (match[5], match[4], match[6])
    if month.lower() not in MONTHS:
        return None
    try:
        return date(int(year), MONTHS[month.lower()], int(day)).isoformat()
    except ValueError:
        return None


def parse_archive(page: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(page, 'html.parser')
    articles = soup.select('article.elementor-post')
    rows = {}
    for article in articles:
        link = article.select_one('.elementor-post__title a[href]')
        if not link:
            continue
        url = urljoin(page_url, link['href']).split('#', 1)[0]
        parsed = urlparse(url)
        if parsed.scheme != 'https' or parsed.hostname != HOST:
            continue
        title = link.get_text(' ', strip=True)
        date_el = article.select_one('.elementor-post-date')
        date_text = date_el.get_text(' ', strip=True) if date_el else ''
        excerpt_el = article.select_one('.elementor-post__excerpt')
        description = excerpt_el.get_text(' ', strip=True) if excerpt_el else ''
        post_id = re.search(r'\bpost-(\d+)\b', ' '.join(article.get('class', [])))
        stable = post_id.group(1) if post_id else url
        rid = 'parcent-edicto-' + hashlib.sha256(stable.encode()).hexdigest()[:20]
        categories = [c.removeprefix('category-') for c in article.get('class', []) if c.startswith('category-')]
        rows[rid] = {'id': rid, 'fuente': 'parcent_edicto', 'url': url,
                     'fuente_url': page_url, 'titulo': title,
                     'fecha_publicacion': _iso(date_text), 'fecha_texto': date_text or None,
                     'descripcion': description or None,
                     'categoria': ', '.join(categories) or 'Edicto (archivo municipal)',
                     'adjuntos': []}
    next_link = None
    for link in soup.select('.elementor-pagination a[href], a.next[href]'):
        if 'siguiente' in link.get_text(' ', strip=True).lower() or '»' in link.get_text(' ', strip=True):
            next_link = urljoin(page_url, link['href'])
            break
    if not articles:
        # A non-200 or empty page is not evidence that the official archive ended.
        raise ValueError(f'No notice archive entries found at {page_url}')
    return list(rows.values()), next_link


def parse_detail(page: str, url: str) -> tuple[str | None, list[dict]]:
    soup = BeautifulSoup(page, 'html.parser')
    title = soup.select_one('article h1, .entry-title')
    description = soup.select_one('article .entry-content')
    attachments = []
    for link in (description or soup).select('a[href]'):
        target = urljoin(url, link['href'])
        parsed = urlparse(target)
        if parsed.scheme == 'https' and parsed.hostname == HOST and re.search(r'\.(pdf|docx?|xlsx?|odt|zip)(?:$|\?)', target, re.I):
            attachments.append({'titulo': link.get_text(' ', strip=True) or target.rsplit('/', 1)[-1], 'url': target})
    return (title.get_text(' ', strip=True) if title else None), attachments


class ParcentAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug='parcent', config=None, base_url='https://www.parcent.es'):
        super().__init__(slug, config, base_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({'User-Agent': 'homes-municipio-parcent/1.0'})
        current = board_url
        visited: set[str] = set()
        by_id = {}
        truncated = False
        while current:
            if current in visited:
                truncated = True
                break
            visited.add(current)
            try:
                response = session.get(current, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    raise ValueError('Unexpected archive redirect')
                rows, next_url = parse_archive(response.text, response.url)
                for row in rows:
                    try:
                        detail = session.get(row['url'], timeout=30)
                        detail.raise_for_status()
                        detail_title, attachments = parse_detail(detail.text, detail.url)
                        row['adjuntos'] = attachments
                        if detail_title:
                            row['titulo'] = detail_title
                    except requests.RequestException:
                        truncated = True
                    by_id.setdefault(row['id'], row)
                if next_url and urlparse(next_url).hostname != HOST:
                    truncated = True
                    break
                current = next_url
            except (requests.RequestException, ValueError):
                truncated = True
                break
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=max(0, len(visited) - 1), truncated=truncated)

    @staticmethod
    def _empty(path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': 'No reliable machine-readable planning-project feed verified'}

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
