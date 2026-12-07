"""Public SEDIPUALBA notice board reader for Cabrales."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://cabrales.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx"
HOSTS = {"cabrales.sedelectronica.e-ayuntamiento.es"}
DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(text: str) -> str | None:
    m = DATE.search(text or "")
    if not m:
        return None
    d, mo, y = map(int, m.groups())
    try:
        return datetime(y, mo, d).date().isoformat()
    except ValueError:
        return None


def parse_list(html: str, page_url: str = BOARD) -> tuple[list[dict], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for a in soup.select('a[href*="/tablondeanuncios/anuncio.aspx?id="]'):
        url = urljoin(page_url, a.get("href", ""))
        p = urlparse(url)
        if p.hostname not in HOSTS or not p.path.endswith("/anuncio.aspx"):
            continue
        ids = parse_qs(p.query).get("id", [])
        if not ids:
            continue
        tr = a.find_parent("tr")
        if not tr:
            continue
        cells = [x.get_text(" ", strip=True) for x in tr.find_all("td")]
        title = a.get("title", "").replace("Haga clic aquí para ver el anuncio", "").strip()
        if not title:
            img = a.find("img")
            title = (img.get("alt", "") if img else "").strip()
        if not title and cells:
            title = cells[-1]
        date_text = cells[1] if len(cells) > 2 else ""
        dates = DATE.findall(date_text)
        dates_iso = [_iso("/".join(x)) for x in dates]
        doc_id = ids[0]
        stable = "cabrales-sedipualba-" + hashlib.sha256(doc_id.encode()).hexdigest()[:20]
        rows.append({"id": stable, "fuente": "sedipualba", "documento_id": doc_id,
                     "titulo": title, "url": url, "fecha_publicacion": dates_iso[0] if dates_iso else None,
                     "fecha_fin": dates_iso[1] if len(dates_iso) > 1 else None})
    next_urls = []
    for a in soup.select('a[href]'):
        label = a.get_text(" ", strip=True).lower()
        href = urljoin(page_url, a["href"])
        if label in {"siguiente", "next", "›", ">"} and href not in next_urls:
            next_urls.append(href)
    return rows, next_urls


def enrich_notice(html: str, row: dict, detail_url: str) -> None:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    for label, key in (("Expediente", "expediente"), ("Categoría", "categoria"),
                       ("Procedimiento", "procedimiento"), ("Descripción", "descripcion")):
        el = soup.find(string=re.compile(rf"{label}\s*: ?", re.I))
        if el:
            val = el.parent.get_text(" ", strip=True)
            val = re.sub(rf"^{label}\s*:\s*", "", val, flags=re.I).strip()
            if val and val.lower() != label.lower():
                row[key] = val
    if not row.get("descripcion"):
        row["descripcion"] = text[:2000]
    files = []
    for a in soup.select("a[href]"):
        href = urljoin(detail_url, a["href"])
        if urlparse(href).hostname in HOSTS and any(x in urlparse(href).path.lower() for x in ("fichero", "document", "descarga", "archivo")):
            files.append({"titulo": a.get_text(" ", strip=True), "url": href})
    if files:
        row["adjuntos"] = files


class CabralesAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})
        first = session.get(board_url, timeout=30)
        first.raise_for_status()
        if urlparse(first.url).hostname not in HOSTS:
            raise ValueError("Unexpected notice board redirect")
        pages = [first.url]
        seen_pages, records = set(), {}
        truncated = False
        while pages:
            page = pages.pop(0)
            if page in seen_pages:
                truncated = True
                break
            seen_pages.add(page)
            response = first if page == first.url else session.get(page, timeout=30)
            try:
                response.raise_for_status()
                rows, next_urls = parse_list(response.text, response.url)
            except Exception:
                truncated = True
                break
            if not rows:
                truncated = True
                break
            for row in rows:
                if row["id"] in records:
                    continue
                try:
                    detail = session.get(row["url"], timeout=30)
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname not in HOSTS:
                        raise ValueError("Unexpected notice detail redirect")
                    enrich_notice(detail.text, row, detail.url)
                except Exception:
                    truncated = True
                records[row["id"]] = row
            pages.extend(url for url in next_urls if url not in seen_pages and url not in pages)
        # Official old board link (pre-14/04/2026) is a separate public archive;
        # it is currently a broken legacy endpoint, so capture is explicitly partial.
        truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(seen_pages)-1), truncated=truncated)

    @staticmethod
    def _empty(path):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_proyectos(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
    def backfill_licencias(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
