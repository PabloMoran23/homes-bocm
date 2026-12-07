"""Read the public Eprinsa notice board for La Victoria, without filtering."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup, Tag

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://sede.eprinsa.es/victoria/tablon-de-edictos"
USER_AGENT = "homes-municipio-la-victoria/1.0 (public municipal notice capture)"
DATE_PATTERNS = (
    (re.compile(r"\b(\d{4}-\d{2}-\d{2})(?:\b|T|$)"), "%Y-%m-%d", ""),
    (re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b"), "%d/%m/%Y", "/"),
    (re.compile(r"\b(\d{1,2})-(\d{1,2})-(\d{4})\b"), "%d-%m-%Y", "-"),
)


class BoardUnavailable(RuntimeError):
    """The official page did not expose a parseable public notice list."""


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    for pattern, fmt, separator in DATE_PATTERNS:
        match = pattern.search(value)
        if match:
            raw = match.group(1) if len(match.groups()) == 1 else separator.join(match.groups())
            try:
                return datetime.strptime(raw, fmt).date().isoformat()
            except ValueError:
                return None
    return None


def _stable_id(source_url: str, document: str) -> str:
    source = urlparse(source_url).netloc.lower()
    digest = hashlib.sha256(f"{source}|{document}".encode("utf-8")).hexdigest()[:24]
    return f"la-victoria-{digest}"


def parse_board_page(page_html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one accessible HTML page and its explicit next-page link.

    Eprinsa's current client-rendered page returns no records in its HTML shell.
    This parser intentionally accepts only concrete notice links, so the shell
    cannot be mistaken for a complete empty board.
    """
    soup = BeautifulSoup(page_html, "html.parser")
    rows: dict[str, dict] = {}
    for link in soup.select('a[href]'):
        href = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(href)
        match = re.search(r"/(?:tablon-de-edictos/)?edicto/([^/?#]+)", parsed.path, re.I)
        if not match or parsed.scheme not in {"http", "https"}:
            continue
        if parsed.netloc.lower() not in {"sede.eprinsa.es", "www.lavictoria.es", "lavictoria.es"}:
            continue
        block: Tag = link
        for parent in link.parents:
            if not isinstance(parent, Tag):
                continue
            if parent.name in {"article", "li"} or any(
                token in " ".join(parent.get("class", [])).lower()
                for token in ("bulletin", "edicto", "notice", "anuncio")
            ):
                block = parent
                break
        title = link.get("aria-label") or link.get_text(" ", strip=True)
        if not title:
            title = block.get("data-title", "").strip()
        if not title:
            continue
        text = block.get_text(" ", strip=True)
        attrs = {str(k).replace("data-", ""): str(v).strip() for k, v in block.attrs.items()
                 if str(k).startswith("data-") and isinstance(v, (str, int, float))}
        doc_id = match.group(1)
        rec = {
            "id": _stable_id(href, doc_id),
            "fuente": "tablon_la_victoria",
            "sede": parsed.netloc.lower(),
            "documento_id": doc_id,
            "url": href,
            "titulo": title,
        }
        # Preserve source-labelled metadata where the markup exposes it.
        labels = {
            "categoria": ("categoria", "category", "board-category"),
            "procedimiento": ("procedimiento", "procedure", "folder-name"),
            "expediente": ("expediente", "file", "folder-code"),
            "descripcion": ("descripcion", "description", "summary"),
        }
        for field, names in labels.items():
            val = next((attrs[n] for n in names if attrs.get(n)), None)
            if val:
                rec[field] = val
        dates = {}
        for key, names in {"fecha_publicacion": ("fecha-publicacion", "fecha", "date", "publication-date"),
                           "fecha_fin": ("fecha-fin", "end-date", "date-to")}.items():
            raw = next((attrs[n] for n in names if attrs.get(n)), None)
            if raw:
                dates[key] = _iso_date(raw)
        if not dates.get("fecha_publicacion"):
            dates["fecha_publicacion"] = _iso_date(text)
        rec.update({k: v for k, v in dates.items() if v})
        if rec.get("expediente") is None:
            rec.pop("expediente", None)
        attachments = []
        for attachment in block.select('a[href]'):
            target = urljoin(page_url, attachment.get("href", ""))
            if re.search(r"\.(?:pdf|docx?|xlsx?|odt)(?:$|\?)", urlparse(target).path, re.I):
                attachments.append({"titulo": attachment.get_text(" ", strip=True), "url": target})
        if attachments:
            rec["adjuntos"] = attachments
        rows.setdefault(rec["id"], rec)
    next_page = None
    for link in soup.select('a[rel~="next"][href], a.next[href], a[aria-label*="iguiente"][href]'):
        target = urljoin(page_url, link.get("href", ""))
        if urlparse(target).netloc == urlparse(page_url).netloc and target != page_url:
            next_page = target
            break
    return list(rows.values()), next_page


