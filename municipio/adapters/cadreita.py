"""Capture Cadreita's public notice board and its official municipal archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, GestionaBoardError, read_board

BOARD_URL = "https://cadreita.sedelectronica.es/board/"
ARCHIVE_URL = "https://cadreita.es/actualidad/anuncios-oficiales/"
MAX_ARCHIVE_PAGES = 100
HEADERS = {"User-Agent": "homes-municipio-anuncios/1.0"}


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    spanish_months = {"ene": "Jan", "abr": "Apr", "ago": "Aug", "dic": "Dec"}
    normalized = raw.strip()
    m = re.match(r"^([A-Za-zÁÉÍÓÚáéíóú]{3})\s+(\d{1,2},\s*\d{4})$", normalized)
    if m:
        normalized = f"{spanish_months.get(m.group(1).lower(), m.group(1))} {m.group(2)}"
    for fmt in ("%b %d, %Y", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(normalized, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse_archive_page(source: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one official WordPress archive page and its next-page link."""
    soup = BeautifulSoup(source, "html.parser")
    records = []
    for article in soup.select("article.et_pb_post"):
        heading = article.select_one("h2.entry-title a[href], h3.entry-title a[href]")
        if not heading:
            continue
        url = urljoin(page_url, heading.get("href", "")).split("#", 1)[0]
        if urlparse(url).hostname != "cadreita.es":
            continue
        title = heading.get_text(" ", strip=True)
        date_node = article.select_one(".published, time[datetime]")
        date_raw = (date_node.get("datetime") or date_node.get_text(" ", strip=True)) if date_node else None
        summary_node = article.select_one(".post-content, .entry-content")
        summary = summary_node.get_text(" ", strip=True) if summary_node else ""
        cat_nodes = article.select(".post-meta a, .post-categories a, .entry-categories a")
        categories = [n.get_text(" ", strip=True) for n in cat_nodes if n.get_text(" ", strip=True)]
        key = "cadreita-web-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        records.append({
            "id": key,
            "fuente": "web_municipal",
            "sede": "cadreita.es",
            "url": url,
            "fuente_url": page_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_raw),
            "descripcion": summary,
            "categoria": ", ".join(categories) if categories else None,
        })
    next_node = soup.select_one("a.next, a[rel='next']")
    if not next_node:
        next_node = next((a for a in soup.select("a[href]") if a.get_text(" ", strip=True) in {"»", "Siguiente"}), None)
    next_url = urljoin(page_url, next_node["href"]) if next_node and next_node.get("href") else None
    if next_url and urlparse(next_url).hostname != "cadreita.es":
        next_url = None
    return records, next_url


def enrich_detail(record: dict, source: str) -> dict:
    """Retain source description, original category and public attachments."""
    soup = BeautifulSoup(source, "html.parser")
    body = soup.select_one("article .entry-content, .et_post_meta_wrapper + .entry-content")
    if body:
        description = body.get_text(" ", strip=True)
        if description:
            record["descripcion"] = description
    categories = [a.get_text(" ", strip=True) for a in soup.select(".post-meta a, .post-categories a, .entry-categories a")]
    categories = [x for x in categories if x]
    if categories:
        record["categoria"] = ", ".join(dict.fromkeys(categories))
    attachments = []
    for a in (body or soup).select("a[href]"):
        target = urljoin(record["url"], a["href"])
        if urlparse(target).hostname != "cadreita.es":
            continue
        path = urlparse(target).path.lower()
        if re.search(r"\.(pdf|docx?|xlsx?|odt|zip)(?:$|\?)", path):
            attachments.append({"titulo": a.get_text(" ", strip=True) or Path(path).name, "url": target})
    if attachments:
        record["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    return record


def crawl_archive(fetch, archive_url: str = ARCHIVE_URL, *, evidence_dir: Path | None = None):
    """Read every accessible page and detail in the municipal announcements archive."""
    rows: dict[str, dict] = {}
    visited: set[str] = set()
    page_url: str | None = archive_url
    truncated = False
    while page_url and len(visited) < MAX_ARCHIVE_PAGES:
        canonical = page_url.split("#", 1)[0]
        if canonical in visited:
            truncated = True
            break
        visited.add(canonical)
        try:
            page_html = fetch(canonical)
        except Exception:
            truncated = True
            break
        if evidence_dir:
            evidence_dir.mkdir(parents=True, exist_ok=True)
            (evidence_dir / f"archive-{len(visited):03d}.html").write_text(page_html, encoding="utf-8")
        page_rows, next_url = parse_archive_page(page_html, canonical)
        if not page_rows and len(visited) == 1:
            truncated = True
        for row in page_rows:
            try:
                detail = fetch(row["url"])
                if evidence_dir:
                    name = row["id"].removeprefix("cadreita-web-")
                    (evidence_dir / f"detail-{name}.html").write_text(detail, encoding="utf-8")
                row = enrich_detail(row, detail)
            except Exception:
                truncated = True
            rows.setdefault(row["id"], row)
        page_url = next_url
    if page_url:
        truncated = True
    return list(rows.values()), len(visited), truncated


class CadreitaAyuntamientoAdapter(AyuntamientoAdapter):
    """Gestiona plus the Council's dedicated public ``Anuncios Oficiales`` archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board_url = self.config.get("board_url") or board_url or BOARD_URL
        archive_url = self.config.get("anuncios_archive_url") or ARCHIVE_URL
        evidence = self.config.get("evidence_dir")
        evidence_dir = Path(evidence) if evidence else None
        truncated = False
        board_rows: list[dict] = []
        clicks = 0
        try:
            board = read_board(board_url)
            board_rows = board.anuncios
            clicks = board.clicks
            truncated = board.truncated
        except GestionaBoardError:
            # The live Cadreita table may render with its explicit empty-row template,
            # which the generic reader cannot classify as an empty Gestiona table.
            # Preserve the gap and continue collecting the official archive.
            truncated = True
        except Exception:
            truncated = True

        session = requests.Session()
        session.headers.update(HEADERS)

        def fetch(url: str) -> str:
            parsed = urlparse(url)
            if parsed.hostname != "cadreita.es":
                raise ValueError(f"Unexpected Cadreita archive host: {parsed.hostname}")
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != "cadreita.es":
                raise ValueError("Cadreita archive redirected outside official domain")
            return response.text

        archive_rows, pages, archive_incomplete = crawl_archive(fetch, archive_url, evidence_dir=evidence_dir)
        by_id = {row["id"]: row for row in board_rows}
        # A document appearing on both official surfaces remains a single record.
        by_url = {row.get("url"): key for key, row in by_id.items() if row.get("url")}
        by_title = {
            " ".join(str(row.get("titulo") or "").casefold().split()): key
            for key, row in by_id.items() if row.get("titulo")
        }
        for row in archive_rows:
            title_key = " ".join(str(row.get("titulo") or "").casefold().split())
            existing = by_url.get(row.get("url")) or by_title.get(title_key)
            if existing and by_id[existing].get("fecha_publicacion") and row.get("fecha_publicacion"):
                if by_id[existing]["fecha_publicacion"] != row["fecha_publicacion"]:
                    existing = None
            if existing:
                by_id[existing].update({k: v for k, v in row.items() if v not in (None, "")})
            else:
                by_id[row["id"]] = row
                by_url[row.get("url")] = row["id"]
                by_title[title_key] = row["id"]
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=clicks + max(0, pages - 1),
            truncated=truncated or archive_incomplete,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public planning feed"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
