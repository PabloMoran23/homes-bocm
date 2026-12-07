"""Read the public notice archives published by the Obejo town hall website."""

from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


TABLON_URL = "https://obejo.es/ayuntamiento/tablon_de_anuncios/"
DOCUMENTS_URL = "https://obejo.es/ayuntamiento/documentos/"
PLANNING_URL = DOCUMENTS_URL
ARCHIVE_URLS = (
    ("Tablón de anuncios", TABLON_URL),
    ("Anuncios municipales", "https://obejo.es/ayuntamiento/anuncios-municipales/"),
    ("Ayudas y Subvenciones", "https://obejo.es/ayuntamiento/ayudas-y-subvenciones/"),
)
SITE_HOST = "obejo.es"
_MONTHS = {
    "ene": 1, "enero": 1, "feb": 2, "febrero": 2, "mar": 3, "marzo": 3,
    "abr": 4, "abril": 4, "may": 5, "mayo": 5, "jun": 6, "junio": 6,
    "jul": 7, "julio": 7, "ago": 8, "agosto": 8, "sep": 9,
    "septiembre": 9, "oct": 10, "octubre": 10, "nov": 11,
    "noviembre": 11, "dic": 12, "diciembre": 12,
}
_DATE = re.compile(r"\b(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\.?\s+(\d{4})\b")
_DATE_MONTH_FIRST = re.compile(r"\b([A-Za-zÁÉÍÓÚáéíóú]+)\.?\s+(\d{1,2}),?\s+(\d{4})\b")
_DATE_SLASH = re.compile(r"\b(\d{1,2})/([A-Za-zÁÉÍÓÚáéíóú]+|\d{1,2})/(\d{4})\b")
_EXPEDIENTE = re.compile(r"\b(?:exp(?:ediente)?\.?\s*(?:n[úu]m(?:ero)?\.?\s*)?[:º°-]?\s*)([A-Z0-9][A-Z0-9./_-]{1,})", re.I)
_DOCUMENT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip)(?:$|\?)", re.I)


def _iso_date(value: str) -> str | None:
    slash = _DATE_SLASH.search(value or "")
    if slash:
        day, month_value, year = slash.groups()
        month = int(month_value) if month_value.isdigit() else _MONTHS.get(month_value.lower().rstrip("."))
        if month:
            try:
                return date(int(year), month, int(day)).isoformat()
            except ValueError:
                return None
    match = _DATE.search(value or "")
    month_first = False
    if not match:
        match = _DATE_MONTH_FIRST.search(value or "")
        month_first = match is not None
    if not match:
        return None
    first, second, year = match.groups()
    month_name, day = (first, second) if month_first else (second, first)
    month = _MONTHS.get(month_name.lower().rstrip("."))
    if not month:
        return None
    try:
        return date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _stable_id(kind: str, url: str) -> str:
    return f"obejo-{kind}-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]


def _official(url: str) -> bool:
    return urlparse(url).hostname in {SITE_HOST, "www.obejo.es"}


