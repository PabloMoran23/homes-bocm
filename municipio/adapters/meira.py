"""Official Meira notice sources and the verified municipal planning record."""
from __future__ import annotations

import json
import re
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

OFFICIAL_SITE = "https://concellodemeira.com"
ARCHIVE = OFFICIAL_SITE + "/category/tablon-de-anuncios/"
WP_API = OFFICIAL_SITE + "/wp-json/wp/v2"
SIOTUGA_LIST = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
MEIRA_INVENTORY = "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27029"
USER_AGENT = "homes-municipio-meira/1.0"
MAX_ARCHIVE_PAGES = 100


def _plain(value: Any) -> str:
    raw = str(value or "")
    if "<" not in raw:
        return " ".join(unescape(raw).split())
    soup = BeautifulSoup(raw, "html.parser")
    return " ".join(unescape(soup.get_text(" ", strip=True)).split())


def parse_wordpress_posts(posts: list[dict[str, Any]], category_names: dict[int, str]) -> list[dict[str, Any]]:
    """Convert REST archive posts without classifying or filtering by subject."""
    records: list[dict[str, Any]] = []
    for post in posts:
        post_id = post.get("id")
        permalink = str(post.get("link") or "")
        if not post_id or not permalink.startswith(("https://", "http://")):
            continue
        date = str(post.get("date", ""))[:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            date = None
        terms = [category_names[cid] for cid in post.get("categories", []) if cid in category_names]
        content_html = (post.get("content") or {}).get("rendered", "")
        soup = BeautifulSoup(content_html, "html.parser")
        attachments = []
        for link in soup.select("a[href]"):
            target = urljoin(permalink, link.get("href", ""))
            if urlparse(target).scheme in {"http", "https"}:
                attachments.append({"titulo": _plain(link.get_text()), "url": target})
        unique_attachments = {item["url"]: item for item in attachments}
        title = _plain((post.get("title") or {}).get("rendered", ""))
        excerpt = _plain((post.get("excerpt") or {}).get("rendered", ""))
        description = _plain(content_html) or excerpt
        records.append({
            "id": f"meira-wp-{post_id}",
            "fuente": "web_municipal_tablon",
            "sede": urlparse(permalink).netloc,
            "documento_id": str(post_id),
            "titulo": title,
            "url": permalink,
            "fecha_publicacion": date,
            "categoria": ", ".join(terms) or "Tablon de anuncios",
            "descripcion": description,
            "adjuntos": list(unique_attachments.values()),
        })
    return records


def read_wordpress_archive(
    *,
    fetch: Callable[[str], requests.Response] | None = None,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read every page of the official municipal WordPress category archive."""
    if fetch is None:
        session = requests.Session()

        def fetch(url: str) -> requests.Response:
            return session.get(url, timeout=35, headers={"User-Agent": USER_AGENT})

    category_response = fetch(f"{WP_API}/categories?slug=tablon-de-anuncios&per_page=100")
    category_response.raise_for_status()
    categories = category_response.json()
    if not categories:
        raise ValueError("La API oficial no devuelve la categoría Tablon de anuncios")
    archive_category = int(categories[0]["id"])
    names = {int(c["id"]): str(c.get("name") or "") for c in categories}
    # Resolve each post's source categories, retaining its original WP category.
    all_category_response = fetch(f"{WP_API}/categories?per_page=100")
    all_category_response.raise_for_status()
    for category in all_category_response.json():
        names[int(category["id"])] = str(category.get("name") or "")

    first_url = f"{WP_API}/posts?categories={archive_category}&per_page=100&page=1&_fields=id,date,link,title,excerpt,content,categories"
    first = fetch(first_url)
    first.raise_for_status()
    raw_total_pages = first.headers.get("X-WP-TotalPages")
    raw_total = first.headers.get("X-WP-Total")
    total_pages = int(raw_total_pages) if raw_total_pages is not None else (
        (int(raw_total) + 99) // 100 if raw_total is not None else 1
    )
    total_pages = max(total_pages, 1)
    limit = min(total_pages, max_pages)
    posts = list(first.json())
    calls = 1
    for page in range(2, limit + 1):
        response = fetch(f"{WP_API}/posts?categories={archive_category}&per_page=100&page={page}&_fields=id,date,link,title,excerpt,content,categories")
        calls += 1
        try:
            response.raise_for_status()
            posts.extend(response.json())
        except Exception:
            return BoardResult(ARCHIVE, parse_wordpress_posts(posts, names), calls, True)
    uncertain_pagination = raw_total_pages is None and raw_total is None and len(posts) >= 100
    unique = {row["id"]: row for row in parse_wordpress_posts(posts, names)}
    return BoardResult(
        ARCHIVE, list(unique.values()), calls,
        total_pages > max_pages or uncertain_pagination,
    )


class MeiraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = OFFICIAL_SITE):
        super().__init__(slug, config, base_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        errors = []
        # The sede is Gestiona: use the common cookie-aware Wicket reader.
        try:
            gestion = read_board(
                board_url,
                delay_s=float(self.config.get("request_delay_s", 0.4)),
                insecure_ssl=self.config.get("insecure_ssl") is True,
            )
            clicks += gestion.clicks
            truncated |= gestion.truncated
            for record in gestion.anuncios:
                records.setdefault(record["id"], record)
        except Exception as exc:
            errors.append(f"Gestiona: {type(exc).__name__}: {exc}")
            truncated = True

        try:
            archive = read_wordpress_archive()
            clicks += archive.clicks
            truncated |= archive.truncated
            for record in archive.anuncios:
                records.setdefault(record["id"], record)
        except Exception as exc:
            errors.append(f"arquivo municipal: {type(exc).__name__}: {exc}")
            truncated = True
        self.last_source_errors = errors
        return BoardResult(board_url, list(records.values()), clicks, truncated)

    @staticmethod
    def _write(path: Path, records: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"status": "ok", "rows": len(records)}

    @staticmethod
    def parse_planning_inventory(html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        rows = []
        for row in soup.select("tr"):
            cells = [" ".join(cell.stripped_strings) for cell in row.select("th,td")]
            if len(cells) >= 4 and cells[0] == "27029" and cells[1].casefold() == "meira":
                if cells[3] != "1977-12-29":
                    raise ValueError("Fecha del registro SIOTUGA de Meira cambió; revisar antes de actualizar")
                rows.append({
                    "id": "meira-plan-general-siotuga-27029",
                    "municipio": "Meira", "codigo_ine": "27029",
                    "titulo": cells[2], "tipo": "planeamiento_urbanistico",
                    "fase": cells[4] if len(cells) > 4 else None,
                    "fecha": None, "fecha_aprob": cells[3],
                    "url": MEIRA_INVENTORY, "url_listado": SIOTUGA_LIST,
                    "source": "ayuntamiento",
                    "origen": "inventario_oficial_siotuga", "lat": None, "lon": None,
                })
        if len(rows) != 1:
            raise ValueError("No se pudo verificar un único registro de planeamiento de Meira en SIOTUGA")
        return rows

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(SIOTUGA_LIST, timeout=35, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        return self._write(out_jsonl, self.parse_planning_inventory(response.text))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
