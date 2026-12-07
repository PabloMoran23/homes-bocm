"""Public municipal announcement sources for Villanueva del Arzobispo."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SEDE_BOARD = "https://villanuevadelarzobispo.sedelectronica.es/board/"
WEB_ARCHIVE = "https://villanuevadelarzobispo.es/category/areas/tablon-de-anuncios/"
USER_AGENT = "homes-municipio-villanueva-del-arzobispo/1.0"
MONTHS = {"enero":1,"febrero":2,"marzo":3,"abril":4,"mayo":5,"junio":6,"julio":7,"agosto":8,"septiembre":9,"octubre":10,"noviembre":11,"diciembre":12}


def _date(text: str | None) -> str | None:
    m = re.search(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", text or "", re.I)
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def parse_archive_page(content: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(content, "html.parser")
    rows = []
    for article in soup.select("article"):
        title_node = article.select_one(".entry-title a[href], h2 a[href], h1 a[href]")
        if not title_node:
            continue
        title = title_node.get_text(" ", strip=True)
        url = urljoin(page_url, title_node.get("href", ""))
        if urlparse(url).hostname != "villanuevadelarzobispo.es":
            continue
        published = None
        time_node = article.select_one("time[datetime]")
        if time_node:
            raw = (time_node.get("datetime") or "")[:10]
            published = raw if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw) else _date(time_node.get_text(" ", strip=True))
        if not published:
            published = _date(article.select_one(".entry-date").get_text(" ", strip=True) if article.select_one(".entry-date") else "")
        text = article.get_text(" ", strip=True)
        attachments = []
        for a in article.select("a[href]"):
            href = urljoin(page_url, a["href"])
            if urlparse(href).hostname == "villanuevadelarzobispo.es" and re.search(r"\.(pdf|docx?|xlsx?|odt|zip)(?:$|\?)", urlparse(href).path, re.I):
                attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
        cats = [a.get_text(" ", strip=True) for a in article.select(".cat-links a, .tags-links a") if a.get_text(strip=True)]
        ident = "vva-web-" + hashlib.sha256(url.encode()).hexdigest()[:20]
        rows.append({"id":ident,"fuente":"web_municipal","sede":"villanuevadelarzobispo.es","documento_id":url.rstrip("/").rsplit("/",1)[-1],"url":url,"titulo":title,"fecha_publicacion":published,"descripcion":text,"categoria":"; ".join(dict.fromkeys(cats)) or "Tablón de anuncios","procedimiento":None,"adjuntos":attachments,"archivo_url":page_url})
    next_url = None
    for a in soup.select("a[href]"):
        if "next" in " ".join(a.get("class", [])).lower() or a.get_text(" ", strip=True).lower() in {"siguiente página", "entradas más antiguas"}:
            candidate = urljoin(page_url, a["href"])
            if urlparse(candidate).hostname == "villanuevadelarzobispo.es" and "/category/areas/tablon-de-anuncios/" in urlparse(candidate).path:
                next_url = candidate
                break
    return rows, next_url


class VillanuevaDelArzobispoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict] = {}
        clicks = 0
        truncated = False
        try:
            result = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.2)))
            for row in result.anuncios:
                records.setdefault(row["id"], row)
            clicks += result.clicks
            truncated |= result.truncated
        except Exception:
            # Keep the municipal website archive available if the sede is down.
            truncated = True
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        current: str | None = WEB_ARCHIVE
        seen: set[str] = set()
        pages = 0
        while current and current not in seen and pages < 100:
            seen.add(current)
            try:
                response = session.get(current, timeout=35)
                response.raise_for_status()
                if urlparse(response.url).hostname != "villanuevadelarzobispo.es":
                    raise ValueError("unexpected archive redirect")
                rows, next_url = parse_archive_page(response.text, response.url)
                if not rows:
                    raise ValueError("archive page has no parseable notice articles")
                for row in rows:
                    records.setdefault(row["id"], row)
                pages += 1
                current = next_url
            except Exception:
                truncated = True
                current = None
        clicks += max(0, pages - 1)
        if current:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _empty(path: Path) -> dict:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); path.write_text("", encoding="utf-8")
        return {"status":"disabled", "rows":0}

    def backfill_licencias(self, out_jsonl: Path) -> dict: return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict: return self._empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path) -> dict: return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict: return self._empty(out_jsonl)
