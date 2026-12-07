"""Etxarri Aranatz public notices and planning archive reader."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class EtxarriAranatzAyuntamientoAdapter(AyuntamientoAdapter):
    BOARD = "https://etxarriaranatz.egoitzaelektronikoa.eus/board/"
    DOCS = "https://www.etxarriaranatz.eus/es/documentos/11"
    MUNICIPAL_BULLETIN = "https://www.etxarriaranatz.eus/es/boletines-municipales"
    MUNICIPAL_NEWS = "https://www.etxarriaranatz.eus/es/noticias"
    EMPLOYMENT_LIST = "https://www.etxarriaranatz.eus/es/ofertas-de-empleo"
    # All categories exposed by the official document archive. The archive is
    # shared by notices, ordinances, calls, budgets and planning documents.
    ARCHIVE_CATEGORIES = (30, 2, 32, 21, 18, 20, 16, 28, 8, 3, 27, 14, 22, 11, 13, 12)
    USER_AGENT = "homes-municipio-etxarri-aranatz/1.0"

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.fetch = (config or {}).get("fetch") or self._fetch

    @classmethod
    def _fetch(cls, url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": cls.USER_AGENT})
        response.raise_for_status()
        return response.text

    @staticmethod
    def _plain(node: Any) -> str:
        return " ".join(node.get_text(" ", strip=True).split()) if node else ""

    @staticmethod
    def _date(text: str) -> str | None:
        for pattern, fmt in ((r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", "%d/%m/%Y"),
                             (r"\b(\d{4})-(\d{2})-(\d{2})\b", "%Y-%m-%d")):
            match = re.search(pattern, text)
            if match:
                try:
                    return datetime.strptime(match.group(0), fmt).date().isoformat()
                except ValueError:
                    return None
        return None

    @classmethod
    def parse_archive_page(cls, body: str, page_url: str, category: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(body, "html.parser")
        rows: list[dict[str, Any]] = []
        for block in soup.select(".doc_adjunto"):
            title = cls._plain(block.select_one("h4"))
            if not title:
                continue
            description = " ".join(
                p.get_text(" ", strip=True) for p in block.select("p")
            ).strip()
            links = []
            for anchor in block.select("a[href]"):
                href = urljoin(page_url, anchor["href"])
                if urlparse(href).scheme in {"http", "https"}:
                    links.append({"titulo": cls._plain(anchor) or "Documento", "url": href})
            url = links[0]["url"] if links else page_url
            key = hashlib.sha256(f"etxarri-archive|{url}|{title}".encode()).hexdigest()[:24]
            rows.append({
                "id": f"etxarri-archive-{key}", "fuente": "archivo_municipal",
                "url": page_url, "titulo": title, "descripcion": description or None,
                "categoria": category, "fecha_publicacion": None,
                "adjuntos": links,
            })
        return rows

    @classmethod
    def _next_page(cls, body: str, current_url: str) -> str | None:
        soup = BeautifulSoup(body, "html.parser")
        next_link = soup.select_one(".pagination a[aria-label='Siguiente']")
        if not next_link or "disabled" in (next_link.parent.get("class") or []):
            return None
        href = next_link.get("href", "")
        parsed = urlparse(current_url)
        # The municipal CMS emits root-relative paths without the leading
        # slash (``es/documentos/...``) while its pages are nested routes.
        url = urljoin(f"{parsed.scheme}://{parsed.netloc}/", href)
        return url if url != current_url else None

    @classmethod
    def _category_name(cls, body: str, category_id: int) -> str:
        soup = BeautifulSoup(body, "html.parser")
        heading = soup.select_one(".page-header h1")
        return cls._plain(heading) or f"Documentos {category_id}"

    def _read_archive(self, start: str, *, category_id: int | None = None,
                      seen_pages: set[str] | None = None) -> tuple[list[dict[str, Any]], int, bool]:
        seen_pages = seen_pages if seen_pages is not None else set()
        url = start
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        category = "Boletín municipal" if category_id is None else f"Documentos {category_id}"
        while url:
            if url in seen_pages:
                truncated = True
                break
            seen_pages.add(url)
            try:
                body = self.fetch(url)
            except Exception:
                truncated = True
                break
            pages += 1
            if category_id is not None:
                category = self._category_name(body, category_id)
            for rec in self.parse_archive_page(body, url, category):
                rows.setdefault(rec["id"], rec)
            next_url = self._next_page(body, url)
            if next_url and next_url in seen_pages:
                truncated = True
                break
            url = next_url
        return list(rows.values()), pages, truncated

    @classmethod
    def parse_news_page(cls, body: str, page_url: str, category: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(body, "html.parser")
        rows: list[dict[str, Any]] = []
        for anchor in soup.select(".noticias_listado h2 a[href]"):
            title = cls._plain(anchor)
            if not title:
                continue
            block = anchor.find_parent(class_="hijo") or anchor.find_parent(class_="noticia")
            if block is None:
                continue
            parsed_page = urlparse(page_url)
            item_url = urljoin(f"{parsed_page.scheme}://{parsed_page.netloc}/", anchor["href"])
            date_node = block.select_one(".fecha")
            date_text = cls._plain(date_node)
            date = None
            if date_text:
                try:
                    date = datetime.strptime(date_text, "%d/%m/%Y").date().isoformat()
                except ValueError:
                    pass
            description = " ".join(p.get_text(" ", strip=True) for p in block.select("p")).strip()
            attachments = []
            for link in block.select("a[href]"):
                href = urljoin(page_url, link["href"])
                if href == item_url or urlparse(href).path.lower().endswith(('.jpg', '.png', '.jpeg')):
                    continue
                if urlparse(href).scheme in {"http", "https"} and "/Argazkiak/files/" in urlparse(href).path:
                    attachments.append({"titulo": cls._plain(link) or "Documento", "url": href})
            key = hashlib.sha256(f"etxarri-noticia|{item_url}".encode()).hexdigest()[:24]
            rows.append({"id": f"etxarri-noticia-{key}", "fuente": "web_municipal",
                         "url": item_url, "url_fuente": page_url, "titulo": title,
                         "fecha_publicacion": date, "categoria": category,
                         "descripcion": description or None, "adjuntos": attachments})
        return rows

    def _read_news_list(self, start: str, seen_pages: set[str]) -> tuple[list[dict[str, Any]], int, bool]:
        url = start
        pages = 0
        truncated = False
        rows: dict[str, dict[str, Any]] = {}
        category = "Ofertas de empleo" if url == self.EMPLOYMENT_LIST else "Noticias municipales"
        while url:
            if url in seen_pages:
                truncated = True
                break
            seen_pages.add(url)
            try:
                body = self.fetch(url)
            except Exception:
                truncated = True
                break
            pages += 1
            for rec in self.parse_news_page(body, url, category):
                rows.setdefault(rec["id"], rec)
            next_url = self._next_page(body, url)
            if next_url and next_url in seen_pages:
                truncated = True
                break
            url = next_url
        return list(rows.values()), pages, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Reuse the shared Gestiona reader for the live electronic board, then
        # union the municipality's own public document and gazette archives.
        board = read_board(board_url, delay_s=0)
        union = {row["id"]: row for row in board.anuncios}
        visited: set[str] = set()
        pages = 0
        truncated = board.truncated
        for category_id in self.ARCHIVE_CATEGORIES:
            start = f"https://www.etxarriaranatz.eus/es/documentos/{category_id}"
            rows, count, gap = self._read_archive(start, category_id=category_id, seen_pages=visited)
            pages += count
            truncated = truncated or gap
            for row in rows:
                union.setdefault(row["id"], row)
        rows, count, gap = self._read_archive(self.MUNICIPAL_BULLETIN, seen_pages=visited)
        pages += count
        truncated = truncated or gap
        for row in rows:
            union.setdefault(row["id"], row)
        for source in (self.MUNICIPAL_NEWS, self.EMPLOYMENT_LIST):
            rows, count, gap = self._read_news_list(source, visited)
            pages += count
            truncated = truncated or gap
            for row in rows:
                union.setdefault(row["id"], row)
        return BoardResult(board_url=board_url, anuncios=list(union.values()),
                           clicks=board.clicks + pages, truncated=truncated)

    @classmethod
    def parse_planning_page(cls, body: str, page_url: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(body, "html.parser")
        heading = cls._plain(soup.select_one(".page-header h1"))
        if not heading:
            return []
        out = []
        for block in soup.select(".doc_adjunto"):
            title = cls._plain(block.select_one("h4")) or heading
            description = cls._plain(block.select_one("p"))
            attachments = [{"titulo": cls._plain(a) or "Documento", "url": urljoin(page_url, a["href"])}
                           for a in block.select("a[href]")]
            out.append({"id": "etxarri-plan-" + hashlib.sha256(
                f"{page_url}|{title}".encode()).hexdigest()[:20],
                "municipio": "Etxarri Aranatz", "titulo": title,
                "tipo": "planeamiento_urbanistico", "fecha": None,
                "fecha_publicacion": None,
                "url": page_url, "source": "ayuntamiento", "origen": "archivo_planeamiento",
                "descripcion": description or None, "documentos": attachments})
        return out

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        import json
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self.parse_planning_page(self.fetch("https://www.etxarriaranatz.eus/es/documentos/30"), "https://www.etxarriaranatz.eus/es/documentos/30"))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
