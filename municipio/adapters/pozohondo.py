"""Read Pozohondo's public Sedipualba notice board and its RSS mirror."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://pozohondo.sedipualba.es/tablondeanuncios/default.aspx"
RSS = urljoin(BOARD, "tablon_rss.aspx")
ARCHIVE = BOARD + "?pub=false"
HOST = "pozohondo.sedipualba.es"
UA = "homes-municipio-pozohondo/1.0"


def _iso(value: str | None) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%d/%m/%Y %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    try:
        return parsedate_to_datetime(value).date().isoformat()
    except (TypeError, ValueError, OverflowError):
        return None


def parse_listing(page: str, page_url: str = BOARD) -> tuple[list[dict], list[str]]:
    """Parse all notice rows and exposed next/archive listing links."""
    soup = BeautifulSoup(page, "html.parser")
    rows = {}
    for row in soup.select("tr[data-clickable-url], tr.clickable"):
        anchor = row.select_one('a[href*="anuncio.aspx?id="]')
        raw_target = row.get("data-clickable-url") or (anchor.get("href") if anchor else "")
        target = urljoin(page_url, raw_target)
        parsed = urlparse(target)
        match = re.search(r"(?:^|/)anuncio\.aspx\?id=(\d+)", parsed.path + "?" + parsed.query, re.I)
        if parsed.hostname != HOST or not match:
            continue
        title = row.select_one(".anuncio-titulo")
        date = row.select_one(".anuncio-ts")
        if not title and anchor:
            title = row.select_one("td:last-child")
            if not title or not title.get_text(" ", strip=True):
                image = anchor.select_one("img[alt]")
                title_text = image.get("alt", "") if image else ""
            else:
                title_text = title.get_text(" ", strip=True)
        else:
            title_text = title.get_text(" ", strip=True) if title else ""
        if not date:
            cells = row.select("td")
            date = cells[1] if len(cells) > 1 else None
        rows[match.group(1)] = {"documento_id": match.group(1), "url": target,
            "titulo": title_text,
            "fecha_publicacion": _iso((date.get_text(" ", strip=True).split(" - ")[0]) if date else None),
            "fecha_fin": _iso((date.get_text(" ", strip=True).split(" - ")[1]) if date and " - " in date.get_text(" ", strip=True) else None)}
    links = []
    for a in soup.select("a[href]"):
        href = urljoin(page_url, a["href"])
        label = a.get_text(" ", strip=True).lower()
        if urlparse(href).hostname == HOST and (re.search(r"(?:page|pagina|página|paginaactual)=\d+", href, re.I)
                or label in {"siguiente", "next", "›", ">"}):
            links.append(href)
    return list(rows.values()), links


def parse_rss(xml: str) -> list[dict]:
    root = ET.fromstring(xml)
    rows = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        target = (item.findtext("link") or "").strip()
        if not title or urlparse(target).hostname != HOST:
            continue
        match = re.search(r"[?&]id=(\d+)", target)
        if not match:
            continue
        rows.append({"documento_id": match.group(1), "titulo": title, "url": target,
                     "fecha_publicacion": _iso(item.findtext("pubDate"))})
    return rows


def parse_detail(page: str, url: str, base: dict) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    rec = dict(base)
    title = soup.select_one("h2") or soup.select_one(".anuncio-titulo")
    if title:
        rec["titulo"] = title.get_text(" ", strip=True)
    published = re.search(r"Expuesto actualmente desde el día\s+(\d{2}/\d{2}/\d{4})", text, re.I)
    if published:
        rec["fecha_publicacion"] = _iso(published.group(1))
    # Keep every official file link exposed under the notice's document section.
    attachments = []
    for a in soup.select('a[href*="/tablondeanuncios/documento.aspx"]'):
        href = urljoin(url, a["href"])
        if urlparse(href).hostname == HOST:
            attachments.append({"titulo": a.get_text(" ", strip=True) or rec["titulo"], "url": href})
    rec["adjuntos"] = attachments
    rec["descripcion"] = None
    rec["categoria"] = None
    rec["procedimiento"] = None
    return rec


class PozohondoAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": UA}
        pages, seen_pages, records = [board_url, ARCHIVE], set(), {}
        truncated = False
        while pages:
            current = pages.pop(0)
            if current in seen_pages:
                truncated = True
                continue
            seen_pages.add(current)
            try:
                response = session.get(current, timeout=30, headers=headers)
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    raise ValueError("unexpected listing redirect")
                found, next_pages = parse_listing(response.text, response.url)
                for row in found:
                    records.setdefault(row["documento_id"], row)
                pages.extend(u for u in next_pages if u not in seen_pages)
            except Exception:
                truncated = True
                break
            if len(seen_pages) >= 100 and pages:
                truncated = True
                break
        try:
            response = session.get(RSS, timeout=30, headers=headers)
            response.raise_for_status()
            for row in parse_rss(response.content.decode(response.encoding or "iso-8859-1")):
                records.setdefault(row["documento_id"], row)
        except Exception:
            truncated = True
        for key, row in list(records.items()):
            try:
                response = session.get(row["url"], timeout=30, headers=headers)
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    raise ValueError("unexpected notice redirect")
                records[key] = parse_detail(response.text, response.url, row)
            except Exception:
                truncated = True
        result = []
        for key, row in records.items():
            row["id"] = "pozohondo-sedipualba-anuncio-" + key
            row["fuente"] = "sedipualba"
            result.append(row)
        return BoardResult(board_url=board_url, anuncios=result, clicks=max(0, len(seen_pages)-1), truncated=truncated)

    @staticmethod
    def _empty(path):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
