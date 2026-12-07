"""Capture Biar's official electronic board and municipal publication archive."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


ARCHIVE_URL = "https://www.biar.es/category/ajuntament/"
OFFICIAL_HOSTS = {"www.biar.es"}
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official WordPress category page and its next-page link."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for article in soup.select("article, .td-module-container"):
        heading = article.select_one(".entry-title a[href], h2 a[href], h3 a[href]")
        if not heading:
            continue
        url = urljoin(page_url, heading.get("href", ""))
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in OFFICIAL_HOSTS:
            continue
        title = heading.get_text(" ", strip=True)
        if not title:
            continue
        date_node = article.select_one("time[datetime], .td-post-date, .entry-date")
        published = None
        if date_node:
            raw_date = date_node.get("datetime")
            if raw_date:
                try:
                    published = datetime.fromisoformat(raw_date).date().isoformat()
                except ValueError:
                    published = _iso_date(raw_date)
            if not published:
                match = _DATE.search(date_node.get_text(" ", strip=True))
                published = _iso_date(match.group(0)) if match else None
        summary_node = article.select_one(".td-excerpt, .entry-content, .td-post-content")
        description = summary_node.get_text(" ", strip=True) if summary_node else None
        stable_key = urlparse(url).path.rstrip("/")
        rows.setdefault(
            stable_key,
            {
                "id": "biar-web-" + hashlib.sha256(stable_key.encode()).hexdigest()[:24],
                "fuente": "web_municipal",
                "url": url,
                "titulo": title,
                "fecha_publicacion": published,
                "descripcion": description or None,
                "categoria": "Ajuntament/Ayuntamiento",
                "source_url": page_url,
            },
        )
    next_link = soup.select_one('a[aria-label="next-page"][href], a.next.page-numbers[href]')
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    return list(rows.values()), next_url


def _fetch_page(url: str, user_agent: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def _rest_post(post: dict[str, Any]) -> dict[str, Any] | None:
    link = str(post.get("link") or "")
    parsed = urlparse(link)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in OFFICIAL_HOSTS:
        return None
    title = BeautifulSoup(str((post.get("title") or {}).get("rendered") or ""), "html.parser").get_text(" ", strip=True)
    if not title:
        return None
    date_value = str(post.get("date") or "")
    try:
        published = datetime.fromisoformat(date_value).date().isoformat()
    except ValueError:
        published = None
    excerpt_html = str((post.get("excerpt") or {}).get("rendered") or "")
    description = BeautifulSoup(excerpt_html, "html.parser").get_text(" ", strip=True) or None
    post_id = str(post.get("id") or parsed.path.rstrip("/").split("/")[-1])
    row: dict[str, Any] = {
        "id": f"biar-web-{post_id}",
        "fuente": "web_municipal",
        "url": link,
        "titulo": title,
        "fecha_publicacion": published,
        "descripcion": description,
        "categoria": "Ajuntament/Ayuntamiento",
        "source_url": ARCHIVE_URL,
    }
    content_html = str((post.get("content") or {}).get("rendered") or "")
    documents = []
    for anchor in BeautifulSoup(content_html, "html.parser").select("a[href]"):
        attachment = urljoin(link, anchor["href"])
        if urlparse(attachment).hostname in OFFICIAL_HOSTS and re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods)(?:$|\?)", attachment, re.I):
            documents.append({"titulo": anchor.get_text(" ", strip=True) or attachment.rsplit("/", 1)[-1], "url": attachment})
    if documents:
        row["adjuntos"] = list({doc["url"]: doc for doc in documents}.values())
    return row


def read_archive(
    archive_url: str = ARCHIVE_URL,
    *,
    fetch: Callable[[str], str] | None = None,
    user_agent: str = "homes-municipio-biar/1.0",
    max_pages: int = 100,
    use_rest: bool = True,
) -> BoardResult:
    """Read every page in Biar's official municipal publication archive."""
    if use_rest and fetch is None:
        request_fetch = lambda url: _fetch_page(url, user_agent)
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        try:
            categories = json.loads(request_fetch("https://www.biar.es/wp-json/wp/v2/categories?slug=ajuntament"))
            category = next((item for item in categories if item.get("slug") == "ajuntament"), None)
            if not category:
                raise ValueError("No se encontró la categoría municipal Ajuntament")
            total_pages = None
            for page_no in range(1, max_pages + 1):
                page_url = (
                    "https://www.biar.es/wp-json/wp/v2/posts?categories="
                    f"{category['id']}&per_page=100&page={page_no}"
                )
                # WordPress exposes pagination in headers; the public category
                # archive is a fallback if the JSON endpoint is unavailable.
                posts = json.loads(request_fetch(page_url))
                if not isinstance(posts, list):
                    raise ValueError("Respuesta JSON de publicaciones no válida")
                for post in posts:
                    record = _rest_post(post)
                    if record:
                        rows.setdefault(record["id"], record)
                if not posts or len(posts) < 100:
                    break
            else:
                truncated = True
            return BoardResult(archive_url, list(rows.values()), max(0, page_no - 1), truncated)
        except Exception:
            # Do not silently call an unavailable API a complete empty archive.
            # Fall through to the visible public HTML archive below.
            pass
    fetch = fetch or (lambda url: _fetch_page(url, user_agent))
    rows: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    current: str | None = archive_url
    pages = 0
    truncated = False
    while current:
        if current in seen or pages >= max_pages:
            truncated = True
            break
        seen.add(current)
        try:
            page = fetch(current)
        except Exception:
            truncated = True
            break
        page_rows, next_url = parse_archive_page(page, current)
        for row in page_rows:
            rows.setdefault(row["id"], row)
        pages += 1
        if next_url:
            next_host = urlparse(next_url).hostname
            if next_host not in OFFICIAL_HOSTS:
                truncated = True
                break
        current = next_url
    return BoardResult(
        board_url=archive_url,
        anuncios=list(rows.values()),
        clicks=max(0, pages - 1),
        truncated=truncated,
    )


