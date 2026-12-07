"""Read Almoharín's municipal notice page and its public archive."""
from __future__ import annotations

import re
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://www.almoharin.es/tablon-de-anuncios/"
SEDE_BOARD_URL = "https://almoharin.sedelectronica.es/board/"
PORTLET_ID = "com_liferay_asset_publisher_web_portlet_AssetPublisherPortlet_INSTANCE_mhQHI2oc3CU1"
USER_AGENT = "homes-municipio-almoharin/1.0 (public read-only municipal capture)"
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DMY = re.compile(r"\b\d{1,2}\s+[a-záéíóú]+\s+\d{4}\b", re.I)
_CVE = re.compile(r"\bBOP-(\d{4}-\d+)\b", re.I)


def _iso_date(value: str) -> str | None:
    m = _DMY.search(value or "")
    if not m:
        return None
    bits = m.group(0).lower().split()
    month = _MONTHS.get(bits[1])
    if not month:
        return None
    try:
        return date(int(bits[2]), month, int(bits[0])).isoformat()
    except ValueError:
        return None


def parse_list_page(page: str, page_url: str) -> list[dict[str, Any]]:
    """Parse one official Liferay list page, preserving every listed item."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for card in soup.select(".card.card-horizontal"):
        link = card.select_one("a.card-title[href]")
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        url = urljoin(page_url, link["href"])
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "www.almoharin.es":
            continue
        doc_id = re.search(r"/content/id/(\d+)", parsed.path)
        if not doc_id:
            continue
        date_el = card.select_one(".card-metadata .date")
        date_text = date_el.get_text(" ", strip=True) if date_el else ""
        cve = _CVE.search(title)
        key = f"almoharin-web-{doc_id.group(1)}"
        records.setdefault(key, {
            "id": key,
            "fuente": "ayuntamiento_almoharin",
            "sede": "www.almoharin.es",
            "documento_id": doc_id.group(1),
            "url": url,
            "source_url": page_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "expediente": f"BOP-{cve.group(1)}" if cve else None,
        })
    return list(records.values())


def parse_detail(page: str, page_url: str) -> dict[str, Any]:
    """Extract source metadata and official attachments exposed on an item page."""
    soup = BeautifulSoup(page, "html.parser")
    region = soup.select_one(".te-tablon-de-anuncios-detail") or soup.select_one(".asset-full-content") or soup
    links: list[dict[str, str]] = []
    for anchor in region.select("a[href]"):
        url = urljoin(page_url, anchor["href"])
        if urlparse(url).scheme not in {"http", "https"}:
            continue
        links.append({"url": url, "titulo": anchor.get_text(" ", strip=True) or url})
    # These item pages expose their date as visible text in the detail card.
    detail_text = region.get_text(" ", strip=True)
    return {
        "fecha_publicacion": _iso_date(detail_text),
        "adjuntos": links,
    }


def _page_url(board_url: str, page_num: int) -> str:
    parts = urlparse(board_url)
    query = parse_qs(parts.query, keep_blank_values=True)
    query.update({
        "p_p_id": [PORTLET_ID],
        "p_p_lifecycle": ["0"],
        "p_p_state": ["normal"],
        "p_p_mode": ["view"],
        f"_{PORTLET_ID}_cur": [str(page_num)],
    })
    return urlunparse(parts._replace(query=urlencode(query, doseq=True)))


def _fetch(url: str, timeout: float = 40) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urlopen(request, timeout=timeout) as response:
        final_host = urlparse(response.geturl()).hostname
        if final_host not in {"www.almoharin.es", "almoharin.es"}:
            raise ValueError(f"Unexpected redirect host {final_host!r}")
        return response.read().decode(response.headers.get_content_charset() or "utf-8", "replace")


def read_municipal_boards(
    board_url: str = BOARD_URL,
    *,
    fetch: Callable[[str], str] = _fetch,
    delay_s: float = 0.1,
    max_pages: int = 20,
    detail_pages: bool = True,
) -> BoardResult:
    """Capture the complete public CMS list/archive without subject filtering."""
    by_id: dict[str, dict[str, Any]] = {}
    seen_page_sets: set[frozenset[str]] = set()
    pages = 0
    truncated = False
    for page_num in range(1, max_pages + 1):
        page_url = _page_url(board_url, page_num)
        try:
            body = fetch(page_url)
        except Exception:
            truncated = True
            break
        pages += 1
        rows = parse_list_page(body, page_url)
        if not rows:
            # Only page one is the published board; an empty page after page 1
            # is the CMS archive's end marker.
            if page_num == 1:
                # The canonical page can be valid even when it lacks portlet params.
                fallback = fetch(board_url)
                rows = parse_list_page(fallback, board_url)
                if not rows:
                    raise ValueError(f"Official municipal board returned no recognizable entries: {board_url}")
            else:
                break
        page_ids = frozenset(row["id"] for row in rows)
        if page_ids in seen_page_sets:
            # CMS may return the same page for an unsupported page index.
            truncated = True
            break
        seen_page_sets.add(page_ids)
        for row in rows:
            by_id.setdefault(row["id"], row)
        if page_num == max_pages:
            truncated = True
        if delay_s:
            time.sleep(delay_s)

    if detail_pages:
        for row in by_id.values():
            try:
                details = parse_detail(fetch(row["url"]), row["url"])
                if not row.get("fecha_publicacion"):
                    row["fecha_publicacion"] = details.get("fecha_publicacion")
                row.update({k: v for k, v in details.items() if k != "fecha_publicacion"})
            except Exception:
                truncated = True
            if delay_s:
                time.sleep(delay_s)

    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=pages, truncated=truncated)


class AlmoharinAyuntamientoAdapter(AyuntamientoAdapter):
    """Almoharín has no verified planning inventory; notices are independently readable."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        municipal = read_municipal_boards(board_url)
        by_id = {row["id"]: row for row in municipal.anuncios}
        truncated = municipal.truncated
        clicks = municipal.clicks
        try:
            sede = read_board(str(self.config.get("sede_board_url") or SEDE_BOARD_URL), delay_s=0)
            clicks += sede.clicks
            truncated = truncated or sede.truncated
            for row in sede.anuncios:
                by_id.setdefault(row["id"], row)
        except Exception:
            # Keep the municipal CMS capture while exposing the inaccessible official mirror.
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
