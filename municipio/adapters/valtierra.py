"""Public Valtierra notice board and its official municipal archive."""
from __future__ import annotations

import hashlib
import html
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sedeelectronica.valtierra.es/tablondeanuncios/default.aspx"
ARCHIVE_URL = BOARD_URL + "?pub=false"
WORDPRESS_URL = "https://www.valtierra.es/actualidad/tablon/"
WORDPRESS_OLD_URL = "https://www.valtierra.es/actualidad/tablon-2/"
USER_AGENT = "homes-municipio-valtierra/1.0"
DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s*[-–]\s*(\d{1,2})/(\d{1,2})/(\d{4}))?")
ANNOUNCEMENT_ID = re.compile(r"(?:^|&)id=(\d+)(?:&|$)")
MAX_ARCHIVE_PAGES = 100


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _clean(value: str) -> str:
    return " ".join(html.unescape(value).split())


class _Rows(HTMLParser):
    """Extract announcement rows without depending on generated row indexes."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.row_depth = 0
        self.in_row = False
        self.row: dict[str, Any] | None = None
        self.rows: list[dict[str, Any]] = []
        self.in_link = False
        self.link_text: list[str] = []
        self.in_span = False
        self.span_text: list[str] = []
        self.current_cell = 0
        self.title_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "tbody":
            self.depth += 1
        if tag == "tr" and self.depth:
            self.in_row = True
            self.row_depth = 1
            self.row = {"url": None, "title": "", "date_text": ""}
            self.current_cell = 0
            self.title_text = []
        elif self.in_row and tag == "tr":
            self.row_depth += 1
        if not self.in_row:
            return
        if tag == "td":
            self.current_cell += 1
        if tag == "a":
            href = html.unescape(attrs_dict.get("href") or "")
            match = ANNOUNCEMENT_ID.search(urlparse(href).query)
            if match:
                self.row["url"] = href
                self.in_link = True
                self.link_text = []
        if tag == "img" and self.row is not None and attrs_dict.get("alt"):
            self.row["image_title"] = attrs_dict["alt"]
        if tag == "span" and "lblFecha" in (attrs_dict.get("id") or ""):
            self.in_span = True
            self.span_text = []

    def handle_data(self, data: str) -> None:
        if self.in_link:
            self.link_text.append(data)
        if self.in_span:
            self.span_text.append(data)
        if self.in_row and self.current_cell >= 3:
            self.title_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.in_link:
            self.row["link_title"] = _clean(" ".join(self.link_text))
            self.in_link = False
        if tag == "span" and self.in_span:
            self.row["date_text"] = _clean(" ".join(self.span_text))
            self.in_span = False
        if tag == "tr" and self.in_row:
            self.row_depth -= 1
            if self.row_depth == 0:
                if self.row.get("url"):
                    self.row["title"] = _clean(" ".join(self.title_text)) or self.row.get("image_title") or self.row.get("link_title") or ""
                    self.rows.append(self.row)
                self.in_row = False
                self.row = None
        if tag == "tbody" and self.depth:
            self.depth -= 1


def _parse_listing(page: str, source_url: str) -> list[dict[str, Any]]:
    parser = _Rows()
    parser.feed(page)
    records = []
    for row in parser.rows:
        match = ANNOUNCEMENT_ID.search(urlparse(row["url"]).query)
        if not match or not row["title"]:
            continue
        dates = DATE_RANGE.search(row["date_text"])
        start = _iso(*dates.group(1, 2, 3)) if dates else None
        end = _iso(*dates.group(4, 5, 6)) if dates and dates.group(4) else None
        records.append({
            "id": f"valtierra-sedipualba-{match.group(1)}",
            "fuente": "sedipualba",
            "documento_id": match.group(1),
            "url": row["url"],
            "url_fuente": source_url,
            "titulo": row["title"],
            "fecha_publicacion": start,
            "fecha_fin": end,
            "fecha_texto": row["date_text"],
        })
    return records


def _form_state(page: str) -> dict[str, str]:
    soup = BeautifulSoup(page, "html.parser")
    form = soup.find("form", id="aspnetForm")
    result: dict[str, str] = {}
    if not form:
        return result
    for field in form.select('input[type="hidden"][name]'):
        result[field.get("name")] = field.get("value", "")
    return result


def _page_choices(page: str) -> list[str]:
    soup = BeautifulSoup(page, "html.parser")
    select = soup.find("select", id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios")
    if not select:
        return []
    return [option.get("value", "") for option in select.select("option")]


def _selected_page(page: str) -> str | None:
    values = _page_choices(page)
    if not values:
        return None
    soup = BeautifulSoup(page, "html.parser")
    select = soup.find("select", id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios")
    selected = select.select_one("option[selected]") if select else None
    return selected.get("value") if selected else values[0]


def _details(page: str, listing: dict[str, Any], detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one("#leer")
    if content is None:
        raise ValueError(f"Respuesta de detalle no reconocida: {detail_url}")
    title = content.find("h2")
    if title:
        listing["titulo"] = title.get_text(" ", strip=True)
    code = content.find(id=re.compile(r"lblCodigo$"))
    if code:
        listing["codigo_anuncio"] = code.get_text(" ", strip=True)
    dates = content.select_one(".fechas-exposicion")
    if dates:
        listing["fecha_exposicion_texto"] = dates.get_text(" ", strip=True)
    description = content.find("div", style=re.compile(r"background-color:\s*#FFFFFF", re.I))
    if description:
        text = description.get_text(" ", strip=True)
        if text:
            listing["descripcion"] = text
    attachments = []
    for block in content.select(".adjunto"):
        link = block.select_one("a[href]")
        label = block.select_one(".adjunto-titulo")
        href = urljoin(detail_url, link.get("href")) if link else block.get("data-clickable-url")
        if href:
            attachments.append({"titulo": label.get_text(" ", strip=True) if label else "", "url": href})
    listing["adjuntos"] = attachments
    # Keep any source-visible metadata labels without inferring their meaning.
    for label in content.select("dt, .campo-etiqueta, .etiqueta"):
        key = label.get_text(" ", strip=True).rstrip(":")
        value = label.find_next_sibling()
        if key and value:
            listing.setdefault("metadatos", {})[key] = value.get_text(" ", strip=True)
    return listing


def _wp_notices(page: str, source_url: str = WORDPRESS_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    # WordPress has unrelated layout/navigation tables. Select its largest
    # two-column attachment table, which is the municipality's published board.
    tables = [t for t in soup.find_all("table") if t.select("a[href*='/wp-content/uploads/']")]
    table = max(tables, key=lambda t: len(t.find_all("tr")), default=None)
    if table is None:
        raise ValueError("El tablón histórico municipal no contiene su tabla de anuncios")
    records: dict[str, dict[str, Any]] = {}
    for row in table.find_all("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 1:
            continue
        main = cells[0].find("a", href=True)
        title = main.get_text(" ", strip=True) if main else cells[0].get_text(" ", strip=True)
        if not title:
            continue
        links = []
        if len(cells) > 1:
            for anchor in cells[1].select("a[href]"):
                links.append({"titulo": anchor.get_text(" ", strip=True), "url": urljoin(source_url, html.unescape(anchor["href"]))})
        # The municipal archive usually places the notice title in plain text
        # in column one and its documents in column two. Some rows link the
        # notice itself from column one.
        for anchor in cells[0].select("a[href]"):
            links.append({"titulo": anchor.get_text(" ", strip=True), "url": urljoin(source_url, html.unescape(anchor["href"]))})
        link_identity = "|".join(sorted(link["url"] for link in links))
        identity = (urljoin(source_url, html.unescape(main["href"])) if main else title) + "|" + link_identity
        key = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        records.setdefault(key, {
            "id": f"valtierra-web-{key}",
            "fuente": "web_municipal_tablon_historico",
            "url": urljoin(source_url, html.unescape(main["href"])) if main else source_url,
            "url_fuente": source_url,
            "titulo": title,
            "fecha_publicacion": None,
            "adjuntos": links,
        })
    return list(records.values())


def _deduplicate_sources(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge an exact legacy mirror row only when its matching board item is unambiguous."""
    board_by_title: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        if record["id"].startswith("valtierra-sedipualba-"):
            board_by_title.setdefault(_clean(record.get("titulo", "")).casefold(), []).append(record)
    keep = []
    mirror_by_attachments: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    for record in records:
        if record["id"].startswith("valtierra-web-"):
            urls = tuple(sorted({item.get("url", "") for item in record.get("adjuntos", []) if item.get("url")}))
            if urls:
                mirror_by_attachments.setdefault(urls, []).append(record)
    for record in records:
        if not record["id"].startswith("valtierra-web-"):
            keep.append(record)
            continue
        urls = tuple(sorted({item.get("url", "") for item in record.get("adjuntos", []) if item.get("url")}))
        mirror_matches = mirror_by_attachments.get(urls, []) if urls else []
        if len(mirror_matches) == 2:
            target = next((candidate for candidate in mirror_matches if candidate["url_fuente"] == WORDPRESS_URL), None)
            if target is not None and record is not target:
                target.setdefault("fuentes_adicionales", []).append({"url_fuente": record["url_fuente"], "url": record["url"]})
                continue
        matches = board_by_title.get(_clean(record.get("titulo", "")).casefold(), [])
        if len(matches) != 1:
            keep.append(record)
            continue
        target = matches[0]
        target.setdefault("fuentes_adicionales", []).append({"url_fuente": record["url_fuente"], "url": record["url"]})
        known = {attachment.get("url") for attachment in target.get("adjuntos", [])}
        target.setdefault("adjuntos", []).extend(
            attachment for attachment in record.get("adjuntos", []) if attachment.get("url") not in known
        )
    return keep


class ValtierraAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads the electronic board (current and archive) and official old mirror."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://sedeelectronica.valtierra.es")
        self.fetch = (config or {}).get("fetch") or self._fetch
        self.delay_s = float((config or {}).get("request_delay_s") or 0.1)
        evidence_dir = (config or {}).get("source_evidence_dir")
        self.evidence_dir = Path(evidence_dir) if evidence_dir else None

    def _remember(self, name: str, page: str) -> None:
        if self.evidence_dir is None:
            return
        safe = re.sub(r"[^a-zA-Z0-9._-]+", "_", name)[:100]
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        (self.evidence_dir / f"{safe}.html").write_text(page, encoding="utf-8")

    def _fetch(self, request: urllib.request.Request) -> str:
        with urllib.request.urlopen(request, timeout=40) as response:
            raw = response.read(4_000_001)
            if len(raw) > 4_000_000:
                raise ValueError(f"Respuesta demasiado grande: {request.full_url}")
            return raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

    def _read_archive_pages(self) -> tuple[list[dict[str, Any]], int, bool]:
        archive = self.fetch(urllib.request.Request(ARCHIVE_URL, headers={"User-Agent": USER_AGENT}))
        self._remember("archive-page-1", archive)
        choices = _page_choices(archive)
        if not choices:
            raise ValueError("El archivo de anuncios no expone el selector de páginas esperado")
        if len(choices) > MAX_ARCHIVE_PAGES:
            choices = choices[:MAX_ARCHIVE_PAGES]
            truncated = True
        else:
            truncated = False
        records = _parse_listing(archive, ARCHIVE_URL)
        clicks = 0
        visited = {_selected_page(archive)}
        current_page = archive
        for page_value in choices:
            if page_value in visited:
                continue
            state = _form_state(current_page)
            if not state.get("__VIEWSTATE"):
                return records, clicks, True
            state["__EVENTTARGET"] = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
            state["__EVENTARGUMENT"] = ""
            state["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] = page_value
            state["ctl00$ctl00$cphM$cph$ddlArea"] = ""
            state["ctl00$ctl00$cphM$cph$txtBuscar"] = ""
            body = urllib.parse.urlencode(state).encode("utf-8")
            request = urllib.request.Request(
                ARCHIVE_URL,
                data=body,
                headers={"User-Agent": USER_AGENT, "Content-Type": "application/x-www-form-urlencoded"},
            )
            time.sleep(self.delay_s)
            try:
                current_page = self.fetch(request)
            except (OSError, urllib.error.URLError, TimeoutError):
                return records, clicks, True
            clicks += 1
            selected = _selected_page(current_page)
            if selected != page_value or not _page_choices(current_page):
                return records, clicks, True
            if selected in visited:
                return records, clicks, True
            visited.add(selected)
            self._remember(f"archive-page-{int(page_value) + 1}", current_page)
            records.extend(_parse_listing(current_page, ARCHIVE_URL))
        return records, clicks, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The query-free route is the current list. It exposes every current row.
        current_page = self.fetch(urllib.request.Request(BOARD_URL, headers={"User-Agent": USER_AGENT}))
        self._remember("current-board", current_page)
        if "tablondeanuncios" not in current_page.lower() or "repAnuncios_ctl" not in current_page:
            raise ValueError(f"Respuesta inesperada del tablón electrónico: {BOARD_URL}")
        records = _parse_listing(current_page, BOARD_URL)
        if not records:
            raise ValueError("El tablón electrónico devolvió una lista vacía no confirmada")

        archive, clicks, truncated = self._read_archive_pages()
        records.extend(archive)

        # The WordPress table is the municipality's own legacy notice board and
        # remains publicly offered as an archive; it is not the provincial gazette.
        try:
            wordpress = self.fetch(urllib.request.Request(WORDPRESS_URL, headers={"User-Agent": USER_AGENT}))
            self._remember("municipal-legacy-board", wordpress)
            records.extend(_wp_notices(wordpress))
        except Exception:
            truncated = True
        try:
            older_wordpress = self.fetch(urllib.request.Request(WORDPRESS_OLD_URL, headers={"User-Agent": USER_AGENT}))
            self._remember("municipal-legacy-board-2", older_wordpress)
            records.extend(_wp_notices(older_wordpress, WORDPRESS_OLD_URL))
        except Exception:
            truncated = True

        by_id: dict[str, dict[str, Any]] = {}
        for record in records:
            by_id.setdefault(record["id"], record)
        unique_records = _deduplicate_sources(list(by_id.values()))

        detail_failures = False
        for record in unique_records:
            if record["fuente"] != "sedipualba":
                continue
            try:
                time.sleep(self.delay_s)
                page = self.fetch(urllib.request.Request(record["url"], headers={"User-Agent": USER_AGENT}))
                self._remember(f"notice-{record['documento_id']}", page)
                _details(page, record, record["url"])
            except Exception:
                detail_failures = True
        return BoardResult(
            board_url=board_url,
            anuncios=unique_records,
            clicks=clicks,
            truncated=truncated or detail_failures,
        )

    def backfill_licencias(self, out_jsonl):
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning inventory"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
