"""Municipal notices and verified PGO source for Fuencaliente de La Palma."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://fuencalientedelapalma.sedelectronica.es/board/"
ARCHIVE_URL = "https://fuencalientedelapalma.es/category/anuncios-y-editos/"
PLAN_URL = "https://fuencalientedelapalma.es/plan-general/"
PLAN_FILE = "https://fuencalientedelapalma.es/doc-plangeneral/plangeneral.zip"
MUNICIPAL_HOST = "fuencalientedelapalma.es"
USER_AGENT = "homes-municipio-fuencaliente-de-la-palma/1.0"
_DATE = re.compile(r"/(\d{4})/(\d{2})/(\d{2})/")
_SPANISH_DATE = re.compile(r"(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})", re.I)
_MONTHS = dict(zip("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), range(1, 13)))


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        match = re.search(r"(\d{1,2})[·/.](\d{1,2})[·/.](\d{4})", value)
        if match:
            try:
                return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
            except ValueError:
                return None
        match = _SPANISH_DATE.search(value.lower())
        if match:
            try:
                return date(int(match[3]), _MONTHS[match[2]], int(match[1])).isoformat()
            except ValueError:
                return None
        return None


def _valid_municipal_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname == MUNICIPAL_HOST


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one WordPress archive page; preserve every listed category entry."""
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for post in soup.select(".category-anuncios-y-editos"):
        link = post.select_one("h2 a[href], h3 a[href], .entry-title a[href], a.read_more[href]")
        if not link:
            link = next((a for a in post.select("a[href]") if _valid_municipal_url(urljoin(page_url, a["href"]))
                         and _DATE.search(urlparse(urljoin(page_url, a["href"])).path)), None)
        if not link:
            continue
        source_url = urljoin(page_url, link["href"]).split("#", 1)[0]
        if not _valid_municipal_url(source_url) or not _DATE.search(urlparse(source_url).path):
            continue
        title_node = post.select_one(".entry-title, h2, h3") or link
        title = title_node.get_text(" ", strip=True)
        if not title:
            continue
        date_node = post.select_one("time[datetime], .date, .entry-date")
        explicit_date = (date_node.get("datetime") if date_node else None) or (date_node.get_text(" ", strip=True) if date_node else None)
        if not explicit_date:
            match = _DATE.search(urlparse(source_url).path)
            explicit_date = "-".join(match.groups()) if match else None
        categories = [node.get_text(" ", strip=True) for node in post.select(".post-categories a, .cat-links a, .categs a")]
        excerpt = post.select_one(".entry-content, .excerpt, .post-content")
        description = excerpt.get_text(" ", strip=True) if excerpt else ""
        key = "wp-" + hashlib.sha256(source_url.encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key, "fuente": "web_municipal_anuncios_editos", "url": source_url,
            "titulo": title, "fecha_publicacion": _iso_date(explicit_date),
            "categoria": " | ".join(dict.fromkeys(categories)) or None,
            "descripcion": description or None, "archivo_url": None,
            "pagina_lista": page_url,
        })
    next_link = soup.select_one("a.next[href]")
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    if next_url and not (_valid_municipal_url(next_url) and "/category/anuncios-y-editos/" in urlparse(next_url).path):
        next_url = None
    return list(records.values()), next_url


def enrich_post(record: dict[str, Any], document: str) -> dict[str, Any]:
    soup = BeautifulSoup(document, "html.parser")
    body = soup.select_one(".entry-content, .single-post .entry")
    if body:
        record["descripcion"] = body.get_text(" ", strip=True) or record.get("descripcion")
        attachments = []
        for anchor in body.select("a[href]"):
            target = urljoin(record["url"], anchor["href"]).split("#", 1)[0]
            host = urlparse(target).hostname or ""
            if target != record["url"] and urlparse(target).scheme == "https" and host.endswith(("fuencalientedelapalma.es", "sedelectronica.es")):
                attachments.append({"titulo": anchor.get_text(" ", strip=True) or target, "url": target})
        record["adjuntos"] = list({item["url"]: item for item in attachments}.values())
        record["archivo_url"] = record["adjuntos"][0]["url"] if record["adjuntos"] else None
    categories = [node.get_text(" ", strip=True) for node in soup.select(".single-post .categs a")]
    if categories:
        record["categoria"] = " | ".join(dict.fromkeys(categories))
    time_node = soup.select_one("time[datetime]")
    published = time_node.get("datetime") if time_node else None
    if not published:
        date_node = soup.select_one(".single-post .post-date")
        published = date_node.get_text(" ", strip=True) if date_node else None
    record["fecha_publicacion"] = _iso_date(published) or record.get("fecha_publicacion")
    return record


class FuencalienteDeLaPalmaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://fuencalientedelapalma.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": (config or {}).get("user_agent", USER_AGENT)})

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=35)
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(url).hostname:
            raise ValueError(f"Unexpected redirect for {url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return the deduplicated union of the official board and municipal archive."""
        board = read_board(board_url, delay_s=0.25)
        collected: dict[str, dict[str, Any]] = {row["id"]: row for row in board.anuncios}
        next_url: str | None = ARCHIVE_URL
        visited: set[str] = set()
        truncated = board.truncated
        while next_url:
            if next_url in visited or len(visited) >= 100:
                truncated = True
                break
            visited.add(next_url)
            try:
                page = self._get(next_url)
            except Exception:
                truncated = True
                break
            rows, following = parse_archive_page(page, next_url)
            if not rows:
                truncated = True
                break
            for row in rows:
                try:
                    time.sleep(0.08)
                    detail = self._get(row["url"])
                    row = enrich_post(row, detail)
                except Exception:
                    truncated = True
                collected.setdefault(row["id"], row)
            if following and following in visited:
                truncated = True
                break
            next_url = following
        return BoardResult(board_url=board_url, anuncios=list(collected.values()),
                           clicks=board.clicks + max(0, len(visited) - 1), truncated=truncated)

    @staticmethod
    def parse_plan_page(document: str) -> dict[str, Any]:
        soup = BeautifulSoup(document, "html.parser")
        link = next((a for a in soup.select("a[href]") if urljoin(PLAN_URL, a["href"]).split("#", 1)[0] == PLAN_FILE), None)
        if not link:
            raise ValueError("Municipal Plan General download link is missing")
        title_node = soup.select_one("h1")
        if not title_node or "plan general" not in title_node.get_text(" ", strip=True).lower():
            raise ValueError("Municipal planning page does not identify the Plan General")
        return {"id": "fuencaliente-pgo-" + hashlib.sha256(PLAN_FILE.encode()).hexdigest()[:16],
                "municipio": "Fuencaliente de la Palma", "codigo_ine": "38014",
                "titulo": "Plan General de Ordenación de Fuencaliente de la Palma",
                "tipo": "Plan General de Ordenación", "fecha": None, "fecha_publicacion": None,
                "url": PLAN_URL, "url_documento": PLAN_FILE, "source": "ayuntamiento",
                "origen": "planeamiento_municipal_vigente", "publication_ready": False,
                "geometry_status": "No se ha verificado geometría de proyectos individuales"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        import json
        row = self.parse_plan_page(self._get(PLAN_URL))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": PLAN_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
