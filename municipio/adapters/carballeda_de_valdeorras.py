"""Public municipal notice board for Carballeda de Valdeorras."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://concellocarballedavaldeorras.com/?page_id=723"
ARCHIVE_URL = "https://concellocarballedavaldeorras.com/?cat=3"
USER_AGENT = "homes-municipio-carballeda-de-valdeorras/1.0"
MAX_ARCHIVE_PAGES = 100
_DMY = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_GENERIC_ATTACHMENT = re.compile(r"^(anuncio|documentaci[oó]n|memoria|modelo|bases de selección|parte\s*\d*|plano\s*\d*)$", re.I)


def _clean(value: str) -> str:
    return " ".join((value or "").split())


def _iso_dmy(value: str) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _stable_id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]
    return f"carballeda-{digest}"


def _absolute_http(url: str, base: str) -> str | None:
    absolute = urljoin(base, url.strip())
    parsed = urlparse(absolute)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return absolute


def _group_for(anchor):
    for selector in (".eael-accordion-list", ".elementor-image-box-wrapper"):
        group = anchor.find_parent(class_=lambda c: c and selector[1:] in c.split())
        if group is not None:
            return group
    if anchor.find_parent(class_=lambda c: c and "eael-tab-content-item" in c.split()):
        return anchor.find_parent("li") or anchor
    return anchor


def parse_board_page(page: str, source_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse the board's static sections, grouping document links as attachments."""
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one("main")
    if main is None:
        raise ValueError("municipal board page has no main content")
    grouped: dict[str, dict[str, Any]] = {}
    for anchor in main.select("a[href]"):
        href = _absolute_http(anchor.get("href", ""), source_url)
        if not href or urlparse(href).netloc != urlparse(source_url).netloc:
            continue
        if href.rstrip("/") == source_url.rstrip("/"):
            continue
        group = _group_for(anchor)
        if parse_qs(urlparse(href).query).get("p") and group is anchor:
            # The board page includes a rolling "latest posts" widget. Its
            # complete, paginated official archive is read separately below.
            continue
        if group is anchor:
            # Only include items in the actual page content, excluding navigation
            # and the sidebar's rolling list, which is covered by the archive.
            if not anchor.find_parent(class_=lambda c: c and ("elementor-widget-wrap" in c or "entry-content" in c)):
                continue
        group_key = href if group is anchor else "|".join((" ".join(group.get("class") or []), _clean(group.get_text(" ", strip=True))))
        if group_key not in grouped:
            if "eael-accordion-list" in (group.get("class") or []):
                heading = group.select_one(".eael-accordion-tab-title")
                title = _clean(heading.get_text(" ", strip=True)) if heading else ""
                date_match = _iso_dmy(title)
                category = "Anuncios de licitación"
            elif "elementor-image-box-wrapper" in (group.get("class") or []):
                heading = group.select_one("h1,h2,h3,h4,h5")
                title = _clean(heading.get_text(" ", strip=True)) if heading else ""
                date_match = None
                section = group.find_previous("h2")
                category = _clean(section.get_text(" ", strip=True)) if section else None
            elif group.name == "li":
                title = _clean(anchor.get_text(" ", strip=True))
                category = "Actas de Pleno"
                date_match = None
            else:
                title = _clean(anchor.get_text(" ", strip=True))
                date_match = None
                section = anchor.find_previous("h2")
                category = _clean(section.get_text(" ", strip=True)) if section else None
            if not title:
                title = _clean(anchor.get_text(" ", strip=True)) or href.rsplit("/", 1)[-1]
            grouped[group_key] = {
                "id": _stable_id("municipal-board", href if group is anchor else f"{category}|{title}|{href}"),
                "fuente": "tablón_municipal",
                "url": source_url,
                "titulo": title,
                "fecha_publicacion": date_match,
                "categoria": category or None,
                "descripcion": _clean(group.get_text(" ", strip=True))[:3000] if group is not anchor else None,
                "adjuntos": [],
            }
        item = grouped[group_key]
        link_title = _clean(anchor.get_text(" ", strip=True))
        if not link_title:
            link_title = href.rsplit("/", 1)[-1]
        attachment = {"titulo": link_title, "url": href}
        if attachment not in item["adjuntos"]:
            item["adjuntos"].append(attachment)
        if not item.get("documento_url"):
            item["documento_url"] = href
    result = []
    seen_attachments: set[str] = set()
    for row in grouped.values():
        links = {item["url"] for item in row["adjuntos"]}
        if links and links <= seen_attachments and _GENERIC_ATTACHMENT.match(row["titulo"]):
            continue
        seen_attachments.update(links)
        result.append(row)
    return result


