"""Public municipal notice capture and documentary planning inventory for Ivars d'Urgell."""
from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://ivarsdurgell.eadministracio.cat/board"
DDL = "https://ivarsurgell.ddl.net"
NOTICE_SEEDS = (DDL + "/tramits/tauler-electronic", DDL + "/tramits/altres-publicacions")
PLANNING = DDL + "/ajuntament/informacio-urbanistica"
UA = "homes-municipio-ivars-d-urgell/1.0"
_DATE = re.compile(r"(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?!\d)")
_MONTHS = {"gener": 1, "febrer": 2, "març": 3, "abril": 4, "maig": 5, "juny": 6,
           "juliol": 7, "agost": 8, "setembre": 9, "octubre": 10, "novembre": 11, "desembre": 12}


def _get(url: str) -> str:
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=40) as response:
        if response.status >= 400:
            raise OSError(f"HTTP {response.status}: {url}")
        return response.read(5_000_001).decode(response.headers.get_content_charset() or "utf-8", "replace")


def _iso(text: str) -> str | None:
    m = _DATE.search(text)
    if m:
        d, mo, y = map(int, m.groups())
        try:
            return date(y, mo, d).isoformat()
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", text.lower())
    if m and m.group(2) in _MONTHS:
        try:
            return date(int(m.group(3)), _MONTHS[m.group(2)], int(m.group(1))).isoformat()
        except ValueError:
            pass
    return None


def _record(title: str, url: str, source: str, context: str, attachment: str | None = None) -> dict[str, Any]:
    # The document URL is the stable identity across duplicate links and mirrors.
    digest = hashlib.sha256(url.encode()).hexdigest()[:24]
    row: dict[str, Any] = {"id": "ivars-" + digest, "fuente": "ivars_d_urgell", "sede": urlparse(source).netloc,
                           "url": url, "titulo": title, "fecha_publicacion": _iso(context),
                           "descripcion": context[:1800], "fuente_url": source}
    if attachment:
        row["adjuntos"] = [attachment]
    return row


def parse_board(html: str, board_url: str = BOARD) -> list[dict[str, Any]]:
    """Read every exposed announcement row, irrespective of its original section/category."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href*="preview-document/"]'):
        target = urljoin(board_url, unescape(link.get("href", "")))
        tr = link.find_parent("tr")
        context = " ".join((tr or link.parent or link).stripped_strings)
        title = link.get("title") or " ".join(link.stripped_strings)
        row = _record(title, target, board_url, context)
        row["documento_id"] = target.rstrip("/").rsplit("/", 1)[-1]
        records.setdefault(row["id"], row)
    return list(records.values())


def parse_publications(html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    pages: list[str] = []
    root = urlparse(DDL)
    for a in soup.select("a[href]"):
        target = urljoin(page_url, unescape(a["href"]))
        p = urlparse(target)
        title = " ".join(a.stripped_strings)
        if p.netloc != root.netloc or not title or target.startswith("#"):
            continue
        if (p.path.startswith(("/tramits/tauler-electronic", "/tramits/altres-publicacions"))
                and p.path != urlparse(page_url).path and "@@download" not in p.path
                and not re.search(r"\.(pdf|docx?)(?:/|$)", p.path, re.I)):
            pages.append(target)
        if not (p.path.startswith("/tramits/tauler-electronic") or p.path.startswith("/tramits/altres-publicacions")):
            continue
        if p.path == urlparse(page_url).path or p.path.endswith(("/tauler-electronic", "/altres-publicacions")):
            continue
        context = " ".join((a.find_parent(["li", "article", "div"]) or a.parent or a).stripped_strings)
        attachment = target if re.search(r"\.(pdf|docx?)(?:/|$)", p.path, re.I) or "@@download" in p.path else None
        row = _record(title, target, page_url, context, attachment)
        records.setdefault(row["id"], row)
    return list(records.values()), pages


def capture_notices(fetch=_get, board_url: str = BOARD) -> BoardResult:
    board_html = fetch(board_url)
    notices = {r["id"]: r for r in parse_board(board_html, board_url)}
    truncated = False
    # AOC exposes each subject and the historical archive as public Wicket
    # views on the same board. Visit every exposed long x= view; never infer or
    # enumerate private endpoints.
    soup = BeautifulSoup(board_html, "html.parser")
    board_views = set()
    for link in soup.select('a[href]'):
        target = urljoin(board_url, unescape(link["href"]))
        parsed = urlparse(target)
        if parsed.netloc == urlparse(board_url).netloc and parsed.path.rstrip("/") == urlparse(board_url).path.rstrip("/") and len(parsed.query) > 80:
            board_views.add(target)
    board_pages = 0
    for page in sorted(board_views):
        if board_pages >= 40:
            truncated = True
            break
        try:
            notices.update((r["id"], r) for r in parse_board(fetch(page), page))
            board_pages += 1
        except Exception:
            truncated = True
    visited: set[str] = set()
    queue = deque(NOTICE_SEEDS)
    while queue and len(visited) < 30:
        page = queue.popleft()
        if page in visited:
            continue
        visited.add(page)
        try:
            html = fetch(page)
        except Exception:
            truncated = True
            continue
        found, more = parse_publications(html, page)
        notices.update((row["id"], row) for row in found)
        queue.extend(u for u in more if u not in visited)
    if queue:
        truncated = True
    if not notices:
        raise ValueError(f"No public notice rows exposed by official sources; board: {board_url}")
    return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=board_pages + max(0, len(visited) - 2), truncated=truncated)


class IvarsDUrgellAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or DDL)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return capture_notices(board_url=board_url)

    @staticmethod
    def parse_projects(html: str, url: str = PLANNING) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        rows: dict[str, dict[str, Any]] = {}
        for a in soup.select('a[href]'):
            title = " ".join(a.stripped_strings)
            target = urljoin(url, a["href"])
            if not title or urlparse(target).netloc != urlparse(DDL).netloc or not re.search(r"(POUM|urban|planej|projecte|pla parcial|modificaci)", title, re.I):
                continue
            key = "ivars-proy-" + hashlib.sha256(target.encode()).hexdigest()[:18]
            rows[key] = {"id": key, "municipio": "Ivars d'Urgell", "codigo_ine": "25113", "titulo": title,
                         "tipo": "planeamiento o proyecto urbanístico", "url": target, "inventory_url": url,
                         "source": "ayuntamiento", "origen": "documentacion_urbanistica_municipal",
                         "publication_ready": False, "geometry_status": "No se publica geometría verificable"}
        if not rows:
            raise ValueError("La página municipal no expone enlaces verificables de planeamiento/proyectos")
        return list(rows.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        html = _get(PLANNING)
        rows = self.parse_projects(html)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
