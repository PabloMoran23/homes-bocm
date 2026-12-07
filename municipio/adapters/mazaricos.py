"""Public municipal notice board and planning inventory for Mazaricos."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.mazaricos.gal/sxc/es/informacion/tablon/"
USER_AGENT = "homes-municipio-mazaricos/1.0"
MAX_LIST_PAGES = 100
DATE_RE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
EXPEDIENTE_RE = re.compile(r"\bEXP(?:EDIENTE)?\s*:\s*([A-Z0-9._/-]+)", re.I)


def iso_date(value: str | None) -> str | None:
    match = DATE_RE.fullmatch((value or "").strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _stable_id(source_url: str) -> str:
    return "mazaricos-" + hashlib.sha256(source_url.split("#", 1)[0].encode("utf-8")).hexdigest()[:24]


def parse_listing(html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Return every public listing card and all exposed archive-page links."""
    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict[str, Any]] = []
    for block in soup.select("div.noticia"):
        link = block.select_one("h3 a[href]")
        if link is None:
            continue
        source_url = urljoin(page_url, link["href"])
        if urlparse(source_url).hostname != "sede.mazaricos.gal":
            continue
        date_el = block.select_one(".fecha")
        date = iso_date(date_el.get_text(" ", strip=True) if date_el else None)
        paragraphs = [p.get_text(" ", strip=True) for p in block.select("p") if p.get_text(" ", strip=True)]
        rows.append({
            "id": _stable_id(source_url),
            "fuente": "sede_municipal_mazaricos",
            "sede": "sede.mazaricos.gal",
            "url": source_url,
            "titulo": " ".join(paragraphs) if paragraphs else link.get_text(" ", strip=True),
            "categoria": link.get_text(" ", strip=True),
            "fecha_publicacion": date,
            "descripcion": " ".join(paragraphs[1:]) if date_el and len(paragraphs) > 1 else None,
        })
    pages = []
    for link in soup.select(".pagination a[href]"):
        target = urljoin(page_url, link["href"])
        if urlparse(target).hostname == "sede.mazaricos.gal" and urlparse(target).path.startswith("/sxc/es/informacion/tablon/"):
            pages.append(target)
    return rows, pages


def parse_detail(html: str, detail_url: str, base_record: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    body = soup.select_one(".col-md-9 .col-md-9")
    if body is None:
        raise ValueError(f"No se reconoce la página de detalle: {detail_url}")

    heading = body.select_one("h2")
    heading_text = heading.get_text(" ", strip=True) if heading else None
    published = None
    if heading:
        date_container = heading.parent
        if date_container:
            for child in date_container.find_all("div", recursive=False):
                published = iso_date(child.get_text(" ", strip=True)) or published
    title_el = body.select_one("p.top40")
    title = title_el.get_text(" ", strip=True) if title_el else base_record.get("titulo")

    article = body.select_one(".article")
    article_text = " ".join(article.stripped_strings) if article else ""
    article_text = re.sub(r"\s+", " ", article_text).strip()
    expediente_match = EXPEDIENTE_RE.search(article_text)
    expediente = expediente_match.group(1).strip() if expediente_match else None
    if expediente:
        article_text = article_text[:expediente_match.start()].strip()

    attachments: list[dict[str, str]] = []
    for link in (article.select("a[href]") if article else []):
        href = urljoin(detail_url, link["href"])
        if urlparse(href).scheme in {"http", "https"}:
            attachments.append({"titulo": link.get("title") or link.get_text(" ", strip=True), "url": href})

    return {
        **base_record,
        "titulo": title,
        "categoria": heading_text or base_record.get("categoria"),
        "fecha_publicacion": published or base_record.get("fecha_publicacion"),
        "expediente": expediente,
        "descripcion": article_text or base_record.get("descripcion"),
        "procedimiento": None,
        "adjuntos": attachments,
    }


class MazaricosAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads the Spanish municipal board, its exposed archive pages and details."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.mazaricos.gal/sxc/es/")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != "sede.mazaricos.gal":
            raise ValueError(f"Tablón fuera del dominio oficial esperado: {board_url}")
        queue = [board_url]
        visited: set[str] = set()
        listing_by_id: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        while queue:
            page_url = queue.pop(0)
            if page_url in visited:
                truncated = True
                continue
            if len(visited) >= MAX_LIST_PAGES:
                truncated = True
                break
            visited.add(page_url)
            clicks += 1
            try:
                response = self.session.get(page_url, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                continue
            rows, pages = parse_listing(response.text, response.url)
            if not rows:
                # The board is only complete if it visibly confirms an empty result.
                soup = BeautifulSoup(response.text, "html.parser")
                if not soup.select_one("div.noticia") and not any(word in soup.get_text(" ", strip=True).lower() for word in ("no hay anuncios", "non hai anuncios", "sin resultados")):
                    truncated = True
            for row in rows:
                listing_by_id.setdefault(row["id"], row)
            for page in pages:
                parsed_page = urlparse(page)
                if parsed_page.path.rstrip("/").endswith("/informacion/tablon/index.html") and parse_qs(parsed_page.query).get("page") == ["1"]:
                    page = board_url
                if page not in visited and page not in queue:
                    queue.append(page)

        records: list[dict[str, Any]] = []
        for listing in listing_by_id.values():
            try:
                response = self.session.get(listing["url"], timeout=30)
                response.raise_for_status()
                record = parse_detail(response.text, response.url, listing)
                records.append(record)
                clicks += 1
            except (requests.RequestException, ValueError):
                truncated = True
                # Retain the list row if its detail is temporarily unavailable.
                records.append({**listing, "expediente": None, "procedimiento": None, "adjuntos": []})
        return BoardResult(board_url=board_url, anuncios=records, clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        result = self.read_anuncios(BOARD_URL)
        projects = []
        for row in result.anuncios:
            title = str(row.get("titulo") or "")
            if not re.search(r"\b(plan especial|plan xeral|plan general|modificaci[oó]n puntual|estudio de detalle)\b", title, re.I):
                continue
            projects.append({
                "id": row["id"], "municipio": "Mazaricos", "codigo_ine": "15045",
                "titulo": title, "tipo": "planeamiento_urbanistico", "fecha_publicacion": row.get("fecha_publicacion"),
                "url": row["url"], "documentos": row.get("adjuntos", []),
                "source": "ayuntamiento", "origen": "tablon_oficial_planeamiento",
                "publication_ready": False, "geometry_status": "unavailable",
            })
        if result.truncated:
            raise RuntimeError("El tablón no se leyó completo; no se puede actualizar el inventario de planeamiento")
        return self._write(out_jsonl, projects)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
