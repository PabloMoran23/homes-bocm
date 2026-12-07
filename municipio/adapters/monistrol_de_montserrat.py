"""Official AOC e-Tauler reader for Monistrol de Montserrat."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = 'https://tauler.seu.cat/inici.do?idens=812710007'

class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.parts=[]
    def handle_data(self, data): self.parts.append(data)

def _get(url):
    with urlopen(Request(url, headers={'User-Agent':'homes-municipio-monistrol/1.0'}), timeout=30) as r:
        return json.loads(r.read(3_000_000).decode('utf-8'))

def parse_page(data: dict[str, Any], source: str) -> list[dict[str, Any]]:
    out=[]
    for item in data.get('edictes', []):
        ed_id=str(item.get('id_edicte') or '')
        if not ed_id: continue
        def date(v):
            if not v: return None
            try: return datetime.fromisoformat(str(v).replace('Z','+00:00')).date().isoformat()
            except ValueError: return None
        refs=[]
        for doc in (item.get('referencies') or [])+(item.get('adjunts') or []):
            if doc.get('url'): refs.append({'url':doc['url'],'descripcion':doc.get('descripcio')})
        out.append({'id':'aoc-monistrol-'+hashlib.sha256(ed_id.encode()).hexdigest()[:20],
          'fuente':'aoc_e-tauler','sede':'tauler.seu-e.cat','documento_id':ed_id,
          'url':'https://tauler.seu-e.cat/detall?idEns=812710007&idEdicte='+ed_id,
          'titulo':item.get('titol'),'descripcion':item.get('descripcio'),
          'fecha_publicacion':date(item.get('data_publicacio')),
          'fecha_fin':date(item.get('data_retirada')),
          'categoria':item.get('classificacions'),'procedimiento':item.get('procediment') or item.get('expedient'),
          'expediente':item.get('expedient'),'adjuntos':refs})
    return out

class MonistrolDeMontserratAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://www.monistroldemontserrat.cat')
    def read_anuncios(self, board_url: str) -> BoardResult:
        p=urlparse(board_url); q=parse_qs(p.query); ens=(q.get('idens') or q.get('idEns') or ['812710007'])[0]
        # AOC's legacy tauler.seu.cat link redirects to its current API host.
        api='https://tauler.seu-e.cat/api/edictes'
        rows=[]; visited=set(); page_count=0; truncated=False
        # state=1 is current exposure; state=2 is the e-Tauler's public archive.
        for state in ('1','2'):
            page=0
            while True:
                if (state,page) in visited: truncated=True; break
                visited.add((state,page))
                query=urlencode({'page':page,'size':25,'sort':'dataPublicacioEfectiva,desc','ens':ens,'locale':'ca'})
                req=Request(f'{api}?{query}',data=json.dumps({'conceptes':[],'cerca':'','destacat':None,'state':state}).encode(),headers={'User-Agent':'homes-municipio-monistrol/1.0','Content-Type':'application/json'})
                try:
                    with urlopen(req,timeout=30) as r: data=json.loads(r.read(3_000_000).decode('utf-8'))
                except Exception:
                    truncated=True; break
                batch=parse_page(data,board_url); rows.extend(batch); page_count+=1
                total=int(data.get('totalPages') or 0)
                if page+1>=total: break
                page+=1
        dedup={r['id']:r for r in rows}
        return BoardResult(board_url, list(dedup.values()), max(0,page_count-2), truncated)
    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True,exist_ok=True); out_jsonl.write_text('',encoding='utf-8'); return {'status':'disabled','rows':0}
    def update_licencias(self,out_jsonl,state_path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self,out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True,exist_ok=True); out_jsonl.write_text('',encoding='utf-8'); return {'status':'disabled','rows':0}
    def update_proyectos(self,out_jsonl,state_path): return self.backfill_proyectos(out_jsonl)
