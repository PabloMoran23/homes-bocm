"""Readers for La Alberca de Záncara's official notice channels.

The municipal sede is Gestiona and is read through the shared Wicket reader.
The municipality also exposes its branded BandoMóvil archive, which is merged
with the sede records here without filtering on subject or category.
"""
from __future__ import annotations

import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


SLUG = "la-alberca-de-zancara"
INE = "16007"
MUNICIPALITY = "La Alberca de Záncara"
SEDE_BOARD = "https://albercadezancara.sedelectronica.es/board/"
BANDOMOVIL = "https://www.bandomovil.com/web_widget.php?municipio=laalbercadezancara"
MUNICIPAL_SITE = "https://www.albercadezancara.es/"
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(
    r"\b(\d{1,2})[-\s/]([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)[-\s/](\d{4})"
    r"(?:\s+(\d{1,2}):(\d{2}))?"
)
_URL = re.compile(r"https?://[^\s<>\"']+", re.I)
_ATTACHMENT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods|jpg|jpeg|png)(?:$|[?#])", re.I)
_MAX_PAGES = 500


def _published_date(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    month = _MONTHS.get(match.group(2).casefold())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def _normalized_title(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value or "")
    return " ".join("".join(c for c in folded if not unicodedata.combining(c)).casefold().split())


def merge_notice_sources(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate source IDs and exact old-archive mirrors without losing URLs."""
    merged: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    bando_by_title: dict[str, dict[str, Any]] = {}
    for source in records:
        row = dict(source)
        if row["id"] in by_id:
            continue
        title_key = _normalized_title(row.get("titulo", ""))
        duplicate = None
        if row.get("fuente_original") == "bandomovil":
            bando_by_title[title_key] = row
        elif row.get("fuente_original") == "web_municipal":
            candidate = bando_by_title.get(title_key)
            title_year = re.search(r"\b(20\d{2})\b", row.get("titulo", ""))
            same_year = bool(
                candidate and title_year and candidate.get("fecha_publicacion", "").startswith(title_year.group(1))
            )
            same_date = bool(
                candidate and row.get("fecha_publicacion")
                and candidate.get("fecha_publicacion") == row.get("fecha_publicacion")
            )
            if candidate and (same_date or same_year):
                duplicate = candidate
        if duplicate is not None:
            sources = list(duplicate.get("fuentes_originales") or [duplicate.get("fuente_original")])
            if row.get("fuente_original") not in sources:
                sources.append(row.get("fuente_original"))
            duplicate["fuentes_originales"] = sources
            urls = list(duplicate.get("urls_fuente") or [duplicate["url"]])
            if row["url"] not in urls:
                urls.append(row["url"])
            duplicate["urls_fuente"] = urls
            for field in ("enlaces", "adjuntos"):
                by_url = {item["url"]: item for item in duplicate.get(field, [])}
                by_url.update({item["url"]: item for item in row.get(field, [])})
                duplicate[field] = list(by_url.values())
            by_id[row["id"]] = duplicate
            continue
        row.setdefault("fuentes_originales", [row.get("fuente_original")])
        row.setdefault("urls_fuente", [row["url"]])
        by_id[row["id"]] = row
        merged.append(row)
    return merged


def parse_bandomovil_page(page: str, page_url: str) -> list[dict[str, Any]]:
    """Parse all notice cards from one public municipal BandoMóvil page."""
    parsed_url = urlparse(page_url)
    params = parse_qs(parsed_url.query)
    if parsed_url.hostname != "www.bandomovil.com" or params.get("municipio") != ["laalbercadezancara"]:
        raise ValueError(f"Unexpected BandoMóvil page URL: {page_url}")
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for card in soup.select('a.evento[href*="sec=Bando"][href*="id="]'):
        href = urljoin(page_url, card.get("href", ""))
        query = parse_qs(urlparse(href).query)
        notice_id = (query.get("id") or [None])[0]
        if not notice_id or (query.get("municipio") or [None])[0] != "laalbercadezancara":
            continue
        title = card.get("title") or ""
        if not title.strip():
            heading = card.select_one("h6")
            title = heading.get_text(" ", strip=True) if heading else ""
        if not title.strip():
            continue
        paragraphs = card.select("article p")
        description = "\n".join(p.get_text("\n", strip=True) for p in paragraphs).strip()
        spans = [s.get_text(" ", strip=True) for s in card.select("span")]
        date_text = spans[0] if spans else ""
        category = spans[-1].strip() if len(spans) > 1 else None
        attachments = []
        links = []
        for link in card.select("a[href]"):
            target = urljoin(page_url, link.get("href", ""))
            if target != href:
                entry = {"titulo": link.get_text(" ", strip=True), "url": target}
                links.append(entry)
                if _ATTACHMENT.search(urlparse(target).path + "?" + urlparse(target).query):
                    attachments.append(entry)
        for raw_url in _URL.findall(description):
            target = raw_url.rstrip(".,;:!?)]}")
            if target and target != href and all(entry["url"] != target for entry in links):
                links.append({"titulo": "", "url": target})
        stable_id = f"bandomovil-{notice_id}"
        rows.setdefault(stable_id, {
            "id": stable_id,
            "fuente": "bandomovil",
            "fuente_original": "bandomovil",
            "sede": "www.bandomovil.com",
            "documento_id": notice_id,
            "url": href,
            "titulo": title.strip(),
            "descripcion": description or None,
            "fecha_publicacion": _published_date(date_text),
            "categoria": category or None,
            "adjuntos": attachments,
            "enlaces": links,
        })
    return list(rows.values())


def _page_links(page: str, page_url: str) -> list[int]:
    soup = BeautifulSoup(page, "html.parser")
    pages = []
    for link in soup.select('a[href*="pag="]'):
        target = urlparse(urljoin(page_url, link["href"]))
        if target.hostname != "www.bandomovil.com":
            continue
        params = parse_qs(target.query)
        if params.get("municipio") != ["laalbercadezancara"]:
            continue
        try:
            pages.append(int((params.get("pag") or ["1"])[0]))
        except ValueError:
            continue
    return pages


def parse_municipal_site_page(page: str, page_url: str) -> list[dict[str, Any]]:
    """Parse all publication cards exposed by the legacy official homepage."""
    parsed_url = urlparse(page_url)
    if parsed_url.hostname != "www.albercadezancara.es":
        raise ValueError(f"Unexpected municipal website URL: {page_url}")
    soup = BeautifulSoup(page, "html.parser")
    rows = {}
    for card in soup.select(".catItemView"):
        title_link = card.select_one(".catItemTitle a[href]")
        if title_link is None:
            continue
        item_url = urljoin(page_url, title_link["href"])
        parsed_item = urlparse(item_url)
        match = re.match(r"^/item/(\d+)-", parsed_item.path)
        if parsed_item.hostname != "www.albercadezancara.es" or not match:
            continue
        title = title_link.get_text(" ", strip=True)
        intro = card.select_one(".catItemIntroText")
        description = intro.get_text("\n", strip=True) if intro else ""
        links = []
        attachments = []
        if intro:
            for anchor in intro.select("a[href]"):
                target = urljoin(page_url, anchor["href"])
                item = {"titulo": anchor.get_text(" ", strip=True), "url": target}
                links.append(item)
                if _ATTACHMENT.search(urlparse(target).path + "?" + urlparse(target).query):
                    attachments.append(item)
            for image in intro.select("img[src]"):
                target = urljoin(page_url, image["src"])
                attachments.append({"titulo": image.get("alt", ""), "url": target})
        stable_id = f"albercadezancara-web-{match.group(1)}"
        rows.setdefault(stable_id, {
            "id": stable_id,
            "fuente": "web_municipal",
            "fuente_original": "web_municipal",
            "sede": "www.albercadezancara.es",
            "documento_id": match.group(1),
            "url": item_url,
            "titulo": title,
            "descripcion": description or None,
            "fecha_publicacion": None,
            "categoria": None,
            "adjuntos": attachments,
            "enlaces": links,
        })
    return list(rows.values())


def read_municipal_site(
    *, fetch: Callable[[str], str] | None = None, max_pages: int = 50,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read the legacy municipal publication feed and exposed archive pages."""
    if fetch is None:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})

        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.text

    rows = {}
    visited: set[int] = set()
    pending = [0]
    truncated = False
    while pending and len(visited) < max_pages:
        start = pending.pop(0)
        if start in visited:
            continue
        visited.add(start)
        page_url = MUNICIPAL_SITE if start == 0 else f"{MUNICIPAL_SITE}?start={start}"
        try:
            page = fetch(page_url)
            current = parse_municipal_site_page(page, page_url)
        except Exception:
            truncated = True
            break
        if start == 0 and not current:
            truncated = True
            break
        if start > 0 and not current:
            truncated = True
            break
        previous_count = len(rows)
        for row in current:
            rows.setdefault(row["id"], row)
        if start > 0 and len(rows) == previous_count:
            truncated = True
            break
        soup = BeautifulSoup(page, "html.parser")
        for anchor in soup.select('a[href*="start="]'):
            target = urlparse(urljoin(page_url, anchor["href"]))
            if target.hostname != "www.albercadezancara.es":
                continue
            query = parse_qs(target.query)
            try:
                next_start = int((query.get("start") or ["0"])[0])
            except ValueError:
                continue
            if next_start not in visited and next_start not in pending:
                pending.append(next_start)
    if pending:
        truncated = True
    return list(rows.values()), len(visited), truncated


def read_bandomovil(
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = _MAX_PAGES,
    include_details: bool = False,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read the exposed archive, following pagination until its final page.

    Returns records, number of pages visited, and whether a page/cap/loop left
    the archive incomplete. ``fetch`` is injectable for deterministic tests.
    """
    if max_pages < 1:
        raise ValueError("max_pages must be positive")
    if fetch is None:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})

        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.text

    rows: dict[str, dict[str, Any]] = {}
    visited: set[int] = set()
    pending = [1]
    truncated = False
    while pending and len(visited) < max_pages:
        page_number = pending.pop(0)
        if page_number in visited:
            continue
        visited.add(page_number)
        page_url = BANDOMOVIL if page_number == 1 else f"{BANDOMOVIL}&pag={page_number}"
        try:
            page = fetch(page_url)
            page_rows = parse_bandomovil_page(page, page_url)
            links = _page_links(page, page_url)
        except Exception:
            truncated = True
            break
        if page_number == 1 and not page_rows:
            truncated = True
            break
        if page_number > 1 and not page_rows:
            truncated = True
            break
        previous_count = len(rows)
        for row in page_rows:
            rows.setdefault(row["id"], row)
        if page_number > 1 and len(rows) == previous_count:
            truncated = True
            break
        if not links:
            # The first page may be a valid single-page archive. Later pages
            # without pagination are only complete if their row set is valid.
            continue
        max_page = max(links)
        next_page = page_number + 1
        if next_page <= max_page and next_page not in visited:
            pending.append(next_page)
        if max_page > max_pages:
            truncated = True
            break
    if pending:
        truncated = True
    result = list(rows.values())
    if include_details and result:
        detail_fetch = fetch
        if detail_fetch is None:
            session = requests.Session()
            session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})

            def detail_fetch(url: str) -> str:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                return response.text

        def enrich(row: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            try:
                page = detail_fetch(row["url"])
                soup = BeautifulSoup(page, "html.parser")
                content = soup.select_one(".listcont2")
                body = soup.body
                body_text = " ".join((body or soup).get_text(" ", strip=True).split())
                if body is None or " ".join(row["titulo"].split()) not in body_text:
                    row["detalle_disponible"] = False
                    return row, False
                content = content or body
                paragraphs = [p.get_text("\n", strip=True) for p in content.select("p")]
                details = [p for p in paragraphs if p and not _DATE.search(p)]
                if details:
                    row["descripcion"] = "\n".join(details).strip() or row.get("descripcion")
                attachments = []
                links = list(row.get("enlaces") or [])
                for anchor in content.select("a[href]"):
                    target = urljoin(row["url"], anchor["href"])
                    parsed_target = urlparse(target)
                    if parsed_target.hostname == "www.bandomovil.com" and "/userFiles/" not in parsed_target.path:
                        continue
                    item = {"titulo": anchor.get_text(" ", strip=True), "url": target}
                    links.append(item)
                    if _ATTACHMENT.search(parsed_target.path + "?" + parsed_target.query) or "/userFiles/" in parsed_target.path:
                        attachments.append(item)
                row["adjuntos"] = attachments
                deduped = {item["url"]: item for item in links}
                row["enlaces"] = list(deduped.values())
                row["detalle_disponible"] = True
                return row, True
            except Exception:
                row["detalle_disponible"] = False
                return row, False

        # A small fixed pool keeps this public read-only archive crawl bounded.
        with ThreadPoolExecutor(max_workers=4) as pool:
            enriched = list(pool.map(enrich, result))
        result = [row for row, _ok in enriched]
        if not all(ok for _row, ok in enriched):
            truncated = True
    return result, len(visited), truncated


class LaAlbercaDeZancaraAyuntamientoAdapter(AyuntamientoAdapter):
    """Combined reader for Gestiona and the official branded BandoMóvil feed."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != SEDE_BOARD.rstrip("/"):
            raise ValueError(f"Unexpected municipal board URL: {board_url}")
        sede = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        bando_rows, pages, bando_truncated = read_bandomovil(
            max_pages=int(self.config.get("bandomovil_max_pages", _MAX_PAGES)),
            include_details=True,
        )
        web_rows, web_pages, web_truncated = read_municipal_site()
        for row in sede.anuncios:
            row["fuente_original"] = "gestiona"
        combined = merge_notice_sources([*sede.anuncios, *bando_rows, *web_rows])
        return BoardResult(
            board_url=board_url,
            anuncios=combined,
            clicks=sede.clicks + max(0, pages - 1) + max(0, web_pages - 1),
            truncated=sede.truncated or bando_truncated or web_truncated,
        )

    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un inventario municipal independiente de planeamiento; la sede captura sus anuncios urbanísticos."}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
