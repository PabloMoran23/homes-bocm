"""Public notice capture for Sant Jaume dels Domenys.

The current electronic board is Gestiona (read with the shared reader). The
municipal website also publishes a paginated archive under "Edictes, Bans i
Anuncis"; both sources are included without subject filtering.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text
from municipio.adapters.portal import AyuntamientoAdapter

ARCHIVE_URL = "https://www.santjaumedelsdomenys.cat/edictes-bans-anuncis.aspx"
URBANISME_URL = "https://www.santjaumedelsdomenys.cat/urbanisme.aspx"
ARCHIVE_HOST = "www.santjaumedelsdomenys.cat"
MAX_ARCHIVE_PAGES = 100
USER_AGENT = "homes-municipio-sant-jaume-dels-domenys/1.0"
_ARCHIVE_ITEM = re.compile(r"^\d{8}/.+\.aspx(?:$|[?#])", re.I)
_PREFIX = re.compile(r"^\s*([^:]{2,40}):\s*(.*)$", re.S)


def _request(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return fetch_text(request, timeout=45)


def _parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for heading in soup.find_all("h2"):
        link = heading.find("a", href=True)
        if not link:
            continue
        href = str(link["href"])
        if not _ARCHIVE_ITEM.match(href):
            continue
        title = " ".join(link.get_text(" ", strip=True).split())
        if not title:
            continue
        url = urljoin(page_url, href)
        identity = urlparse(url)._replace(query="", fragment="").geturl()
        prefix = _PREFIX.match(title)
        rec: dict[str, Any] = {
            "id": "sjd-archive-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente": "archivo_municipal",
            "sede": ARCHIVE_HOST,
            "url": identity,
            "titulo": title,
            "fecha_publicacion": None,
            "categoria": prefix.group(1).strip() if prefix else None,
        }
        records.append(rec)
    next_page = None
    for link in soup.find_all("a", href=True):
        if " ".join(link.get_text(" ", strip=True).lower().split()) == "següent":
            next_page = urljoin(page_url, str(link["href"]))
            break
    return records, next_page


def _detail_metadata(record: dict[str, Any], page: str) -> None:
    soup = BeautifulSoup(page, "html.parser")
    detail = soup.select_one(".CNoticiaSola")
    if detail:
        for node in detail.select("h1, .share, .compartir"):
            node.decompose()
        description = " ".join(detail.get_text(" ", strip=True).split())
        published = re.match(r"^(\d{2})[-/](\d{2})[-/](\d{4})\b", description)
        if published:
            try:
                record["fecha_publicacion"] = date(
                    int(published.group(3)), int(published.group(2)), int(published.group(1))
                ).isoformat()
            except ValueError:
                pass
        # The publication date and heading are already separate fields.
        description = re.sub(r"^\d{2}[-/]\d{2}[-/]\d{4}\s*", "", description)
        description = description.replace(record["titulo"], "", 1).strip()
        if description:
            record["descripcion"] = description
        attachments = []
        for link in detail.find_all("a", href=True):
            href = urljoin(record["url"], str(link["href"]))
            label = " ".join(link.get_text(" ", strip=True).split())
            if label and ("pdf" in label.lower() or "document" in href.lower() or "binary" in href.lower()):
                attachments.append({"titulo": label, "url": href})
        if attachments:
            record["adjuntos"] = attachments


def parse_planning_inventory(page: str, page_url: str = URBANISME_URL) -> list[dict[str, Any]]:
    """Parse the municipality's named official urbanism inventory."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for link in soup.select(".CNoticia2 h2 a[href]"):
        title = " ".join(link.get_text(" ", strip=True).split())
        if not title:
            continue
        detail_url = urljoin(page_url, str(link["href"]))
        if urlparse(detail_url).hostname != ARCHIVE_HOST:
            continue
        identity = urlparse(detail_url)._replace(query="", fragment="").geturl()
        record_id = "sjd-plan-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        records.setdefault(record_id, {
            "id": record_id,
            "municipio": "Sant Jaume dels Domenys",
            "codigo_ine": "43137",
            "titulo": title,
            "tipo": "document urbanístic",
            "url": page_url,
            "url_documento": identity,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "No se verificó geometría asociada a estos documentos.",
        })
    if not records:
        raise ValueError("La página oficial de Urbanisme no expone documentos urbanísticos reconocibles")
    return list(records.values())


def read_legacy_archive(
    archive_url: str = ARCHIVE_URL,
    *,
    fetch: Callable[[str], str] = _request,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every page and linked detail on the municipal legacy archive."""
    url = archive_url
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    while url:
        canonical = urlparse(url)._replace(fragment="").geturl()
        if canonical in visited:
            truncated = True
            break
        if pages >= max_pages:
            truncated = True
            break
        visited.add(canonical)
        try:
            page = fetch(canonical)
        except Exception:  # noqa: BLE001 - preserve partial archive if a page fails
            truncated = True
            break
        pages += 1
        batch, next_url = _parse_archive_page(page, canonical)
        if not batch and pages == 1:
            truncated = True  # empty is only complete if the source confirms an empty archive
            break
        for rec in batch:
            if rec["id"] in records:
                continue
            try:
                _detail_metadata(rec, fetch(rec["url"]))
            except Exception:  # noqa: BLE001 - retain listed item and record incomplete detail coverage
                truncated = True
            records[rec["id"]] = rec
        if next_url and next_url in visited:
            truncated = True
            break
        url = next_url
    return list(records.values()), pages, truncated


class SantJaumeDelsDomenysAdapter(AyuntamientoAdapter):
    """The project feed is unverified; this adapter captures public notices."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "reason": "No hi ha un registre públic verificat de llicències."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "disabled", "reason": "No hi ha un registre públic verificat de llicències."}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_planning_inventory(_request(URBANISME_URL))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {
            "status": "ok",
            "rows": len(rows),
            "source": URBANISME_URL,
            "publication_ready": False,
            "coverage": "municipal_named_urbanism_inventory",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        try:
            board = read_board(board_url, user_agent=USER_AGENT)
            board_rows = list(board.anuncios)
            board_clicks = board.clicks
            board_truncated = board.truncated
        except Exception:  # noqa: BLE001 - retain municipal archive if the live board fails
            board_rows = []
            board_clicks = 0
            board_truncated = True
        archive, pages, archive_truncated = read_legacy_archive()
        by_id = {row["id"]: row for row in board_rows}
        for row in by_id.values():
            row["fuente_captura"] = "gestiona_tablero"
        known_urls = {row.get("url") for row in by_id.values()}
        for row in archive:
            row["fuente_captura"] = "archivo_municipal"
            # De-duplicate exact links and matching title/date copies across the
            # municipal CMS and the electronic board.
            same = next(
                (existing for existing in by_id.values()
                 if existing.get("url") == row.get("url")
                 or (existing.get("titulo", "").casefold() == row.get("titulo", "").casefold()
                     and existing.get("fecha_publicacion") == row.get("fecha_publicacion"))),
                None,
            )
            if same:
                same.setdefault("fuentes_adicionales", []).append(row["url"])
                continue
            if row.get("url") not in known_urls:
                by_id[row["id"]] = row
                known_urls.add(row.get("url"))
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board_clicks + pages,
            truncated=board_truncated or archive_truncated,
        )
