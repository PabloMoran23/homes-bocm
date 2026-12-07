"""Official Arbo notice board and municipal notice archive reader."""
from __future__ import annotations

import hashlib
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://concellodearbo.es/eportal/portal/index.php?id_seccion=80"
ARCHIVE_HOSTS = {"concellodearbo.es", "www.concellodearbo.es"}
USER_AGENT = "homes-municipio-arbo/1.0"
MAX_ARCHIVE_PAGES = 100


def _archive_page_url(url: str, offset: int) -> str:
    parts = urlsplit(url)
    query = parse_qs(parts.query, keep_blank_values=True)
    query["id_seccion"] = ["80"]
    query["offset"] = [str(offset)]
    query["cpp"] = ["5"]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), ""))


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict[str, Any]], list[int]]:
    """Parse all notice cards and advertised page offsets from an archive page."""
    soup = BeautifulSoup(document, "html.parser")
    cards: list[dict[str, Any]] = []
    for article in soup.select("article"):
        link = article.select_one('h3 a[href*="solo_caja="]')
        if not link:
            continue
        target = urljoin(page_url, link.get("href", ""))
        parsed = urlsplit(target)
        if parsed.hostname not in ARCHIVE_HOSTS or parse_qs(parsed.query).get("id_seccion") != ["80"]:
            continue
        params = parse_qs(parsed.query)
        item_key = (params.get("solo_caja") or [""])[0]
        if not item_key:
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        description_node = article.select_one(".texto")
        description = description_node.get_text(" ", strip=True) if description_node else ""
        canonical_item_url = urlunsplit(
            (
                parsed.scheme,
                parsed.netloc,
                parsed.path,
                urlencode({"id_seccion": "80", "solo_caja": item_key}),
                "",
            )
        )
        attachments = []
        for attachment in article.select(".adjuntos a[href]"):
            name = attachment.get_text(" ", strip=True)
            attachments.append({"titulo": name, "url": urljoin(page_url, attachment["href"])})
        # The archive card does not provide a publication date field. Preserve
        # any source wording but do not infer a date from adjacent news items.
        records: dict[str, Any] = {
            "id": "arbo-archivo-" + hashlib.sha256(item_key.encode()).hexdigest()[:20],
            "origen_fuente": "archivo_web_municipal",
            "feed_url": ARCHIVE_URL,
            "documento_id": item_key,
            "url": canonical_item_url,
            "titulo": title,
            "descripcion": description or None,
            "adjuntos": attachments,
            "fecha_publicacion": None,
            "fecha_fin": None,
        }
        cards.append(records)

    offsets = set()
    for link in soup.select('a[href*="id_seccion=80"][href*="offset="]'):
        query = parse_qs(urlsplit(urljoin(page_url, link["href"])).query)
        try:
            offsets.add(int(query["offset"][0]))
        except (KeyError, ValueError, IndexError):
            continue
    # A nonempty archive is a valid response even when it is on its last page.
    if not cards and not soup.select_one(".listado, .listado_cajas, #contenido"):
        raise ValueError(f"La respuesta no parece el archivo municipal: {page_url}")
    return cards, sorted(offsets)


def read_archive(
    archive_url: str = ARCHIVE_URL,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read the 5-item pagination of the legacy official municipal archive."""
    if fetch is None:
        def fetch(url: str) -> str:
            response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlsplit(response.url).hostname not in ARCHIVE_HOSTS:
                raise ValueError(f"Redirección fuera del dominio municipal: {response.url}")
            return response.text

    records: dict[str, dict[str, Any]] = {}
    pending = [0]
    visited: set[int] = set()
    truncated = False
    while pending and len(visited) < max_pages:
        offset = pending.pop(0)
        if offset in visited:
            continue
        visited.add(offset)
        try:
            page = fetch(_archive_page_url(archive_url, offset))
            rows, offsets = parse_archive_page(page, _archive_page_url(archive_url, offset))
        except Exception:
            truncated = True
            continue
        for row in rows:
            records.setdefault(row["id"], row)
        for next_offset in offsets:
            if next_offset not in visited and next_offset not in pending:
                pending.append(next_offset)
        pending.sort()
    if pending:
        truncated = True
    return BoardResult(archive_url, list(records.values()), len(visited), truncated)


class ArboAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concellodearbo.sedelectronica.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        current: BoardResult | None = None
        current_error = False
        try:
            current = read_board(board_url, user_agent=self.config.get("user_agent", USER_AGENT))
        except Exception:
            current_error = True

        archive = read_archive()
        merged: dict[str, dict[str, Any]] = {}
        if current:
            for record in current.anuncios:
                record.setdefault("origen_fuente", "sede_electronica_gestiona")
                record.setdefault("feed_url", board_url)
                merged.setdefault(record["id"], record)
        for record in archive.anuncios:
            merged.setdefault(record["id"], record)
        return BoardResult(
            board_url=board_url,
            anuncios=list(merged.values()),
            clicks=(current.clicks if current else 0) + archive.clicks,
            truncated=current_error or archive.truncated or bool(current and current.truncated),
        )

    # No reliable public planning or licence register was verified. These
    # methods satisfy the common portal adapter interface without emitting data.
    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public planning feed verified"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public licence register verified"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
