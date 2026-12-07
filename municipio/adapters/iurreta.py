"""Lectura pública del tablón de anuncios municipal de Iurreta."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://www.iurreta.eus"
ALL = BASE + "/es-ES/Tramites/tablonanuncios/Paginas/todos-los-anuncios.aspx"
LANDING = BASE + "/es-ES/Tramites/tablonanuncios/Paginas/default.aspx"
ARCHIVE = BASE + "/es-ES/Tramites/tablonanuncios/Paginas/anteriores.aspx"
LEGACY = BASE + "/es-ES/Ayuntamiento/tablondeanuncios/Paginas/default.aspx"
_DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\s*[-–]\s*(\d{1,2})/(\d{1,2})/(\d{4})")
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_DETAIL = re.compile(r"/Tramites/tablonanuncios/ayuntamiento/Paginas/[^/?#]+\.aspx$", re.I)


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _absolute(url: str, base: str) -> str | None:
    result = urljoin(base, url.strip())
    parsed = urlparse(result)
    if parsed.scheme not in {"http", "https"} or parsed.hostname != "www.iurreta.eus":
        return None
    return result


def parse_board_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Return notice records and same-board pagination URLs from a rendered list page."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for card in soup.select("div.princiNews"):
        detail_anchor = next((a for a in card.select("a[href]")
                              if _DETAIL.search(urlparse(urljoin(page_url, a.get("href", ""))).path)), None)
        if detail_anchor is None:
            continue
        detail_url = _absolute(detail_anchor.get("href", ""), page_url)
        if not detail_url:
            continue
        title = detail_anchor.get_text(" ", strip=True)
        if not title:
            continue
        text = " ".join(card.stripped_strings)
        category_match = re.search(r"Categoría:\s*(.*?)\s*(?=Tiempo de vigencia:|Edicto o anuncio:|$)", text, re.I)
        sender_match = re.search(r"Remitente:\s*(.*?)\s*(?=Categoría:|Tiempo de vigencia:|$)", text, re.I)
        range_match = _DATE_RANGE.search(text)
        pub_date = _iso(*range_match.groups()[:3]) if range_match else None
        end_date = _iso(*range_match.groups()[3:]) if range_match else None
        attachments = []
        for anchor in card.select("a[href]"):
            href = _absolute(anchor.get("href", ""), page_url)
            label = anchor.get_text(" ", strip=True)
            if href and href != detail_url and (urlparse(href).path.lower().endswith((".pdf", ".doc", ".docx", ".odt"))):
                attachments.append({"titulo": label or title, "url": href})
        identity = hashlib.sha256(detail_url.encode("utf-8")).hexdigest()[:24]
        records[detail_url] = {
            "id": f"iurreta-{identity}",
            "fuente": "tablon_municipal_iurreta",
            "url": detail_url,
            "url_tablero": page_url,
            "titulo": title,
            "fecha_inicio_vigencia": pub_date,
            "fecha_fin_vigencia": end_date,
            "categoria": category_match.group(1).strip() if category_match else None,
            "remitente": sender_match.group(1).strip() if sender_match else None,
            "descripcion": None,
            "expediente": None,
            "procedimiento": None,
            "adjuntos": attachments,
        }

    pagination: list[str] = []
    base_path = urlparse(page_url).path
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(target)
        if parsed.hostname != "www.iurreta.eus" or parsed.path != base_path:
            continue
        query = parse_qs(parsed.query)
        if query.get("page", [""])[0].isdigit():
            pagination.append(urlunparse(parsed))
    return list(records.values()), list(dict.fromkeys(pagination))


def _category_urls(page: str) -> list[str]:
    soup = BeautifulSoup(page, "html.parser")
    out = []
    prefix = "/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/"
    for anchor in soup.select("a[href]"):
        target = urljoin(BASE, anchor.get("href", ""))
        parsed = urlparse(target)
        if (parsed.hostname == "www.iurreta.eus" and parsed.path.startswith(prefix)
                and parsed.path.lower().endswith(".aspx") and "anuncio-" not in parsed.path.lower()):
            out.append(urlunparse(parsed))
    return list(dict.fromkeys(out))


def parse_legacy_page(page: str, page_url: str = LEGACY) -> list[dict[str, Any]]:
    """Capture the older static notice-board archive linked from Ayuntamiento."""
    soup = BeautifulSoup(page, "html.parser")
    rows = {}
    prefix = "/es-ES/Ayuntamiento/tablondeanuncios/Documents/"
    for anchor in soup.select("a[href]"):
        href = _absolute(anchor.get("href", ""), page_url)
        if not href or not urlparse(href).path.startswith(prefix):
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        rows[href] = {
            "id": "iurreta-" + hashlib.sha256(href.encode("utf-8")).hexdigest()[:24],
            "fuente": "tablon_municipal_iurreta_archivo_estatico",
            "url": page_url,
            "url_tablero": page_url,
            "titulo": title,
            "fecha_inicio_vigencia": None,
            "fecha_fin_vigencia": None,
            "categoria": None,
            "remitente": "Ayuntamiento de Iurreta",
            "descripcion": None,
            "expediente": None,
            "procedimiento": None,
            "adjuntos": [{"titulo": title, "url": href}],
        }
    return list(rows.values())


def _fetch(url: str, user_agent: str, timeout: float) -> str:
    request = Request(url, headers={"User-Agent": user_agent})
    with urlopen(request, timeout=timeout) as response:
        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type.lower():
            raise ValueError(f"Respuesta no HTML en {url}: {content_type}")
        body = response.read(3_000_001)
        if len(body) > 3_000_000:
            raise ValueError(f"Página demasiado grande: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def read_iurreta_board(
    board_url: str,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = 200,
    timeout: float = 30,
    user_agent: str = "homes-municipio-iurreta/1.0",
) -> BoardResult:
    """Read the current list, all municipal category lists, and every archive page."""
    if urlparse(board_url).hostname != "www.iurreta.eus":
        raise ValueError("El tablón debe pertenecer al dominio oficial www.iurreta.eus")
    fetch_page = fetch or (lambda url: _fetch(url, user_agent, timeout))
    # Landing supplies category routes; ALL is the current combined list; ARCHIVE
    # supplies the historic list. Category routes include public archive pages too.
    queue = [board_url, LANDING, ARCHIVE, LEGACY]
    seen_pages: set[str] = set()
    by_id: dict[str, dict[str, Any]] = {}
    truncated = False
    while queue:
        url = queue.pop(0)
        if url in seen_pages:
            continue
        if len(seen_pages) >= max_pages:
            truncated = True
            break
        seen_pages.add(url)
        try:
            page = fetch_page(url)
        except Exception:
            truncated = True
            continue
        rows, pagination = parse_board_page(page, url)
        # A page is valid only when it is a recognized SharePoint municipal board.
        lowered = page.lower()
        if ("www.iurreta.eus" not in lowered
                or not any(marker in lowered for marker in ("tablonanuncios", "tablondeanuncios"))):
            truncated = True
            continue
        for row in rows:
            by_id.setdefault(row["id"], row)
        if url == LEGACY:
            for row in parse_legacy_page(page, url):
                by_id.setdefault(row["id"], row)
        for target in pagination:
            if target not in seen_pages:
                queue.append(target)
        if url == LANDING:
            for target in _category_urls(page):
                if target not in seen_pages:
                    queue.append(target)
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                       clicks=max(0, len(seen_pages) - 1), truncated=truncated)


class IurretaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_iurreta_board(board_url, user_agent=self.config.get("user_agent", "homes-municipio-iurreta/1.0"))

    @staticmethod
    def _disabled(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified structured feed of municipal project cases")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public structured licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
