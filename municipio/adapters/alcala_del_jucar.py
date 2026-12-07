"""Read the public Sedipualba notice board for Alcalá del Júcar."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin
from urllib.request import Request, build_opener, HTTPCookieProcessor
import http.cookiejar

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult
from municipio.http import fetch_text

BOARD = "https://alcaladeljucar.sedipualba.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"


def _iso(value: str) -> str | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value or "")
    if not m:
        return None
    try:
        d, mo, y = map(int, m.groups())
        return datetime(y, mo, d).date().isoformat()
    except ValueError:
        return None


def parse_list_page(page: str, base_url: str = BOARD) -> tuple[list[dict[str, Any]], int]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for tr in soup.select("tr.clickable"):
        link = tr.select_one('a[href*="anuncio.aspx?id="]')
        cells = tr.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        href = urljoin(base_url, link.get("href", ""))
        ident = re.search(r"[?&]id=(\d+)", href)
        if not ident:
            continue
        title = cells[-1].get_text(" ", strip=True)
        dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", cells[1].get_text(" ", strip=True))
        rows.append({
            "id": "sedipualba-02007-" + ident.group(1), "fuente": "sedipualba",
            "documento_id": ident.group(1), "url": href, "titulo": title,
            "fecha_publicacion": _iso(dates[0]) if dates else None,
            "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None,
        })
    options = soup.select('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] option')
    total = 1
    if options:
        m = re.search(r"de\s+(\d+)", options[0].get_text(" ", strip=True), re.I)
        if m:
            total = int(m.group(1))
    return rows, total


def _detail_fields(page: str, board_url: str, row: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    details = dict(row)
    alltext = soup.get_text(" ", strip=True)
    # Preserve the board's description and explicit issue timestamp when present.
    for key, patterns in {
        "descripcion": (r"Descripción\s*:?\s*(.+?)(?=Procedimiento|Categoría|Expediente|$)",),
        "expediente": (r"Expediente\s*:?\s*([^|]+)",),
        "procedimiento": (r"Procedimiento\s*:?\s*([^|]+)",),
        "categoria": (r"Categoría\s*:?\s*([^|]+)",),
    }.items():
        for pattern in patterns:
            m = re.search(pattern, alltext, re.I)
            if m:
                details[key] = re.sub(r"\s+", " ", m.group(1)).strip()
                break
    attachments = []
    for a in soup.select('a[href*="documento.aspx"]'):
        attachments.append({"url": urljoin(board_url, a["href"]), "titulo": a.get_text(" ", strip=True) or a.get("title", "")})
    if attachments:
        details["adjuntos"] = attachments
    return details


class AlcalaDelJucarAdapter(AyuntamientoAdapter):
    """Municipal publications from the official Sedipualba board and archive."""
    def __init__(self, slug: str = "alcala-del-jucar", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://alcaladeljucar.sedipualba.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        fetch = lambda req: fetch_text(req, opener=opener.open, timeout=45)
        collected: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        for source in (board_url, urljoin(board_url, "default.aspx?pub=false") if board_url.endswith("/") else ARCHIVE):
            try:
                first = fetch(Request(source, headers={"User-Agent": "homes-municipio-anuncios/1.0"}))
                rows, total = parse_list_page(first, source)
                if not rows:
                    raise ValueError(f"El tablón no contiene anuncios reconocibles: {source}")
                for row in rows:
                    collected.setdefault(row["id"], row)
                pages += 1
                for page_no in range(1, total):
                    if page_no >= 50:
                        truncated = True
                        break
                    form = BeautifulSoup(first, "html.parser").find("form")
                    post = {
                        field.get("name"): field.get("value", "")
                        for field in form.find_all("input", {"type": "hidden"})
                        if field.get("name")
                    }
                    post.update({"__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios", "__EVENTARGUMENT": "", "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": str(page_no)})
                    body = fetch(Request(source, data=urlencode(post).encode(), headers={"User-Agent": "homes-municipio-anuncios/1.0", "Content-Type": "application/x-www-form-urlencoded"}))
                    rows, _ = parse_list_page(body, source)
                    if not rows:
                        truncated = True
                        break
                    for row in rows:
                        collected.setdefault(row["id"], row)
                    first = body
                    pages += 1
            except Exception:
                truncated = True
                continue
        # Open each public notice for its available documents and metadata.
        for key, row in list(collected.items()):
            try:
                collected[key] = _detail_fields(fetch(Request(row["url"], headers={"User-Agent": "homes-municipio-anuncios/1.0"})), board_url, row)
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(collected.values()), clicks=max(0, pages - 2), truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]: return {"status": "skipped", "reason": "sin feed verificado"}
    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return {"status": "skipped", "reason": "sin feed verificado"}
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]: return {"status": "skipped", "reason": "sin feed verificado"}
    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return {"status": "skipped", "reason": "sin feed verificado"}
