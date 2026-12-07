"""Public Sedipualba notice board for Montealegre del Castillo."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlencode
from urllib.request import Request, build_opener, HTTPCookieProcessor
from http.cookiejar import CookieJar

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://montealegredelcastillo.sedipualba.es/tablondeanuncios/default.aspx"
RSS = "https://montealegredelcastillo.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
POM = "https://montealegredelcastillo.es/wp-content/uploads/2024/03/BOP-130-15-P-2-POM-MONTELAGRE.pdf"


def _iso(value: str) -> str | None:
    m = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value)
    if not m: return None
    try: return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError: return None


class _ListParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.rows=[]; self.opts=[]; self.row=None; self.cell=None; self.select=False; self.in_link=False
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag == 'select' and a.get('name','').endswith('ddlPaginaAnuncios'): self.select=True
        if tag == 'option' and self.select: self.opts.append(a.get('value',''))
        if tag == 'tr' and 'click-to-seleccionar' in a.get('class',''): self.row={'url':None,'date':'','title':''}
        if self.row is not None and tag == 'a':
            self.in_link=True
            if 'anuncio.aspx?id=' in a.get('href',''): self.row['url']=a['href']
        if self.row is not None and tag == 'span' and 'lblFecha' in a.get('id',''): self.cell='date'
    def handle_data(self, data):
        if self.row is not None:
            if self.cell: self.row[self.cell]+=data
            elif data.strip() and not self.in_link and not self.row['title']: self.row['title']=data.strip()
    def handle_endtag(self, tag):
        if tag=='span': self.cell=None
        if tag=='a': self.in_link=False
        if tag=='tr' and self.row is not None:
            self.row['title']=' '.join(self.row['title'].split()); self.row['date']=' '.join(self.row['date'].split())
            if self.row['url'] and self.row['title']: self.rows.append(self.row)
            self.row=None
        if tag=='select': self.select=False


def parse_list(html: str, board_url: str = BOARD) -> tuple[list[dict[str, Any]], list[str]]:
    p=_ListParser(); p.feed(html)
    rows=[]
    for r in p.rows:
        dates=[_iso(x) for x in re.findall(r'\d{1,2}/\d{1,2}/\d{4}',r['date'])]
        url=urljoin(board_url,r['url'])
        ident=re.search(r'[?&]id=(\d+)',url)
        rows.append({'id':'sedipualba-montealegre-'+(ident.group(1) if ident else hashlib.sha256(url.encode()).hexdigest()[:20]),
          'fuente':'sedipualba','sede':'montealegredelcastillo.sedipualba.es','documento_id':ident.group(1) if ident else None,
          'url':url,'url_fuente':url,'titulo':r['title'],'fecha_publicacion':dates[0] if dates else None,
          'fecha_fin':dates[1] if len(dates)>1 else None})
    return rows,p.opts


def _detail(html: str, detail_url: str) -> dict[str, Any]:
    # Keep all official attachment links, regardless of type or subject.
    class Links(HTMLParser):
        def __init__(self): super().__init__(); self.links=[]
        def handle_starttag(self,t,a):
            d=dict(a); h=d.get('href','')
            if h and ('.pdf' in h.lower() or 'documento' in h.lower() or 'archivo' in h.lower()): self.links.append(urljoin(detail_url,h))
    p=Links(); p.feed(html)
    return {'adjuntos':list(dict.fromkeys(p.links))}


class MontealegreDelCastilloAdapter(AyuntamientoAdapter):
    def __init__(self,slug,config=None,base_url=''):
        super().__init__(slug,config,base_url or 'https://montealegredelcastillo.es')

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener=build_opener(HTTPCookieProcessor(CookieJar()))
        def fetch(url, data=None):
            req=Request(url,data=data,headers={'User-Agent':'homes-municipio-montealegre/1.0','Content-Type':'application/x-www-form-urlencoded'})
            with opener.open(req,timeout=45) as r: return r.read(2_000_001).decode(r.headers.get_content_charset() or 'utf-8','replace')
        seen={}; clicks=0; truncated=False
        def add(source):
            for item in source: seen.setdefault(item['id'],item)
        # Current notices and the board's explicit public archive are separate
        # list views. Both use the same ASP.NET numbered-page selector.
        for list_url in (board_url, board_url + ('&' if '?' in board_url else '?') + 'pub=false'):
            try: first=fetch(list_url)
            except Exception: truncated=True; continue
            if len(first)>2_000_000: truncated=True; continue
            rows,options=parse_list(first,list_url)
            if not rows or not options: truncated=True; continue
            add(rows); h=None
            # ASP.NET WebForms exposes numbered pages through a select postback.
            if len(options)>1:
                from html.parser import HTMLParser
                class Hidden(HTMLParser):
                    def __init__(self): super().__init__(); self.values={}
                    def handle_starttag(self,t,a):
                        d=dict(a)
                        if t=='input' and d.get('type')=='hidden' and d.get('name'): self.values[d['name']]=d.get('value','')
                h=Hidden(); h.feed(first)
                for page in range(1,len(options)):
                    form=dict(h.values); form.update({'__EVENTTARGET':'ctl00$ctl00$cphM$cph$ddlPaginaAnuncios','__EVENTARGUMENT':'','ctl00$ctl00$cphM$cph$ddlPaginaAnuncios':str(page)})
                    try: body=fetch(list_url,urlencode(form).encode()); clicks+=1
                    except Exception: truncated=True; break
                    next_rows,_=parse_list(body,list_url)
                    if not next_rows or not any(x['id'] not in seen for x in next_rows):
                        # The current list can overlap the archive, so a page
                        # is valid when its entries already came from another view.
                        if next_rows: continue
                        truncated=True; break
                    add(next_rows); h=Hidden(); h.feed(body)
        # RSS is an additional official mirror/list. It can expose items not
        # currently visible in the HTML lists, so include its union as well.
        try:
            rss=fetch(RSS); root=ET.fromstring(rss)
            for item in root.findall('.//item'):
                link=(item.findtext('link') or '').strip(); title=(item.findtext('title') or '').strip()
                pub=(item.findtext('pubDate') or '').strip()
                if link and title:
                    ident=re.search(r'[?&]id=(\d+)',link); published=None
                    if pub:
                        from email.utils import parsedate_to_datetime
                        try: published=parsedate_to_datetime(pub).date().isoformat()
                        except (TypeError,ValueError): pass
                    url=urljoin(RSS,link); key=ident.group(1) if ident else hashlib.sha256(url.encode()).hexdigest()[:20]
                    add([{'id':'sedipualba-montealegre-'+key,'fuente':'sedipualba','sede':'montealegredelcastillo.sedipualba.es','documento_id':ident.group(1) if ident else None,'url':url,'url_fuente':url,'titulo':title,'fecha_publicacion':published,'fecha_fin':None}])
        except Exception: truncated=True
        # Read detail pages concurrently; each is a public, read-only view.
        def enrich(item):
            try: return item['id'],_detail(fetch(item['url']),item['url']),False
            except Exception: return item['id'],{'adjuntos':[]},True
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures=[pool.submit(enrich,item) for item in seen.values()]
            for future in as_completed(futures):
                key,details,failed=future.result(); seen[key].update(details); truncated = truncated or failed
        return BoardResult(board_url=board_url,anuncios=list(seen.values()),clicks=clicks,truncated=truncated)

    def backfill_proyectos(self,out_jsonl:Path)->dict[str,Any]:
        out_jsonl.parent.mkdir(parents=True,exist_ok=True)
        row={'id':'montealegre-pom-2015','municipio':'Montealegre del Castillo','codigo_ine':'02051','titulo':'Plan de Ordenación Municipal de Montealegre del Castillo','tipo':'POM','fase':'aprobado','fecha':None,'fecha_publicacion':None,'fecha_aprob':None,'url':POM,'url_documento':POM,'source':'ayuntamiento','lat':None,'lon':None,'geometry':None,'publication_ready':False,'geometry_status':'No verified spatial geometry available'}
        out_jsonl.write_text(json.dumps(row,ensure_ascii=False)+'\n',encoding='utf-8'); return {'status':'ok','rows':1,'source':POM,'publication_ready':False}
    def update_proyectos(self,out_jsonl,state_path): return self.backfill_proyectos(out_jsonl)
    def backfill_licencias(self,out_jsonl):
        out_jsonl.parent.mkdir(parents=True,exist_ok=True); out_jsonl.write_text('',encoding='utf-8'); return {'status':'disabled','rows':0}
    def update_licencias(self,out_jsonl,state_path): return self.backfill_licencias(out_jsonl)
