"""Public reader for Aller OpenSiac notice board and its municipal categories."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from html import unescape
from urllib.parse import urljoin, urlparse
from urllib.request import Request, build_opener, HTTPCookieProcessor
import http.cookiejar

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://ayuntamientodealler.sede.e-ayuntamiento.es/informacionpublica/infopublica.action?edictos=1"
HOST = "ayuntamientodealler.sede.e-ayuntamiento.es"


def _iso(value: str) -> str | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value or "")
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


def _municipal_tables(page: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for table in soup.select("table.listaPublicaciones"):
        summary = table.get("summary", "")
        heading = table.find_previous("h2")
        category = heading.get_text(" ", strip=True) if heading else summary
        # Capture every municipal category, but not autonomous, state, court,
        # notary or other administration publication lists shown on this page.
        if "EDICTOS DEL AYUNTAMIENTO DE ALLER" not in category.upper():
            continue
        for row in table.select("tbody tr"):
            cells = row.select("td")
            if len(cells) < 3:
                continue
            title = cells[0].get_text(" ", strip=True)
            show = row.select_one('a[href*="infopublica_ver.action"]')
            if not title or show is None:
                continue
            detail = urljoin(page_url, unescape(show["href"]))
            doc_id = (re.search(r"[?&]id=(\d+)", detail) or [None, ""])[1]
            record_id = "aller-opensiac-" + hashlib.sha256(f"{HOST}|{doc_id or detail}".encode()).hexdigest()[:24]
            records.append({
                "id": record_id, "fuente": "aller_opensiac", "sede": HOST,
                "documento_id": doc_id or None, "url": detail, "url_fuente": page_url,
                "titulo": title, "categoria": category,
                "fecha_publicacion": _iso(cells[1].get_text(" ", strip=True)) if len(cells) > 1 else None,
                "fecha_fin": _iso(cells[2].get_text(" ", strip=True)) if len(cells) > 2 else None,
            })
    return records


def _next_url(page: str, current: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    for link in soup.select('a[rel="next"][href], a.next[href], a[aria-label*="iguiente"][href]'):
        return urljoin(current, unescape(link["href"]))
    return None


class AllerAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or BOARD)

    @staticmethod
    def parse_page(page: str, page_url: str = BOARD) -> list[dict]:
        return _municipal_tables(page, page_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-aller/1.0")}
        url, clicks = board_url, 0
        visited: set[str] = set()
        records: dict[str, dict] = {}
        truncated = False
        while url:
            if url in visited:
                truncated = True
                break
            visited.add(url)
            try:
                req = Request(url, headers=headers)
                with opener.open(req, timeout=40) as response:
                    if urlparse(response.geturl()).hostname != HOST:
                        raise ValueError("unexpected redirect outside official Aller electronic office")
                    page = response.read(5_000_001)
                    if len(page) > 5_000_000:
                        truncated = True
                        break
                    page = page.decode(response.headers.get_content_charset() or "iso-8859-15", "replace")
            except Exception:
                truncated = True
                break
            found = _municipal_tables(page, url)
            if not found and not records:
                raise ValueError("official page did not expose a municipal notice list")
            for record in found:
                records.setdefault(record["id"], record)
            next_url = _next_url(page, url)
            if next_url:
                if urlparse(next_url).hostname != HOST:
                    truncated = True
                    break
                clicks += 1
            url = next_url
        # Official detail pages expose the publication description and its
        # downloadable files. Keep those links in the captured record.
        for record in records.values():
            try:
                with opener.open(Request(record["url"], headers=headers), timeout=40) as response:
                    if urlparse(response.geturl()).hostname != HOST:
                        raise ValueError("unexpected detail redirect outside official Aller electronic office")
                    body = response.read(2_000_001)
                    if len(body) > 2_000_000:
                        truncated = True
                        continue
                    detail = BeautifulSoup(body.decode(response.headers.get_content_charset() or "iso-8859-15", "replace"), "html.parser")
                text = detail.get_text(" ", strip=True)
                if "Detalle Publicación" not in text and "Detalle Publicacion" not in text:
                    truncated = True
                    continue
                for row in detail.select("tr"):
                    cells = row.find_all(["th", "td"], recursive=False)
                    if len(cells) >= 2 and "Descripción" in cells[0].get_text(" ", strip=True):
                        record["descripcion"] = cells[1].get_text(" ", strip=True) or None
                attachments = []
                for link in detail.select('a[href*="infopublica_descargar.action"]'):
                    attachments.append({"titulo": link.get_text(" ", strip=True) or None,
                                        "url": urljoin(response.geturl(), unescape(link["href"]))})
                if attachments:
                    record["adjuntos"] = attachments
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified planning feed"}
    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