class BiarAyuntamientoAdapter(AyuntamientoAdapter):
    """Portal adapter for Biar; announcements use the shared Gestiona reader."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        archive = read_archive(
            user_agent=str(self.config.get("user_agent") or "homes-municipio-biar/1.0")
        )
        union: dict[str, dict[str, Any]] = {}
        canonical_urls = set()
        for row in [*board.anuncios, *archive.anuncios]:
            url = str(row.get("url") or "")
            key = url.split("?", 1)[0].rstrip("/")
            if key and key in canonical_urls:
                continue
            if key:
                canonical_urls.add(key)
            union.setdefault(str(row["id"]), row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=board.clicks + archive.clicks,
            truncated=board.truncated or archive.truncated,
        )

    def _planning_records(self) -> list[dict[str, Any]]:
        result = read_archive(
            user_agent=str(self.config.get("user_agent") or "homes-municipio-biar/1.0")
        )
        if result.truncated:
            raise RuntimeError("El archivo municipal de publicaciones de Biar quedó incompleto")
        terms = re.compile(
            r"estudi d['’]integraci[oó] pais(?:atg|aj)|estudio de integraci[oó]n paisaj|"
            r"planejament|planeamiento|\bpgou\b|plan general|modificaci[oó]n puntual",
            re.I,
        )
        records = []
        for notice in result.anuncios:
            if not terms.search(str(notice.get("titulo") or "")):
                continue
            ident = "biar-proy-" + hashlib.sha256(str(notice["id"]).encode()).hexdigest()[:20]
            row = {
                "id": ident,
                "municipio": "Biar",
                "codigo_ine": "03043",
                "titulo": notice["titulo"],
                "tipo": "planeamiento_urbanistico",
                "fecha_publicacion": notice.get("fecha_publicacion"),
                "url": notice["url"],
                "source": "ayuntamiento",
                "origen": "publicaciones_municipales_urbanismo",
                "descripcion": notice.get("descripcion"),
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El aviso municipal no publica geometría verificable.",
            }
            attachments = notice.get("adjuntos") or []
            if attachments:
                row["documentos"] = attachments
                row["url_documento"] = attachments[0]["url"]
            records.append(row)
        return records

    @staticmethod
    def _write_jsonl(out_jsonl: Path, rows: list[dict[str, Any]]) -> None:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )

    def backfill_licencias(self, out_jsonl):
        self._write_jsonl(Path(out_jsonl), [])
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl, state_path):
        return {"status": "ok", "rows": 0}

    def backfill_proyectos(self, out_jsonl):
        rows = self._planning_records()
        self._write_jsonl(Path(out_jsonl), rows)
        return {"status": "ok", "rows": len(rows), "source": ARCHIVE_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl, state_path):
        return {"status": "ok", "rows": 0}
