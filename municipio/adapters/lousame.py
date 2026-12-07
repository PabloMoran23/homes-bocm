"""Public Lousame electronic-seat notice board and planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse, parse_qs

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.lousame.es/sxc/es/informacion/tablon"
SIOTUGA = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
UA = "homes-municipio-lousame/1.0"


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_listing(html: str, page_url: str) -> tuple[list[dict], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for card in soup.select(".noticia"):
        a = card.select_one("h3 a[href]")
        if not a:
            continue
        url = urljoin(page_url, a["href"])
        if urlparse(url).hostname != "sede.lousame.es":
            continue
        ps = card.select("p")
        date_text = next((p.get_text(" ", strip=True) for p in ps if "fecha" in (p.get("class") or [])), "")
        desc = next((p.get_text(" ", strip=True) for p in ps if "fecha" not in (p.get("class") or [])), "")
        title = desc or a.get("title", "").strip() or a.get_text(" ", strip=True)
        doc_id = url.rsplit("/", 1)[-1].removesuffix(".html")
        rows.append({"id": "lousame-" + hashlib.sha256((urlparse(url).netloc + urlparse(url).path).encode()).hexdigest()[:24],
                     "fuente": "sede_lousame", "sede": "sede.lousame.es", "documento_id": doc_id,
                     "url": url, "titulo": title, "categoria": a.get_text(" ", strip=True),
                     "descripcion": desc, "fecha_publicacion": _iso(date_text), "adjuntos": []})
    pages = []
    for a in soup.select('a[href*="page="]'):
        target = urljoin(page_url, a["href"])
        if urlparse(target).hostname == "sede.lousame.es":
            pages.append(target)
    return rows, pages


def enrich_notice(record: dict, html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    expediente = re.search(r"\bEXP(?:EDIENTE)?\s*:\s*([^\s]+)", text, re.I)
    if expediente:
        record["expediente"] = expediente.group(1).strip(".,;")
    docs = {}
    for a in soup.select("a[href]"):
        href = urljoin(base_url, a["href"])
        if urlparse(href).hostname != "sede.lousame.es" or "/downloads/Tablon/" not in urlparse(href).path:
            continue
        label = a.get_text(" ", strip=True)
        docs[href] = {"titulo": label, "url": href}
    record["adjuntos"] = list(docs.values())
    return record


class LousameAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != "sede.lousame.es":
            raise ValueError("Unexpected Lousame board host")
        sess = requests.Session()
        sess.headers.update({"User-Agent": UA})
        first = sess.get(board_url, timeout=30); first.raise_for_status()
        rows, links = parse_listing(first.text, first.url)
        if not rows:
            raise ValueError("Lousame notice board returned no recognizable notices")
        seen_pages, all_rows = {first.url}, {r["id"]: r for r in rows}
        truncated = False

        def add_listing(response, *, allow_empty=False):
            nonlocal truncated
            response.raise_for_status()
            page_rows, page_links = parse_listing(response.text, response.url)
            if not page_rows and not allow_empty:
                truncated = True
                return
            for record in page_rows:
                all_rows.setdefault(record["id"], record)
            return page_links

        # Walk every page advertised by the default current-notices listing.
        max_page = max([1] + [int(parse_qs(urlparse(u).query).get("page", ["1"])[0]) for u in links])
        for number in range(1, max_page + 1):
            url = urljoin(board_url.rstrip("/") + "/", f"index.html?page={number}")
            if url in seen_pages:
                continue
            seen_pages.add(url)
            try:
                add_listing(sess.get(url, timeout=30))
            except requests.RequestException:
                truncated = True

        # The board's date form is its public archive. Query complete calendar
        # years from the oldest year represented in its official stored paths.
        # This also recovers notices outside the default 100-row window.
        current_year = datetime.now().year
        for year in range(2014, current_year + 1):
            try:
                response = sess.post(board_url, data={"query": "", "search": "search",
                    "startDate": f"01/01/{year}", "endDate": f"31/12/{year}"}, timeout=30)
                seen_pages.add(f"{board_url} [date range {year}]")
                page_links = add_listing(response, allow_empty=True) or []
                max_archive_page = max([1] + [int(parse_qs(urlparse(u).query).get("page", ["1"])[0]) for u in page_links])
                for number in range(1, max_archive_page + 1):
                    if number == 1:
                        continue
                    page_url = urljoin(board_url.rstrip("/") + "/", f"index.html?page={number}")
                    archive_page = sess.get(page_url, timeout=30)
                    seen_pages.add(f"{page_url} [date range {year}]")
                    add_listing(archive_page)
            except requests.RequestException:
                truncated = True
        for record in all_rows.values():
            try:
                response = sess.get(record["url"], timeout=30); response.raise_for_status()
                enrich_notice(record, response.text, response.url)
            except requests.RequestException:
                truncated = True
            time.sleep(0.03)
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=max(0, len(seen_pages)-1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "status": "ok"}

    def backfill_proyectos(self, out_jsonl: Path):
        # SIOTUGA's official municipality row verifies the current general plan.
        row = {"id": "lousame-siotuga-15042-pxom", "municipio": "Lousame", "codigo_ine": "15042",
               "titulo": "Plan xeral de ordenación municipal", "tipo": "planeamiento_urbanistico",
               "fecha_aprob": "2004-12-29", "url": SIOTUGA, "source": "Xunta de Galicia",
               "origen": "SIOTUGA", "publication_ready": False, "geometry_status": "unavailable"}
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