def _archive_url(board_url: str) -> str:
    parsed = urlparse(board_url)
    query = parse_qs(parsed.query, keep_blank_values=True)
    query["caducados"] = ["true"]
    return urlunparse(parsed._replace(query=urlencode(query, doseq=True)))


MUNICIPAL_ARCHIVE = "https://lavictoria.es/ayuntamiento/ayuntamiento-tablon-ayuntamiento-tablon/"
MUNICIPAL_DOCUMENTS = "https://lavictoria.es/ayuntamiento/ayuntamiento-tablon-ayuntamiento-documentos/"


def parse_municipal_archive_page(page_html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse the municipality's own paginated Tablón listing."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows = {}
    for post in soup.select("article.et_pb_post"):
        classes = post.get("class", [])
        if "type-post" not in classes or "category-tablon" not in classes:
            continue
        post_id = next((token[5:] for token in classes if re.fullmatch(r"post-\d+", token)), None)
        title_link = post.select_one("h2 a[href], h3 a[href], .entry-title a[href]")
        if not post_id or not title_link:
            continue
        target = urljoin(page_url, title_link["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.netloc.lower() not in {"lavictoria.es", "www.lavictoria.es"}:
            continue
        title = title_link.get_text(" ", strip=True)
        if not title:
            continue
        row = {
            "id": _stable_id(target, "wp-post-" + post_id),
            "fuente": "web_municipal_tablon",
            "sede": parsed.netloc.lower(),
            "documento_id": "wp-post-" + post_id,
            "url": target,
            "titulo": title,
            "descripcion": post.get_text(" ", strip=True),
        }
        time_tag = post.select_one("time[datetime]")
        if time_tag:
            published = _iso_date(time_tag.get("datetime") or time_tag.get_text(" ", strip=True))
            if published:
                row["fecha_publicacion"] = published
        categories = sorted({token.removeprefix("category-") for token in classes
                             if token.startswith("category-")})
        if categories:
            row["categoria"] = categories
        attachments = []
        for link in post.select("a[href]"):
            target_file = urljoin(page_url, link["href"])
            if re.search(r"\.(?:pdf|docx?|xlsx?|odt)(?:$|\?)", urlparse(target_file).path, re.I):
                attachments.append({"titulo": link.get_text(" ", strip=True), "url": target_file})
        if attachments:
            row["adjuntos"] = attachments
        rows.setdefault(row["id"], row)
    next_page = None
    # WordPress/Divi sometimes renders pagination; otherwise the archive is
    # still exposed as deterministic /page/N/ URLs and the caller probes them.
    for link in soup.select('a[rel~="next"][href], a.next[href], .pagination a[href]'):
        target = urljoin(page_url, link["href"])
        if urlparse(target).netloc == urlparse(page_url).netloc and target != page_url:
            next_page = target
            break
    return list(rows.values()), next_page


def parse_wordpress_posts(posts: list[dict]) -> list[dict]:
    """Normalize the municipality's public WordPress Tablón archive API."""
    rows = []
    for post in posts:
        post_id = post.get("id")
        title_data = post.get("title") or {}
        target = post.get("link")
        title = BeautifulSoup(str(title_data.get("rendered") or ""), "html.parser").get_text(" ", strip=True)
        if not post_id or not target or not title:
            continue
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.netloc.lower() not in {"lavictoria.es", "www.lavictoria.es"}:
            continue
        row = {
            "id": _stable_id(target, "wp-post-" + str(post_id)),
            "fuente": "web_municipal_tablon",
            "sede": parsed.netloc.lower(),
            "documento_id": "wp-post-" + str(post_id),
            "url": target,
            "titulo": title,
        }
        published = _iso_date(str(post.get("date") or ""))
        if published:
            row["fecha_publicacion"] = published
        content_html = str((post.get("content") or {}).get("rendered") or "")
        content = BeautifulSoup(content_html, "html.parser")
        description = content.get_text(" ", strip=True)
        if description:
            row["descripcion"] = description
        embedded = (post.get("_embedded") or {}).get("wp:term") or []
        categories = sorted({term.get("name", "") for group in embedded for term in group
                             if term.get("taxonomy") == "category" and term.get("name")})
        category_slugs = sorted({term.get("slug", "") for group in embedded for term in group
                                 if term.get("taxonomy") == "category" and term.get("slug")})
        if categories:
            row["categoria"] = categories
        if category_slugs:
            row["categoria_slug"] = category_slugs
        attachments = []
        for link in content.select("a[href]"):
            file_url = urljoin(target, link["href"])
            if re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)", urlparse(file_url).path, re.I):
                attachments.append({"titulo": link.get_text(" ", strip=True), "url": file_url})
        if attachments:
            row["adjuntos"] = attachments
        rows.append(row)
    return rows


def parse_bandos_index(page_html: str, page_url: str) -> list[dict]:
    """Read every entry under the municipality's explicit BANDOS archive heading."""
    soup = BeautifulSoup(page_html, "html.parser")
    heading = next((node for node in soup.select("h1,h2,h3,h4,h5,h6")
                    if node.get_text(" ", strip=True).casefold() == "bandos"), None)
    if heading is None:
        return []
    row = heading.find_parent(class_="et_pb_row")
    if row is None:
        return []
    rows = {}
    for following in row.find_next_siblings("div", class_="et_pb_row"):
        for link in following.select("a[href]"):
            target = urljoin(page_url, link["href"])
            parsed = urlparse(target)
            if parsed.scheme not in {"http", "https"} or parsed.netloc.lower() not in {
                "lavictoria.es", "www.lavictoria.es", "dropbox.com", "www.dropbox.com"
            }:
                continue
            if target.split("#", 1)[0].rstrip("/") == page_url.rstrip("/"):
                continue
            title = link.get_text(" ", strip=True)
            if not title or target.endswith("#"):
                continue
            doc_id = "bando-" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:20]
            row_data = {
                "id": _stable_id(target, doc_id),
                "fuente": "web_municipal_bandos",
                "sede": parsed.netloc.lower(),
                "documento_id": doc_id,
                "url": target,
                "titulo": title,
                "categoria": ["Bandos"],
                "fuente_url": page_url,
            }
            published = _iso_date(title)
            if published:
                row_data["fecha_publicacion"] = published
            if re.search(r"\.(?:pdf|docx?|xlsx?|odt)(?:$|\?)", parsed.path, re.I):
                row_data["adjuntos"] = [{"titulo": title, "url": target}]
            rows.setdefault(row_data["id"], row_data)
    return list(rows.values())


def _wordpress_category_id(get) -> int:
    response = get("https://lavictoria.es/wp-json/wp/v2/categories?slug=tablon", timeout=30,
                   headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    categories = response.json()
    if not isinstance(categories, list) or not categories or not categories[0].get("id"):
        raise BoardUnavailable("API WordPress: categoría Tablón sin identificador público")
    return int(categories[0]["id"])


def read_public_board(board_url: str, *, get=requests.get, max_pages: int = 100) -> BoardResult:
    """Union the official Eprinsa board and the municipality's dedicated Tablón archive."""
    all_rows: dict[str, dict] = {}
    visited: set[str] = set()
    page_count = 0
    truncated = False
    errors: list[str] = []
    for start in (board_url, _archive_url(board_url)):
        current = start
        while current:
            if current in visited:
                truncated = True
                break
            if page_count >= max_pages:
                truncated = True
                break
            visited.add(current)
            page_count += 1
            try:
                response = get(current, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
            except Exception as exc:  # noqa: BLE001 - mark a partial official read
                errors.append(f"{current}: {type(exc).__name__}: {exc}")
                truncated = True
                break
            rows, next_page = parse_board_page(response.text, response.url)
            if not rows:
                errors.append(f"{current}: respuesta sin avisos parseables (aplicación shell o lista vacía no verificable)")
                truncated = True
                break
            for row in rows:
                all_rows.setdefault(row["id"], row)
            if next_page in visited:
                truncated = True
                break
            current = next_page
    # The official municipal website exposes a dedicated Tablón page and a
    # public WordPress category archive. Prefer its paginated public API; fall
    # back to the HTML archive if the API is unavailable.
    api_error = None
    try:
        category_id = _wordpress_category_id(get)
        api_page = 1
        api_total_pages = None
        while page_count < max_pages:
            api_url = "https://lavictoria.es/wp-json/wp/v2/posts?" + urlencode({
                "categories": category_id, "per_page": 100, "page": api_page, "_embed": "wp:term"
            })
            response = get(api_url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            try:
                api_total_pages = int(response.headers.get("X-WP-TotalPages") or api_total_pages or 0) or api_total_pages
            except (TypeError, ValueError):
                pass
            payload = response.json()
            if not isinstance(payload, list):
                raise BoardUnavailable(f"{api_url}: respuesta JSON no es una lista")
            page_count += 1
            rows = parse_wordpress_posts(payload)
            for row in rows:
                all_rows.setdefault(row["id"], row)
            if not payload:
                break
            if api_total_pages is not None and api_page >= api_total_pages:
                break
            api_page += 1
        if page_count >= max_pages and api_page:
            truncated = True
    except Exception as exc:  # noqa: BLE001 - attempt official HTML archive fallback
        api_error = f"API WordPress: {type(exc).__name__}: {exc}"
        truncated = True

    # This separate official section explicitly inventories mayoral bandos.
    # Read its entire archive too, then deduplicate entries mirrored in the
    # Tablón category by their canonical notice URL.
    try:
        response = get(MUNICIPAL_DOCUMENTS, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        page_count += 1
        bando_rows = parse_bandos_index(response.text, response.url)
        if not bando_rows:
            errors.append(f"{MUNICIPAL_DOCUMENTS}: no se pudo leer el archivo BANDOS")
            truncated = True
        known_urls = {urlparse(row.get("url", ""))._replace(query="", fragment="").geturl().rstrip("/")
                      for row in all_rows.values()}
        for row in bando_rows:
            key = urlparse(row["url"])._replace(query="", fragment="").geturl().rstrip("/")
            if key not in known_urls:
                all_rows.setdefault(row["id"], row)
    except Exception as exc:  # noqa: BLE001 - visible auxiliary source gap
        errors.append(f"{MUNICIPAL_DOCUMENTS}: {type(exc).__name__}: {exc}")
        truncated = True

    if not all_rows:
        if api_error:
            errors.append(api_error)
    # HTML archive fallback also checks for pages not exposed by the API.
    current = MUNICIPAL_ARCHIVE
    page_number = 1
    archive_seen: set[str] = set()
    while (not all_rows or api_error) and current and page_count < max_pages:
        if current in archive_seen:
            truncated = True
            break
        archive_seen.add(current)
        page_count += 1
        try:
            response = get(current, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{current}: {type(exc).__name__}: {exc}")
            truncated = True
            break
        rows, next_page = parse_municipal_archive_page(response.text, response.url)
        if not rows:
            # A zero-post page after a non-empty sequence confirms archive end;
            # an empty first page does not establish a complete source.
            if page_number == 1:
                errors.append(f"{current}: tablón municipal sin artículos parseables")
                truncated = True
            break
        new_rows = 0
        for row in rows:
            if row["id"] not in all_rows:
                all_rows[row["id"]] = row
                new_rows += 1
        if not new_rows:
            # A theme redirect or looping archive URL is not another page.
            truncated = True
            break
        if next_page:
            current = next_page
        else:
            page_number += 1
            current = urljoin(MUNICIPAL_ARCHIVE, f"page/{page_number}/")
            # Stop only when the explicit archive URL no longer yields post
            # records. This visits exposed older pages not linked by the theme.
    if page_count >= max_pages and current:
        truncated = True
    if not all_rows:
        raise BoardUnavailable("; ".join(errors) or f"{board_url}: no se encontró contenido verificable del tablón")
    # A failed archive/current listing remains an explicit gap even if the other
    # list yielded rows; the runner will preserve the partial result.
    return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=max(0, page_count - 4),
                       truncated=truncated)


class LaVictoriaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; planning and licences are not verified feeds."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_public_board(board_url)

    @staticmethod
    def _empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un feed municipal público accesible"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
