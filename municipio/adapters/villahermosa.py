"""Official Villahermosa notices and planning document inventory."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://villahermosa.sedelectronica.es/board/"
TABLON_CATEGORY_URL = "https://www.villahermosa.es/category/tablon-informativo/"
WP_CATEGORIES_URL = "https://www.villahermosa.es/wp-json/wp/v2/categories"
WP_POSTS_URL = "https://www.villahermosa.es/wp-json/wp/v2/posts"
BANDOMOVIL_URL = "https://www.bandomovil.com/web_widget.php?municipio=villahermosa&pag=1"
PLANNING_URL = "https://www.villahermosa.es/ayuntamiento/urbanismo/"
USER_AGENT = "homes-municipio-villahermosa/1.0"


def _plain(markup: str) -> str:
    return " ".join(BeautifulSoup(html.unescape(markup or ""), "html.parser").get_text(" ", strip=True).split())


def _post_record(post: dict[str, Any], category_names: dict[int, str]) -> dict[str, Any]:
    post_id = str(post.get("id") or "")
    if not post_id.isdigit():
        raise ValueError("WordPress notice missing numeric post ID")
    categories = [category_names[c] for c in post.get("categories", []) if c in category_names]
    content = post.get("content", {}).get("rendered", "")
    soup = BeautifulSoup(content, "html.parser")
    attachments = []
    for anchor in soup.select("a[href]"):
        url = urljoin(post.get("link", TABLON_CATEGORY_URL), anchor["href"])
        if urlparse(url).scheme in {"http", "https"}:
            attachments.append({"titulo": anchor.get_text(" ", strip=True) or url, "url": url})
    try:
        published = datetime.fromisoformat(str(post.get("date", "")).replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        published = None
    title = _plain(post.get("title", {}).get("rendered", ""))
    permalink = str(post.get("link") or "")
    if not title or urlparse(permalink).hostname != "www.villahermosa.es":
        raise ValueError("Malformed Villahermosa Tablón Informativo post")
    return {
        "id": f"villahermosa-webtablon-{post_id}", "fuente_original": "web_municipal_tablon_informativo",
        "documento_id": post_id, "url": permalink, "titulo": title,
        "fecha_publicacion": published, "categoria": categories,
        "descripcion": _plain(content), "adjuntos": attachments,
        "origen": TABLON_CATEGORY_URL,
    }


def read_wordpress_archive(
    fetch_json: Callable[[str], tuple[Any, dict[str, str]]], *, max_pages: int = 100,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every page of the official WordPress Tablón Informativo category."""
    category_data, _ = fetch_json(f"{WP_CATEGORIES_URL}?slug=tablon-informativo&per_page=100")
    if not isinstance(category_data, list) or not category_data:
        raise ValueError("Official Tablón Informativo category is unavailable")
    category_id = category_data[0].get("id")
    if not isinstance(category_id, int):
        raise ValueError("Official Tablón Informativo category has no numeric ID")
    category_names = {category_id: str(category_data[0].get("name") or "Tablón informativo")}
    # Fetch all category labels so the original post categories can be retained.
    all_categories, _ = fetch_json(f"{WP_CATEGORIES_URL}?per_page=100")
    if isinstance(all_categories, list):
        category_names.update({x["id"]: str(x["name"]) for x in all_categories if isinstance(x.get("id"), int)})

    first_url = f"{WP_POSTS_URL}?categories={category_id}&per_page=100&page=1"
    first, headers = fetch_json(first_url)
    try:
        total_pages = max(1, int(headers.get("X-WP-TotalPages", "1")))
    except ValueError:
        total_pages = 1
    pages_to_read = min(total_pages, max_pages)
    rows: dict[str, dict[str, Any]] = {}
    visited = 0
    for page in range(1, pages_to_read + 1):
        if page == 1:
            posts = first
        else:
            posts, _ = fetch_json(f"{WP_POSTS_URL}?categories={category_id}&per_page=100&page={page}")
        if not isinstance(posts, list):
            return list(rows.values()), visited, True
        visited += 1
        for post in posts:
            record = _post_record(post, category_names)
            rows.setdefault(record["id"], record)
    return list(rows.values()), visited, total_pages > max_pages


_SPANISH_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _bandomovil_date(value: str) -> str | None:
    match = re.search(r"(\d{1,2})[- ]([A-Za-záéíóúñ]+)[- ](\d{4})", value, re.I)
    if not match:
        return None
    try:
        return date(int(match.group(3)), _SPANISH_MONTHS[match.group(2).lower()], int(match.group(1))).isoformat()
    except (ValueError, KeyError):
        return None


