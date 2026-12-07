"""Public notice board reader for the Mendigorria Sedipualba e-office."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
import json
import requests
from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://sedeelectronica.mendigorria.es/tablondeanuncios/'
BASE = 'https://sedeelectronica.mendigorria.es/'
UA = 'homes-municipio-mendigorria/1.0'
_DATE = re.compile(r'(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)')


def _iso(value):
    m = _DATE.search(value or '')
    if not m: return None
    try: return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError: return None


def parse_list(html, board_url=BOARD):
    soup = BeautifulSoup(html, 'html.parser')
    rows = []
    for tr in soup.select('tr.clickable'):
        a = tr.select_one('a[href*="anuncio.aspx?id="]')
        if not a: continue
        detail = urljoin(board_url, a['href'])
        if urlparse(detail).hostname != urlparse(BOARD).hostname: continue
        img = a.select_one('img[alt]')
        title = (img.get('alt','').strip() if img else '')
        if not title:
            title = (a.get('title') or a.get('aria-label') or '').strip()
        if not title:
            title = tr.get_text(' ', strip=True)
            title = re.sub(r'^\d{1,2}/\d{1,2}/\d{4}(?:\s*-\s*\d{1,2}/\d{1,2}/\d{4})?\s*', '', title)
        cells = tr.find_all('td')
        dates = _DATE.findall(cells[1].get_text(' ', strip=True)) if len(cells)>1 else []
        start = _iso('/'.join(dates[0])) if dates else None
        end = _iso('/'.join(dates[1])) if len(dates)>1 else None
        notice_id = re.search(r'[?&]id=(\d+)', detail).group(1)
        rows.append({'id': f'mendigorria-sedipualba-{notice_id}', 'fuente':'sedipualba',
                     'sede':'sedeelectronica.mendigorria.es', 'documento_id':notice_id,
                     'url':detail, 'titulo':title, 'fecha_publicacion':start, 'fecha_fin':end,
                     'categoria':None, 'procedimiento':None, 'descripcion':None, 'adjuntos':[]})
    return rows


def _detail(row, html):
    soup=BeautifulSoup(html,'html.parser')
    content=soup.select_one('.contenido-conmenu') or soup
    text=content.get_text(' ',strip=True)
    m=re.search(r'Expuesto actualmente desde el día\s*(\d{1,2}/\d{1,2}/\d{4})',text,re.I)
    if m: row['fecha_publicacion']=_iso(m.group(1))
    # The detail page exposes document links; keep only public HTTP(S) URLs.
    links=[]
    for a in content.select('a[href]'):
        target=urljoin(row['url'],a['href'])
        if target.startswith(('https://','http://')) and '/tablondeanuncios/documento.aspx' in target:
            links.append({'titulo':a.get_text(' ',strip=True) or a.get('title') or 'Documento', 'url':target})
    row['adjuntos']=list({x['url']:x for x in links}.values())
    if not row.get('descripcion'):
        row['descripcion']=text[:2000] or None
    return row


class MendigorriaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url):
        session=requests.Session(); session.headers.update({'User-Agent':UA})
        first=session.get(board_url,timeout=30); first.raise_for_status()
        if urlparse(first.url).hostname != urlparse(BOARD).hostname: raise ValueError('Unexpected notice-board redirect')
        rows=parse_list(first.text,first.url)
        if not rows: raise ValueError('Official notice board returned no recognizable notices')
        # The public archive has a single exposed list; detect pagination controls and follow them.
        urls=[]; soup=BeautifulSoup(first.text,'html.parser')
        for a in soup.select('a[href]'):
            label=(a.get_text(' ',strip=True)+' '+a.get('title','')).lower()
            if any(k in label for k in ('siguiente','next','»','más anuncios')):
                u=urljoin(first.url,a['href'])
                if u not in urls and u != first.url: urls.append(u)
        seen={first.url}; truncated=False; byid={r['id']:r for r in rows}; clicks=0
        while urls and clicks<100:
            u=urls.pop(0)
            if u in seen: continue
            seen.add(u); clicks+=1
            try:
                resp=session.get(u,timeout=30); resp.raise_for_status()
                if urlparse(resp.url).hostname != urlparse(BOARD).hostname: raise ValueError('Unexpected pagination redirect')
                page=parse_list(resp.text,resp.url)
                if not page: truncated=True; continue
                for r in page: byid.setdefault(r['id'],r)
                ps=BeautifulSoup(resp.text,'html.parser')
                for a in ps.select('a[href]'):
                    label=(a.get_text(' ',strip=True)+' '+a.get('title','')).lower()
                    if any(k in label for k in ('siguiente','next','»','más anuncios')):
                        nxt=urljoin(resp.url,a['href'])
                        if nxt not in seen and nxt not in urls: urls.append(nxt)
            except Exception: truncated=True
        if urls: truncated=True
        for row in byid.values():
            try:
                d=session.get(row['url'],timeout=30); d.raise_for_status()
                if urlparse(d.url).hostname != urlparse(BOARD).hostname: raise ValueError('Unexpected detail redirect')
                _detail(row,d.text)
            except Exception: truncated=True
        return BoardResult(board_url=board_url, anuncios=list(byid.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path, rows):
        p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8')
        return {'count':len(rows),'written':len(rows)}
    def backfill_proyectos(self,out_jsonl): return self._write(out_jsonl,[])
    def update_proyectos(self,out_jsonl,state_path): return self.backfill_proyectos(out_jsonl)
    def backfill_licencias(self,out_jsonl): return self._write(out_jsonl,[])
    def update_licencias(self,out_jsonl,state_path): return self.backfill_licencias(out_jsonl)
