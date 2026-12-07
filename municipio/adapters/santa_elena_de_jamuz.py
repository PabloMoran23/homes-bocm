"""Official notice capture for Santa Elena de Jamuz (Gestiona + municipal archive)."""
from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.aytosantaelenadejamuz.com/tablon-de-anuncios/"
GESTIONA_URL = "https://aytosantaelenadejamuz.sedelectronica.es/board/"
USER_AGENT = "homes-municipio-santa-elena-de-jamuz/1.0"
MAX_ARCHIVE_PAGES = 100


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    for pattern in (r"(\d{4})-(\d{2})-(\d{2})", r"(\d{1,2})/(\d{1,2})/(\d{4})"):
        match = re.search(pattern, value)
        if match:
            parts = match.groups()
            y, m, d = (parts if pattern.startswith("(\\d{4})") else (parts[2], parts[1], parts[0]))
            try:
                from datetime import date
                return date(int(y), int(m), int(d)).isoformat()
            except ValueError:
                return None
    return None


def parse_archive_page(document: str, page_url: str) -> list[dict]:
    """Extract every public notice card from one official archive page."""
    soup = BeautifulSoup(document, "html.parser")
    rows: dict[str, dict] = {}
    # Essential Grid cards are wrappers with a canonical post link and title.
    for wrapper in soup.select(".esg-media-cover-wrapper"):
        links = wrapper.select("a[href]")
        title_link = next((a for a in links if a.get_text(" ", strip=True) and a.get_text(" ", strip=True).lower() != "leer más"), None)
        link = title_link or next((a for a in links if a.get_text(" ", strip=True) != ""), None)
        title_el = title_link
        if not link or not title_el:
            continue
        url = urljoin(page_url, link.get("href", ""))
        title = title_el.get_text(" ", strip=True)
        if not title or not url.startswith("https://www.aytosantaelenadejamuz.com/"):
            continue
        parent = wrapper.parent
        desc_el = wrapper.select_one(".eg-tilted-blog-single-element-9")
        description = desc_el.get_text(" ", strip=True) if desc_el else ""
        date_el = wrapper.select_one("time[datetime]") or (parent.select_one("time[datetime]") if parent else None)
        pub_date = _iso_date((date_el.get("datetime") or date_el.get_text(" ", strip=True)) if date_el else None)
        if not pub_date and parent and parent.get("data-date"):
            try:
                pub_date = datetime.fromtimestamp(int(parent["data-date"]), UTC).date().isoformat()
            except (ValueError, OverflowError, OSError):
                pub_date = None
        categories = []
        if parent:
            categories = [cls.removeprefix("filter-").replace("-", " ") for cls in parent.get("class", [])
                          if cls.startswith("filter-") and cls not in {"filter-all", "filter-post-format-image", "filter-post-format-standard"}]
        stable = "santa-elena-jamuz-web-" + hashlib.sha256(url.encode()).hexdigest()[:20]
        rows.setdefault(stable, {
            "id": stable, "fuente": "web_municipal", "origen": "archivo_web_municipal", "url": url, "titulo": title,
            "descripcion": description, "fecha_publicacion": pub_date,
            "archivo": None, "categoria": ", ".join(categories) or None, "procedimiento": None,
            "adjuntos": [], "pagina_listado": page_url,
        })
    return list(rows.values())


class SantaElenaDeJamuzAdapter(AyuntamientoAdapter):
    """Captures the live Gestiona board and all pages of the official web archive."""

    def __init__(self, slug="santa-elena-de-jamuz", config=None, base_url=""):
        super().__init__(slug, config, base_url)
        self._get = requests.get

    def read_anuncios(self, board_url: str) -> BoardResult:
        primary = read_board(board_url)
        combined = {row["id"]: {**row, "origen": "tablon_gestiona"} for row in primary.anuncios}
        truncated = primary.truncated
        visited: set[str] = set()
        archive_count = 0
        for page_no in range(1, MAX_ARCHIVE_PAGES + 1):
            page_url = ARCHIVE_URL if page_no == 1 else urljoin(ARCHIVE_URL, f"page/{page_no}/")
            if page_url in visited:
                truncated = True
                break
            visited.add(page_url)
            try:
                response = self._get(page_url, timeout=30, headers={"User-Agent": USER_AGENT})
                if page_no > 1 and getattr(response, "status_code", 200) == 404:
                    break
                response.raise_for_status()
                if response.url.rstrip("/") != page_url.rstrip("/"):
                    # redirects to the previous page are a pagination loop
                    if page_no > 1:
                        truncated = True
                        break
                rows = parse_archive_page(response.text, response.url)
            except Exception:
                truncated = True
                break
            if not rows:
                truncated = True
                break
            new = 0
            for row in rows:
                if row["id"] not in combined:
                    new += 1
                    archive_count += 1
                combined.setdefault(row["id"], row)
            if page_no > 1 and not new:
                truncated = True
                break
        else:
            truncated = True
        self.last_capture = {"gestion_pages": primary.clicks + 1, "archive_pages": len(visited), "archive_rows": archive_count}
        return BoardResult(board_url=board_url, anuncios=list(combined.values()), clicks=primary.clicks + max(0, len(visited)-1), truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se ha verificado un inventario oficial de planeamiento con catálogo fiable."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
