"""Potes public notice board and its official BOC municipal archive."""
from __future__ import annotations

import hashlib
import re
import time
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://potes.sedelectronica.es/board/"
BOC_URL = "https://www.cantabria.es/web/boc/todos/-/categories/6802366"
USER_AGENT = "homes-municipio-potes/1.0"
MAX_BOC_PAGES = 20
DATE_RE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
BOC_CODE_RE = re.compile(r"BOC-\d{4}-\d+", re.I)


def _iso_date(value: str) -> str | None:
    match = DATE_RE.fullmatch(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


def parse_boc_page(page: str, page_url: str = BOC_URL) -> tuple[list[dict[str, Any]], list[str], int | None]:
    """Parse one page of the Potes issuer category and its page links."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for item_index, item in enumerate(soup.select(".anuncio")):
        title_node = item.select_one(".titulo")
        if title_node is None:
            continue
        issuer = item.select_one(".categoria.emisor")
        title = title_node.get_text(" ", strip=True)
        pdf_links: list[dict[str, str]] = []
        notice_code = None
        for anchor in item.select('a[href*="verAnuncioAction"]'):
            url = urljoin(page_url, anchor.get("href", ""))
            label = anchor.get_text(" ", strip=True)
            code_match = BOC_CODE_RE.search(label)
            if code_match:
                notice_code = code_match.group(0).upper()
            if urlparse(url).scheme in ("http", "https"):
                pdf_links.append({"url": url, "titulo": label})
        date_node = item.select_one(".fecha-completa")
        publication_date = _iso_date(date_node.get_text(" ", strip=True)) if date_node else None
        cats = [node.get_text(" ", strip=True) for node in item.select(".categoria")]
        procedure = next((name for name in cats if name.upper() in {"ORD", "EXTRACTO"}), None)
        issuer_name = issuer.get_text(" ", strip=True) if issuer else None
        published_categories = [name for name in cats if name != issuer_name and name != procedure]
        doc_identity = (
            notice_code
            or (urlparse(pdf_links[0]["url"]).query if pdf_links else "")
            or f"{page_url}|{title}|{publication_date or ''}|{item_index}"
        )
        stable_id = "potes-boc-" + hashlib.sha256(doc_identity.encode("utf-8")).hexdigest()[:20]
        records.append({
            "id": stable_id,
            "fuente_origen": "boc_cantabria_potes",
            "url": pdf_links[0]["url"] if pdf_links else BOC_URL,
            "url_fuente": BOC_URL,
            "titulo": title,
            "fecha_publicacion": publication_date,
            "codigo_boc": notice_code,
            "categoria": published_categories[0] if published_categories else None,
            "subcategoria": published_categories[1] if len(published_categories) > 1 else None,
            "categorias": cats,
            "procedimiento": procedure,
            "adjuntos": pdf_links,
            **({"emisor": issuer_name} if issuer_name else {}),
        })

    page_links: list[str] = []
    for anchor in soup.select(".pagination a[href]"):
        href = urljoin(page_url, anchor.get("href", ""))
        if urlparse(href).hostname == "www.cantabria.es" and "/web/boc/todos" in urlparse(href).path:
            query = parse_qs(urlparse(href).query)
            # Liferay links page 1 separately even though the category URL is page 1.
            if any(name.endswith("_cur") and values == ["1"] for name, values in query.items()):
                continue
            page_links.append(href)
    # Keep pagination navigation only, not category links inside a result.
    total = None
    summary = soup.select_one(".pagination-results")
    if summary:
        count_match = re.search(r"de\s+(\d+)\s+resultados", summary.get_text(" ", strip=True), re.I)
        if count_match:
            total = int(count_match.group(1))
    if not records and total != 0:
        raise ValueError(f"{page_url}: BOC category response has no recognized notices")
    return records, list(dict.fromkeys(page_links)), total


class PotesAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads Gestiona's active board plus the dedicated Cantabria BOC Potes archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.potes.es")

    def read_anuncios(
        self,
        board_url: str,
        *,
        board_reader: Callable[..., BoardResult] = read_board,
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> BoardResult:
        records: list[dict[str, Any]] = []
        truncated = False
        clicks = 0
        try:
            board = board_reader(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            records.extend(board.anuncios)
            clicks += board.clicks
            truncated = board.truncated
        except Exception:
            # Keep any accessible official mirror results, but never claim completeness.
            truncated = True

        client = session or requests.Session()
        client.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        pending = [BOC_URL]
        visited: set[str] = set()
        by_key: dict[str, dict[str, Any]] = {}
        while pending and len(visited) < MAX_BOC_PAGES:
            page_url = pending.pop(0)
            if page_url in visited:
                continue
            visited.add(page_url)
            try:
                response = client.get(page_url, timeout=30)
                response.raise_for_status()
                rows, page_links, count = parse_boc_page(response.text, response.url)
            except Exception:
                truncated = True
                break
            # The pagination controls, rather than a result count that can contain
            # repeated gazette entries, determine whether every archive page ran.
            for record in rows:
                key = str(record["id"])
                by_key.setdefault(key, record)
            for link in page_links:
                if link not in visited and link not in pending:
                    pending.append(link)
            if len(visited) < MAX_BOC_PAGES:
                sleep(0)
        if pending:
            truncated = True
        # Deduplicate only cross-source copies. Distinct BOC issue IDs can share
        # the same title and publication date and must remain separate notices.
        existing_board = {
            (_norm(str(row.get("titulo") or "")), str(row.get("fecha_publicacion") or "")): row
            for row in records
        }
        for row in by_key.values():
            key = (_norm(str(row.get("titulo") or "")), str(row.get("fecha_publicacion") or ""))
            match = existing_board.get(key)
            if match is None:
                records.append(row)
            else:
                match.setdefault("otras_fuentes", []).append(row["url"])
                match.setdefault("adjuntos", []).extend(row.get("adjuntos", []))
        return BoardResult(board_url=board_url, anuncios=records, clicks=clicks + max(0, len(visited) - 1), truncated=truncated)

    # This municipality has no verified live planning-project feed or public licence register.
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_disabled(out_jsonl, "No verified municipal planning-project publication feed; the PGOU is an approved plan, not an active project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_disabled(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
