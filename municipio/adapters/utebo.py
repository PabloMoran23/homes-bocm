from __future__ import annotations
import hashlib
import json
import re
from datetime import date
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, quote
from http.cookiejar import CookieJar
from urllib.request import Request, urlopen, build_opener, HTTPCookieProcessor
from municipio.adapters.portal import AyuntamientoAdapter

def clean(value):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', value)).split())

# La ficha de transparencia ya no enlaza el PDF. El documento sigue en la página del PGOU.
PAGES = (
    'https://www.utebo.es/plan-general-de-ordenacion-urbana',
    'https://www.utebo.es/planes-de-ordenacion-urbana-y-convenios-urbanisticos',
)
SOURCE = PAGES[0]
NAME = 'Utebo'
INE = '50272'
SLUG = 'utebo'

def record(title, key, page, **extra):
    return dict(id=SLUG+'-proy-'+hashlib.sha256(key.encode()).hexdigest()[:14],
                municipio=NAME, codigo_ine=INE, titulo=title, tipo='planeamiento',
                fecha=None, fecha_aprob=None, fecha_publicacion=None, url=page,
                source='ayuntamiento', lat=None, lon=None, geometry=None,
                publication_ready=False, **extra)

def _is_pgou_pdf(title, url):
    path = url.lower().split('?', 1)[0]
    if not path.endswith('.pdf'):
        return False
    label = title.lower()
    return (
        'plan general de ordenación urbana' in label
        or 'plan general de ordenacion urbana' in label
        or 'pgou' in path
    )

def parse_projects(html, page=SOURCE):
    from bs4 import BeautifulSoup
    rows = []
    seen = set()
    for a in BeautifulSoup(html, 'html.parser').select('a[href]'):
        title = a.get_text(' ', strip=True)
        url = urljoin(page, a['href'])
        if not _is_pgou_pdf(title, url) or url in seen:
            continue
        seen.add(url)
        rows.append(record('Plan General de Ordenación Urbana de Utebo — normas y modificaciones publicadas', url, page,
            documentos=[{'titulo':title or 'Plan General de Ordenación Urbana', 'url':url}], coverage='Published PGOU consultation compilation; not a complete current amendments register'))
    return rows

class UteboAyuntamientoAdapter(AyuntamientoAdapter):
    parse_projects = staticmethod(parse_projects)

    def _load_page(self, page: str) -> str:
        req = Request(quote(page, safe=':/?=&%'), headers={'User-Agent': 'homes-municipal-research/1.0'})
        with build_opener(HTTPCookieProcessor(CookieJar())).open(req, timeout=30) as response:
            raw = response.read(3_000_001)
            if len(raw) > 3_000_000:
                raise ValueError('Municipal response too large')
            return raw.decode(response.headers.get_content_charset() or 'utf-8')

    def backfill_proyectos(self, out_jsonl: Path):
        rows = []
        seen = set()
        loaded = []
        last_error = None
        for page in PAGES:
            try:
                html = self._load_page(page)
            except Exception as exc:
                last_error = exc
                continue
            loaded.append(page)
            for row in parse_projects(html, page):
                if row['id'] in seen:
                    continue
                seen.add(row['id'])
                rows.append(row)
        if not rows:
            if not loaded and last_error is not None:
                raise last_error
            raise ValueError('No verified projects; source structure may have changed')
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8')
        return {'status':'ok','rows':len(rows),'source':loaded[0],'pages':loaded,'publication_ready':False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'status':'disabled','rows':0,'reason':'No verified granted licence register'}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
