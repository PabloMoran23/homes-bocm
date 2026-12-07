"""Public municipal notice sources for La Fuliola.

The legal notice board is Gestiona and is read through the shared reader. The
municipal website also publishes an official, paginated ``Avisos / Pregons``
archive; its entries are merged into the same unfiltered capture.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urldefrag, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

AVISOS_URL = "https://www.fuliola.cat/actualitat/avisos-pregons"
OTHER_PUBLICATIONS_URL = "https://www.fuliola.cat/actualitat/altres-publicacions"
MAX_ARCHIVE_PAGES = 100
USER_AGENT = "homes-municipio-la-fuliola/1.0"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def _canonical(url: str) -> str:
    return urldefrag(url)[0]


def _iso_day(value: str | None) -> str | None:
    if not value:
        return None
    match = _DATE.search(value)
    if match:
        try:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        return None


class LaFuliolaAyuntamientoAdapter(AyuntamientoAdapter):
    """Union the official Gestiona board and all pages of the official archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://lafuliola.eadministracio.cat")

    @staticmethod
    def parse_archive_page(page_html: str, page_url: str) -> tuple[list[dict[str, str]], str | None]:
        soup = BeautifulSoup(page_html, "html.parser")
        rows: dict[str, dict[str, str]] = {}
        for article in soup.select("article.entry, article.tileItem"):
            link = article.select_one(".summary a[href], .tileHeadline a[href]")
            if not link:
                continue
            url = _canonical(urljoin(page_url, link["href"]))
            if urlparse(url).hostname != "www.fuliola.cat":
                continue
            title = link.get_text(" ", strip=True)
            if not title:
                continue
            category = "Announcement" if "avisos-pregons" in url else "Altres publicacions"
            rows[url] = {"url": url, "titulo": title, "categoria": category}

        next_url = None
        for link in soup.select("a[href]"):
            label = link.get_text(" ", strip=True).lower()
            rel = " ".join(link.get("rel", [])).lower()
            if "next" in rel or "següent" in label or "siguiente" in label:
                candidate = _canonical(urljoin(page_url, link["href"]))
                if urlparse(candidate).hostname == "www.fuliola.cat":
                    next_url = candidate
                    break
        return list(rows.values()), next_url

    @staticmethod
    def parse_notice(page_html: str, row: dict[str, str]) -> dict[str, Any]:
        soup = BeautifulSoup(page_html, "html.parser")
        main = (soup.select_one("#content-core") or soup.select_one(".documentContent")
                or soup.select_one("#content") or soup.select_one("main") or soup)
        title_el = soup.select_one(".documentFirstHeading") or main.select_one("h1, h2")
        title = title_el.get_text(" ", strip=True) if title_el else row["titulo"]
        description_el = main.select_one(".entry-content, .documentDescription, .field-name-text")
        if description_el is None:
            description_el = main
        description = description_el.get_text(" ", strip=True)
        attachments: dict[str, dict[str, str]] = {}
        for link in main.select("a[href]"):
            url = _canonical(urljoin(row["url"], link["href"]))
            path = urlparse(url).path.lower()
            if re.search(r"\.(?:pdf|docx?|odt|xlsx?)(?:/view)?$", path) or "@@download" in path:
                attachments.setdefault(url, {"titulo": link.get_text(" ", strip=True), "url": url})

        published = None
        time_el = main.select_one("time[datetime]") or soup.select_one("time[datetime]")
        if time_el:
            published = _iso_day(time_el.get("datetime"))
        if published is None:
            for meta in soup.select('meta[property="article:published_time"], meta[name="date"]'):
                published = _iso_day(meta.get("content"))
                if published:
                    break
        identity = row["url"]
        result: dict[str, Any] = {
            "id": "la-fuliola-aviso-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente": "web_municipal_avisos_pregons",
            "sede": "www.fuliola.cat",
            "url": row["url"],
            "titulo": title,
            "categoria": row.get("categoria"),
            "descripcion": description,
            "adjuntos": list(attachments.values()),
        }
        if published:
            result["fecha_publicacion"] = published
        return result

    def _fetch(self, url: str) -> str:
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", USER_AGENT)},
        )
        response.raise_for_status()
        response.encoding = response.encoding or "utf-8"
        return response.text

    def _read_archive(self, start_url: str, fetch: Callable[[str], str]) -> tuple[list[dict[str, Any]], int, bool]:
        page_url: str | None = start_url
        seen_pages: set[str] = set()
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        while page_url:
            page_url = _canonical(page_url)
            if page_url in seen_pages:
                truncated = True
                break
            if pages >= MAX_ARCHIVE_PAGES:
                truncated = True
                break
            seen_pages.add(page_url)
            try:
                page = fetch(page_url)
            except Exception:  # noqa: BLE001 - retain rows already read and expose partial coverage
                truncated = True
                break
            pages += 1
            page_rows, next_url = self.parse_archive_page(page, page_url)
            if not page_rows and not rows:
                # This page is a known archive only if the expected Plone listing remains.
                if not BeautifulSoup(page, "html.parser").select("article.entry, article.tileItem"):
                    truncated = True
            for row in page_rows:
                try:
                    detail = fetch(row["url"])
                    rows.setdefault(row["url"], self.parse_notice(detail, row))
                except Exception:  # noqa: BLE001 - keep the published title and record a gap
                    truncated = True
                    identity = row["url"]
                    rows.setdefault(identity, {
                        "id": "la-fuliola-aviso-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
                        "fuente": "web_municipal_avisos_pregons", "sede": "www.fuliola.cat",
                        "url": identity, "titulo": row["titulo"], "categoria": row.get("categoria"),
                    })
            if next_url and _canonical(next_url) in seen_pages:
                truncated = True
                break
            page_url = next_url
        return list(rows.values()), pages, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read both public sources; inaccessible pages make the union partial."""
        records: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        try:
            board = read_board(
                board_url,
                delay_s=float(self.config.get("request_delay_s", 0.0)),
                user_agent=self.config.get("user_agent", USER_AGENT),
            )
            clicks += board.clicks
            truncated = board.truncated
            for row in board.anuncios:
                records.setdefault(str(row["id"]), row)
        except Exception:  # noqa: BLE001 - still capture the official municipal archive
            truncated = True

        sources = (
            str(self.config.get("avisos_url") or AVISOS_URL),
            str(self.config.get("other_publications_url") or OTHER_PUBLICATIONS_URL),
        )
        for archive_url in sources:
            archive, pages, archive_truncated = self._read_archive(archive_url, self._fetch)
            clicks += max(0, pages - 1)
            truncated = truncated or archive_truncated
            for row in archive:
                records.setdefault(str(row["id"]), row)
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
