"""Lectores públicos del tablón y archivo de anuncios de Chozas de Abajo."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.gestiona_board import BoardResult, read_board
from municipio.adapters.portal import AyuntamientoAdapter

SITE = "https://www.chozasdeabajo.com"
CATEGORY_URL = f"{SITE}/category/tablon-de-anuncios/"
REST = f"{SITE}/wp-json/wp/v2/"
USER_AGENT = "homes-municipio-chozas-de-abajo/1.0"
PAGE_SIZE = 100
MAX_PAGES = 100
_EXPEDIENTE = re.compile(r"\b(?:expediente|expte\.?|n[uú]m(?:ero)?\.?\s+de\s+expediente)\s*[:#-]?\s*([\w./-]+)", re.I)


def _http_json(url: str, *, timeout: float = 30) -> tuple[Any, dict[str, str]]:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as response:
        return json.load(response), {k.lower(): v for k, v in response.headers.items()}


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def _post_record(post: dict[str, Any], category_url: str = CATEGORY_URL) -> dict[str, Any]:
    title = BeautifulSoup(post.get("title", {}).get("rendered", ""), "html.parser").get_text(" ", strip=True)
    content_html = post.get("content", {}).get("rendered", "")
    soup = BeautifulSoup(content_html, "html.parser")
    description = soup.get_text(" ", strip=True)
    excerpt = BeautifulSoup(post.get("excerpt", {}).get("rendered", ""), "html.parser").get_text(" ", strip=True)
    links: list[str] = []
    for anchor in soup.select("a[href]"):
        href = urljoin(SITE, anchor["href"])
        if urlparse(href).scheme in {"http", "https"} and href not in links:
            links.append(href)
    url = str(post.get("link") or category_url)
    post_id = str(post.get("id") or "")
    stable_id = "chozas-wp-" + hashlib.sha256(f"{urlparse(SITE).netloc}|{post_id}|{url}".encode()).hexdigest()[:24]
    taxonomy_names = []
    embedded_terms = post.get("_embedded", {}).get("wp:term", [])
    for group in embedded_terms:
        for term in group:
            if term.get("taxonomy") == "category" and term.get("name"):
                taxonomy_names.append(str(term["name"]))
    category = "; ".join(dict.fromkeys(taxonomy_names)) or "Tablón de Anuncios"
    match = _EXPEDIENTE.search(description)
    return {
        "id": stable_id,
        "fuente_original": "web_municipal_tablon_archivo",
        "sede": urlparse(SITE).netloc,
        "documento_id": post_id or None,
        "url": url,
        "titulo": title,
        "fecha_publicacion": _iso_date(post.get("date_gmt") or post.get("date")),
        "categoria": category,
        "descripcion": description or excerpt,
        "expediente": match.group(1) if match else None,
        "adjuntos": links,
        "archivo_url": category_url,
    }


def _same_notice(a: dict[str, Any], b: dict[str, Any]) -> bool:
    norm = lambda s: re.sub(r"\W+", " ", str(s or "").casefold()).strip()
    return bool(norm(a.get("titulo")) and norm(a.get("titulo")) == norm(b.get("titulo"))
                and a.get("fecha_publicacion") == b.get("fecha_publicacion"))


def read_wordpress_archive(
    *,
    category_slug: str = "tablon-de-anuncios",
    category_url: str | None = None,
    fetch_json: Callable[[str], tuple[Any, dict[str, str]]] = _http_json,
    max_pages: int = MAX_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Return every public post in a municipal category via WP REST pagination."""
    category_url = category_url or f"{SITE}/category/{category_slug}/"
    categories, _ = fetch_json(REST + "categories?" + urlencode({"slug": category_slug, "per_page": 100}))
    if not isinstance(categories, list):
        raise ValueError("La API pública de WordPress no devolvió categorías")
    category = next((x for x in categories if x.get("slug") == category_slug), None)
    if not category:
        raise ValueError(f"No se encontró la categoría pública {category_slug!r}")
    rows: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    for page in range(1, max_pages + 1):
        query = urlencode({"categories": category["id"], "per_page": PAGE_SIZE, "page": page, "_embed": "1"})
        try:
            payload, headers = fetch_json(REST + "posts?" + query)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError):
            if page == 1:
                raise
            truncated = True
            break
        pages_visited += 1
        if not isinstance(payload, list):
            truncated = True
            break
        for post in payload:
            if isinstance(post, dict):
                rec = _post_record(post, category_url)
                rows.setdefault(rec["id"], rec)
        total_pages = int(headers.get("x-wp-totalpages", "0") or 0)
        if total_pages and page >= total_pages:
            break
        if not payload:
            break
        if page == max_pages:
            truncated = True
    return list(rows.values()), pages_visited, truncated


def _project_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    projects = []
    for rec in records:
        projects.append({
            "id": "chozas-proyecto-" + rec["id"].removeprefix("chozas-wp-"),
            "municipio": "Chozas de Abajo",
            "codigo_ine": "24065",
            "titulo": rec["titulo"],
            "tipo": "actuación publicada en la sección municipal de Urbanismo",
            "fecha": None,
            "fecha_publicacion": rec["fecha_publicacion"],
            "url": rec["url"],
            "url_documento": rec["adjuntos"][0] if rec["adjuntos"] else None,
            "documentos": [{"url": url} for url in rec["adjuntos"]],
            "descripcion": rec["descripcion"],
            "source": "ayuntamiento",
            "origen": "archivo_municipal_urbanismo",
            "publication_ready": False,
            "geometry_status": "No se publica geometría vinculada al proyecto",
        })
    return projects


class ChozasDeAbajoAyuntamientoAdapter(AyuntamientoAdapter):
    """Gestiona shared reader plus the municipal website's dedicated notice archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        config = self.config
        board = read_board(
            board_url,
            insecure_ssl=config.get("insecure_ssl") is True,
            delay_s=float(config.get("request_delay_s") or 0.4),
        )
        archive_error = False
        try:
            archived, archive_pages, archive_truncated = read_wordpress_archive()
        except Exception:  # Archive outage must not discard the independently-read official board.
            archived, archive_pages, archive_truncated = [], 0, True
            archive_error = True
        union = [{**record, "fuente_original": "sede_gestiona_tablon"} for record in board.anuncios]
        for record in archived:
            if not any(_same_notice(record, current) for current in union):
                union.append(record)
        self.last_anuncios_sources = {
            "gestiona_url": board_url,
            "gestiona_notices": len(board.anuncios),
            "gestiona_clicks": board.clicks,
            "archive_url": CATEGORY_URL,
            "archive_api_base": REST,
            "archive_pages": archive_pages,
            "archive_notices": len(archived),
            "archive_error": archive_error,
        }
        return BoardResult(
            board_url=board_url,
            anuncios=union,
            clicks=board.clicks + max(archive_pages - 1, 0),
            truncated=board.truncated or archive_truncated,
        )

    # No public licence register was verified for this municipality.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público fiable"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        records, pages, truncated = read_wordpress_archive(category_slug="urbanismo")
        if truncated:
            raise RuntimeError("El archivo municipal de Urbanismo no se pudo leer completo")
        projects = _project_records(records)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in projects), encoding="utf-8")
        return {"status": "ok", "rows": len(projects), "pages": pages,
                "source": f"{SITE}/category/urbanismo/", "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
