"""Public Sedipualba notice board for Elche de la Sierra."""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://elchedelasierra.sedipualba.es/tablondeanuncios/"
ARCHIVE = urljoin(BASE, "default.aspx?pub=false")
RSS = urljoin(BASE, "tablon_rss.aspx")
UA = "homes-municipio-elche-de-la-sierra/1.0 (public notice capture)"
DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(value: str) -> str | None:
    m = DATE.search(value or "")
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError:
        return None


def parse_listing(body: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(body, "html.parser")
    out = {}
    for row in soup.select("tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        cells = [c.get_text(" ", strip=True) for c in row.select("td")]
        if not title:
            title = next((value for value in cells if value and not DATE.search(value)), "")
        if not title:
            continue
        url = urljoin(page_url, link["href"])
        if urlparse(url).hostname != "elchedelasierra.sedipualba.es":
            continue
        date_text = next((value for value in cells if len(DATE.findall(value)) >= 1), "")
        dates = DATE.findall(date_text)
        start = _iso("/".join(dates[0])) if dates else None
        end = _iso("/".join(dates[1])) if len(dates) > 1 else None
        ident = re.search(r"[?&]id=(\d+)", url)
        doc_id = ident.group(1) if ident else hashlib.sha256(url.encode()).hexdigest()[:16]
        out[doc_id] = {
            "id": f"sedipualba-elchedelasierra-{doc_id}", "fuente": "sedipualba",
            "sede": "elchedelasierra.sedipualba.es", "documento_id": doc_id,
            "url": url, "titulo": title, "fecha_publicacion": start,
            "fecha_fin": end, "categoria": None, "expediente": None,
            "descripcion": None, "procedimiento": None, "adjuntos": [],
        }
    return list(out.values())


def parse_detail(body: str, record: dict, detail_url: str) -> dict:
    soup = BeautifulSoup(body, "html.parser")
    text = soup.get_text(" ", strip=True)
    # Keep only explicit label/value metadata exposed by the detail page.
    for key, labels in (("descripcion", ("Descripción", "Observaciones")),
                        ("expediente", ("Expediente",)), ("categoria", ("Área", "Categoría"))):
        for label in labels:
            node = soup.find(string=re.compile(rf"^{re.escape(label)}\s*:? ?$", re.I))
            if node and node.parent:
                value = node.parent.get_text(" ", strip=True).replace(label, "", 1).strip(" :")
                if value:
                    record[key] = value
                    break
    docs = []
    for a in soup.select("a[href]"):
        href = urljoin(detail_url, a["href"])
        if urlparse(href).hostname == "elchedelasierra.sedipualba.es" and any(x in href.lower() for x in ("document", "descarga", ".pdf", ".doc")):
            docs.append({"titulo": a.get_text(" ", strip=True) or "Documento adjunto", "url": href})
    record["adjuntos"] = list({d["url"]: d for d in docs}.values())
    return record


def parse_rss(body: str) -> list[dict]:
    root = ET.fromstring(body)
    rows = []
    for item in root.findall("./channel/item"):
        link = item.findtext("link")
        title = item.findtext("title")
        if not link or not title:
            continue
        url = link.strip()
        if urlparse(url).hostname != "elchedelasierra.sedipualba.es":
            continue
        doc_id = (re.search(r"[?&]id=(\d+)", url) or [None, hashlib.sha256(url.encode()).hexdigest()[:16]])[1]
        pub_date = item.findtext("pubDate")
        try:
            date = parsedate_to_datetime(pub_date.strip()).date().isoformat() if pub_date else None
        except (TypeError, ValueError):
            date = None
        rows.append({"id": f"sedipualba-elchedelasierra-{doc_id}", "fuente": "sedipualba",
                     "sede": "elchedelasierra.sedipualba.es", "documento_id": doc_id,
                     "url": url, "titulo": title.strip(),
                     "fecha_publicacion": date, "fecha_fin": None, "categoria": None,
                     "expediente": None, "descripcion": None, "procedimiento": None, "adjuntos": []})
    return rows


class ElcheDeLaSierraAdapter(AyuntamientoAdapter):
    """Union of current announcements and the officially exposed expired archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": UA})
        sources = [board_url, ARCHIVE]
        records: dict[str, dict] = {}
        visited: set[str] = set()
        truncated = False
        for source in sources:
            url = source
            source_seen: set[str] = set()
            while url and url not in source_seen:
                source_seen.add(url)
                visited.add(url)
                response = session.get(url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != "elchedelasierra.sedipualba.es":
                    truncated = True
                    break
                page_records = parse_listing(response.text, response.url)
                for rec in page_records:
                    records.setdefault(rec["id"], rec)
                soup = BeautifulSoup(response.text, "html.parser")
                next_link = next((a for a in soup.select("a[href]")
                                  if a.get_text(" ", strip=True).lower() in {"siguiente", "next", "›", ">"}
                                  and a.get("href") not in {"", "#"}), None)
                url = urljoin(response.url, next_link["href"]) if next_link else ""
            if url and url in source_seen:
                truncated = True
            # The public archive currently returns exactly 30 entries and exposes
            # no pager. Treat that apparent page-size boundary as a coverage gap.
            if source == ARCHIVE and len(page_records) >= 30 and not next_link:
                truncated = True
        rss = session.get(RSS, timeout=30)
        rss.raise_for_status()
        if urlparse(rss.url).hostname != "elchedelasierra.sedipualba.es":
            truncated = True
        else:
            for rec in parse_rss(rss.text):
                records.setdefault(rec["id"], rec)
        # Detail pages carry the source document links and additional fields.
        for rec in records.values():
            response = session.get(rec["url"], timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != "elchedelasierra.sedipualba.es":
                truncated = True
                continue
            parse_detail(response.text, rec, response.url)
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(visited)-len(sources)), truncated=truncated)

    def _empty(self, path: Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
