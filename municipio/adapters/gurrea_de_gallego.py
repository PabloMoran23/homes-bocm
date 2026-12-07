"""Public SEDIPUALB@ notice board and municipal PGOU document inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://gurreadegallego.sedipualba.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
PGOU = "https://www.xn--gurreadegllego-3gb.es/pgou-plan-general-de-ordenacion-urbana-"
UA = "homes-municipio-gurrea-de-gallego/1.0"
_PAGE_FIELD = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"


def parse_listing(page: str, url: str) -> tuple[list[dict], int]:
    soup = BeautifulSoup(page, "html.parser")
    total_pages = 1
    picker = soup.find("select", {"name": _PAGE_FIELD})
    if picker:
        total_pages = max(1, len(picker.select("option")))
    rows = []
    for tr in soup.select("tr.clickable"):
        a = tr.select_one('a[href*="anuncio.aspx?id="]')
        if not a:
            continue
        detail = urljoin(url, a["href"])
        if urlparse(detail).hostname != urlparse(BOARD).hostname:
            continue
        img = a.select_one("img[alt]")
        title = (img.get("alt", "") if img else a.get("title", "")).replace("Haga clic aquí para ver el anuncio", "").strip()
        if not title:
            # The board's title is the second non-date cell.
            cells = tr.find_all("td", recursive=False)
            title = cells[-1].get_text(" ", strip=True) if cells else ""
        title = " ".join(title.split())
        cells = tr.find_all("td", recursive=False)
        date_text = cells[1].get_text(" ", strip=True) if len(cells) > 1 else ""
        dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", date_text)
        parsed = []
        for d in dates[:2]:
            try: parsed.append(datetime.strptime(d, "%d/%m/%Y").date().isoformat())
            except ValueError: pass
        ident = re.search(r"[?&]id=(\d+)", detail)
        if not title or not ident:
            continue
        rows.append({"id": f"sedipualba-gurrea-{ident.group(1)}", "fuente": "sedipualba",
                     "documento_id": ident.group(1), "url": detail, "titulo": title,
                     "fecha_publicacion": parsed[0] if parsed else None,
                     "fecha_fin": parsed[1] if len(parsed) > 1 else None,
                     "pagina_listado": url, "categoria": None, "expediente": None,
                     "descripcion": None, "procedimiento": None, "adjuntos": []})
    return rows, total_pages


def read_board(board_url: str, *, session=None, timeout=30) -> BoardResult:
    """Capture current and all exposed archived pages using WebForms postbacks."""
    sess = session or requests.Session()
    headers = {"User-Agent": UA}
    records = {}
    pages_visited = 0
    truncated = False
    for listing_url in (board_url, ARCHIVE):
        try:
            response = sess.get(listing_url, headers=headers, timeout=timeout)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(BOARD).hostname:
                raise ValueError("unexpected redirect off municipal sede")
            page, total = response.text, 1
            index = 0
            while index < total:
                rows, exposed = parse_listing(page, listing_url)
                total = exposed
                pages_visited += 1
                for row in rows:
                    records.setdefault(row["id"], row)
                if index + 1 >= total:
                    break
                soup = BeautifulSoup(page, "html.parser")
                data = {x.get("name"): x.get("value", "") for x in soup.select("input[name]")}
                data.update({"__EVENTTARGET": _PAGE_FIELD, "__EVENTARGUMENT": "",
                             _PAGE_FIELD: str(index + 1)})
                page_response = sess.post(response.url, data=data, headers=headers, timeout=timeout)
                page_response.raise_for_status()
                if urlparse(page_response.url).hostname != urlparse(BOARD).hostname:
                    raise ValueError("unexpected pagination redirect")
                page = page_response.text
                if not BeautifulSoup(page, "html.parser").select("tr.clickable"):
                    truncated = True
                    break
                index += 1
            if truncated:
                break
        except Exception:
            truncated = True
            break
    # Detail pages expose the official attachment/document links. Keep only
    # same-sede links and retain the notice page as its citation URL.
    for row in records.values():
        try:
            detail = sess.get(row["url"], headers=headers, timeout=timeout)
            detail.raise_for_status()
            if urlparse(detail.url).hostname != urlparse(BOARD).hostname:
                raise ValueError("unexpected notice detail redirect")
            soup = BeautifulSoup(detail.text, "html.parser")
            attachments = []
            for a in soup.select('a[href*="documento.aspx"]'):
                target = urljoin(detail.url, a["href"])
                if urlparse(target).hostname != urlparse(BOARD).hostname:
                    continue
                attachments.append({"titulo": " ".join(a.get_text(" ", strip=True).split()) or "Documento del anuncio",
                                    "url": target})
            row["adjuntos"] = attachments
        except Exception:
            truncated = True
    return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages_visited-2), truncated=truncated)


class GurreaDeGallegoAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path):
        r = requests.get(PGOU, headers={"User-Agent": UA}, timeout=30); r.raise_for_status()
        if urlparse(r.url).hostname != urlparse(PGOU).hostname: raise ValueError("unexpected PGOU redirect")
        soup = BeautifulSoup(r.text, "html.parser"); docs = {}
        for a in soup.select("a[href]"):
            title = " ".join(a.get_text(" ", strip=True).split())
            url = urljoin(PGOU, a["href"])
            if urlparse(url).hostname != urlparse(PGOU).hostname: continue
            if not title or not ("pdf" in url.lower() or "document" in title.lower() or "anuncio" in title.lower()): continue
            key = "gurrea-pgou-" + hashlib.sha256(url.encode()).hexdigest()[:16]
            docs[key] = {"id": key, "municipio": "Gurrea de Gállego", "codigo_ine": "22119",
                         "titulo": title, "tipo": "planeamiento_urbanistico", "url": url,
                         "inventory_url": PGOU, "source": "ayuntamiento", "origen": "pgou_municipal",
                         "publication_ready": False, "geometry_status": "unavailable"}
        if not docs: raise ValueError("PGOU municipal page exposes no document links")
        return self._write(out_jsonl, list(docs.values()))

    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self.backfill_proyectos(out_jsonl)
    def backfill_licencias(self, out_jsonl: Path): return self._write(out_jsonl, [])
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self.backfill_licencias(out_jsonl)
