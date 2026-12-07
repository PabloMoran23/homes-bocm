"""Gata's official Gestiona board and the municipal site's notice archive."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://gata.sedelectronica.es/board/"
ARCHIVE_URL = "https://gata.es/index.php/inicio/noticias-y-tablon-de-anuncios"
_DATE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b")


def _iso(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_archive_page(source_html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse every published K2 item on the official municipal notice page."""
    soup = BeautifulSoup(source_html, "html.parser")
    rows: list[dict[str, Any]] = []
    for item in soup.select(".itemContainer"):
        link = item.select_one("h3.catItemTitle a[href]")
        if not link:
            continue
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        match = re.search(r"/item/(\d+)(?:-|$)", parsed.path)
        if parsed.hostname != "gata.es" or not match:
            continue
        description = " ".join(
            p.get_text(" ", strip=True)
            for p in item.select(".catItemIntroText p")
            if p.get_text(" ", strip=True)
        )
        attachments = []
        for anchor in item.select(".catItemAttachments a[href]"):
            attachments.append({
                "titulo": anchor.get("title") or anchor.get_text(" ", strip=True),
                "url": urljoin(page_url, anchor["href"]),
            })
        date_node = item.select_one(".catItemDateCreated, .catItemDateModified")
        date_text = date_node.get_text(" ", strip=True) if date_node else ""
        identifier = match.group(1)
        rows.append({
            "id": f"gata-web-notice-{identifier}",
            "fuente": "web_municipal_tablon",
            "sede": "gata.es",
            "documento_id": identifier,
            "url": target,
            "url_listado": page_url,
            "titulo": link.get_text(" ", strip=True),
            "descripcion": description or None,
            "fecha_publicacion": _iso(date_text),
            "adjuntos": attachments,
        })

    next_urls: list[str] = []
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True).lower()
        if label not in {"siguiente", "next", "final", "»", ">"}:
            continue
        target = urljoin(page_url, anchor["href"])
        if urlparse(target).hostname == "gata.es" and urlparse(target).path == urlparse(ARCHIVE_URL).path:
            next_urls.append(target)
    return rows, next_urls


class GataAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the complete Gestiona board plus Gata's official web archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://gata.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"Unexpected Gata board URL: {board_url}")
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        rows = list(board.anuncios)
        visited: set[str] = set()
        queued = [ARCHIVE_URL]
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})
        evidence = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)
        page_count = 0
        truncated = board.truncated
        while queued and page_count < 100:
            current = queued.pop(0)
            key = current.split("#", 1)[0]
            if key in visited:
                truncated = True
                continue
            visited.add(key)
            try:
                response = session.get(current, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != "gata.es":
                    raise ValueError(f"Municipal archive redirected outside gata.es: {response.url}")
            except (requests.RequestException, ValueError):
                truncated = True
                break
            page_count += 1
            if evidence:
                (evidence / f"municipal_archive_{page_count:03d}.html").write_bytes(response.content)
            page_rows, next_urls = parse_archive_page(response.text, response.url)
            if not page_rows:
                truncated = True
                break
            rows.extend(page_rows)
            for target in next_urls:
                if target not in visited and target not in queued:
                    queued.append(target)
        if queued:
            truncated = True
        # Stable first-seen union. IDs identify Gestiona UUIDs or Joomla article IDs.
        unique = {row["id"]: row for row in rows}
        return BoardResult(
            board_url=board_url,
            anuncios=list(unique.values()),
            clicks=board.clicks + max(0, page_count - 1),
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable separate municipal planning inventory verified; urbanism notices remain in anuncios."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
