from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BANDOMOVIL_URL = "https://www.bandomovil.com/web.php?id=9&municipio=castropodame&sec=bando&pag=0"
MUNICIPAL_BOARD_URL = "https://aytocastropodame.com/ayuntamiento/tablon-anuncios/"
_DATE = re.compile(r"(\d{1,2})-([A-Za-zÁÉÍÓÚáéíóú]+)-(\d{4})")
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso_date(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    day, month, year = match.groups()
    month_number = _MONTHS.get(month.lower())
    if not month_number:
        return None
    return f"{int(year):04d}-{month_number:02d}-{int(day):02d}"


def parse_bandomovil_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str], list[int]]:
    """Parse one public Castropodame Informa archive page without filtering posts."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for link in soup.select('a.external[href^="/castropodame/"]'):
        match = re.fullmatch(r"/castropodame/(\d+)/(\d+)", link.get("href", ""))
        card = link.select_one(".post")
        if not match or not card:
            continue
        title_node = card.select_one(".post-category h3")
        date_node = card.select_one(".post-publication")
        category_node = card.select_one(".badge")
        body = card.select_one(".comunicadobody")
        if not title_node:
            continue
        attachments: list[dict[str, str]] = []
        if body:
            for attachment in body.select("a[href]"):
                href = urljoin(page_url, attachment.get("href", ""))
                if href.startswith("https://www.bandomovil.com/") and href != page_url:
                    attachments.append({"url": href, "nombre": attachment.get_text(" ", strip=True)})
            for image in body.select("img[src]"):
                href = urljoin(page_url, image.get("src", ""))
                attachments.append({"url": href, "nombre": ""})
        post_id = match.group(1)
        published_text = date_node.get_text(" ", strip=True) if date_node else ""
        rows.append({
            "id": f"bandomovil-castropodame-{post_id}",
            "fuente_original": "bandomovil",
            "documento_id": post_id,
            "url": urljoin(page_url, link.get("href", "")),
            "titulo": title_node.get_text(" ", strip=True),
            "fecha_publicacion": _iso_date(published_text),
            "categoria": category_node.get_text(" ", strip=True) if category_node else None,
            "descripcion": body.get_text(" ", strip=True) if body else None,
            "adjuntos": attachments,
        })
    pages = []
    for anchor in soup.select("a.numerador[onclick]"):
        match = re.search(r"pag=(\d+)", anchor.get("onclick", ""))
        if match:
            pages.append(int(match.group(1)))
    attachment_links = sorted({item["url"] for row in rows for item in row["adjuntos"]})
    return rows, attachment_links, pages


def _page_url(base: str, page_number: int) -> str:
    parts = urlsplit(base)
    query = parse_qs(parts.query, keep_blank_values=True)
    query["pag"] = [str(page_number)]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), parts.fragment))


class CastropodameAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter municipal; proyectos/licencias desactivados por falta de feed fiable."""

    def _empty(self, out_jsonl: Path, *, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, reason="No verified municipal planning/project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, reason="No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the Gestiona board with the town's dedicated Bandomovil archive."""
        by_id: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        try:
            gestiona = read_board(
                board_url,
                delay_s=float(self.config.get("request_delay_s") or 0.4),
                insecure_ssl=self.config.get("insecure_ssl") is True,
            )
            by_id.update((row["id"], row) for row in gestiona.anuncios)
            for row in by_id.values():
                row.setdefault("fuente_original", "gestiona")
            clicks += gestiona.clicks
            truncated = gestiona.truncated
        except Exception:
            truncated = True

        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-castropodame/1.0")})
        base_url = BANDOMOVIL_URL
        try:
            first_response = session.get(_page_url(base_url, 0), timeout=30)
            first_response.raise_for_status()
            first_rows, _, first_page_numbers = parse_bandomovil_page(first_response.text, first_response.url)
            for row in first_rows:
                by_id.setdefault(row["id"], row)
        except (requests.RequestException, ValueError):
            first_page_numbers = []
            truncated = True
        # The archive's numeric pager is a sliding window on later pages. The
        # highest number on page zero is its advertised final page.
        last_page = max(first_page_numbers, default=0)
        if not first_page_numbers:
            truncated = True
        for page_number in range(1, min(last_page, 99) + 1):
            try:
                response = session.get(_page_url(base_url, page_number), timeout=30)
                response.raise_for_status()
                page_rows, _, _ = parse_bandomovil_page(response.text, response.url)
            except (requests.RequestException, ValueError):
                truncated = True
                continue
            for row in page_rows:
                by_id.setdefault(row["id"], row)
            if not page_rows:
                truncated = True
            clicks += 1
        if last_page > 99:
            truncated = True
        # This separate municipal site labels a page "Tablón Anuncios". It
        # currently returns HTTP 500; keep the capture partial until that
        # dedicated official listing can be read and merged.
        try:
            response = session.get(MUNICIPAL_BOARD_URL, timeout=30)
            response.raise_for_status()
            truncated = True  # reachable but not yet parsed/merged
        except requests.RequestException:
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=clicks,
            truncated=truncated,
        )
