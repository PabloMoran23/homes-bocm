"""Public As Neves notices from the Gestiona board and municipal archive."""
from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_MAX_PAGES = 100
USER_AGENT = "homes-municipio-as-neves/1.0"
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_FILE = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip)(?:$|\?)", re.I)


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(query="", fragment="").geturl().rstrip("/")


def _archive_rows(page: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for article in soup.select("article"):
        title_link = article.select_one(".entry-title a[href], h2 a[href], h3 a[href]")
        if not title_link:
            continue
        title = title_link.get_text(" ", strip=True)
        url = _canonical(urljoin(page_url, title_link["href"]))
        if urlparse(url).hostname not in {"asneves.gal", "www.asneves.gal"} or not title:
            continue
        time_tag = article.select_one("time[datetime]")
        date_value = time_tag.get("datetime", "")[:10] if time_tag else ""
        if not _DATE.fullmatch(date_value):
            date_tag = article.select_one(".elementor-post-date")
            match = _DMY.search(date_tag.get_text(" ", strip=True) if date_tag else "")
            if match:
                try:
                    day, month, year = (int(value) for value in match.groups())
                    date_value = date(year, month, day).isoformat()
                except ValueError:
                    date_value = ""
        summary = article.select_one(".entry-summary, .entry-content, .excerpt, .elementor-post__excerpt")
        attachments = []
        for link in article.select("a[href]"):
            target = urljoin(page_url, link["href"])
            if _FILE.search(target):
                attachments.append({"titulo": link.get_text(" ", strip=True), "url": target})
        key = "asneves-web-" + hashlib.sha256(url.encode()).hexdigest()[:20]
        records.append({
            "id": key,
            "fuente": "web_municipal",
            "sede": "asneves.gal",
            "url": url,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": date_value or None,
            "descripcion": summary.get_text(" ", strip=True) if summary else None,
            "listado": "Anuncios e Licitacións",
            "adjuntos": attachments,
        })
    return records


def _read_archive(
    archive_url: str,
    *,
    fetch: Callable[[str], str],
    max_pages: int = ARCHIVE_MAX_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    current = archive_url
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    while current and pages < max_pages:
        canonical = _canonical(current)
        if canonical in visited:
            truncated = True
            break
        visited.add(canonical)
        try:
            page = fetch(current)
        except Exception:
            if pages == 0:
                raise
            truncated = True
            break
        soup = BeautifulSoup(page, "html.parser")
        rows = _archive_rows(page, current)
        if not rows:
            if pages == 0:
                raise ValueError(f"Municipal archive has no notice entries: {current}")
            truncated = True
            break
        for row in rows:
            records.setdefault(row["id"], row)
        pages += 1
        next_link = soup.select_one('a[rel="next"][href], a.next[href], .pagination a.next[href]')
        current = urljoin(current, next_link["href"]) if next_link else ""
    if current and pages >= max_pages:
        truncated = True
    return list(records.values()), pages, truncated


def _read_archive_detail(row: dict[str, Any], fetch: Callable[[str], str]) -> bool:
    # Archive cards omit the body and some document links.
    try:
        detail = BeautifulSoup(fetch(row["url"]), "html.parser")
    except (OSError, ValueError, requests.exceptions.RequestException):
        return False
    content = detail.select_one(".elementor-widget-theme-post-content, .entry-content")
    if content:
        row["descripcion"] = content.get_text(" ", strip=True) or row.get("descripcion")
        attachments = {entry["url"]: entry for entry in row["adjuntos"]}
        for link in content.select("a[href]"):
            target = urljoin(row["url"], link["href"])
            if _FILE.search(target):
                attachments.setdefault(target, {"titulo": link.get_text(" ", strip=True), "url": target})
        row["adjuntos"] = list(attachments.values())
    detail_time = detail.select_one("time[datetime]")
    if detail_time and not row.get("fecha_publicacion"):
        candidate = detail_time.get("datetime", "")[:10]
        if _DATE.fullmatch(candidate):
            try:
                row["fecha_publicacion"] = date.fromisoformat(candidate).isoformat()
            except ValueError:
                pass
    return True


class AsNevesAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public municipal planning-project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)),
                           user_agent=USER_AGENT)
        archive_url = str(self.config.get("archive_url") or "https://asneves.gal/anuncios-e-licitacions/")

        def fetch_archive(url: str) -> str:
            response = requests.get(url, timeout=35, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlparse(response.url).hostname not in {"asneves.gal", "www.asneves.gal"}:
                raise ValueError(f"Unexpected municipal archive redirect: {response.url}")
            return response.text

        archive_rows, archive_pages, archive_truncated = _read_archive(archive_url, fetch=fetch_archive)
        with ThreadPoolExecutor(max_workers=3) as pool:
            details_ok = list(pool.map(lambda row: _read_archive_detail(row, fetch_archive), archive_rows))
        by_id = {row["id"]: row for row in board.anuncios}
        for row in archive_rows:
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks + archive_pages,
            truncated=board.truncated or archive_truncated or not all(details_ok),
        )
