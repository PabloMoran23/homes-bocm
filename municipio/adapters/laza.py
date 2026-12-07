"""Laza notices from the municipal archive and shared Gestiona board."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


ANNOUNCEMENTS_URL = "http://www.laza.es/index.php/concello-principal/anuncios"
PLANNING_PAGES = {
    "http://www.laza.es/index.php/concello-principal/p-x-o-m": "PXOM de Laza",
    "http://www.laza.es/index.php/concello-principal/modificacion-puntual-do-p-x-o-m": "Modificación puntual nº 1 do PXOM de Laza",
}
USER_AGENT = "homes-municipio-laza/1.0"
_ARTICLE_ID = re.compile(r"/anuncios/(\d+)-")
_DOC_EXT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip)(?:$|\?)", re.I)


def _article_rows(page: str, page_url: str) -> list[dict]:
    """Parse one municipal Joomla archive page without subject filters."""
    soup = BeautifulSoup(page, "html.parser")
    records = []
    seen = set()
    content = soup.select_one("#content")
    if content is None:
        raise ValueError(f"Municipal archive page has no #content: {page_url}")
    for link in content.select('a[href*="/anuncios/"]'):
        href = quote(urljoin(page_url, link["href"]), safe=":/?#[]@!$&'()*+,;=%")
        match = _ARTICLE_ID.search(urlparse(href).path)
        title = link.get_text(" ", strip=True)
        if not match or not title or href in seen:
            continue
        seen.add(href)
        row = link.find_parent("tr")
        cells = row.find_all("td", recursive=False) if row else []
        date = None
        if len(cells) >= 2:
            raw_date = cells[1].get_text(" ", strip=True)
            try:
                date = datetime.strptime(raw_date, "%d-%m-%Y").date().isoformat()
            except ValueError:
                date = None
        records.append({
            "id": f"laza-web-anuncio-{match.group(1)}",
            "fuente_url": href,
            "url": href,
            "titulo": title,
            "fecha_publicacion": date,
            "categoria": "Anuncios",
            "articulo_id": match.group(1),
        })
    if not records:
        raise ValueError(f"No municipal notice rows found in {page_url}")
    return records


def _article_detail(page: str, url: str) -> tuple[str | None, list[dict]]:
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one("#content")
    if content is None:
        raise ValueError(f"Municipal notice detail has no #content: {url}")
    heading = content.find(["h1", "h2", "h3"])
    description = content.get_text(" ", strip=True)
    if heading:
        title = heading.get_text(" ", strip=True)
        description = description.replace(title, "", 1).strip()
    else:
        title = None
    attachments = []
    for link in content.select("a[href]"):
        target = quote(urljoin(url, link["href"]), safe=":/?#[]@!$&'()*+,;=%")
        if _DOC_EXT.search(urlparse(target).path) and urlparse(target).hostname == "www.laza.es":
            attachments.append({"titulo": link.get_text(" ", strip=True) or target.rsplit("/", 1)[-1], "url": target})
    return description or None, attachments


def _norm_title(value: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").casefold()).strip()


def _planning_inventory(pages: dict[str, str]) -> list[dict]:
    """Build two planning records with every PDF linked by the official inventories."""
    result = []
    for page_url, title in PLANNING_PAGES.items():
        soup = BeautifulSoup(pages[page_url], "html.parser")
        content = soup.select_one("#content")
        if content is None:
            raise ValueError(f"Municipal planning page has no #content: {page_url}")
        docs = {}
        for link in content.select('a[href*=".pdf"]'):
            target = quote(urljoin(page_url, link["href"]), safe=":/?#[]@!$&'()*+,;=%")
            if urlparse(target).hostname != "www.laza.es":
                continue
            label = link.get_text(" ", strip=True)
            if not label:
                label = urlparse(target).path.rsplit("/", 1)[-1]
            docs.setdefault(target, {"titulo": label, "url": target})
        if not docs:
            raise ValueError(f"No planning documents found in {page_url}")
        key = "laza-plan-" + hashlib.sha256(page_url.encode()).hexdigest()[:16]
        result.append({
            "id": key,
            "municipio": "Laza",
            "codigo_ine": "32039",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "url": page_url,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "inventario_municipal_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
            "documentos": list(docs.values()),
        })
    return result


class LazaAyuntamientoAdapter(AyuntamientoAdapter):
    """Laza portal adapter, including its non-Gestiona municipal archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the entire Gestiona board and all pages of the official web archive."""
        board = read_board(board_url, user_agent=USER_AGENT)
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        url = ANNOUNCEMENTS_URL
        visited: set[str] = set()
        records: dict[str, dict] = {}
        detail_pages = 0
        truncated = board.truncated
        while url and url not in visited and len(visited) < 100:
            visited.add(url)
            response = session.get(url, timeout=30)
            if response.status_code != 200:
                truncated = True
                break
            batch = _article_rows(response.text, response.url)
            for record in batch:
                try:
                    detail = session.get(record["url"], timeout=30)
                    detail_pages += 1
                    if detail.status_code != 200:
                        truncated = True
                    else:
                        record["descripcion"], record["adjuntos"] = _article_detail(detail.text, detail.url)
                except (requests.RequestException, ValueError):
                    truncated = True
                records.setdefault(record["id"], record)
            soup = BeautifulSoup(response.text, "html.parser")
            next_url = None
            for link in soup.select('a[href*="start="]'):
                if link.get_text(" ", strip=True) in {"»", "Seguinte", "Siguiente", "Next"}:
                    next_url = urljoin(response.url, link["href"])
                    break
            url = next_url
        if url and url not in visited:
            truncated = True

        # The municipal archive and live board sometimes republish the same item.
        board_rows = list(board.anuncios)
        board_titles = {
            _norm_title(row.get("descripcion") or row.get("titulo"))
            for row in board_rows
        }
        for record in records.values():
            if _norm_title(record.get("titulo")) in board_titles:
                continue
            board_rows.append(record)
        return BoardResult(
            board_url=board_url,
            anuncios=board_rows,
            clicks=board.clicks + max(0, len(visited) - 1) + detail_pages,
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        pages = {}
        for url in PLANNING_PAGES:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            pages[url] = response.text
        rows = _planning_inventory(pages)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "municipal_pxom_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}
