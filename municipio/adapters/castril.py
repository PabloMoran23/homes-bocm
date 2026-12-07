"""Castril official planning document feed (separate from its notice board)."""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PGOU_URL = "https://castril.sedelectronica.es/transparency/6d4fe625-7f26-466b-8e13-a1da280524ac/"
_AJAX = re.compile(r"wicketAjaxGet\(\s*['\"]([^'\"]+)['\"]", re.I)
_DOCUMENT = re.compile(r"/preview-document/([0-9a-f-]{36})", re.I)
_CDATA = re.compile(r"<!\[CDATA\[(.*?)\]\]>", re.S)


def _response_markup(page: str) -> str:
    if "<ajax-response" not in page:
        return page
    fragments = _CDATA.findall(page)
    return "\n".join(fragments) if fragments else page


def parse_pgou_documents(page: str, page_url: str = PGOU_URL) -> list[dict[str, str]]:
    """Return every PGOU document link exposed in one HTML/AJAX response."""
    soup = BeautifulSoup(html.unescape(_response_markup(page)), "html.parser")
    documents: dict[str, dict[str, str]] = {}
    for anchor in soup.select('a[href*="/preview-document/"]'):
        href = urljoin(page_url, anchor.get("href", ""))
        match = _DOCUMENT.search(href)
        title = anchor.get_text(" ", strip=True)
        if not match or not title or urlparse(href).hostname != "castril.sedelectronica.es":
            continue
        doc_id = match.group(1).lower()
        documents.setdefault(doc_id, {"id": doc_id, "titulo": title, "url": href})
    return list(documents.values())


class CastrilAyuntamientoAdapter(AyuntamientoAdapter):
    """Exports the official PGOU transparency folder as one project with docs."""

    def _planning_records(self) -> list[dict]:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-castril/1.0"}
        response = session.get(PGOU_URL, timeout=30, headers=headers)
        response.raise_for_status()
        if response.url.rstrip("/") != PGOU_URL.rstrip("/"):
            raise ValueError(f"Unexpected PGOU redirect: {response.url}")
        documents = {doc["id"]: doc for doc in parse_pgou_documents(response.text, response.url)}
        page_html = response.text
        clicks = 0
        while clicks < 60:
            markup = _response_markup(page_html)
            soup = BeautifulSoup(markup, "html.parser")
            more = soup.select_one(".more_results button[onclick], .more_results a[onclick]")
            if more is None:
                break
            onclick = more.get("onclick") or ""
            match = _AJAX.search(onclick)
            if not match:
                raise ValueError("PGOU document list has an unreadable pagination control")
            target = urljoin(PGOU_URL, html.unescape(match.group(1)))
            time.sleep(float(self.config.get("request_delay_s", 0.4)))
            ajax = session.get(target, timeout=30, headers={
                **headers,
                "Wicket-Ajax": "true",
                "Wicket-Ajax-BaseURL": "transparency/6d4fe625-7f26-466b-8e13-a1da280524ac/",
                "Accept": "text/xml",
                "Referer": PGOU_URL,
            })
            ajax.raise_for_status()
            page_html = ajax.text
            before = len(documents)
            for doc in parse_pgou_documents(page_html, PGOU_URL):
                documents.setdefault(doc["id"], doc)
            clicks += 1
            if len(documents) == before and not BeautifulSoup(_response_markup(page_html), "html.parser").select_one(".more_results"):
                break
        if clicks >= 60 and BeautifulSoup(_response_markup(page_html), "html.parser").select_one(".more_results"):
            raise ValueError("PGOU document list exceeded the 60-page limit")
        if not documents:
            raise ValueError("Official PGOU transparency folder contained no documents")
        self.planning_pages_visited = clicks + 1
        self.planning_documents_found = len(documents)
        folder_id = hashlib.sha256(PGOU_URL.encode()).hexdigest()[:16]
        return [{
            "id": f"castril-pgou-{folder_id}",
            "municipio": "Castril",
            "codigo_ine": "18046",
            "titulo": "Plan General de Ordenación Urbanística (PGOU) — documentación publicada",
            "tipo": "planeamiento_urbanistico",
            "url": PGOU_URL,
            "source": "ayuntamiento",
            "origen": "expediente_pgou_transparencia",
            "publication_ready": False,
            "geometry_status": "unavailable",
            "documentos": list(documents.values()),
        }]

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "official_pgou_transparency_documents"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text(json.dumps({"source": PGOU_URL, **result}, ensure_ascii=False, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
