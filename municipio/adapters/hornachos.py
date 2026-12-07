"""Public municipal notice board and its official electronic-office mirror."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import datetime
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://hornachos.es/tablon.php"
OFFICE_BOARD = "https://sede.hornachos.es/portal/noEstatica.do?opc_id=268&ent_id=149&idioma=1"
_DATE = re.compile(r"\b(\d{1,2})-(\d{1,2})-(\d{4})\b")


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    try:
        return datetime(int(match[3]), int(match[2]), int(match[1])).date().isoformat()
    except ValueError:
        return None


def parse_listing(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href*="ver.php?pag="]'):
        href = urljoin(page_url, link["href"])
        if urlparse(href).hostname not in {"hornachos.es", "www.hornachos.es"}:
            continue
        title = link.get_text(" ", strip=True)
        title = re.sub(r"^\d{1,2}-\d{1,2}-\d{4}\s*[.]\s*", "", title).strip()
        query = parse_qs(urlparse(href).query)
        doc_id = (query.get("pag") or [None])[0]
        if not title or not doc_id:
            continue
        date_text = link.get("title", "")
        date = _iso(date_text) or _iso(link.get_text(" ", strip=True))
        key = "hornachos-tablon-" + hashlib.sha256(f"{urlparse(href).hostname}|{doc_id}".encode()).hexdigest()[:20]
        records[key] = {
            "id": key, "fuente": "hornachos_tablon", "url": href,
            "titulo": title, "fecha_publicacion": date,
        }
    next_pages = []
    for link in soup.select('a[href*="tablon.php?ini="]'):
        target = urljoin(page_url, link["href"])
        # Follow the explicit numbered archive pages. The site's "Siguientes"
        # link is a moving offset that can jump beyond the archive and loop.
        if (urlparse(target).hostname in {"hornachos.es", "www.hornachos.es"}
                and link.get_text(" ", strip=True).isdigit()):
            next_pages.append(target)
    return list(records.values()), next_pages


def _details(html: str, base: str) -> tuple[str | None, list[dict[str, str]]]:
    soup = BeautifulSoup(html, "html.parser")
    description = soup.get_text(" ", strip=True)
    attachments: dict[str, dict[str, str]] = {}
    for a in soup.select("a[href]"):
        url = urljoin(base, a["href"])
        if urlparse(url).hostname not in {"hornachos.es", "www.hornachos.es"}:
            continue
        path = urlparse(url).path.lower()
        if path.endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx")) or "descarga" in path:
            attachments.setdefault(url, {"titulo": a.get_text(" ", strip=True), "url": url})
    return (description or None), list(attachments.values())


class HornachosAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://hornachos.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-hornachos/1.0"})
        pending = [board_url]
        seen_pages: set[str] = set()
        by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        while pending:
            page_url = pending.pop(0)
            canonical = page_url.split("#", 1)[0]
            if canonical in seen_pages:
                continue
            if len(seen_pages) >= 100:
                truncated = True
                break
            seen_pages.add(canonical)
            try:
                response = session.get(canonical, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname not in {"hornachos.es", "www.hornachos.es"}:
                    raise ValueError("unexpected listing redirect")
                rows, next_pages = parse_listing(response.text, response.url)
                if not rows:
                    # The site explicitly renders an empty list only when no records exist.
                    if len(seen_pages) == 1 and "tablón" not in response.text.lower():
                        truncated = True
                    continue
                for row in rows:
                    by_id.setdefault(row["id"], row)
                pending.extend(url for url in next_pages if url.split("#", 1)[0] not in seen_pages)
            except Exception:
                truncated = True
            time.sleep(float(self.config.get("request_delay_s", 0.1)))

        # Fetch each notice page for source description and attached files.
        for row in by_id.values():
            try:
                response = session.get(row["url"], timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname not in {"hornachos.es", "www.hornachos.es"}:
                    raise ValueError("unexpected notice redirect")
                description, attachments = _details(response.text, response.url)
                row["descripcion"] = description
                row["adjuntos"] = attachments
            except Exception:
                truncated = True
        # Sede Virtual is a distinct official mirror; currently it reports no public
        # expedientes or documents, so it contributes no additional records.
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, len(seen_pages) - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public planning feed verified"}

    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
