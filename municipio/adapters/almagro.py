"""Almagro notice-board reader and official planning document inventory."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_SOURCE = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf"
MUNICIPAL_ARCHIVE = "https://www.almagro.es/transparencia/index.php/anuncio"
PLANNING_SOURCE = "https://www.almagro.es/urbanismo/index.html"
USER_AGENT = "homes-municipio-almagro/1.0"
DATE_PATTERNS = (
    (re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b"), "%d/%m/%Y"),
    (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), "%Y-%m-%d"),
)


class BoardReadError(RuntimeError):
    """The official board could not be read as a public notice list."""


def _iso_date(value: str) -> str | None:
    from datetime import date, datetime

    for pattern, fmt in DATE_PATTERNS:
        match = pattern.search(value)
        if match:
            try:
                if fmt == "%d/%m/%Y":
                    day, month, year = (int(x) for x in match.groups())
                    return date(year, month, day).isoformat()
                year, month, day = (int(x) for x in match.groups())
                return date(year, month, day).isoformat()
            except ValueError:
                return None
    for fmt in ("%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    spanish_months = {
        "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
        "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
        "noviembre": 11, "diciembre": 12,
    }
    match = re.search(r"\b(\d{1,2})\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)\s+(\d{4})\b", value)
    if match:
        day, month, year = match.groups()
        month_number = spanish_months.get(unicodedata.normalize("NFKD", month.lower()).encode("ascii", "ignore").decode())
        if month_number:
            try:
                return date(int(year), month_number, int(day)).isoformat()
            except ValueError:
                return None
    return None


def parse_board_page(page: str, page_url: str) -> tuple[list[dict], list[str], bool]:
    """Parse one HTML list page, its exposed next-page links, and empty marker."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    tables = soup.select("table#j_id20\\:tabla_publicaciones")
    # Compact, accessible fallback layout used by deterministic parser fixtures.
    tables.extend(soup.select("table.public-notices"))
    for table in tables:
        headers = [th.get_text(" ", strip=True).lower() for th in table.select("thead th")]
        for tr in table.select("tbody tr"):
            cells = tr.find_all(["td", "th"], recursive=False)
            values = [cell.get_text(" ", strip=True) for cell in cells]
            if not any(values):
                continue
            links = []
            attachment = None
            for anchor in tr.select("a[href]"):
                target = urljoin(page_url, anchor["href"])
                if urlparse(target).scheme in {"http", "https"}:
                    links.append({"titulo": anchor.get_text(" ", strip=True), "url": target})
                # This eTablón exposes PDF downloads as an official JSF POST
                # action; retain the published filename and its official page.
                onclick = anchor.get("onclick", "")
                match = re.search(r"nombreArchivo['\"]\s*:\s*['\"]([^'\"]+\.pdf)", onclick, re.I)
                if match:
                    attachment = {"nombre": match.group(1), "url": page_url}
            title = next((x["titulo"] for x in links if x["titulo"]), "") or values[0]
            if not title:
                continue
            detail_url = next((x["url"] for x in links), page_url)
            fields = {}
            for index, value in enumerate(values):
                label = headers[index] if index < len(headers) else ""
                normalized = re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", label.lower()).encode("ascii", "ignore").decode())
                if normalized:
                    fields[label] = value
                if normalized == "categoría" or normalized == "categoria":
                    fields["categoria"] = value
                elif normalized == "descripción" or normalized == "descripcion":
                    fields["descripcion"] = value
                elif normalized == "origen":
                    fields["origen_publicado"] = value
                if "fecha" in normalized or normalized == "vigencia":
                    parts = re.split(r"\s*→\s*", value)
                    start_date = _iso_date(parts[0]) if parts else None
                    end_date = _iso_date(parts[1]) if len(parts) > 1 else None
                    if start_date:
                        fields["fecha_publicacion"] = start_date
                    if end_date:
                        fields["fecha_fin"] = end_date
            identity = detail_url if detail_url != page_url else "|".join((title, *values))
            stable_id = "almagro-edict-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
            row = {
                "id": stable_id,
                "fuente_original": "etablon_dipucr_almagro",
                "url": detail_url,
                "source_url": page_url,
                "titulo": title,
                "adjuntos": ([{**attachment, "metodo": "POST"}] if attachment else links),
                **fields,
            }
            filename = re.search(r"nombreArchivo['\"]\s*:\s*['\"]([^'\"]+\.pdf)", str(tr), re.I)
            if filename:
                row["archivo"] = filename.group(1)
            # Preserve the source's remaining visible columns without inventing fields.
            if values:
                row["columnas"] = {headers[i] if i < len(headers) and headers[i] else f"columna_{i + 1}": value
                                   for i, value in enumerate(values) if value}
            records.setdefault(stable_id, row)
    next_links = []
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True).lower()
        rel = " ".join(anchor.get("rel", [])).lower()
        if label in {"siguiente", "next", "›", ">", "»"} or "next" in rel:
            target = urljoin(page_url, anchor["href"])
            if urlparse(target).scheme in {"http", "https"}:
                next_links.append(target)
    text = soup.get_text(" ", strip=True).lower()
    empty = any(marker in text for marker in ("no existen edictos", "no hay edictos", "sin resultados", "no se han encontrado"))
    return list(records.values()), list(dict.fromkeys(next_links)), empty