def parse_bandomovil_page(markup: str) -> tuple[list[dict[str, Any]], int]:
    soup = BeautifulSoup(markup, "html.parser")
    rows = []
    for anchor in soup.select("a.evento[href]"):
        target = urljoin("https://www.bandomovil.com/", anchor["href"])
        parsed = urlparse(target)
        match = re.search(r"[?&]id=(\d+)", parsed.query)
        if parsed.hostname != "www.bandomovil.com" or not match:
            continue
        title = anchor.get("title") or anchor.select_one("h6").get_text(" ", strip=True)
        article = anchor.select_one("article")
        description = article.get_text(" ", strip=True) if article else ""
        spans = [x.get_text(" ", strip=True) for x in anchor.select("span p")]
        date_text = next((x for x in spans if _bandomovil_date(x)), "")
        category = spans[-1] if len(spans) > 1 else None
        attachments = []
        for image in anchor.select("img[src]"):
            src = urljoin(target, image["src"])
            if "/userFiles/" in urlparse(src).path:
                attachments.append({"titulo": image.get("alt") or src.rsplit("/", 1)[-1], "url": src})
        # Bandomóvil places many poster links inside HTML comments in the list cards.
        for path in re.findall(r"/userFiles/[A-Za-z0-9._/-]+", str(anchor)):
            src = urljoin(target, path)
            if all(item["url"] != src for item in attachments):
                attachments.append({"titulo": src.rsplit("/", 1)[-1], "url": src})
        document_id = match.group(1)
        rows.append({
            "id": f"villahermosa-bandomovil-{document_id}", "fuente_original": "bandomovil_villahermosa_informa",
            "documento_id": document_id, "url": target, "titulo": _plain(title),
            "fecha_publicacion": _bandomovil_date(date_text), "categoria": category,
            "descripcion": _plain(description), "adjuntos": attachments, "origen": BANDOMOVIL_URL,
        })
    pages = [int(x) for x in re.findall(r"[?&]pag=(\d+)", html.unescape(markup))]
    return rows, max(pages, default=1)


def read_bandomovil_archive(fetch_text: Callable[[str], str], *, max_pages: int = 100) -> tuple[list[dict[str, Any]], int, bool]:
    """Read the entire public municipal Bandomóvil archive, without category filters."""
    first_markup = fetch_text(BANDOMOVIL_URL)
    first_rows, discovered_pages = parse_bandomovil_page(first_markup)
    pages_to_read = min(discovered_pages, max_pages)
    rows = {row["id"]: row for row in first_rows}
    visited = 1
    for page in range(2, pages_to_read + 1):
        url = f"https://www.bandomovil.com/web_widget.php?municipio=villahermosa&pag={page}"
        markup = fetch_text(url)
        page_rows, _ = parse_bandomovil_page(markup)
        if not page_rows:
            return list(rows.values()), visited, True
        visited += 1
        for row in page_rows:
            rows.setdefault(row["id"], row)
    return list(rows.values()), visited, discovered_pages > max_pages


def parse_planning_inventory(markup: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(markup, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="/download/"]'):
        title = anchor.get_text(" ", strip=True)
        url = urljoin(source_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname != "www.villahermosa.es" or not parsed.path.startswith("/download/"):
            continue
        canonical = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if not title:
            continue
        block = anchor.find_parent(class_=re.compile(r"wpdm|package|download", re.I)) or anchor.parent
        block_text = block.get_text(" ", strip=True) if block else ""
        date_match = re.search(r"(\d{1,2})\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(\d{4})", block_text, re.I)
        published = None
        if date_match:
            months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
                      "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
            try:
                published = date(int(date_match.group(3)), months[date_match.group(2).lower()], int(date_match.group(1))).isoformat()
            except ValueError:
                pass
        key = "villahermosa-plan-" + hashlib.sha256(canonical.encode()).hexdigest()[:16]
        records.setdefault(key, {
            "id": key, "municipio": "Villahermosa", "codigo_ine": "13089", "titulo": title,
            "tipo": "documento de planeamiento urbanístico", "url": source_url,
            "url_documento": canonical, "fecha_publicacion": published,
            "source": "ayuntamiento", "origen": "inventario_municipal_planeamiento",
            "publication_ready": False, "geometry_status": "No se publica geometría vinculada al documento",
        })
    if not records:
        raise ValueError("Official Villahermosa planning inventory no longer exposes documents")
    return list(records.values())


class VillahermosaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.villahermosa.es")

    @staticmethod
    def _fetch_json(url: str) -> tuple[Any, dict[str, str]]:
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        return response.json(), dict(response.headers)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"Unexpected Villahermosa official board URL: {board_url}")
        notices: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            notices.update({row["id"]: row for row in board.anuncios})
            clicks = board.clicks
            truncated = board.truncated
        except Exception:
            # Keep archive records if the primary board fails and mark the union partial.
            truncated = True
        def fetch_json(url: str):
            return self._fetch_json(url)
        try:
            archive, _visited, archive_truncated = read_wordpress_archive(fetch_json)
            notices.update({row["id"]: row for row in archive})
            truncated = truncated or archive_truncated
        except Exception:
            truncated = True
        try:
            def fetch_text(url: str) -> str:
                response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                return response.text
            bando_rows, _visited, bando_truncated = read_bandomovil_archive(fetch_text)
            notices.update({row["id"]: row for row in bando_rows})
            truncated = truncated or bando_truncated
        except Exception:
            truncated = True
        if not notices:
            raise RuntimeError("Both official Villahermosa notice feeds failed or returned no verifiable records")
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_planning_inventory(response.text, response.url)
        return {**self._write_jsonl(out_jsonl, rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write_jsonl(out_jsonl, []), "disabled": True, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
