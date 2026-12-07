"""Public municipal publication archive for El Puente del Arzobispo.

The municipal Bandomovil channel exposes a chronological, paginated archive.
The archive is captured without category or subject filtering. The municipality's
Sede Electrónica URL currently fails DNS resolution; see RESEARCH.md.
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://www.bandomovil.com/web.php?municipio=puentedelarzobispo"
HOST = "www.bandomovil.com"
USER_AGENT = "homes-municipio-anuncios/1.0 (+https://www.bandomovil.com/)"
MAX_ARCHIVE_PAGES = 100
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4,
    "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
    "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}
DATE_RE = re.compile(r"\b(\d{1,2})[-\s]([A-Za-zÁÉÍÓÚáéíóú]+)[-\s](\d{4})\b")
ARTICLE_RE = re.compile(r"^/puentedelarzobispo/(\d+)/(\d+)/?$")


def _iso_date(text: str) -> str | None:
    match = DATE_RE.search(text or "")
    if not match:
        return None
    day, month_name, year = match.groups()
    month = MONTHS.get(month_name.lower())
    if not month:
        return None
    try:
        return date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def _attachment_links(soup: BeautifulSoup, page_url: str) -> list[dict[str, str]]:
    attachments: dict[str, dict[str, str]] = {}
    for link in soup.select("ul.adjuntos a[href]"):
        href = link.get("href", "").strip()
        image = link.select_one("img[alt], img[src]")
        # Image attachments are often opened by JavaScript and have href="#";
        # their source image URL is the only public file URL in the markup.
        target = image.get("src", "") if (not href or href == "#") and image else href
        target = urljoin(page_url, target)
        if not target or urlparse(target).scheme not in {"http", "https"}:
            continue
        label = link.get_text(" ", strip=True)
        if not label and image:
            label = image.get("alt") or image.get("src", "").rsplit("/", 1)[-1]
        attachments.setdefault(target, {"titulo": label or target.rsplit("/", 1)[-1], "url": target})
    # Bandomovil sometimes puts a document directly in an attachment list.
    for link in soup.select("a[href]"):
        href = urljoin(page_url, link.get("href", ""))
        path = urlparse(href).path.lower()
        if path.endswith((".pdf", ".doc", ".docx", ".xls", ".xlsx", ".odt", ".jpg", ".png")):
            label = link.get_text(" ", strip=True) or href.rsplit("/", 1)[-1]
            attachments.setdefault(href, {"titulo": label, "url": href})
    return list(attachments.values())


def parse_archive_page(page_html: str, page_url: str) -> list[dict]:
    """Parse one Bandomovil archive page into unfiltered municipal notices."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: dict[str, dict] = {}
    for link in soup.select("ul.post-list a[href]"):
        href = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(href)
        match = ARTICLE_RE.match(parsed.path)
        if parsed.hostname != HOST or not match:
            continue
        article_id, archive_page = match.groups()
        card = link.select_one(".post") or link
        title = card.select_one(".post-category h3")
        if title is None:
            title = card.select_one(".post-category")
        title_text = title.get_text(" ", strip=True) if title else ""
        if not title_text:
            continue
        publication = card.select_one(".post-publication")
        publication_text = publication.get_text(" ", strip=True) if publication else ""
        category = card.select_one(".badge")
        description = card.select_one(".comunicadobody")
        desc_text = description.get_text("\n", strip=True) if description else ""
        canonical_url = urlunparse((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), "", "", ""))
        uid = f"bandomovil-el-puente-del-arzobispo-{article_id}"
        rows.setdefault(uid, {
            "id": uid,
            "fuente": "bandomovil_municipal",
            "sede": HOST,
            "documento_id": article_id,
            "titulo": title_text,
            "url": canonical_url,
            "fecha_publicacion": _iso_date(publication_text),
            "categoria": category.get_text(" ", strip=True) if category else None,
            "descripcion": desc_text,
            "procedimiento": None,
            "expediente": None,
            "adjuntos": _attachment_links(card, page_url),
            "pagina_archivo": int(archive_page),
        })
    return list(rows.values())


def parse_article_page(page_html: str, page_url: str, record: dict) -> dict:
    """Enrich an archive row with full article text and document links."""
    soup = BeautifulSoup(page_html, "html.parser")
    title = soup.select_one(".post-category")
    body = soup.select_one(".post-title-content2")
    if title:
        record["titulo"] = title.get_text(" ", strip=True)
    if body:
        record["descripcion"] = body.get_text("\n", strip=True)
    record["adjuntos"] = _merge_attachments(
        record.get("adjuntos", []), _attachment_links(soup, page_url)
    )
    return record


def _merge_attachments(first: list[dict], second: list[dict]) -> list[dict]:
    result: dict[str, dict] = {}
    for item in [*first, *second]:
        if item.get("url"):
            result.setdefault(item["url"], item)
    return list(result.values())


class ElPuenteDelArzobispoAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for municipal notices and their Bandomovil public archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"URL de tablón no reconocida: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        all_rows: dict[str, dict] = {}
        seen_signatures: set[tuple[str, ...]] = set()
        pages_visited = 0
        # The ordinance names puente.toledo.gob.es as the municipal sede, but
        # it failed DNS resolution during source verification. This public
        # municipal channel is capturable, while coverage of the formal sede
        # board remains unverified until that host is reachable.
        truncated = True
        for page_no in range(1, MAX_ARCHIVE_PAGES + 1):
            params = {"municipio": "puentedelarzobispo"}
            if page_no > 1:
                params["pag"] = str(page_no)
            list_url = f"https://www.bandomovil.com/web.php?{urlencode(params)}"
            try:
                response = session.get(list_url, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            if urlparse(response.url).hostname != HOST:
                truncated = True
                break
            pages_visited += 1
            rows = parse_archive_page(response.text, response.url)
            if not rows:
                # The archive's numbered page is the end marker; the empty page
                # is still fetched so page-count changes remain observable.
                soup = BeautifulSoup(response.text, "html.parser")
                if soup.select_one("ul.post-list") is None:
                    truncated = True
                break
            signature = tuple(row["id"] for row in rows)
            if signature in seen_signatures:
                truncated = True
                break
            seen_signatures.add(signature)
            for row in rows:
                all_rows.setdefault(row["id"], row)
        else:
            truncated = True

        # Individual official entries expose the full text and, where present,
        # attachments. Keep the list capture if a document page fails.
        for record in all_rows.values():
            try:
                response = session.get(record["url"], timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    truncated = True
                    continue
                parse_article_page(response.text, response.url, record)
            except requests.RequestException:
                truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(all_rows.values()),
            clicks=max(0, pages_visited - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
