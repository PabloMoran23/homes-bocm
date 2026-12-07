"""Read Sariego's public electronic notice board and current official plan."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse, parse_qs
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://sariego.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx'
ARCHIVE = 'https://sariego.sede.e-ayuntamiento.es/action/infopublica?method=enter'
PLAN = 'https://www54.asturias.es/rpgur/action/publico/gestionConsulta?idInstrumento=1893&method=retrieve'
UA = 'homes-municipio-sariego/1.0'

class _BoardParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.rows=[]; self.current=None; self.capture=None; self.buf=[]; self.pages=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=='tr': self.current={'url':'','dates':'','title':''}
        if tag=='a' and a.get('href'):
            href=a['href']
            if 'anuncio.aspx?id=' in href and self.current is not None: self.current['url']=href
            elif self.current is None and ('page=' in href.lower() or 'pageindex=' in href.lower()): self.pages.append(href)
        if self.current is not None and tag in ('span','td'):
            self.capture='dates' if 'lblFecha' in a.get('id','') else ('title' if tag=='td' else None); self.buf=[]
    def handle_data(self,data):
        if self.capture: self.buf.append(data)
    def handle_endtag(self,tag):
        if self.capture and tag in ('span','td'):
            value=' '.join(''.join(self.buf).split())
            if value: self.current[self.capture]=value
            self.capture=None
        if tag=='tr' and self.current is not None:
            if self.current['url']: self.rows.append(self.current)
            self.current=None

def _iso(raw):
    m=re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})',raw or '')
    if not m:return None
    try:return date(int(m[3]),int(m[2]),int(m[1])).isoformat()
    except ValueError:return None

class SariegoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self,slug,config=None,base_url=''):
        super().__init__(slug,config,base_url or 'https://www.sariego.org')
    def read_anuncios(self,board_url:str)->BoardResult:
        queue=[board_url]; seen=set(); records={}; clicks=0; truncated=False
        while queue and clicks<100:
            url=queue.pop(0)
            if url in seen: continue
            seen.add(url); req=Request(url,headers={'User-Agent':UA})
            with urlopen(req,timeout=30) as resp:
                body=resp.read(3_000_001)
                if len(body)>3_000_000: truncated=True; continue
                text=body.decode(resp.headers.get_content_charset() or 'utf-8','replace')
            clicks+=1; parser=_BoardParser(); parser.feed(text)
            if not parser.rows and 'tabl' not in text.lower() and 'infopublica' not in url: truncated=True; continue
            for row in parser.rows:
                source=urljoin(url,row['url']); ident=parse_qs(urlparse(source).query).get('id',[''])[0]
                pub, end=(row['dates'].split('-',1)+[''])[:2] if '-' in row['dates'] else (row['dates'],'')
                item={'id':'sariego-'+hashlib.sha256(source.encode()).hexdigest()[:24],'fuente':'tablon_municipal','sede':urlparse(source).netloc,'documento_id':ident or None,'url':source,'titulo':row['title'],'fecha_publicacion':_iso(pub.strip()),'fecha_fin':_iso(end.strip()),'categoria':None,'descripcion':None,'procedimiento':None,'adjuntos':[]}
                records[item['id']]=item
            for page in parser.pages:
                absolute=urljoin(url,page)
                if absolute not in seen: queue.append(absolute)
        if queue: truncated=True
        # Query legacy archive as an official dedicated board, preserving partial failure.
        if ARCHIVE not in seen:
            try:
                req=Request(ARCHIVE,headers={'User-Agent':UA})
                with urlopen(req,timeout=30) as resp:
                    body=resp.read(3_000_001)
                    text=body.decode(resp.headers.get_content_charset() or 'iso-8859-15','replace')
                p=_BoardParser(); p.feed(text)
                # Legacy OpenSIAC archive has a distinct table layout; until its
                # rows are parsed, explicitly expose the archival coverage gap.
                if 'listaPublicaciones' in text and not p.rows: truncated=True
                for row in p.rows:
                    source=urljoin(ARCHIVE,row['url']); ident=parse_qs(urlparse(source).query).get('id',[''])[0]
                    key='sariego-'+hashlib.sha256(source.encode()).hexdigest()[:24]
                    records.setdefault(key,{'id':key,'fuente':'tablon_municipal','sede':urlparse(source).netloc,'documento_id':ident or None,'url':source,'titulo':row['title'],'fecha_publicacion':_iso(row['dates']),'fecha_fin':None,'categoria':None,'descripcion':None,'procedimiento':None,'adjuntos':[]})
                clicks+=1
            except Exception: truncated=True
        return BoardResult(board_url=board_url,anuncios=list(records.values()),clicks=clicks,truncated=truncated)
    def _plan(self):
        # Verified current PGO record from the Principality's municipal planning register.
        url=PLAN
        return [{'id':'sariego-plan-1893','municipio':'Sariego','codigo_ine':'33065','titulo':'Plan General de Ordenación de Sariego - vigente','tipo':'Plan General','fase':'vigente','fecha':None,'fecha_publicacion':'2008-12-30','fecha_aprob':'2007-03-01','url':'https://www.sariego.org/urbanismo1','url_documento':url,'source':'ayuntamiento','origen':'planeamiento_municipal','expediente':'C-0620/06','descripcion':'Plan General vigente según el Registro de Planeamiento y Gestión Urbanística del Principado de Asturias. Texto refundido publicado en BOPA el 30/12/2008.','lat':None,'lon':None,'geometry':None,'publication_ready':False,'geometry_status':'El registro acredita el instrumento y su documentación, sin geometría verificada en esta captura.'}]
    def backfill_proyectos(self,out_jsonl:Path)->dict[str,Any]:
        rows=self._plan(); out_jsonl.parent.mkdir(parents=True,exist_ok=True); out_jsonl.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8'); return {'status':'ok','rows':len(rows),'source':PLAN,'publication_ready':False}
    def update_proyectos(self,out_jsonl:Path,state_path:Path)->dict[str,Any]: return self.backfill_proyectos(out_jsonl)
    def backfill_licencias(self,out_jsonl:Path)->dict[str,Any]:
        out_jsonl.parent.mkdir(parents=True,exist_ok=True); out_jsonl.write_text('',encoding='utf8'); return {'status':'disabled','rows':0}
    def update_licencias(self,out_jsonl:Path,state_path:Path)->dict[str,Any]: return self.backfill_licencias(out_jsonl)
