"""Public notices from Simat's Sedipualba board and its official archive mirror."""
from __future__ import annotations

import hashlib
import html
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://simatdelavalldigna.sede.dival.es/tablondeanuncios/"
ARCHIVE = "https://simat.portal-transparencia.com/tauler/?lang=es"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(s: str) -> str | None:
    m = _DATE.search(s)
    if not m: return None
    try: return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError: return None


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.rows=[]; self.row=None; self.cell=None; self.link=None
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="tr": self.row={"cells":[],"links":[]}
        elif self.row is not None and tag in ("td","th"): self.cell=[]
        elif self.row is not None and tag=="a" and a.get("href"): self.link=[a["href"],[],a.get("title","")]
        elif self.row is not None and tag=="img" and a.get("alt") and self.link is not None: self.link[2]=a["alt"]
    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)
        if self.link is not None: self.link[1].append(data)
    def handle_endtag(self, tag):
        if tag=="a" and self.link is not None:
            self.row["links"].append((self.link[0]," ".join("".join(self.link[1]).split()) or self.link[2])); self.link=None
        elif tag in ("td","th") and self.cell is not None:
            self.row["cells"].append(" ".join("".join(self.cell).split())); self.cell=None
        elif tag=="tr" and self.row is not None:
            self.rows.append(self.row); self.row=None


def parse_board(page: str, source: str = BOARD) -> list[dict[str, Any]]:
    p=_Rows(); p.feed(page); out=[]
    for row in p.rows:
        link=next(((u,t) for u,t in row["links"] if "anuncio.aspx?id=" in u or "documento.aspx?id=" in u),None)
        if not link: continue
        url,title=link; title=title or next((c for c in reversed(row["cells"]) if c and not _DATE.search(c)),"")
        dates=[_iso(m.group(0)) for c in row["cells"] for m in _DATE.finditer(c)]
        identity=re.search(r"id=(\d+)",url)
        out.append({"id":"simat-anuncio-"+(identity.group(1) if identity else hashlib.sha256(url.encode()).hexdigest()[:20]),"fuente_url":source,"url":url,"titulo":html.unescape(title),"fecha_publicacion":dates[0] if dates else None,"fecha_fin":dates[1] if len(dates)>1 else None})
    return out


class SimatDeLaValldignaAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.simat.org")
    def read_anuncios(self, board_url: str) -> BoardResult:
        # Sedipualba's public listing is a single unfiltered page. The official
        # transparency portal preserves expired notices and exposes the archive.
        sources=[board_url, ARCHIVE]; all_rows={}; truncated=False; visited=0
        for source in sources:
            req=Request(source,headers={"User-Agent":"homes-municipio-simat/1.0"})
            try:
                with urlopen(req,timeout=35) as response:
                    body=response.read(5_000_001)
                    if len(body)>5_000_000: truncated=True
                    page=body[:5_000_000].decode(response.headers.get_content_charset() or "utf-8","replace")
                visited+=1
                rows=parse_board(page,source)
                if not rows: truncated=True
                for row in rows: all_rows.setdefault(row["id"],row)
            except Exception:
                truncated=True
        return BoardResult(board_url=board_url,anuncios=list(all_rows.values()),clicks=visited,truncated=truncated)
    def backfill_licencias(self, out_jsonl: Path): return {"status":"disabled","rows":0}
    def update_licencias(self, out_jsonl: Path,state_path: Path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path): return {"status":"disabled","rows":0,"reason":"No verified machine-readable municipal planning register; planning documents remain accessible through the official transparency portal."}
    def update_proyectos(self,out_jsonl:Path,state_path:Path): return self.backfill_proyectos(out_jsonl)
