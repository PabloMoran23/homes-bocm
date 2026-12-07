"""Read Touro's public municipal notice board and its searchable archive."""
from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.touro.gal/sxc/gl/informacion/tablon/index.html?page=1"
_HOST = "sede.touro.gal"


def _records(html: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    result: dict[str, dict[str, Any]] = {}
    for block in soup.select(".noticia"):
        anchor = block.select_one("h3 a[href]")
        if not anchor:
            continue
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname != _HOST or "/informacion/tablon/" not in parsed.path:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        date_text = block.select_one(".fecha")
        published = None
        if date_text:
            try:
                d, m, y = map(int, date_text.get_text(strip=True).split("/"))
                published = date(y, m, d).isoformat()
            except (ValueError, TypeError):
                pass
        description = " ".join(p.get_text(" ", strip=True) for p in block.select("p") if p is not date_text)
        row = {"id": "touro-tablon-" + hashlib.sha256(url.encode()).hexdigest()[:24],
               "fuente": "tablon_municipal", "url": url, "titulo": title,
               "fecha_publicacion": published, "descripcion": description or None,
               "categoria": None, "expediente": None, "procedimiento": None,
               "adjuntos": []}
        result[row["id"]] = row
    return list(result.values())


def _page_links(html: str, page_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = []
    for a in soup.select("#pagination a[href]"):
        url = urljoin(page_url, a["href"])
        if urlparse(url).hostname == _HOST and "/informacion/tablon/" in urlparse(url).path:
            links.append(url)
    return list(dict.fromkeys(links))


class TouroAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning inventory/feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-touro/1.0"}
        # The board says it only shows the 100 latest notices and directs users
        # to its date search for older notices. An unfiltered date-range search
        # captures the offered archive, without searching by subject.
        archive_url = board_url.split("?", 1)[0] + "?page=1"
        response = session.get(archive_url, timeout=30, headers=headers)
        response.raise_for_status()
        if urlparse(response.url).hostname != _HOST:
            raise ValueError("Unexpected notice-board redirect")
        form = {"search": "search", "query": "", "startDate": "01/01/1900",
                "endDate": date.today().strftime("%d/%m/%Y")}
        archive = session.post(response.url, data=form, timeout=45, headers=headers)
        archive.raise_for_status()
        if urlparse(archive.url).hostname != _HOST:
            raise ValueError("Unexpected notice archive redirect")
        first_html = archive.text
        pending = [archive.url]
        seen_pages: set[str] = set()
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        # This installation currently renders the complete search result on one
        # response; follow pagination whenever the server exposes it.
        while pending and len(seen_pages) < 500:
            page_url = pending.pop(0)
            if page_url in seen_pages:
                truncated = True
                break
            seen_pages.add(page_url)
            if page_url == archive.url:
                page = first_html
            else:
                try:
                    page_response = session.get(page_url, timeout=30, headers=headers)
                    page_response.raise_for_status()
                    page = page_response.text
                except requests.RequestException:
                    truncated = True
                    break
            for record in _records(page, page_url):
                rows.setdefault(record["id"], record)
            links = _page_links(page, page_url)
            pending.extend(link for link in links if link not in seen_pages and link not in pending)
        if pending:
            truncated = True
        # Official announcement pages expose their attached notices and stamped
        # copies. Preserve those direct links in addition to the list-page link.
        for record in rows.values():
            try:
                detail = session.get(record["url"], timeout=30, headers=headers)
                detail.raise_for_status()
                if urlparse(detail.url).hostname != _HOST:
                    truncated = True
                    continue
                soup = BeautifulSoup(detail.text, "html.parser")
                attachments = []
                for anchor in soup.select('a[href]'):
                    target = urljoin(detail.url, anchor["href"])
                    if urlparse(target).hostname == _HOST and "/downloads/Tablon/" in urlparse(target).path:
                        attachments.append({"titulo": anchor.get_text(" ", strip=True) or None, "url": target})
                record["adjuntos"] = list({item["url"]: item for item in attachments}.values())
            except requests.RequestException:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, len(seen_pages)-1), truncated=truncated)
