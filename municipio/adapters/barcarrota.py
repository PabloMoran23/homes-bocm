"""Capture the official Barcarrota electronic board and municipal notice archive."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://barcarrota.sedelectronica.es/board/"
ARCHIVE = "https://barcarrota.es/tablon.php"
BOP_ARCHIVE = "https://barcarrota.es/bop.php"
UA = "homes-municipio-barcarrota/1.0"


def parse_archive_page(source_url: str, page_html: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse all notice rows and discover archive pagination links."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: list[dict[str, Any]] = []
    main = soup.find(id=re.compile(r"contenido|principal", re.I)) or soup
    for a in main.select('a[href*="ver.php?pag="]'):
        href = urljoin(source_url, a.get("href", ""))
        if urlparse(href).hostname != "barcarrota.es":
            continue
        title = a.get_text(" ", strip=True)
        if not title:
            continue
        # The list presents each item as a date followed by its title.
        container = a.parent
        for _ in range(3):
            if container and re.search(r"\d{2}-\d{2}-\d{4}", container.get_text(" ", strip=True)):
                break
            container = container.parent if container else None
        context = container.get_text(" ", strip=True) if container else title
        date_match = re.search(r"(\d{2})-(\d{2})-(\d{4})", context)
        date = None
        if date_match:
            d, m, y = map(int, date_match.groups())
            try:
                date = datetime(y, m, d).date().isoformat()
            except ValueError:
                date = None
        stable = re.search(r"[?&]pag=(\d+)", href).group(1)
        records.append({
            "id": f"barcarrota-archivo-{stable}", "fuente": "web_municipal", "url": href,
            "origen": "archivo_municipal", "source_url": href, "titulo": title,
            "fecha_publicacion": date, "archivo_url": ARCHIVE,
        })
    pages = []
    for a in soup.select('a[href*="tablon.php"]'):
        href = urljoin(source_url, a.get("href", ""))
        label = a.get_text(" ", strip=True).lower()
        # Numeric page links and the explicit last-page link form a finite
        # archive map. "Siguientes" advances into empty offsets indefinitely;
        # the last-page offset is retained because it can expose distinct rows.
        if (urlparse(href).hostname == "barcarrota.es" and "ini=" in href
                and (label.isdigit() or label.startswith("última"))):
            pages.append(href)
    return records, list(dict.fromkeys(pages))


def parse_bop_page(source_url: str, page_html: str) -> list[dict[str, Any]]:
    """Parse all entries in the municipality's dedicated BOP listing."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: list[dict[str, Any]] = []
    for link in soup.select('a[href*="/bop/ventana_anuncio.php?id_anuncio="]'):
        href = urljoin(source_url, link.get("href", ""))
        if urlparse(href).hostname not in {"dip-badajoz.es", "www.dip-badajoz.es"}:
            continue
        query = dict(re.findall(r"(?:^|&)([^=&]+)=([^&]*)", urlparse(href).query))
        document_id = query.get("id_anuncio")
        if not document_id:
            continue
        full_title = link.get("title") or link.get_text(" ", strip=True)
        notice = re.match(r"\[(\d+/\d{4})\]\s*(.*)", full_title)
        notice_number, title = (notice.group(1), notice.group(2)) if notice else (None, full_title)
        date = None
        date_match = re.match(r"(\d{4})(\d{2})(\d{2})", query.get("FechaSolicitada", ""))
        if date_match:
            year, month, day = map(int, date_match.groups())
            try:
                date = datetime(year, month, day).date().isoformat()
            except ValueError:
                pass
        records.append({
            "id": f"barcarrota-bop-{document_id}", "origen": "bop_municipal",
            "source_url": href, "url": href, "titulo": title,
            "expediente": notice_number, "fecha_publicacion": date,
            "archivo_url": BOP_ARCHIVE,
        })
    return records


class BarcarrotaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        by_id = {row["id"]: row for row in board.anuncios}
        visited: set[str] = set()
        queue = [ARCHIVE]
        truncated = board.truncated
        max_pages = 40
        while queue:
            page_url = queue.pop(0)
            if page_url in visited:
                continue
            visited.add(page_url)
            try:
                response = requests.get(page_url, timeout=30, headers={"User-Agent": UA})
                response.raise_for_status()
                rows, next_pages = parse_archive_page(response.url, response.text)
                for row in rows:
                    detail = requests.get(row["url"], timeout=30, headers={"User-Agent": UA})
                    detail.raise_for_status()
                    ds = BeautifulSoup(detail.text, "html.parser")
                    attachments = []
                    for link in ds.select("a[href]"):
                        target = urljoin(row["url"], link["href"])
                        path = urlparse(target).path.lower()
                        if urlparse(target).hostname == "barcarrota.es" and re.search(r"\.(pdf|docx?|xlsx?|odt|zip)$", path):
                            attachments.append({"titulo": link.get_text(" ", strip=True) or Path(path).name, "url": target})
                    row["adjuntos"] = attachments
                    for element in ds.find_all(string=re.compile(r"^\s*Descripci[oó]n\s*:\s*$", re.I)):
                        container = element.parent.parent or element.parent
                        description = container.get_text(" ", strip=True).split(":", 1)[-1].strip()
                        if description:
                            row["descripcion"] = description
                            break
                    by_id.setdefault(row["id"], row)
                for next_page in next_pages:
                    if next_page not in visited:
                        queue.append(next_page)
                if len(visited) >= max_pages and queue:
                    truncated = True
                    break
            except Exception:
                truncated = True
                # Continue with other discovered pages where possible.
        bop_pages = 0
        try:
            response = requests.get(BOP_ARCHIVE, timeout=30, headers={"User-Agent": UA})
            response.raise_for_status()
            bop_pages = 1
            for row in parse_bop_page(response.url, response.text):
                try:
                    detail = requests.get(row["url"], timeout=30, headers={"User-Agent": UA})
                    detail.raise_for_status()
                    ds = BeautifulSoup(detail.text, "html.parser")
                    article = ds.find("article", class_="bloque_anuncio") or ds.find("article")
                    if article:
                        row["descripcion"] = article.get_text(" ", strip=True)
                        if article.find(string=re.compile(r"Administraci[oó]n Local")):
                            row["categoria"] = "Administración Local / Ayuntamientos"
                    notice = re.search(r"Anuncio\s+(\d+/\d{4})", ds.get_text(" ", strip=True))
                    if notice:
                        row["expediente"] = notice.group(1)
                    attachments = []
                    for link in ds.select("article a[href]"):
                        target = urljoin(row["url"], link["href"])
                        if re.search(r"\.(pdf|docx?|xlsx?|odt|zip)(?:$|[?#])", target, re.I):
                            attachments.append({"titulo": link.get_text(" ", strip=True) or Path(urlparse(target).path).name, "url": target})
                    row["adjuntos"] = attachments
                except Exception:
                    truncated = True
                by_id.setdefault(row["id"], row)
        except Exception:
            truncated = True
        return BoardResult(
            board_url=board_url, anuncios=list(by_id.values()),
            clicks=board.clicks + len(visited) + bop_pages, truncated=truncated,
        )

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
