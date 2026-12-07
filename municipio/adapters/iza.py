"""Read the public Sedipualba notice board for Iza/Itza."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://sedeelectronica.municipiodeiza.es/tablondeanuncios/"
LIST = BASE + "default.aspx"
RSS = BASE + "tablon_rss.aspx"


def _date(value: str | None) -> str | None:
    if not value:
        return None
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError:
        return None


def parse_list(html: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.select("table.gridview tr"):
        a = tr.select_one('a[href*="anuncio.aspx?id="]')
        if not a:
            continue
        title = a.get_text(" ", strip=True) or (tr.select("td")[-1].get_text(" ", strip=True) if tr.select("td") else "")
        link = urljoin(page_url, a["href"])
        ident = re.search(r"[?&]id=(\d+)", link)
        date_text = tr.get_text(" ", strip=True).replace(title, "", 1).strip(" |\n")
        parts = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", date_text)
        rows.append({"id": "iza-sedipualba-" + (ident.group(1) if ident else hashlib.sha256(link.encode()).hexdigest()[:20]),
                     "fuente": "sedipualba-iza", "documento_id": ident.group(1) if ident else None,
                     "titulo": title, "url": link,
                     "fecha_publicacion": _date(parts[0]) if parts else None,
                     "fecha_fin": _date(parts[1]) if len(parts) > 1 else None})
    nxt = None
    for a in soup.select('a[href]'):
        if a.get_text(" ", strip=True).lower() in {"siguiente", "»", "siguiente »", "next"}:
            nxt = urljoin(page_url, a["href"])
            break
    return rows, nxt


def enrich_notice(row: dict, html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    for label, key in (("Categoría", "categoria"), ("Procedimiento", "procedimiento"), ("Expediente", "expediente"), ("Descripción", "descripcion")):
        node = soup.find(string=re.compile(label, re.I))
        if node:
            value = node.parent.parent.get_text(" ", strip=True) if node.parent else ""
            value = re.sub(rf"^.*?{label}\s*:?[\s]*", "", value, flags=re.I)
            if value and value != text:
                row[key] = value[:2000]
    attachments = []
    for a in soup.select('a[href]'):
        href = urljoin(row["url"], a["href"])
        if urlparse(href).hostname == "sedeelectronica.municipiodeiza.es" and any(ext in href.lower() for ext in (".pdf", ".doc", ".odt", "descarga", "documento")):
            attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
    if attachments:
        row["adjuntos"] = attachments
    return row


class IzaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug="iza", config=None, base_url=""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "homes-municipio-iza/1.0 (public notice capture)"})

    def read_anuncios(self, board_url: str) -> BoardResult:
        pending, seen, pages, truncated = [board_url, board_url + "?pub=false"], set(), {}, False
        while pending:
            url = pending.pop(0)
            if url in seen:
                truncated = True
                break
            seen.add(url)
            try:
                res = self.session.get(url, timeout=30); res.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            rows, nxt = parse_list(res.text, res.url)
            for row in rows:
                pages[row["url"]] = row
            if nxt:
                if nxt in seen: truncated = True; break
                pending.append(nxt)
            if "pub=false" in url and len(BeautifulSoup(res.text, "html.parser").select("option")) > 1:
                # ASP.NET archive pager requires a stateful postback; do not claim completeness.
                truncated = True
            # Exact public list has no pager; an unrecognized empty page is not proof of completion.
            if not rows and len(seen) == 1:
                raise RuntimeError(f"No public notice rows found at {res.url}")
        for row in list(pages.values()):
            try:
                res = self.session.get(row["url"], timeout=30); res.raise_for_status()
                enrich_notice(row, res.text)
            except requests.RequestException:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(pages.values()), clicks=max(0, len(seen)-1), truncated=truncated)

    def backfill_licencias(self, out_jsonl): return {"rows": 0, "status": "ok"}
    def update_licencias(self, out_jsonl, state_path): return {"rows": 0, "status": "ok"}
    def backfill_proyectos(self, out_jsonl): return {"rows": 0, "status": "ok"}
    def update_proyectos(self, out_jsonl, state_path): return {"rows": 0, "status": "ok"}
