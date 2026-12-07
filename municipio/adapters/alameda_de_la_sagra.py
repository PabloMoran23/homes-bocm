"""Alameda de la Sagra: municipal planning documents and public notices."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITE = "https://alamedadelasagra.es"
POSTS_API = f"{SITE}/wp-json/wp/v2/posts"
BANDOS_PAGE = f"{SITE}/bandos/"
BANDOMOVIL_BANDOS = "https://www.bandomovil.com/web_widget.php?id=537835&municipio=alamedadelasagra&sec=Bando"
URBANISMO_PAGE = f"{SITE}/urbanismo/"
USER_AGENT = "homes-municipio-alameda-de-la-sagra/1.0"
MAX_ARCHIVE_PAGES = 50
ATTACHMENT_SUFFIXES = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ods", ".odt", ".rtf", ".txt", ".zip", ".jpg", ".jpeg", ".png")
SPANISH_MONTHS = {
    "enero": "01", "febrero": "02", "marzo": "03", "abril": "04", "mayo": "05", "junio": "06",
    "julio": "07", "agosto": "08", "septiembre": "09", "octubre": "10", "noviembre": "11", "diciembre": "12",
}


def _text(markup: str) -> str:
    return " ".join(BeautifulSoup(markup or "", "html.parser").get_text(" ", strip=True).split())


def _attachments(markup: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(markup or "", "html.parser")
    found: dict[str, dict[str, str]] = {}
    for link in soup.select("a[href]"):
        href = link["href"].strip()
        parsed = urlparse(href)
        is_public_file = parsed.path.lower().endswith(ATTACHMENT_SUFFIXES)
        if parsed.scheme in {"http", "https"} and ("/wp-content/uploads/" in parsed.path or is_public_file):
            found.setdefault(href, {"titulo": link.get_text(" ", strip=True) or href.rsplit("/", 1)[-1], "url": href})
    for image in soup.select("img[src]"):
        href = image["src"].strip()
        parsed = urlparse(href)
        if parsed.scheme in {"http", "https"} and "/wp-content/uploads/" in parsed.path:
            found.setdefault(href, {"titulo": image.get("alt", "").strip() or href.rsplit("/", 1)[-1], "url": href})
    for frame in soup.select("iframe[src], embed[src]"):
        href = frame.get("src", "").strip()
        parsed = urlparse(href)
        if parsed.scheme in {"http", "https"} and ("/wp-content/uploads/" in parsed.path or parsed.path.lower().endswith(ATTACHMENT_SUFFIXES)):
            found.setdefault(href, {"titulo": href.rsplit("/", 1)[-1], "url": href})
    return list(found.values())


def parse_notice_posts(posts: list[dict[str, Any]], category_names: dict[int, str] | None = None) -> list[dict[str, Any]]:
    """Parse every published post in the official municipal archive, without category filters."""
    category_names = category_names or {}
    rows: dict[str, dict[str, Any]] = {}
    for post in posts:
        post_id = str(post.get("id", ""))
        if not post_id.isdigit():
            raise ValueError("Bandos archive item lacks a numeric WordPress ID")
        title = _text((post.get("title") or {}).get("rendered", ""))
        url = str(post.get("link") or "")
        content = (post.get("content") or {}).get("rendered", "")
        description = _text(content) or _text((post.get("excerpt") or {}).get("rendered", ""))
        date = str(post.get("date", ""))[:10] or None
        if date and (len(date) != 10 or date[4] != "-" or date[7] != "-"):
            date = None
        attachments = _attachments(content)
        published_categories = [category_names[cid] for cid in post.get("categories", []) if cid in category_names]
        # The long-lived /bandos/ item is itself an archive of original notices;
        # each linked source document is the record, with no inherited archive date.
        if url.rstrip("/") == BANDOS_PAGE.rstrip("/") and attachments:
            for attachment in attachments:
                notice_id = "alameda-wp-doc-" + hashlib.sha256(attachment["url"].encode()).hexdigest()[:20]
                rows.setdefault(notice_id, {
                    "id": notice_id, "fuente": "web_municipal_web", "url": url,
                    "titulo": attachment["titulo"], "fecha_publicacion": None,
                    "categoria": ", ".join(published_categories) or None, "procedimiento": None,
                    "descripcion": None, "expediente": None,
                    "adjuntos": [attachment], "url_documento": attachment["url"],
                })
            continue
        if not title or not url:
            raise ValueError(f"Bandos archive item {post_id} lacks title or source URL")
        notice_id = f"alameda-wp-{post_id}"
        rows.setdefault(notice_id, {
            "id": notice_id, "fuente": "web_municipal_web", "documento_id": post_id,
            "url": url, "titulo": title, "fecha_publicacion": date,
            "categoria": ", ".join(published_categories) or None, "procedimiento": None, "expediente": None,
            "descripcion": description or None, "adjuntos": attachments,
        })
    return list(rows.values())


def parse_bandomovil_notice(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.select_one("h1")
    if not heading:
        raise ValueError("Bandomovil public item lacks its title")
    title = heading.get_text(" ", strip=True)
    category_heading = soup.select_one("h3")
    original_category = category_heading.get_text(" ", strip=True) if category_heading else None
    date = None
    description_parts: list[str] = []
    for paragraph in soup.select("p"):
        text = paragraph.get_text(" ", strip=True)
        match = re.search(r"\b(\d{1,2})-([A-Za-zÁÉÍÓÚáéíóú]+)-(\d{4})\b", text)
        if match and match.group(2).lower() in SPANISH_MONTHS:
            date = f"{int(match.group(3)):04d}-{SPANISH_MONTHS[match.group(2).lower()]}-{int(match.group(1)):02d}"
        elif text and text != title:
            description_parts.append(text)
    attachment_links = []
    for link in soup.select('a[href*="userFiles/"]'):
        href = link["href"].strip()
        attachment_links.append({"titulo": link.get_text(" ", strip=True) or href.rsplit("/", 1)[-1], "url": href})
    identity = hashlib.sha256((title + "|" + BANDOMOVIL_BANDOS).encode()).hexdigest()[:20]
    return {
        "id": f"alameda-bandomovil-{identity}", "fuente": "web_municipal_bandomovil",
        "documento_id": "537835", "url": BANDOMOVIL_BANDOS, "titulo": title,
        "fecha_publicacion": date, "categoria": original_category, "seccion": "Bando", "procedimiento": None,
        "expediente": None, "descripcion": " ".join(description_parts) or None,
        "adjuntos": attachment_links,
    }


def parse_planning_documents(html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("#content") or soup.select_one("main") or soup
    rows: dict[str, dict[str, Any]] = {}
    current_section = "Urbanismo"
    for node in main.select("h1, h2, h3, h4, a[href]"):
        if node.name in {"h1", "h2", "h3", "h4"}:
            label = node.get_text(" ", strip=True)
            if label:
                current_section = label
            continue
        href = node.get("href", "").strip()
        parsed = urlparse(href)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "alamedadelasagra.es":
            continue
        if "/wp-content/uploads/" not in parsed.path or not href.lower().endswith((".pdf", ".doc", ".docx", ".jpg", ".png")):
            continue
        title = node.get_text(" ", strip=True) or href.rsplit("/", 1)[-1]
        record_id = "alameda-plan-" + hashlib.sha256(href.encode()).hexdigest()[:20]
        rows.setdefault(record_id, {
            "id": record_id, "municipio": "Alameda de la Sagra", "codigo_ine": "45002",
            "titulo": title, "tipo": "documento urbanístico municipal",
            "fase": current_section, "fecha": None, "fecha_publicacion": None,
            "url": URBANISMO_PAGE, "url_documento": href,
            "documentos": [{"titulo": title, "url": href}],
            "source": "ayuntamiento", "origen": "pagina_urbanismo_municipal",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "No se publica geometría en el inventario verificado",
        })
    if not rows:
        raise ValueError("La página oficial de Urbanismo no expone documentos urbanísticos")
    return list(rows.values())


class AlamedaDeLaSagraAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://alamedadelasagra.sedelectronica.es")

    def _get(self, url: str, **params: Any) -> requests.Response:
        response = requests.get(url, params=params or None, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        return response

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        try:
            board = read_board(board_url, delay_s=0.4)
            clicks += board.clicks
            truncated = board.truncated
            for row in board.anuncios:
                rows.setdefault(row["id"], row)
        except Exception:
            # Continue with the separately published official municipal archive.
            truncated = True

        try:
            categories_response = self._get(f"{SITE}/wp-json/wp/v2/categories", per_page=100)
            category_names = {int(item["id"]): str(item["name"]) for item in categories_response.json() if "id" in item and "name" in item}
            first = self._get(POSTS_API, per_page=100, page=1, status="publish")
            total_pages = int(first.headers.get("X-WP-TotalPages", "1"))
            if total_pages < 1:
                raise ValueError("WordPress archive returned an invalid page count")
            if total_pages > MAX_ARCHIVE_PAGES:
                truncated = True
                total_pages = MAX_ARCHIVE_PAGES
            posts = first.json()
            clicks += 1
            captured_posts = list(posts)
            for row in parse_notice_posts(posts, category_names):
                rows.setdefault(row["id"], row)
            for page in range(2, total_pages + 1):
                response = self._get(POSTS_API, per_page=100, page=page, status="publish")
                clicks += 1
                if str(response.url).find(f"page={page}") == -1 and response.url != POSTS_API:
                    raise ValueError("WordPress archive pagination URL did not match requested page")
                page_posts = response.json()
                if not page_posts:
                    truncated = True
                    break
                captured_posts.extend(page_posts)
                for row in parse_notice_posts(page_posts, category_names):
                    rows.setdefault(row["id"], row)
        except Exception:
            truncated = True

        # The municipality links to its Bandomovil app; this public widget exposes
        # a legacy Bando item directly, with no working list or pagination control.
        try:
            response = self._get(BANDOMOVIL_BANDOS)
            mobile_notice = parse_bandomovil_notice(response.text)
            rows.setdefault(mobile_notice["id"], mobile_notice)
        except Exception:
            truncated = True

        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    def _planning(self) -> list[dict[str, Any]]:
        response = self._get(URBANISMO_PAGE)
        if urlparse(response.url).hostname != "alamedadelasagra.es":
            raise ValueError("Unexpected redirect from municipal Urbanismo page")
        return parse_planning_documents(response.text)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning()
        result = self._write(Path(out_jsonl), rows)
        result["source"] = URBANISMO_PAGE
        result["coverage"] = "published_urban_planning_documents"
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
