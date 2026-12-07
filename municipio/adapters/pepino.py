"""Capture Pepino's official municipal notice archives."""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://ayto-pepino.com"
LISTS = (
    ("tablon", f"{BASE}/category/tablon/"),
    ("convocatorias", f"{BASE}/category/convocatorias/"),
)
MAX_PAGES_PER_LIST = 100
USER_AGENT = "homes-municipio-anuncios/1.0 (public read-only municipal capture)"
_DATE_PATH = re.compile(r"/(\d{4})/(\d{2})/(\d{2})/$")


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _official_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and parsed.hostname in {"ayto-pepino.com", "www.ayto-pepino.com"}


def parse_listing(page_html: str, page_url: str, list_name: str = "tablon") -> tuple[list[dict[str, Any]], str | None]:
    """Return notice cards and the archive's explicit next-page link."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for link in soup.select("a.wp-block-kubio-post-title__link[href]"):
        title_node = link.select_one("h1,h2,h3,h4,h5,h6")
        title = _clean(title_node.get_text(" ", strip=True) if title_node else link.get_text(" ", strip=True))
        target = urljoin(page_url, link["href"]).split("#", 1)[0]
        if not title or not _official_url(target) or "/category/" in urlparse(target).path:
            continue
        if target in records:
            records[target]["listas_fuente"].add(list_name)
            continue
        card = link.find_parent("div", class_=re.compile(r"wp-block-kubio-column__inner")) or link.parent
        excerpt = card.select_one(".wp-block-kubio-post-excerpt") if hasattr(card, "select_one") else None
        date_url = None
        for date_link in card.select("a[href]") if hasattr(card, "select") else []:
            candidate = urljoin(page_url, date_link.get("href", ""))
            if _DATE_PATH.search(urlparse(candidate).path):
                date_url = candidate
                break
        date_match = _DATE_PATH.search(urlparse(date_url or "").path)
        date = None
        if date_match:
            y, m, d = date_match.groups()
            date = f"{y}-{m}-{d}"
        records[target] = {
            "titulo": title,
            "url": target,
            "fecha_publicacion": date,
            "descripcion": _clean(excerpt.get_text(" ", strip=True)) if excerpt else "",
            "listas_fuente": {list_name},
        }
    next_page = None
    for link in soup.select("a[href]"):
        label = _clean(link.get_text(" ", strip=True)).lower()
        classes = set(link.get("class", []))
        if label in {"next", "siguiente", "»", "›"} or "next" in classes:
            candidate = urljoin(page_url, link["href"])
            if _official_url(candidate) and "/category/" in urlparse(candidate).path:
                next_page = candidate
                break
    return list(records.values()), next_page


def parse_detail(page_html: str, record: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page_html, "html.parser")
    content = soup.select_one(".entry-content") or soup.select_one(".wp-block-post-content")
    if content is None:
        raise ValueError(f"Notice page has no readable content: {record['url']}")
    description = _clean(content.get_text(" ", strip=True))
    attachments: dict[str, dict[str, str]] = {}
    for node in content.select("a[href], object[data], embed[src]"):
        href = node.get("href") or node.get("data") or node.get("src")
        target = urljoin(record["url"], href)
        if urlparse(target).scheme not in {"http", "https"}:
            continue
        path = urlparse(target).path.lower()
        if not (re.search(r"\.(pdf|docx?|xlsx?|odt|ods|zip)(?:$|\?)", path) or "/wp-content/uploads/" in path):
            continue
        label = _clean(node.get_text(" ", strip=True) or node.get("aria-label") or Path(urlparse(target).path).name)
        attachments.setdefault(target, {"titulo": label, "url": target})
    record["descripcion"] = description or record["descripcion"]
    record["adjuntos"] = list(attachments.values())
    return record


class PepinoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)

    def read_anuncios(self, board_url: str) -> BoardResult:
        timeout = float(self.config.get("timeout", 30))
        delay = float(self.config.get("request_delay_s", 0.15))
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        visited: set[str] = set()
        list_rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        for list_name, initial_url in LISTS:
            page_url = initial_url
            seen_in_list: set[str] = set()
            for _ in range(MAX_PAGES_PER_LIST):
                if page_url in seen_in_list:
                    truncated = True
                    break
                seen_in_list.add(page_url)
                try:
                    response = session.get(page_url, timeout=timeout)
                    response.raise_for_status()
                    if not _official_url(response.url):
                        raise ValueError(f"Unexpected archive redirect: {response.url}")
                    cards, next_page = parse_listing(response.text, response.url, list_name)
                except Exception:
                    if pages == 0:
                        raise
                    truncated = True
                    break
                visited.add(response.url)
                pages += 1
                for row in cards:
                    target = row["url"]
                    if target in list_rows:
                        list_rows[target]["listas_fuente"].update(row["listas_fuente"])
                    else:
                        list_rows[target] = row
                if not next_page:
                    break
                page_url = next_page
                time.sleep(delay)
            else:
                truncated = True

        rows: list[dict[str, Any]] = []
        for index, row in enumerate(list_rows.values()):
            if index:
                time.sleep(delay)
            try:
                response = session.get(row["url"], timeout=timeout)
                response.raise_for_status()
                if not _official_url(response.url):
                    raise ValueError(f"Unexpected notice redirect: {response.url}")
                row = parse_detail(response.text, row)
            except Exception:
                truncated = True
            row["id"] = "pepino-wp-" + hashlib.sha256(row["url"].encode()).hexdigest()[:24]
            row["fuente"] = "ayuntamiento_pepino"
            row["sede"] = "ayto-pepino.com"
            row["categoria"] = ",".join(sorted(row.pop("listas_fuente")))
            row["fecha_fin"] = None
            row["expediente"] = None
            row["procedimiento"] = None
            row["listas_visitadas"] = sorted(visited)
            rows.append(row)
        return BoardResult(board_url=board_url, anuncios=rows, clicks=pages, truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Pepino has no verified public planning or licence inventory"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