def parse_municipal_archive_page(page: str, page_url: str) -> tuple[list[dict], list[str]]:
    """Parse all announcements and attachment links from one municipal archive page."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for article in soup.select("article.item-page"):
        heading = article.select_one("header h3 a[href]")
        if not heading:
            continue
        title = heading.get_text(" ", strip=True)
        article_url = urljoin(page_url, heading["href"])
        if urlparse(article_url).hostname != "www.almagro.es":
            continue
        published_text = article.select_one(".published")
        published_date = _iso_date(published_text.get_text(" ", strip=True) if published_text else "")
        excluded = {article_url, ""}
        attachments = []
        for anchor in article.select("a[href]"):
            href = anchor.get("href", "")
            target = urljoin(page_url, href)
            text = anchor.get_text(" ", strip=True)
            if target in excluded or "mailto" in target or "component/mailto" in target:
                continue
            if "print=1" in target or "tmpl=component" in target:
                continue
            if urlparse(target).hostname != "www.almagro.es":
                continue
            if target.rstrip("/") == article_url.rstrip("/"):
                continue
            attachments.append({"titulo": text, "url": target})
        unique_attachments = {item["url"]: item for item in attachments}
        stable_id = "almagro-web-anuncio-" + hashlib.sha256(article_url.encode("utf-8")).hexdigest()[:20]
        records.setdefault(stable_id, {
            "id": stable_id, "fuente_original": "web_municipal_anuncios", "url": article_url,
            "source_url": page_url, "titulo": title, "fecha_publicacion": published_date,
            "categoria": "Anuncio", "adjuntos": list(unique_attachments.values()),
        })
    next_pages = []
    for anchor in soup.select(".pagination-next a[href], .pagination-end a[href]"):
        target = urljoin(page_url, anchor["href"])
        if urlparse(target).hostname == "www.almagro.es" and urlparse(target).path == urlparse(MUNICIPAL_ARCHIVE).path:
            next_pages.append(target)
    return list(records.values()), list(dict.fromkeys(next_pages))


def crawl_municipal_archive(fetch: Callable[[str], str], *, max_pages: int = 100) -> tuple[list[dict], int, bool]:
    queue = [MUNICIPAL_ARCHIVE]
    seen: set[str] = set()
    records: dict[str, dict] = {}
    truncated = False
    while queue and len(seen) < max_pages:
        current = queue.pop(0)
        if current in seen:
            truncated = True
            continue
        seen.add(current)
        try:
            body = fetch(current)
        except Exception:
            truncated = True
            break
        page_rows, next_pages = parse_municipal_archive_page(body, current)
        if not page_rows:
            truncated = True
        for row in page_rows:
            records.setdefault(row["id"], row)
        queue.extend(url for url in next_pages if url not in seen and url not in queue)
    if queue:
        truncated = True
    return list(records.values()), len(seen), truncated


def deduplicate_union(rows: list[dict]) -> list[dict]:
    unique: dict[str, dict] = {}
    source_identity: dict[tuple[str, str, str], str] = {}
    for row in rows:
        title = re.sub(r"\s+", " ", str(row.get("titulo") or "").casefold()).strip()
        date = str(row.get("fecha_publicacion") or "")
        source = str(row.get("fuente_original") or row.get("fuente") or "")
        cross_source = (title, date, source)
        prior_identity = next((identity for (prior_title, prior_date, prior_source), identity in source_identity.items()
                               if len(title) > 4 and title not in {"anuncio", "aviso", "bando"}
                               and title == prior_title and date == prior_date and source != prior_source), None)
        identity = prior_identity or str(row.get("id"))
        prior = unique.get(identity)
        if prior is None:
            unique[identity] = row
            source_identity[cross_source] = identity
        else:
            source_identity[cross_source] = identity
            attachments = {item.get("url"): item for item in prior.get("adjuntos", [])}
            attachments.update({item.get("url"): item for item in row.get("adjuntos", [])})
            prior["adjuntos"] = list(attachments.values())
    return list(unique.values())


def crawl_board(board_url: str, fetch: Callable[[str], str], *, max_pages: int = 100) -> BoardResult:
    """Read exposed pages; preserve recovered rows and flag pagination gaps."""
    queue = [board_url]
    seen: set[str] = set()
    rows: dict[str, dict] = {}
    truncated = False
    while queue and len(seen) < max_pages:
        current = queue.pop(0)
        if current in seen:
            truncated = True
            continue
        seen.add(current)
        try:
            body = fetch(current)
        except Exception as exc:
            if not rows:
                raise BoardReadError(f"{current}: {type(exc).__name__}: {exc}") from exc
            truncated = True
            break
        page_rows, next_links, empty = parse_board_page(body, current)
        if not page_rows and not empty and len(seen) == 1:
            raise BoardReadError(f"{current}: respuesta sin avisos ni confirmación de tablón vacío")
        for row in page_rows:
            rows.setdefault(row["id"], row)
        queue.extend(link for link in next_links if link not in seen and link not in queue)
    if queue:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, len(seen) - 1), truncated=truncated)


def _rich_page_number(page: str, current_page: int) -> int | None:
    soup = BeautifulSoup(page, "html.parser")
    pager = soup.select_one("#j_id20\\:scroll_table, table.rich-dtascroller-table")
    if not pager:
        return None
    numbers = []
    for cell in pager.select("td[onclick]"):
        match = re.search(r"['\"]page['\"]\s*:\s*['\"](\d+)['\"]", cell.get("onclick", ""))
        if match and int(match.group(1)) > current_page:
            numbers.append(int(match.group(1)))
    if numbers:
        return min(numbers)
    for cell in pager.select("td[onclick]"):
        if re.search(r"['\"]page['\"]\s*:\s*['\"]next['\"]", cell.get("onclick", "")):
            return current_page + 1
    return None


def crawl_rich_board(board_url: str, first_page: str, post_page: Callable[[str, int], str], *, max_pages: int = 100) -> BoardResult:
    """Follow the eTablón RichFaces page control through its public JSF postback."""
    records: dict[str, dict] = {}
    html_page = first_page
    current_page = 1
    pages = 0
    truncated = False
    while True:
        page_rows, _, empty = parse_board_page(html_page, board_url)
        if not page_rows and not empty:
            if pages == 0:
                raise BoardReadError(f"{board_url}: respuesta sin avisos ni confirmación de tablón vacío")
            truncated = True
            break
        for row in page_rows:
            records.setdefault(row["id"], row)
        pages += 1
        next_page = _rich_page_number(html_page, current_page)
        if next_page is None:
            break
        if pages >= max_pages:
            truncated = True
            break
        try:
            html_page = post_page(html_page, next_page)
        except Exception:
            truncated = True
            break
        current_page = next_page
    return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages - 1), truncated=truncated)


def parse_planning_inventory(page: str, source_url: str = PLANNING_SOURCE) -> list[dict]:
    """Extract named municipal planning documents from the official urbanismo page."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(source_url, anchor["href"])
        if not title or urlparse(target).hostname != "www.almagro.es":
            continue
        if not re.search(r"planeamiento|plan general|modificaci[oó]n puntual|normas subsidiarias|suelo r[uú]stico|cat[aá]logo de elementos", title, re.I):
            continue
        key = "almagro-plan-" + hashlib.sha256(target.split("#", 1)[0].encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key, "municipio": "Almagro", "codigo_ine": "13013", "titulo": title,
            "tipo": "planeamiento_urbanistico", "url": target, "inventory_url": source_url,
            "source": "ayuntamiento", "origen": "inventario_planeamiento",
            "publication_ready": False, "geometry_status": "unavailable",
        })
    if not records:
        raise ValueError("La página oficial de Urbanismo no expone enlaces de planeamiento reconocibles")
    return list(records.values())


class AlmagroAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        response = session.get(board_url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        page_title = soup.title.get_text(" ", strip=True) if soup.title else ""
        if "Error - Cant instantiate" in page_title or "Almagro" not in soup.get_text(" ", strip=True):
            raise BoardReadError(f"{board_url}: no es el tablón público de Almagro ({page_title or 'identidad no verificada'})")
        if not soup.select_one("table#j_id20\\:tabla_publicaciones"):
            raise BoardReadError(f"{board_url}: no se encuentra el listado de publicaciones")

        capture_page = response.text
        records: list[dict] = []
        truncated = False

        # The official "Ver Histórico" control is a JSF postback, not a link.
        history = soup.select_one("a.enlace_historico[onclick]")
        form = soup.select_one("form#j_id20")
        if history and form:
            data = {field.get("name"): field.get("value", "") for field in form.select("input[type=hidden][name]")}
            data["j_id20:j_id47"] = "j_id20:j_id47"
            archived = session.post(response.url, data=data, timeout=30, headers={"User-Agent": USER_AGENT})
            if archived.ok and "Error - Cant instantiate" not in archived.text:
                archive_rows, _, archive_empty = parse_board_page(archived.text, archived.url)
                if archive_rows:
                    initial_rows, _, _ = parse_board_page(response.text, response.url)
                    current_ids = {row["id"] for row in initial_rows}
                    # The action returned only the same active rows. The site
                    # offers history, but this response did not establish that
                    # historical records were actually loaded.
                    if {row["id"] for row in archive_rows} <= current_ids:
                        truncated = True
                    else:
                        records = archive_rows
                    capture_page = archived.text
                elif not archive_empty:
                    truncated = True
            else:
                truncated = True
        else:
            truncated = True

        def post_page(current_html: str, page_number: int) -> str:
            current_soup = BeautifulSoup(current_html, "html.parser")
            form = current_soup.select_one("form#j_id20")
            if not form:
                raise BoardReadError("eTablón no expone formulario JSF para paginar")
            data = {field.get("name"): field.get("value", "") for field in form.select("input[type=hidden][name]")}
            data.update({"j_id20:scroll": str(page_number), "ajaxSingle": "j_id20:scroll", "AJAX:EVENTS_COUNT": "1"})
            action = re.search(r"actionUrl':'([^']+)'", current_html)
            if not action:
                raise BoardReadError("eTablón no expone el destino RichFaces del paginador")
            target = urljoin(response.url, action.group(1))
            result = session.post(target, data=data, timeout=30, headers={
                "User-Agent": USER_AGENT, "Faces-Request": "partial/ajax",
                "X-Requested-With": "XMLHttpRequest", "Referer": response.url,
            })
            result.raise_for_status()
            if not BeautifulSoup(result.text, "html.parser").select_one("table#j_id20\\:tabla_publicaciones"):
                raise BoardReadError("postback eTablón sin el listado de publicaciones")
            return result.text

        board_result = crawl_rich_board(board_url, capture_page, post_page)
        records_by_id = {row["id"]: row for row in records}
        records_by_id.update({row["id"]: row for row in board_result.anuncios})
        records = list(records_by_id.values())
        truncated = truncated or board_result.truncated
        # The municipal transparency site publishes a separate, paginated
        # archive of announcements. Capture every linked page without category
        # or date filters and union it with the dedicated eTablón.
        def fetch_archive(url: str) -> str:
            page_response = session.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
            page_response.raise_for_status()
            if urlparse(page_response.url).hostname != "www.almagro.es":
                raise BoardReadError(f"redirección fuera del host municipal: {page_response.url}")
            return page_response.text

        archive_rows, archive_pages, archive_truncated = crawl_municipal_archive(fetch_archive)
        records = deduplicate_union([*records, *archive_rows])
        truncated = truncated or archive_truncated
        return BoardResult(board_url=board_url, anuncios=records, clicks=board_result.clicks + (1 if history else 0) + max(0, archive_pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_SOURCE, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_planning_inventory(response.text, response.url)
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
