"""Read Brozas's current Gestiona board and official municipal notice archive."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import date
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_BOARD = "https://www.brozas.es/tablon-de-anuncios"
SEDE_BOARD = "https://brozas.sedelectronica.es/board/"
BANDOMOVIL_BOARD = "https://bandomovil.com/brozas"
ASSET_PORTLET = "com_liferay_asset_publisher_web_portlet_AssetPublisherPortlet_INSTANCE_mhQHI2oc3CU1"
# The municipal Liferay portlet accepts a larger delta and returns its full
# historical archive (currently 217 entries) in one response. Tests also cover
# the cursor loop used if a future portal response spans multiple pages.
PAGE_SIZE = 500
MAX_PAGES = 100
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
DATE_RE = re.compile(r"\b(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})\b")
REF_RE = re.compile(r"\bBOP-\d{4}-\d+\b", re.I)


def _request(url: str, user_agent: str) -> str:
    req = Request(url, headers={"User-Agent": user_agent})
    with urlopen(req, timeout=30) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status}: {url}")
        return response.read().decode("utf-8", "replace")


def _page_url(page: int) -> str:
    query = {
        "p_p_id": ASSET_PORTLET,
        "p_p_lifecycle": "0",
        "p_p_state": "normal",
        "p_p_mode": "view",
        f"_{ASSET_PORTLET}_cur": str(page),
        f"_{ASSET_PORTLET}_delta": str(PAGE_SIZE),
    }
    return MUNICIPAL_BOARD + "?" + urlencode(query)


def _published_date(text: str) -> str | None:
    match = DATE_RE.search(text)
    if not match:
        return None
    day, month, year = match.groups()
    number = MONTHS.get(month.lower())
    if not number:
        return None
    try:
        return date(int(year), number, int(day)).isoformat()
    except ValueError:
        return None


def parse_archive_page(page_html: str, page_url: str = MUNICIPAL_BOARD) -> list[dict[str, Any]]:
    """Parse all notice cards on one municipal archive page."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: list[dict[str, Any]] = []
    for link in soup.select("a.card-title[href]"):
        title = link.get_text(" ", strip=True)
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "www.brozas.es":
            continue
        asset_id = re.search(r"/content/id/(\d+)", parsed.path)
        reference = REF_RE.search(title)
        identity = asset_id.group(1) if asset_id else target
        stable_id = "brozas-web-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        records.append({
            "id": stable_id,
            "fuente": "portal_municipal_brozas",
            "fuente_url": MUNICIPAL_BOARD,
            "url": target,
            "titulo": title,
            "expediente": reference.group(0).upper() if reference else None,
            "documento_id": asset_id.group(1) if asset_id else None,
            "fecha_publicacion": None,
        })
    return records


def enrich_archive_record(record: dict[str, Any], detail_html: str) -> dict[str, Any]:
    """Add only fields explicitly shown on the published municipal detail page."""
    soup = BeautifulSoup(detail_html, "html.parser")
    text = soup.get_text(" ", strip=True)
    result = dict(record)
    result["fecha_publicacion"] = _published_date(text)
    attachments = []
    for link in soup.select("a[href]"):
        target = urljoin(record["url"], link["href"])
        if urlparse(target).scheme in {"http", "https"} and urlparse(target).hostname and urlparse(target).hostname.endswith(".dip-caceres.es"):
            attachments.append({"titulo": link.get_text(" ", strip=True) or record.get("expediente") or "Documento", "url": target})
    if attachments:
        result["adjuntos"] = attachments
    return result


