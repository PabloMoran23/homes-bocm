"""San Isidro uses Gestiona's shared public notice board reader."""
from __future__ import annotations

import json
import hashlib
import re
from pathlib import Path
from typing import Any
from datetime import date
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVES = (
    "https://sanisidro.es/category/tablon-de-anuncios/",
    "https://sanisidro.es/category/comunicado-alcaldia/edictos/",
)
SITE_HOST = "sanisidro.es"


def _iso_date(value: str) -> str | None:
    match = re.search(r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})\b", value, re.I)
    if not match:
        return None
    months = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
    try:
        return date(int(match.group(3)), months.index(match.group(2).lower()) + 1, int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_archive_page(source_url: str, content: str) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(content, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for article in soup.select("article"):
        link = article.select_one("h2 a[href], h3 a[href], h4.entry-title a[href], a[href].post-title")
        if not link:
            link = next((a for a in article.select("a[href]") if a.get_text(" ", strip=True)), None)
        if not link:
            continue
        url = urljoin(source_url, link.get("href", ""))
        parsed = urlparse(url)
        if parsed.hostname != SITE_HOST or parsed.path.startswith("/category/"):
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        text = article.get_text(" ", strip=True)
        published = None
        time_tag = article.select_one("time[datetime]")
        if time_tag:
            raw_date = time_tag.get("datetime", "")[:10]
            try:
                published = date.fromisoformat(raw_date).isoformat()
            except ValueError:
                pass
        date_text = article.select_one(".mg-blog-date")
        published = published or (_iso_date(date_text.get_text(" ", strip=True)) if date_text else None)
        attachments = []
        for a in article.select("a[href]"):
            target = urljoin(source_url, a["href"])
            if urlparse(target).hostname == SITE_HOST and re.search(r"\.(pdf|docx?|xlsx?|odt)(?:$|\?)", target, re.I):
                attachments.append({"titulo": a.get_text(" ", strip=True), "url": target})
        key = "sanisidro-web-" + hashlib.sha256(url.split("#", 1)[0].encode()).hexdigest()[:20]
        records[key] = {"id": key, "fuente": "web_municipal", "url": url, "fuente_url": source_url,
                        "titulo": title, "descripcion": text, "fecha_publicacion": published,
                        "adjuntos": attachments}
    pages = []
    for link in soup.select("a[href]"):
        href = urljoin(source_url, link["href"])
        if urlparse(href).hostname == SITE_HOST and re.search(r"/page/\d+/?$", urlparse(href).path):
            pages.append(href)
    return list(records.values()), pages


class SanIsidroAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # The current official board is read by the shared Gestiona reader;
        # the municipal website also exposes dedicated, paginated board/edict archives.
        current = read_board(board_url, insecure_ssl=self.config.get("insecure_ssl") is True,
                             delay_s=float(self.config.get("request_delay_s") or 0.4))
        rows = {row["id"]: row for row in current.anuncios}
        visited: set[str] = set()
        pending = list(ARCHIVES)
        clicks = current.clicks
        truncated = current.truncated
        while pending:
            url = pending.pop(0)
            if url in visited:
                truncated = True
                continue
            visited.add(url)
            try:
                response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
                response.raise_for_status()
                if urlparse(response.url).hostname != SITE_HOST:
                    raise ValueError("unexpected archive redirect")
                found, pages = parse_archive_page(response.url, response.text)
                for row in found:
                    rows.setdefault(row["id"], row)
                pending.extend(page for page in pages if page not in visited and page not in pending)
            except Exception:
                truncated = True
                continue
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks + len(visited), truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified reliable municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
