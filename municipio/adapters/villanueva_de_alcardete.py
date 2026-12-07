"""Municipal notice-board mirrors and the published PDSU inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SEDE_BOARD = "https://villanuevadealcardete.sedelectronica.es/board/"
MUNICIPAL_BOARD = "https://villanuevadealcardete.es/tablon-de-anuncios/"
URBANISM_ARCHIVE = "https://villanuevadealcardete.es/urbanismo/"
WEB_ARCHIVES = (
    ("tablon", MUNICIPAL_BOARD, True),
    ("empleo", "https://villanuevadealcardete.es/empleo-formacion/", False),
    ("bandos", "https://villanuevadealcardete.es/documentos/bandos/", False),
    ("ordenanzas", "https://villanuevadealcardete.es/documentos/ordenanzas/", False),
    ("reglamentos", "https://villanuevadealcardete.es/documentos/reglamentos-y-estatutos/", False),
    ("urbanismo", URBANISM_ARCHIVE, False),
)
OFFICIAL_HOST = "villanuevadealcardete.es"
_MONTHS = {
    name: number for number, names in enumerate(
        ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"), 1
    ) for name in (names,)
}
_DATE = re.compile(r"\b(\d{1,2})\s+([A-Za-záéíóúñ]+),?\s+(\d{4})\b", re.I)


def _clean(value: str) -> str:
    return " ".join(value.split())


def _parse_date(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    month = _MONTHS.get(match.group(2).lower())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def _slug_id(url: str) -> str:
    slug = urlparse(url).path.strip("/").split("/")[-1] or "notice"
    return "villanueva-web-" + re.sub(r"[^a-z0-9-]+", "-", slug.lower()).strip("-")


def _archive_posts(
    document: str, page_url: str, *, require_board_category: bool = True,
    source: str = "web_municipal_tablon",
) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse posts from a public municipal archive without inferring metadata."""
    soup = BeautifulSoup(document, "html.parser")
    posts: list[dict[str, Any]] = []
    for article in soup.select("article.post"):
        classes = set(article.get("class", []))
        if require_board_category and "category-tablon-de-anuncios" not in classes:
            continue
        title_link = article.select_one(".entry-title a[href]")
        if not title_link:
            continue
        url = urljoin(page_url, title_link["href"])
        if urlparse(url).hostname != OFFICIAL_HOST:
            continue
        title = _clean(title_link.get_text(" ", strip=True))
        if not title:
            continue
        time_el = article.select_one("time[datetime]")
        date_text = time_el.get("datetime") if time_el else ""
        published = _parse_date(date_text) or _parse_date(article.get_text(" ", strip=True))
        categories = []
        for link in article.select(".meta-category a[href], .entry-meta a[href], .post-meta a[href], .cat-links a[href]"):
            value = _clean(link.get_text(" ", strip=True))
            if value and value not in categories:
                categories.append(value)
        excerpt_el = article.select_one(".entry-content, .entry-summary, .entry-excerpt")
        description = _clean(excerpt_el.get_text(" ", strip=True)) if excerpt_el else ""
        posts.append({
            "id": _slug_id(url), "fuente": source,
            "sede": OFFICIAL_HOST, "documento_id": None, "url": url,
            "titulo": title, "fecha_publicacion": published,
            "categoria": ", ".join(categories) if categories else None,
            "descripcion": description or None, "procedimiento": None,
            "expediente": None, "adjuntos": [], "celdas": {},
        })
    next_links = []
    for anchor in soup.select("a.page-numbers[href], a.next[href]"):
        href = urljoin(page_url, anchor["href"])
        if href not in next_links and urlparse(href).hostname == OFFICIAL_HOST:
            next_links.append(href)
    # Prefer the explicit next control. Numeric page links are visited in order
    # by the crawler as well, so return links sorted by their /page/N/ index.
    return posts, next_links