def parse_archive_page(page: str, page_url: str, source_category: str) -> tuple[list[dict[str, Any]], str | None]:
    """Return every published article on one archive page and its older-page link."""
    soup = BeautifulSoup(page, "html.parser")
    container = soup.select_one("#left-area") or soup
    records: dict[str, dict[str, Any]] = {}
    for article in container.select("article.et_pb_post, article"):
        link = article.select_one("h1 a[href], h2 a[href], h3 a[href], .entry-title a[href]")
        if not link:
            continue
        url = urljoin(page_url, link.get("href", ""))
        if not _official(url):
            continue
        title = _clean(link.get_text(" ", strip=True))
        if not title:
            continue
        time_tag = article.select_one("time[datetime]")
        date_value = (time_tag.get("datetime", "") if time_tag else "")
        pub_date = date_value[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", date_value) else None
        if not pub_date:
            date_node = article.select_one(".published, .post-meta, time")
            pub_date = _iso_date(date_node.get_text(" ", strip=True) if date_node else "")
        excerpt = article.select_one(".post-content, .entry-content, .post-content-inner")
        description = _clean(excerpt.get_text(" ", strip=True)) if excerpt else None
        records.setdefault(url, {
            "id": _stable_id("notice", url), "fuente": "web_municipal_obejo",
            "sede": SITE_HOST, "url": url, "titulo": title,
            "fecha_publicacion": pub_date, "categoria": source_category,
            "descripcion": description or None, "archivos": [],
        })
    older = None
    for link in container.select("a[href]"):
        label = _clean(link.get_text(" ", strip=True)).lower()
        if "entradas más antiguas" in label or "older entries" in label:
            candidate = urljoin(page_url, link["href"])
            if _official(candidate):
                older = candidate
                break
    return list(records.values()), older


def parse_post(page: str, url: str, category_fallback: str) -> dict[str, Any] | None:
    soup = BeautifulSoup(page, "html.parser")
    title_node = soup.select_one("h1.entry-title, .entry-title")
    if not title_node:
        title_node = soup.select_one("article h1, article h2")
    title = _clean(title_node.get_text(" ", strip=True)) if title_node else ""
    if not title:
        return None
    content = soup.select_one(".entry-content, article .post-content") or soup
    text = _clean(content.get_text(" ", strip=True))
    date_text = ""
    date_node = soup.select_one("article time[datetime], article .published, article .post-meta")
    if date_node:
        date_text = date_node.get("datetime", "") or date_node.get_text(" ", strip=True)
    pub_date = date_text[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", date_text) else _iso_date(date_text)
    categories = []
    for link in soup.select("article .post-meta a, article .entry-content a[rel='category tag']"):
        value = _clean(link.get_text(" ", strip=True))
        if value and value not in categories:
            categories.append(value)
    if not categories:
        article = soup.select_one("article")
        if article:
            categories = [token.removeprefix("category-") for token in article.get("class", []) if token.startswith("category-")]
    attachments: dict[str, dict[str, str]] = {}
    for link in content.select("a[href]"):
        target = urljoin(url, link.get("href", ""))
        if _official(target) and _DOCUMENT.search(target):
            attachments.setdefault(target, {"titulo": _clean(link.get_text(" ", strip=True)) or target.rsplit("/", 1)[-1], "url": target})
    expediente = _EXPEDIENTE.search(text)
    return {
        "id": _stable_id("notice", url), "fuente": "web_municipal_obejo",
        "sede": SITE_HOST, "url": url, "titulo": title,
        "fecha_publicacion": pub_date,
        "categoria": ", ".join(categories) if categories else category_fallback,
        "descripcion": text or None,
        "expediente": expediente.group(1) if expediente else None,
        "procedimiento": None,
        "archivos": list(attachments.values()),
    }


def parse_document_list(page: str, page_url: str, source_category: str) -> list[dict[str, Any]]:
    """Parse official municipal document lists that expose individual files."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".entry-content") or soup.select_one("#left-area") or soup
    rows: dict[str, dict[str, Any]] = {}
    for link in content.select("a[href]"):
        target = urljoin(page_url, link.get("href", ""))
        if not _official(target) or not _DOCUMENT.search(target):
            continue
        title = _clean(link.get_text(" ", strip=True)) or target.rsplit("/", 1)[-1]
        parent_text = _clean(link.parent.get_text(" ", strip=True)) if link.parent else title
        expediente = _EXPEDIENTE.search(parent_text)
        rows.setdefault(target, {
            "id": _stable_id("document", target), "fuente": "web_municipal_obejo",
            "sede": SITE_HOST, "documento_id": hashlib.sha256(target.encode()).hexdigest()[:24],
            "url": target, "titulo": title,
            "fecha_publicacion": _iso_date(parent_text), "categoria": source_category,
            "descripcion": parent_text or None,
            "expediente": expediente.group(1) if expediente else None,
            "procedimiento": None, "archivos": [{"titulo": title, "url": target}],
        })
    return list(rows.values())


def parse_document_section(page: str, page_url: str, section_name: str) -> list[dict[str, Any]]:
    """Read file links in one named section of the municipal Documents page."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".entry-content") or soup.select_one("#left-area") or soup
    target_heading = next((h for h in content.select("h1, h2, h3, h4")
                           if _clean(h.get_text(" ", strip=True)).casefold() == section_name.casefold()), None)
    if target_heading is None:
        raise ValueError(f"Municipal documents page no longer exposes section {section_name!r}")
    rows: dict[str, dict[str, Any]] = {}
    for element in target_heading.find_all_next():
        if element is not target_heading and element.name in {"h1", "h2", "h3", "h4"}:
            break
        if element.name != "a" or not element.get("href"):
            continue
        url = urljoin(page_url, element["href"])
        if not _official(url) or not _DOCUMENT.search(url):
            continue
        title = _clean(element.get_text(" ", strip=True)) or url.rsplit("/", 1)[-1]
        context = _clean(element.parent.get_text(" ", strip=True)) if element.parent else title
        rows.setdefault(url, {
            "id": _stable_id("document", url), "fuente": "web_municipal_obejo",
            "sede": SITE_HOST, "documento_id": hashlib.sha256(url.encode()).hexdigest()[:24],
            "url": url, "titulo": title, "fecha_publicacion": _iso_date(context),
            "categoria": section_name, "descripcion": context or None,
            "expediente": None, "procedimiento": None,
            "archivos": [{"titulo": title, "url": url}],
        })
    return list(rows.values())


def parse_projects(page: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Group the official urban-planning document inventory into plan records."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".entry-content") or soup.select_one("#left-area") or soup
    heading = next((h for h in content.select("h1, h2, h3, h4")
                    if _clean(h.get_text(" ", strip=True)).casefold() == "documentos urbanísticos"), None)
    if heading is None:
        raise ValueError("Obejo planning inventory no longer exposes Documentos urbanísticos")
    links = []
    for sibling in heading.find_all_next():
        if sibling is not heading and sibling.name in {"h1", "h2", "h3", "h4"}:
            break
        if sibling.name == "a" and sibling.get("href"):
            url = urljoin(page_url, sibling["href"])
            if _official(url) and _DOCUMENT.search(url):
                title = _clean(sibling.get_text(" ", strip=True))
                if title:
                    links.append({"titulo": title, "url": url})
    if not links:
        raise ValueError("Obejo planning inventory contains no linked planning documents")

    groups: dict[str, list[dict[str, str]]] = {}
    last_planning_group: str | None = None
    for document in links:
        title_folded = document["titulo"].casefold()
        if "pozo de las pilas" in title_folded:
            key = "innovacion-pozo-pilas"
            last_planning_group = key
        elif ("regularizaci" in title_folded or "situación urbanística" in title_folded
              or ("modificación" in title_folded and "planeamiento municipal" in title_folded)):
            key = "regularizacion-estacion-obejo"
            last_planning_group = key
        elif last_planning_group == "regularizacion-estacion-obejo" and any(
            term in title_folded for term in ("plano", "memoria", "estudio", "resumen", "ambiental")
        ):
            key = last_planning_group
        else:
            key = document["url"]
        groups.setdefault(key, []).append(document)

    records = []
    for key, documents in groups.items():
        if key == "innovacion-pozo-pilas":
            title = "Innovación del PGOU de Obejo para la incorporación de Pozo de las Pilas"
        elif key == "regularizacion-estacion-obejo":
            title = "Modificación de planeamiento para regularizar terrenos edificados en suelo no urbanizable en la Estación de Obejo"
        else:
            title = documents[0]["titulo"]
        identity = "|".join(sorted(item["url"] for item in documents))
        records.append({
            "id": "obejo-proy-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16],
            "municipio": "Obejo", "codigo_ine": "14047", "titulo": title,
            "tipo": "planeamiento_urbanistico", "url": page_url,
            "source": "ayuntamiento", "origen": "inventario_documentos_urbanisticos",
            "categoria": "Documentos urbanísticos", "documentos": documents,
            "fecha_publicacion": None, "fecha_aprob": None, "fase": None,
            "descripcion": "Documentos publicados en la sección municipal Documentos urbanísticos.",
            "publication_ready": False, "geometry": None, "lat": None, "lon": None,
            "geometry_status": "No se verificó geometría asociada a estos documentos.",
        })
    return records


class ObejoAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the official municipal website's notice and document archives."""

    MAX_PAGES = 100

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.last_capture_report: dict[str, Any] = {}

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[str], str] | None = None,
        max_pages: int | None = None,
        delay_s: float = 0.0,
    ) -> BoardResult:
        """Union the paginated notice archive with the site's document indexes."""
        headers = {"User-Agent": "homes-municipio-obejo/1.0 (public read-only notice capture)"}

        def get(url: str) -> str:
            if fetch is not None:
                return fetch(url)
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            return response.text

        page_cap = max_pages or self.MAX_PAGES
        all_rows: dict[str, dict[str, Any]] = {}
        pages_visited: list[str] = []
        failures: list[str] = []
        truncated = False
        clicks = 0

        # Follow the public archive's own older-page link until it ends, repeats,
        # fails, or reaches the safety cap. No topic/date filtering is applied.
        next_url: str | None = TABLON_URL
        seen_pages: set[str] = set()
        page_count = 0
        while next_url and page_count < page_cap:
            if next_url in seen_pages:
                truncated = True
                failures.append(f"pagination loop: {next_url}")
                break
            seen_pages.add(next_url)
            try:
                html_page = get(next_url)
            except Exception as exc:  # noqa: BLE001 - preserve partial coverage
                truncated = True
                failures.append(f"{next_url}: {type(exc).__name__}: {exc}")
                break
            pages_visited.append(next_url)
            page_count += 1
            rows, older = parse_archive_page(html_page, next_url, "Tablón de anuncios")
            if not rows:
                truncated = True
                failures.append(f"no recognizable archive entries: {next_url}")
                break
            for row in rows:
                all_rows.setdefault(row["id"], row)
            if older:
                clicks += 1
            next_url = older
            if next_url and delay_s:
                time.sleep(delay_s)
        if next_url and page_count >= page_cap:
            truncated = True
            failures.append(f"archive page cap reached ({page_cap})")

        # Individual article pages provide complete descriptions and original
        # attachment links. A failed detail page marks the union incomplete.
        article_ids = [rid for rid, row in all_rows.items() if row.get("url", "").startswith("https://obejo.es/")]
        def read_detail(rid: str) -> tuple[str, dict[str, Any] | None, str | None]:
            row = all_rows[rid]
            try:
                detail = parse_post(get(row["url"]), row["url"], row.get("categoria") or "Tablón de anuncios")
                if detail:
                    return rid, detail, None
                return rid, None, f"unrecognized article page: {row['url']}"
            except Exception as exc:  # noqa: BLE001
                return rid, None, f"{row['url']}: {type(exc).__name__}: {exc}"

        if fetch is None:
            # The public archive currently spans hundreds of posts. Bounded
            # concurrency keeps the complete detail pass practical while each
            # request remains a simple read-only GET.
            with ThreadPoolExecutor(max_workers=10) as pool:
                detail_results = list(pool.map(read_detail, article_ids))
        else:
            detail_results = [read_detail(rid) for rid in article_ids]
        for rid, detail, failure in detail_results:
            if detail:
                all_rows[rid] = detail
                pages_visited.append(all_rows[rid]["url"])
            else:
                truncated = True
                if failure:
                    failures.append(failure)
            if delay_s and fetch is not None:
                time.sleep(delay_s)

        # The municipal document indexes contain published notices, including
        # old employment, rules, subsidy and service documents. Retain every
        # official file link they expose; overlap is deduplicated by URL/ID.
        for label, source_url in ARCHIVE_URLS[1:]:
            try:
                html_page = get(source_url)
                pages_visited.append(source_url)
                rows = parse_document_list(html_page, source_url, label)
                if not rows:
                    truncated = True
                    failures.append(f"no recognizable documents: {source_url}")
                for row in rows:
                    all_rows.setdefault(row["id"], row)
            except Exception as exc:  # noqa: BLE001
                truncated = True
                failures.append(f"{source_url}: {type(exc).__name__}: {exc}")

        # The Documents page also exposes a separate Bandos list. These links
        # commonly overlap the municipal notice index, and stable URL IDs merge
        # them while keeping any additional public edicts.
        try:
            html_page = get(DOCUMENTS_URL)
            pages_visited.append(DOCUMENTS_URL)
            for row in parse_document_section(html_page, DOCUMENTS_URL, "Bandos"):
                all_rows.setdefault(row["id"], row)
        except Exception as exc:  # noqa: BLE001
            truncated = True
            failures.append(f"{DOCUMENTS_URL} (Bandos): {type(exc).__name__}: {exc}")

        self.last_capture_report = {
            "pages_visited": pages_visited,
            "archive_pages": page_count,
            "rows": len(all_rows),
            "failures": failures,
        }
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=clicks, truncated=truncated)

    # No public licence or grant register was verified. The dedicated planning
    # inventory is handled above; these methods satisfy the remaining interface.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "skipped", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, headers={"User-Agent": "homes-municipio-obejo/1.0"}, timeout=30)
        response.raise_for_status()
        if not _official(response.url):
            raise ValueError(f"Unexpected planning inventory redirect: {response.url}")
        rows = parse_projects(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
