from __future__ import annotations
import hashlib
import json
import re
import time
from datetime import date
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, quote
from http.cookiejar import CookieJar
from urllib.request import Request, urlopen, build_opener, HTTPCookieProcessor
from municipio.adapters.portal import AyuntamientoAdapter

def clean(value):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', value)).split())

SOURCE = 'https://albolote.org/wp-json/wp/v2/posts?search=obras&per_page=100'
SEARCH = 'https://albolote.org/?s=obras'
UA = 'homes-municipal-research/1.0'
MAX_SEARCH_PAGES = 40
NAME = 'Albolote'
INE = '18003'
SLUG = 'albolote'

def record(title, key, **extra):
    return dict(id=SLUG+'-proy-'+hashlib.sha256(key.encode()).hexdigest()[:14],
                municipio=NAME, codigo_ine=INE, titulo=title, tipo='planeamiento',
                fecha=None, fecha_aprob=None, fecha_publicacion=None, url=SOURCE,
                source='ayuntamiento', lat=None, lon=None, geometry=None,
                publication_ready=False, **extra)


def parse_projects(data):
    rows=[]
    for item in data:
        title=clean(item.get('title',{}).get('rendered',''))
        if not re.search(r'\bobras?\b',title,re.I) or not re.search(r'(asfalt|ampliaci|centro de salud|campo de f[uú]tbol|puente|reforma|carril bici|pabell[oó]n|construcci|remodel|rehabilit|urbaniz|instituto|colegio)',title,re.I):
            continue
        url=item.get('link','')
        if not url.startswith('https://albolote.org/'):
            continue
        row=record(title,str(item['id']),descripcion=clean(item.get('content',{}).get('rendered','')),origen='noticia_municipal_obra')
        row['url']=url
        row['tipo']='obra pública'
        value=item.get('date','')[:10]
        row['fecha_publicacion']=date.fromisoformat(value).isoformat() if value else None
        rows.append(row)
    return rows

RE_SEARCH_PAGE = re.compile(r'/page/(\d+)/\?s=obras')
RE_ARTICLE = re.compile(
    r'<article id="post-(\d+)"[\s\S]*?<h2[^>]*>\s*<a href="(https://albolote\.org/[^"]+)"[^>]*>([\s\S]*?)</a>([\s\S]*?)</article>',
    re.I,
)
RE_PUBLISHED = re.compile(r'datetime="(\d{4}-\d{2}-\d{2})')

def search_page_count(html):
    nums = [int(n) for n in RE_SEARCH_PAGE.findall(html or '')]
    return max(nums) if nums else 1

def posts_from_search_html(html):
    items = []
    for pid, link, title, rest in RE_ARTICLE.findall(html or ''):
        published = RE_PUBLISHED.search(rest)
        items.append({
            'id': int(pid),
            'link': link,
            'title': {'rendered': clean(title)},
            'date': published.group(1) + 'T00:00:00' if published else '',
            'content': {'rendered': clean(rest)},
        })
    return items

def _read(url):
    req = Request(url, headers={'User-Agent': UA})
    with urlopen(req, timeout=25) as response:
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError('search page exceeds size bound')
        return raw.decode('utf-8', 'replace')

def _rows_from_wp():
    rows = []
    page = 1
    total = 1
    while page <= total:
        req = Request(SOURCE + '&page=' + str(page), headers={'User-Agent': UA})
        try:
            with urlopen(req, timeout=25) as response:
                total = int(response.headers.get('X-WP-TotalPages', '1'))
                if total > 10:
                    raise ValueError('WP coverage exceeds 10-page safety bound')
                raw = response.read(6_000_001)
                if len(raw) > 6_000_000:
                    raise ValueError('WP response exceeds size bound')
                rows.extend(parse_projects(json.loads(raw)))
        except HTTPError as exc:
            if exc.code == 429:
                return None
            raise
        page += 1
    return rows

def _rows_from_search():
    first = _read(SEARCH)
    pages = search_page_count(first)
    if pages > MAX_SEARCH_PAGES:
        raise ValueError('search coverage exceeds 40-page safety bound')
    items = posts_from_search_html(first)
    for page in range(2, pages + 1):
        time.sleep(0.2)
        items.extend(posts_from_search_html(_read(f'https://albolote.org/page/{page}/?s=obras')))
    return parse_projects(items)

class AlboloteAyuntamientoAdapter(AyuntamientoAdapter):
    parse_projects = staticmethod(parse_projects)

    def backfill_proyectos(self, out_jsonl: Path):
        source = SOURCE
        rows = _rows_from_wp()
        if rows is None:
            source = SEARCH
            rows = _rows_from_search()
        rows=list({r['id']:r for r in rows}.values())
        if not rows:
            raise ValueError('No verified projects; source structure may have changed')
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8')
        return {'status':'ok','rows':len(rows),'source':source,'publication_ready':False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status':'disabled','rows':0,'reason':'No verified granted licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
