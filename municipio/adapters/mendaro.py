"""Read Mendaro's public municipal notice archive and its Gestiona mirror."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.mendaro.eus/es/tablon-anuncios"
BOARD_URL = "https://mendaro.egoitzaelektronikoa.eus/board"
USER_AGENT = "homes-municipio-mendaro/1.0"
DATE_RE = re.compile(r"(\d{1,2})[·•./](\d{1,2})[·•./](\d{4})")
EXP_RE = re.compile(r"(?:expediente|espedientea)\s*[:#]?\s*([\w./-]+)", re.I)


def _iso(text: str) -> str | None:
    match = DATE_RE.search(text or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _archive_page_url(page_url: str, page_number: int) -> str:
    """Set Liferay's actual AssetPublisher cursor while retaining its context."""
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    split = urlsplit(page_url)
    query = parse_qsl(split.query, keep_blank_values=True)
    cursor_key = next((key for key, _ in query if key.endswith("_cur")), None)
    if cursor_key is None:
        raise ValueError("Liferay archive pagination cursor missing")
    query = [(key, str(page_number) if key == cursor_key else value) for key, value in query]
    return urlunsplit((split.scheme, split.netloc, split.path, urlencode(query), split.fragment))


def parse_archive_page(document: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(document, "html.parser")
    grouped: dict[tuple[str, str | None, str | None], dict[str, Any]] = {}
    for item in soup.select(".documento"):
        title_el = item.select_one(".datos .titulo")
        if not title_el:
            continue
        title = title_el.get_text(" ", strip=True)
        description = item.select_one(".descripcion")
        desc_text = description.get_text(" ", strip=True) if description else ""
        start_match = re.search(r"Fecha\s+inicio\s*:\s*([^F]+?)(?=Fecha\s+fin|$)", desc_text, re.I)
        end_match = re.search(r"Fecha\s+fin\s*:\s*(.+)$", desc_text, re.I)
        start = _iso(start_match.group(1)) if start_match else None
        end = _iso(end_match.group(1)) if end_match else None
        key = (re.sub(r"\s+", " ", title).casefold(), start, end)
        rec = grouped.setdefault(key, {
            "titulo": title, "fecha_publicacion": start, "fecha_fin": end,
            "descripcion": desc_text or None, "categoria": None, "procedimiento": None,
            "expediente": None, "adjuntos": [], "fuentes": [],
        })
        for link in item.select("a[href]"):
            href = urljoin(page_url, link.get("href", ""))
            if urlparse(href).hostname == "www.mendaro.eus" and "/documents/" in urlparse(href).path:
                if href not in rec["adjuntos"]:
                    rec["adjuntos"].append(href)
        if page_url not in rec["fuentes"]:
            rec["fuentes"].append(page_url)
        expediente = EXP_RE.search(title + " " + desc_text)
        if expediente:
            rec["expediente"] = expediente.group(1)
    rows = []
    for rec in grouped.values():
        identity = "|".join((rec["titulo"].casefold(), rec["fecha_publicacion"] or "", rec["fecha_fin"] or ""))
        stable = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        rows.append({"id": "mendaro-archive-" + stable, "fuente": "mendaro_web_archive",
                     "url": rec["adjuntos"][0] if rec["adjuntos"] else page_url,
                     "source_url": page_url, **rec})
    return rows


class MendaroAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config or {}, base_url or "https://www.mendaro.eus")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return the deduplicated union of archive pages and current Gestiona board."""
        truncated = False
        clicks = 0
        collected: dict[str, dict[str, Any]] = {}
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.1)))
            clicks += board.clicks
            truncated = truncated or board.truncated
            for row in board.anuncios:
                row = {**row, "fuente": "gestiona", "source_url": board_url}
                collected[self._dedupe_key(row)] = row
        except Exception:
            # Archive capture remains useful; a missing mirror must be reflected.
            truncated = True

        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", USER_AGENT)}
        docs: dict[int, str] = {}
        pages: dict[int, str] = {}
        try:
            response = session.get(ARCHIVE_URL, headers=headers, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != "www.mendaro.eus":
                raise ValueError("Unexpected archive redirect")
            first = response.text
            pages = {1: response.url}
            soup = BeautifulSoup(first, "html.parser")
            page_numbers = set()
            for anchor in soup.select("a[href]"):
                href = urljoin(response.url, anchor["href"])
                if urlparse(href).hostname != "www.mendaro.eus":
                    continue
                cursor = next((v for k, v in parse_qs(urlparse(href).query).items() if k.endswith("_cur")), None)
                if cursor and cursor[0].isdigit():
                    page_numbers.add(int(cursor[0]))
                    pages[int(cursor[0])] = href
            max_page = max(page_numbers, default=1)
            if max_page > 100:
                truncated = True
                max_page = 100
            docs = {1: first}
            for number in range(2, max_page + 1):
                page_url = pages.get(number)
                if page_url is None:
                    page_url = _archive_page_url(response.url, number)
                page_response = session.get(page_url, headers=headers, timeout=30)
                page_response.raise_for_status()
                if urlparse(page_response.url).hostname != "www.mendaro.eus":
                    raise ValueError("Unexpected archive pagination redirect")
                docs[number] = page_response.text
                clicks += 1
        except Exception:
            truncated = True
        for number, body in docs.items():
            page_url = pages.get(number, ARCHIVE_URL)
            try:
                page_rows = parse_archive_page(body, page_url)
            except Exception:
                truncated = True
                continue
            for row in page_rows:
                key = self._dedupe_key(row)
                if key in collected:
                    current = collected[key]
                    current.setdefault("adjuntos", [])
                    for attachment in row.get("adjuntos", []):
                        if attachment not in current["adjuntos"]:
                            current["adjuntos"].append(attachment)
                else:
                    collected[key] = row
        return BoardResult(board_url=board_url, anuncios=list(collected.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _dedupe_key(row: dict[str, Any]) -> str:
        title = re.sub(r"\s+", " ", str(row.get("titulo", ""))).casefold()
        return "|".join((title, str(row.get("fecha_publicacion") or ""), str(row.get("fecha_fin") or "")))

    def backfill_proyectos(self, out_jsonl):
        raise RuntimeError("No reliable current municipal planning project feed verified")

    def update_proyectos(self, out_jsonl, state_path):
        raise RuntimeError("No reliable current municipal planning project feed verified")

    def backfill_licencias(self, out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    update_licencias = backfill_licencias