def parse_municipal_archive_page(
    document: str, page_url: str = MUNICIPAL_BOARD, *,
    require_board_category: bool = True, source: str = "web_municipal_tablon",
) -> tuple[list[dict[str, Any]], str | None]:
    posts, links = _archive_posts(document, page_url, require_board_category=require_board_category, source=source)
    next_url = next((u for u in links if "next" in u or u != page_url), None)
    # WordPress uses numbered links. Resolve the immediate next page, not the
    # last numbered page, to keep order and avoid skipping any archive pages.
    numbers = []
    for url in links:
        match = re.search(r"/page/(\d+)/?", url)
        if match:
            numbers.append((int(match.group(1)), url))
    current = re.search(r"/page/(\d+)/?", urlparse(page_url).path)
    current_number = int(current.group(1)) if current else 1
    following = sorted((n, u) for n, u in numbers if n > current_number)
    if following:
        next_url = following[0][1]
    elif re.search(r"class=[\"'][^\"']*\bnext\b", document):
        next_url = next((u for u in links if u != page_url), None)
    else:
        next_url = None
    return posts, next_url


def _detail_metadata(document: str, page_url: str) -> tuple[str | None, list[dict[str, str]]]:
    soup = BeautifulSoup(document, "html.parser")
    article = soup.select_one("article.post") or soup
    content = article.select_one(".entry-content")
    description = _clean(content.get_text(" ", strip=True)) if content else None
    attachments: dict[str, dict[str, str]] = {}
    if content:
        for anchor in content.select("a[href]"):
            url = urljoin(page_url, anchor["href"])
            if urlparse(url).scheme not in ("http", "https"):
                continue
            path = urlparse(url).path.lower()
            if re.search(r"\.(pdf|docx?|xlsx?|odt|zip)(?:$|\?)", path):
                attachments.setdefault(url, {"titulo": _clean(anchor.get_text(" ", strip=True)) or url.rsplit("/", 1)[-1], "url": url})
    return description, list(attachments.values())


class VillanuevaDeAlcardeteAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the Gestiona board and the municipal site's dedicated archives."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://villanuevadealcardete.es")
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": self.config.get("user_agent", "homes-municipio-villanueva-de-alcardete/1.0")
        })
        self.visited_pages: list[str] = []

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname not in {OFFICIAL_HOST, "villanuevadealcardete.sedelectronica.es"}:
            raise ValueError(f"Unexpected redirect outside official domains: {response.url}")
        self.visited_pages.append(response.url)
        return response.text

    def _save_evidence(self, name: str, body: str) -> None:
        directory = self.config.get("evidence_dir")
        if not directory:
            return
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(body, encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        self.visited_pages = []
        # Keep Gestiona pagination/cookies and parsing in the shared reader.
        managed = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        records: list[dict[str, Any]] = []
        managed_by_title: dict[tuple[str, str | None], dict[str, Any]] = {}
        by_url: dict[str, dict[str, Any]] = {}
        truncated = bool(managed.truncated)
        for row in managed.anuncios:
            try:
                document_page = self._get(str(row["url"]))
                soup = BeautifulSoup(document_page, "html.parser")
                attachments = []
                for anchor in soup.select("a[href]"):
                    title = _clean(anchor.get_text(" ", strip=True))
                    if "descargar una copia" in title.lower():
                        attachments.append({"titulo": title, "tipo": "PDF", "url": urljoin(row["url"], anchor["href"])})
                if attachments:
                    row["adjuntos"] = attachments
                document_id = row.get("documento_id") or row.get("id", "notice")
                self._save_evidence(f"gestiona-notice-{document_id}.html", document_page)
            except Exception:
                # The board listing still contributes its notice; a failed
                # detail response means attachment metadata may be incomplete.
                truncated = True
        for row in managed.anuncios:
            copied = dict(row)
            identity = (_clean(str(copied.get("titulo", ""))).casefold(), copied.get("fecha_publicacion"))
            records.append(copied)
            managed_by_title[identity] = copied
            by_url[str(copied.get("url") or "").split("#", 1)[0].rstrip("/")] = copied

        archive_pages = 0
        listing_feeds_visited = 0
        max_pages = int(self.config.get("archive_max_pages", 40))
        detail_cache: dict[str, tuple[str | None, list[dict[str, str]]]] = {}
        for feed_name, feed_url, require_board_category in self.config.get("archive_feeds", WEB_ARCHIVES):
            next_url: str | None = feed_url
            visited: set[str] = set()
            page_count = 0
            while next_url:
                if next_url in visited or page_count >= max_pages:
                    truncated = True
                    break
                visited.add(next_url)
                try:
                    page = self._get(next_url)
                except Exception:
                    truncated = True
                    break
                page_count += 1
                archive_pages += 1
                if page_count == 1:
                    listing_feeds_visited += 1
                self._save_evidence(f"web-{feed_name}-page-{page_count}.html", page)
                posts, following = parse_municipal_archive_page(
                    page, next_url, require_board_category=require_board_category,
                    source=f"web_municipal_{feed_name}",
                )
                if not posts and page_count == 1:
                    if not re.search(r"no posts|no hay entradas|sin resultados", page, re.I):
                        truncated = True
                for post in posts:
                    title_key = (_clean(post["titulo"]).casefold(), post.get("fecha_publicacion"))
                    canonical_url = post["url"].split("#", 1)[0].rstrip("/")
                    try:
                        if canonical_url not in detail_cache:
                            detail = self._get(post["url"])
                            detail_cache[canonical_url] = _detail_metadata(detail, post["url"])
                            self._save_evidence(f"web-notice-{post['id']}.html", detail)
                        detail_description, attachments = detail_cache[canonical_url]
                        post["descripcion"] = detail_description or post["descripcion"]
                        post["adjuntos"] = attachments
                    except Exception:
                        truncated = True
                    existing = by_url.get(canonical_url) or managed_by_title.get(title_key)
                    if existing:
                        sources = existing.setdefault("fuentes", [])
                        mirror = {"fuente": post["fuente"], "url": post["url"]}
                        if mirror not in sources:
                            sources.append(mirror)
                        for field in ("categoria", "descripcion", "adjuntos"):
                            if not existing.get(field) and post.get(field):
                                existing[field] = post[field]
                    else:
                        records.append(post)
                        by_url[canonical_url] = post
                next_url = following
        return BoardResult(
            board_url=board_url, anuncios=records,
            clicks=managed.clicks + max(0, archive_pages - listing_feeds_visited), truncated=truncated,
        )

    @staticmethod
    def parse_projects(document: str, url: str = URBANISM_ARCHIVE) -> list[dict[str, Any]]:
        """Return the published PDSU notice from the official urbanism archive."""
        posts, _ = _archive_posts(document, url, require_board_category=False)
        records: dict[str, dict[str, Any]] = {}
        for post in posts:
            title = post["titulo"]
            if not re.search(r"plan de delimitación de suelo urbano|\bPDSU\b", title, re.I):
                continue
            key = "villanueva-proy-" + hashlib.sha256(post["url"].encode()).hexdigest()[:16]
            records[key] = {
                "id": key, "municipio": "Villanueva de Alcardete", "codigo_ine": "45192",
                "titulo": title, "tipo": "Plan de Delimitación de Suelo Urbano",
                "fase": "exposición pública",
                "fecha_publicacion": post.get("fecha_publicacion"), "url": post["url"],
                "url_documento": "https://villanuevadealcardete.sedelectronica.es/transparency/d4207c10-8d7e-4f35-92b2-52b32b303f79/",
                "descripcion": post.get("descripcion"), "source": "ayuntamiento",
                "origen": "archivo_urbanismo_municipal", "publication_ready": False,
                "geometry_status": "No se publica geometría vinculada en la fuente consultada",
            }
        if not records:
            raise ValueError("No se encontró el aviso PDSU en el archivo oficial de Urbanismo")
        return list(records.values())

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self.parse_projects(self._get(URBANISM_ARCHIVE), URBANISM_ARCHIVE)
        for row in rows:
            detail = self._get(row["url"])
            description, attachments = _detail_metadata(detail, row["url"])
            row["descripcion"] = description or row["descripcion"]
            row["documentos"] = attachments
            self._save_evidence(f"urbanism-notice-{row['id']}.html", detail)
        return self._write_jsonl(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write_jsonl(out_jsonl, [])
        return {**result, "disabled": True, "reason": "No se ha verificado un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
