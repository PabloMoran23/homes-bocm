"""Capture the municipal BOP notice mirror maintained by Cornellà del Terri."""
from __future__ import annotations

import hashlib
import re
from html import unescape
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SOURCE = "https://cornelladelterri.cat/seu-electronica/edictes-bop/"
BOARD = "https://seu-e.cat/ca/web/cornelladelterri/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
_META = re.compile(r"Exercici:\s*(\d{4})\s+Bop:\s*([\d-]+)\s+Edicte:\s*(\d+)", re.I)


def parse_page(document: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse all linked municipal notices and an explicitly exposed next page."""
    soup = BeautifulSoup(document, "html.parser")
    records = {}
    for block in soup.select(".hungryfeed_item"):
        description = block.select_one(".hungryfeed_item_description")
        link = block.select_one("a[href]")
        if not description or not link:
            continue
        detail = " ".join(description.get_text(" ", strip=True).split())
        title = " ".join(link.get_text(" ", strip=True).split())
        url = urljoin(page_url, unescape(link.get("href", "")))
        if not title or urlparse(url).scheme not in ("http", "https"):
            continue
        meta = _META.search(detail)
        if meta:
            year, issue, document = meta.groups()
            identity = f"{year}-{issue}-{document}"
        else:
            identity = hashlib.sha256(url.encode()).hexdigest()
        rec_id = "cornella-del-terri-bop-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        records.setdefault(rec_id, {
            "id": rec_id, "fuente": "cornella_del_terri_bop", "url": url,
            "source_url": page_url, "titulo": title, "descripcion": detail,
            "expediente": meta.group(3) if meta else None,
            "categoria": None, "procedimiento": None,
            "fecha_publicacion": None, "fecha_fin": None,
            "adjuntos": [{"url": url, "titulo": title}],
            "bop_ejercicio": meta.group(1) if meta else None,
            "bop_numero": meta.group(2) if meta else None,
        })
    next_url = None
    for a in soup.select('a[rel="next"], .nav-links a.next, a.next, a[aria-label*=iguiente]'):
        href = a.get("href")
        if href:
            next_url = urljoin(page_url, href)
            break
    return list(records.values()), next_url


class CornellaDelTerriAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl):
        from pathlib import Path
        p = Path(out_jsonl); p.parent.mkdir(parents=True, exist_ok=True); p.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        from pathlib import Path
        p = Path(out_jsonl); p.parent.mkdir(parents=True, exist_ok=True); p.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified planning inventory"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-cornella-del-terri/1.0")})
        queue, seen, by_id = [board_url], set(), {}
        failed = False
        while queue and len(seen) < 100:
            url = queue.pop(0)
            if url in seen:
                failed = True
                break
            seen.add(url)
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                rows, next_url = parse_page(response.text, response.url)
                if not rows and url == board_url:
                    raise ValueError("La lista oficial no contiene avisos reconocibles")
                for row in rows:
                    by_id.setdefault(row["id"], row)
                if next_url:
                    if urlparse(next_url).hostname != urlparse(board_url).hostname:
                        failed = True
                        break
                    queue.append(next_url)
            except Exception:
                failed = True
                break
        # e-Seu links to the electronic board, but its anonymous HTML exposes only
        # explanatory copy; the municipality's BOP mirror is a separate official list.
        # Do not claim a complete capture of that inaccessible live board.
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, len(seen)-1), truncated=bool(queue or failed or by_id))
