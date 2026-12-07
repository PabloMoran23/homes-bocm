"""Capture Gálvez's municipal web board and its official Gestiona board."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_BOARD = "https://ayto-galvez.es/ayuntamiento/tabl%C3%B3n-de-anuncios"
USER_AGENT = "homes-municipio-galvez/1.0"


def parse_municipal_page(document: str, page_url: str) -> tuple[list[dict], list[str]]:
    """Parse all notice cards and pagination links on the town's public board."""
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict] = {}
    for link in soup.select("a[href]"):
        title = " ".join(link.get_text(" ", strip=True).split())
        href = urljoin(page_url, link.get("href", ""))
        if not title or urlparse(href).hostname not in {"ayto-galvez.es", "www.ayto-galvez.es"}:
            continue
        if not urlparse(href).path.startswith("/ayuntamiento/tabl"):
            continue
        # Article titles link to their public detail page. Pager links are kept
        # separately and never become notice records.
        if title.lower() in {"siguiente", "anterior", "next", "previous"} or re.fullmatch(r"\d+", title):
            continue
        container = link.find_parent("tr") or link.find_parent("article")
        text = " ".join(container.get_text(" ", strip=True).split()) if container else title
        if title.lower() in {"tablón de anuncios", "saltar al contenido principal"}:
            continue
        date_match = re.search(r"\b(\d{1,2})\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(\d{4})\b", text, re.I)
        date = None
        if date_match:
            months = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
            date = f"{int(date_match.group(3)):04d}-{months.index(date_match.group(2).lower())+1:02d}-{int(date_match.group(1)):02d}"
        key = "galvez-web-" + hashlib.sha256(href.split("#", 1)[0].encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key, "fuente": "web_municipal", "url": href.split("#", 1)[0],
            "url_tablero": page_url, "titulo": title, "descripcion": text,
            "fecha_publicacion": date,
        })
    pages = []
    for link in soup.select("a[href]"):
        href = urljoin(page_url, link.get("href", ""))
        if (urlparse(href).hostname in {"ayto-galvez.es", "www.ayto-galvez.es"}
                and unquote(urlparse(href).path).rstrip("/") == unquote(urlparse(MUNICIPAL_BOARD).path).rstrip("/")
                and not urlparse(href).fragment):
            pages.append(href)
    return list(records.values()), list(dict.fromkeys(pages))


def enrich_notice(row: dict, document: str, page_url: str) -> dict:
    """Retain publication metadata and official attachments from an article page."""
    soup = BeautifulSoup(document, "html.parser")
    article = soup.select_one(".article-details") or soup.select_one("article")
    if not article:
        return row
    time_tag = article.select_one('time[itemprop="datePublished"]') or article.select_one("time[datetime]")
    if time_tag and time_tag.get("datetime"):
        row["fecha_publicacion"] = time_tag["datetime"][:10]
    content = article.select_one(".article-fulltext") or article.select_one(".article-body") or article
    description = " ".join(content.get_text(" ", strip=True).split())
    if description:
        row["descripcion"] = description
    attachments = []
    for link in article.select("a[href]"):
        href = urljoin(page_url, link["href"])
        if urlparse(href).hostname in {"ayto-galvez.es", "www.ayto-galvez.es"} and re.search(r"\.(pdf|docx?|xlsx?|odt|zip)(?:$|\?)", urlparse(href).path, re.I):
            attachments.append({"titulo": " ".join(link.get_text(" ", strip=True).split()) or href.rsplit("/", 1)[-1], "url": href})
    if attachments:
        row["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    return row


class GalvezAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona is the current official electronic board. The municipal site
        # exposes a second public archive, paged in Joomla's `start` increments.
        managed = read_board(board_url, delay_s=0)
        rows = {r["id"]: r for r in managed.anuncios}
        visited: set[str] = set()
        queue = [MUNICIPAL_BOARD]
        truncated = managed.truncated
        while queue and len(visited) < 100:
            page = queue.pop(0)
            parsed = urlparse(page)
            page = urlunparse((parsed.scheme, parsed.netloc, unquote(parsed.path), parsed.params, parsed.query, ""))
            if page in visited:
                continue
            visited.add(page)
            try:
                response = requests.get(page, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if urlparse(response.url).hostname not in {"ayto-galvez.es", "www.ayto-galvez.es"}:
                    raise ValueError("unexpected redirect off municipal domain")
                found, links = parse_municipal_page(response.text, response.url)
                def fetch_detail(row):
                    detail = requests.get(row["url"], timeout=12, headers={"User-Agent": USER_AGENT})
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname not in {"ayto-galvez.es", "www.ayto-galvez.es"}:
                        raise ValueError("unexpected notice redirect off municipal domain")
                    return enrich_notice(row, detail.text, detail.url)
                with ThreadPoolExecutor(max_workers=10) as pool:
                    futures = {pool.submit(fetch_detail, row): row for row in found}
                    for future in as_completed(futures):
                        row = futures[future]
                        try:
                            row = future.result()
                        except Exception:
                            truncated = True
                        rows.setdefault(row["id"], row)
                for link in links:
                    canonical = urlparse(link)
                    link = urlunparse((canonical.scheme, canonical.netloc, unquote(canonical.path), canonical.params, canonical.query, ""))
                    if link not in visited and link not in queue:
                        queue.append(link)
            except Exception:
                # Keep the electronic board results, but expose the archive gap.
                truncated = True
                break
        if queue:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=managed.clicks + max(0, len(visited)-1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