def parse_archive_page(page: str, source_url: str = ARCHIVE_URL) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one WordPress archive page and return the next exposed page, if any."""
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one("main")
    if main is None:
        raise ValueError("municipal archive page has no main content")
    records: list[dict[str, Any]] = []
    for article in main.select("article"):
        heading = article.select_one("h1,h2,h3")
        link = heading.select_one("a[href]") if heading else article.select_one("a[href]")
        if heading is None or link is None:
            continue
        title = _clean(heading.get_text(" ", strip=True))
        post_url = _absolute_http(link.get("href", ""), source_url)
        if not title or not post_url:
            continue
        time_tag = article.select_one("time[datetime]")
        published = None
        if time_tag:
            candidate = (time_tag.get("datetime") or "")[:10]
            try:
                published = date.fromisoformat(candidate).isoformat()
            except ValueError:
                pass
        attachments = []
        for attachment in article.select(".entry-content a[href]"):
            absolute = _absolute_http(attachment.get("href", ""), source_url)
            if absolute and absolute != post_url:
                attachments.append({"titulo": _clean(attachment.get_text(" ", strip=True)) or absolute.rsplit("/", 1)[-1], "url": absolute})
        category_links = article.select(".cat-links a[href]")
        category = ", ".join(dict.fromkeys(_clean(item.get_text(" ", strip=True)) for item in category_links if _clean(item.get_text(" ", strip=True)))) or None
        records.append({
            "id": _stable_id("municipal-post", post_url),
            "fuente": "archivo_municipal",
            "url": post_url,
            "titulo": title,
            "fecha_publicacion": published,
            "categoria": category,
            "descripcion": _clean(article.get_text(" ", strip=True))[:3000],
            "adjuntos": attachments,
        })
    next_link = main.select_one(".nav-previous a[href], a.next.page-numbers[href], a[rel='next'][href]")
    next_url = _absolute_http(next_link.get("href", ""), source_url) if next_link else None
    return records, next_url


def _fetch(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urlopen(request, timeout=45) as response:
        body = response.read(4_000_001)
        if len(body) > 4_000_000:
            raise ValueError(f"source page exceeds 4 MB: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


class CarballedaDeValdeorrasAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concellocarballedavaldeorras.com")

    def read_anuncios(self, board_url: str) -> BoardResult:
        first_url = board_url or BOARD_URL
        by_id: dict[str, dict[str, Any]] = {}
        board_page = _fetch(first_url)
        for row in parse_board_page(board_page, first_url):
            by_id.setdefault(row["id"], row)

        next_url: str | None = ARCHIVE_URL
        pages = 0
        visited: set[str] = set()
        truncated = False
        while next_url:
            if next_url in visited or pages >= MAX_ARCHIVE_PAGES:
                truncated = True
                break
            visited.add(next_url)
            try:
                page = _fetch(next_url)
                rows, following = parse_archive_page(page, next_url)
            except Exception:  # noqa: BLE001 - preserve partial archive coverage
                truncated = True
                break
            if not rows:
                truncated = True
                break
            for row in rows:
                duplicate_ids = []
                for existing_id, existing in by_id.items():
                    # The board's standalone sections can link to a WordPress
                    # post that also appears in the paginated archive. Match by
                    # that canonical post URL only; shared reusable attachments
                    # (for example municipal logos or templates) are not IDs.
                    linked_posts = {existing.get("documento_url")}
                    linked_posts.update(
                        item["url"] for item in existing.get("adjuntos", [])
                        if parse_qs(urlparse(item["url"]).query).get("p")
                    )
                    if row.get("url") in linked_posts:
                        duplicate_ids.append(existing_id)
                if duplicate_ids:
                    for duplicate_id in duplicate_ids:
                        existing = by_id.pop(duplicate_id)
                        merged_attachments = list(existing.get("adjuntos", []))
                        for item in row.get("adjuntos", []):
                            if item not in merged_attachments:
                                merged_attachments.append(item)
                        row["adjuntos"] = merged_attachments
                by_id.setdefault(row["id"], row)
            pages += 1
            if following and following in visited:
                truncated = True
                break
            next_url = following
        if pages == 0:
            truncated = True
        return BoardResult(board_url=first_url, anuncios=list(by_id.values()), clicks=pages, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public granted-licence feed verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "The municipal site exposes announcement attachments but no verified planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