def parse_bandomovil_page(page_html: str) -> list[dict[str, Any]]:
    """Parse all public posts exposed on Brozas Informa's current list."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: list[dict[str, Any]] = []
    for link in soup.select("ul.post-list a[href^='/brozas/']"):
        path = urlparse(link["href"]).path.rstrip("/")
        match = re.fullmatch(r"/brozas/(\d+)/0", path)
        if not match:
            continue
        post = link.select_one(".post")
        if not post:
            continue
        title = post.select_one(".post-category h3")
        published = post.select_one(".post-publication")
        badge = post.select_one(".badge")
        body = post.select_one(".comunicadobody")
        record: dict[str, Any] = {
            "id": "brozas-bandomovil-" + match.group(1),
            "fuente": "bandomovil_brozas",
            "fuente_url": BANDOMOVIL_BOARD,
            "url": urljoin(BANDOMOVIL_BOARD, link["href"]),
            "documento_id": match.group(1),
            "titulo": title.get_text(" ", strip=True) if title else "",
            "fecha_publicacion": None,
            "categoria": badge.get_text(" ", strip=True) if badge else None,
            "descripcion": body.get_text(" ", strip=True) if body else None,
        }
        if published:
            record["fecha_publicacion"] = _bandomovil_date(published.get_text(" ", strip=True))
        attachments = []
        if body:
            for image in body.select("ul.adjuntos img[src]"):
                target = urljoin(BANDOMOVIL_BOARD, image["src"])
                if urlparse(target).scheme in {"http", "https"}:
                    attachments.append({"titulo": image.get("alt") or record["titulo"], "url": target})
        if attachments:
            record["adjuntos"] = attachments
        records.append(record)
    return records


def _bandomovil_date(text: str) -> str | None:
    match = DATE_RE.search(text.replace("-", " "))
    if not match:
        return None
    day, month, year = match.groups()
    number = MONTHS.get(month.lower())
    if not number:
        return None
    try:
        return date(int(year), number, int(day)).isoformat()
    except ValueError:
        return None


def enrich_bandomovil_record(record: dict[str, Any], detail_html: str) -> dict[str, Any]:
    soup = BeautifulSoup(detail_html, "html.parser")
    result = dict(record)
    body = soup.select_one(".comunicadobody")
    if body:
        result["descripcion"] = body.get_text(" ", strip=True)
        attachments = []
        for image in body.select("ul.adjuntos img[src]"):
            target = urljoin(BANDOMOVIL_BOARD, image["src"])
            if urlparse(target).scheme in {"http", "https"}:
                attachments.append({"titulo": image.get("alt") or record["titulo"], "url": target})
        if attachments:
            result["adjuntos"] = attachments
    return result


class BrozasAyuntamientoAdapter(AyuntamientoAdapter):
    """Union reader for the municipal Liferay archive and the live Gestiona board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.user_agent = str((config or {}).get("user_agent") or "homes-municipio-brozas/1.0")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[str], str] | None = None,
        gestion_reader: Callable[..., BoardResult] = read_board,
        sleep: Callable[[float], None] = time.sleep,
    ) -> BoardResult:
        fetch = fetch or (lambda url: _request(url, self.user_agent))
        by_id: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        try:
            current_board = gestion_reader(board_url)
            for record in current_board.anuncios:
                # Both the current board and the archive can carry the same BOP item.
                key = record.get("expediente") or record.get("documento_id") or record["id"]
                by_id.setdefault("ref:" + str(key), record)
            clicks += current_board.clicks
            truncated = current_board.truncated
        except Exception:
            truncated = True

        # Brozas links “Bando Móvil” to this official public communications feed.
        # Only the list currently exposed by the service is crawled; no hidden
        # post IDs are guessed.
        try:
            bando_html = fetch(BANDOMOVIL_BOARD)
            clicks += 1
            bando_records = parse_bandomovil_page(bando_html)
            for record in bando_records:
                try:
                    detail_html = fetch(record["url"])
                    clicks += 1
                    record = enrich_bandomovil_record(record, detail_html)
                except Exception:
                    truncated = True
                by_id.setdefault("id:" + str(record["id"]), record)
        except Exception:
            truncated = True

        seen_pages: set[str] = set()
        page = 1
        while page <= MAX_PAGES:
            page_url = _page_url(page)
            if page_url in seen_pages:
                truncated = True
                break
            seen_pages.add(page_url)
            try:
                page_html = fetch(page_url)
            except Exception:
                truncated = True
                break
            clicks += 1
            page_records = parse_archive_page(page_html, page_url)
            if not page_records:
                break
            for record in page_records:
                try:
                    detail_html = fetch(record["url"])
                    clicks += 1
                    record = enrich_archive_record(record, detail_html)
                except Exception:
                    truncated = True
                key = "ref:" + str(record["expediente"]) if record.get("expediente") else "id:" + str(record["id"])
                by_id.setdefault(key, record)
            if len(page_records) < PAGE_SIZE:
                break
            page += 1
            sleep(0.05)
        else:
            truncated = True

        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=clicks,
            truncated=truncated,
        )

    @staticmethod
    def _disabled(out_jsonl):
        from pathlib import Path
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl): return self._disabled(out_jsonl)
    def update_licencias(self, out_jsonl, state_path): return self._disabled(out_jsonl)
    def backfill_proyectos(self, out_jsonl): return self._disabled(out_jsonl)
    def update_proyectos(self, out_jsonl, state_path): return self._disabled(out_jsonl)
