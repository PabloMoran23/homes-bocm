"""Readers for Irurtzun's official notice board and its official mirror."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse, urlunparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SEDE = "https://sedeelectronica.irurtzun.eus/tablondeanuncios/default.aspx"
ANIMSA = "https://irurtzun.animsa.es/anuncios/"
SEDE_RSS = "https://sedeelectronica.irurtzun.eus/tablondeanuncios/tablon_rss.aspx"
ANIMSA_RSS = "https://irurtzun.animsa.es/anuncios/feed/"
USER_AGENT = "homes-municipio-irurtzun/1.0 (public municipal notice capture)"
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_DASH_DATE = re.compile(r"(?<!\d)(\d{1,2})-(\d{1,2})-(\d{4})(?!\d)")
_SEDE_ID = re.compile(r"[?&]id=(\d+)", re.I)


def _iso_dmy(text: str | None, pattern: re.Pattern[str] = _DMY) -> str | None:
    match = pattern.search(text or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _clean(text: str) -> str:
    return " ".join((text or "").split())


def _title_aliases(title: str) -> set[str]:
    parts = [title, *re.split(r"[/|–—]", title)]
    return {re.sub(r"\W+", " ", part.casefold()).strip() for part in parts
            if re.sub(r"\W+", " ", part.casefold()).strip()}


def _form_values(soup: BeautifulSoup) -> dict[str, str]:
    values = {e["name"]: e.get("value", "") for e in soup.select("input[name]")}
    for select in soup.select("select[name]"):
        selected = select.select_one("option[selected]") or select.select_one("option")
        if selected:
            values[select["name"]] = selected.get("value", "")
    for textarea in soup.select("textarea[name]"):
        values[textarea["name"]] = textarea.get_text()
    return values


def _archive_rows(soup: BeautifulSoup, categoria: str | None = None) -> list[dict[str, Any]]:
    rows = []
    table = soup.select_one("table.gridview") or soup.select_one("table")
    if not table:
        return rows
    for tr in table.select("tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 2:
            continue
        a = tr.select_one('a[href*="anuncio.aspx?id="]')
        if not a:
            continue
        href = urljoin(SEDE, a["href"])
        found = _SEDE_ID.search(href)
        if not found:
            continue
        date_cell = cells[1] if len(cells) > 2 else cells[0]
        dates = list(_DMY.finditer(date_cell.get_text(" ", strip=True)))
        title_cell = cells[-1]
        title = _clean(title_cell.get("title") or title_cell.get_text(" ", strip=True))
        if not title:
            image = title_cell.select_one("img[alt]")
            title = _clean(image.get("alt", "")) if image else ""
        rows.append({
            "id": f"irurtzun-sedipualba-{found.group(1)}",
            "fuente": "sedipualba",
            "documento_id": found.group(1),
            "url": href,
            "titulo": title,
            "fecha_publicacion": _iso_dmy(dates[0].group(0)) if dates else None,
            "fecha_fin": _iso_dmy(dates[1].group(0)) if len(dates) > 1 else None,
            "categoria": categoria,
            "expediente": found.group(1),
            "procedimiento": None,
        })
    return rows


def parse_sedipualba_detail(html: str, record: dict[str, Any], page_url: str | None = None) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.select_one("#contenido h2") or soup.select_one("h2")
    if heading:
        record["titulo"] = _clean(heading.get_text(" ", strip=True)) or record.get("titulo")
    body = soup.select_one("#contenido") or soup.select_one(".contenido") or soup.body
    text = _clean(body.get_text(" ", strip=True) if body else "")
    if text:
        record["descripcion"] = text
    stamp = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if stamp:
        record["fecha_publicacion"] = _iso_dmy(stamp.group(1))
    if page_url:
        record["url"] = page_url
    attachments = []
    for a in soup.select('a[href*="documento.aspx"]'):
        url = urljoin(record["url"], a["href"])
        label = _clean(a.get_text(" ", strip=True))
        if not any(item["url"] == url for item in attachments):
            attachments.append({"titulo": label or None, "url": url})
    if attachments:
        record["adjuntos"] = attachments
    return record


def parse_animsa_archive(html: str, page_url: str = ANIMSA) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for heading in soup.select("h3"):
        block = heading.find_parent(class_="col-xs-12")
        if not block:
            continue
        links = [a for a in block.select('a[href*="/anuncios/"]')
                 if "/anuncios-type/" not in a["href"] and "/anuncios/page/" not in a["href"]]
        if not links:
            continue
        link = links[0]
        url = urljoin(page_url, link["href"])
        title = _clean(heading.get_text(" ", strip=True))
        date_text = _clean(block.get_text(" ", strip=True))
        category_link = block.select_one('a[href*="/anuncios-type/"]')
        published = _iso_dmy(date_text, _DASH_DATE)
        row_id = "irurtzun-animsa-" + hashlib.sha256(url.encode()).hexdigest()[:20]
        rows[url] = {
            "id": row_id, "fuente": "animsa", "documento_id": url.rstrip("/").rsplit("/", 1)[-1],
            "url": url, "titulo": title, "fecha_publicacion": published,
            "fecha_fin": None, "categoria": _clean(category_link.get_text(" ", strip=True)) if category_link else None,
            "expediente": None, "procedimiento": None,
        }
    next_pages = []
    for a in soup.select('a[href*="/anuncios/page/"]'):
        href = urljoin(page_url, a["href"])
        label = _clean(a.get_text(" ", strip=True)).casefold()
        is_next = label in {"siguiente", "next", "hurrengoa"} or a.get("rel") == ["next"]
        # Ignore language switch links and previous-page links. The Spanish
        # archive has one forward link per page and includes all notice posts.
        if is_next and urlparse(href).path.startswith("/anuncios/page/") and re.search(r"/anuncios/page/\d+/?$", urlparse(href).path):
            next_pages.append(href)
    return list(rows.values()), next_pages


def parse_animsa_detail(html: str, record: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one(".contenido.content") or soup.select_one(".single-post") or soup.select_one("main") or soup.body
    if not main:
        return record
    text = _clean(main.get_text(" ", strip=True))
    if text:
        record["descripcion"] = text
    # Detail pages sometimes carry a more precise heading and an explicit date.
    heading = main.select_one("h1, h2, h3")
    if heading:
        record["titulo"] = _clean(heading.get_text(" ", strip=True)) or record.get("titulo")
    attachments = []
    for a in main.select("a[href]"):
        href = urljoin(record["url"], a["href"])
        if urlparse(href).scheme in {"http", "https"} and href != record["url"]:
            attachments.append({"titulo": _clean(a.get_text(" ", strip=True)) or None, "url": href})
    if attachments:
        record["adjuntos"] = attachments
    return record


def parse_rss(xml: str, source: str) -> list[dict[str, Any]]:
    root = ElementTree.fromstring(xml)
    records: list[dict[str, Any]] = []
    for item in root.findall(".//item"):
        title = _clean(item.findtext("title") or "")
        link = _clean(item.findtext("link") or "")
        if not title or not link or urlparse(link).scheme not in {"http", "https"}:
            continue
        parsed = urlparse(link)
        canonical = urlunparse((parsed.scheme, parsed.netloc, parsed.path.rstrip("/") + "/", "", "", ""))
        pub_date = item.findtext("pubDate")
        try:
            published = parsedate_to_datetime(pub_date).date().isoformat() if pub_date else None
        except (TypeError, ValueError, OverflowError):
            published = None
        category = _clean(item.findtext("category") or "") or None
        if source == "sedipualba":
            found = _SEDE_ID.search(canonical)
            if not found:
                continue
            row_id = f"irurtzun-sedipualba-{found.group(1)}"
            doc_id = found.group(1)
        else:
            row_id = "irurtzun-animsa-" + hashlib.sha256(canonical.encode()).hexdigest()[:20]
            doc_id = canonical.rstrip("/").rsplit("/", 1)[-1]
        description = item.findtext("description")
        records.append({
            "id": row_id, "fuente": source, "plataforma": source,
            "documento_id": doc_id, "url": canonical, "titulo": title,
            "fecha_publicacion": published, "fecha_fin": None,
            "categoria": category, "expediente": doc_id if source == "sedipualba" else None,
            "procedimiento": None,
            "descripcion": _clean(BeautifulSoup(description or "", "html.parser").get_text(" ", strip=True)) or None,
        })
    return records


class IrurtzunAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.irurtzun.eus")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.evidence_dir = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        self._visited = 0
        self._truncated = False

    def _save(self, filename: str, content: str) -> None:
        if self.evidence_dir:
            self.evidence_dir.mkdir(parents=True, exist_ok=True)
            (self.evidence_dir / filename).write_text(content, encoding="utf-8")

    def _get(self, url: str, evidence_name: str) -> str:
        response = self.session.get(url, timeout=35)
        response.raise_for_status()
        body = response.text
        self._visited += 1
        self._save(evidence_name, body)
        return body

    def _post_search(self, url: str, soup: BeautifulSoup, year: str, area: str) -> BeautifulSoup:
        form = soup.find("form")
        action = urljoin(url, form.get("action") or url) if form else url
        data = _form_values(soup)
        data["ctl00$ctl00$cphM$cph$ddlAño"] = year
        data["ctl00$ctl00$cphM$cph$ddlArea"] = area
        data["ctl00$ctl00$cphM$cph$btnBuscar"] = "Buscar"
        response = self.session.post(action, data=data, headers={"Referer": url}, timeout=35)
        response.raise_for_status()
        self._visited += 1
        return BeautifulSoup(response.text, "html.parser")

    def _sedipualba(self) -> list[dict[str, Any]]:
        active_html = self._get(SEDE, "sedipualba-active.html")
        active_soup = BeautifulSoup(active_html, "html.parser")
        records = _archive_rows(active_soup)
        archive_url = SEDE + "?pub=false"
        archive_html = self._get(archive_url, "sedipualba-archive-index.html")
        archive_soup = BeautifulSoup(archive_html, "html.parser")
        area_select = archive_soup.select_one("#ctl00_ctl00_cphM_cph_ddlArea")
        year_select = archive_soup.select_one("#ctl00_ctl00_cphM_cph_ddlAño")
        areas = [(o.get("value", ""), _clean(o.get_text(" ", strip=True)))
                 for o in area_select.select("option") if o.get("value")]
        years = [(o.get("value", ""), _clean(o.get_text(" ", strip=True)))
                 for o in year_select.select("option") if o.get("value")]
        for year, _ in years:
            for area_value, category in areas:
                try:
                    result = self._post_search(archive_url, archive_soup, year, area_value)
                    pager = result.select_one("#ctl00_ctl00_cphM_cph_pnlPaginaAnuncios")
                    pager_text = _clean(pager.get_text(" ", strip=True) if pager else "")
                    pages = int(re.search(r"de\s+(\d+)", pager_text).group(1)) if re.search(r"de\s+(\d+)", pager_text) else 1
                    if pages > 1:
                        self._truncated = True
                    page_records = _archive_rows(result, category)
                    records.extend(page_records)
                    self._save(f"sedipualba-archive-{year}-{area_value}.html", str(result))
                except (requests.RequestException, ValueError):
                    self._truncated = True
        # Fetch public detail pages for descriptions, source categories, procedures and documents.
        by_id: dict[str, dict[str, Any]] = {}
        for row in records:
            existing = by_id.setdefault(row["id"], row)
            if not existing.get("categoria") and row.get("categoria"):
                existing["categoria"] = row["categoria"]
        out = list(by_id.values())
        for index, row in enumerate(out):
            try:
                detail_html = self._get(row["url"], f"sedipualba-detail-{row['documento_id']}.html")
                parse_sedipualba_detail(detail_html, row)
            except (requests.RequestException, ValueError):
                self._truncated = True
        return out

    def _animsa(self) -> list[dict[str, Any]]:
        queue = [ANIMSA]
        visited: set[str] = set()
        rows: dict[str, dict[str, Any]] = {}
        while queue and len(visited) < 100:
            url = queue.pop(0)
            if url in visited:
                self._truncated = True
                continue
            visited.add(url)
            try:
                html = self._get(url, f"animsa-page-{len(visited)}.html")
            except requests.RequestException:
                self._truncated = True
                continue
            page_rows, next_pages = parse_animsa_archive(html, url)
            for row in page_rows:
                rows.setdefault(row["url"], row)
            queue.extend(p for p in next_pages if p not in visited)
        if queue:
            self._truncated = True
        for row in rows.values():
            try:
                html = self._get(row["url"], "animsa-detail-" + hashlib.sha256(row["url"].encode()).hexdigest()[:16] + ".html")
                parse_animsa_detail(html, row)
            except requests.RequestException:
                self._truncated = True
        return list(rows.values())

    def _rss(self, url: str, source: str) -> list[dict[str, Any]]:
        try:
            body = self._get(url, f"{source}-rss.xml")
            return parse_rss(body, source)
        except (requests.RequestException, ElementTree.ParseError):
            self._truncated = True
            return []

    def read_anuncios(self, board_url: str) -> BoardResult:
        self._visited = 0
        self._truncated = False
        # board_url identifies the main municipal listing; its dedicated official
        # Sedipualba board, public archive and Animsa mirror form one union.
        if urlparse(board_url).hostname not in {"sedeelectronica.irurtzun.eus", "irurtzun.animsa.es"}:
            raise ValueError(f"Unexpected Irurtzun board host: {board_url}")
        sede_records = self._sedipualba()
        mirror_records = self._animsa()
        # Both published RSS endpoints are checked as official exposed lists;
        # their entries are unioned and deduplicated against the HTML archives.
        feed_records = self._rss(SEDE_RSS, "sedipualba") + self._rss(ANIMSA_RSS, "animsa")
        merged: dict[str, dict[str, Any]] = {}
        title_sources: dict[str, list[str]] = {}
        for row in sede_records + mirror_records + feed_records:
            # Match exact-title copies between official surfaces while keeping
            # repeated notices from the same platform as separate records.
            aliases = _title_aliases(row.get("titulo", ""))
            same_post = merged.get(row["id"])
            match_ids = list(dict.fromkeys(mid for alias in aliases for mid in title_sources.get(alias, [])))
            existing = same_post or next((merged[mid] for mid in match_ids
                                          if merged[mid].get("fuente") != row.get("fuente")), None)
            if existing is None:
                merged[row["id"]] = row
                for alias in aliases:
                    title_sources.setdefault(alias, []).append(row["id"])
                row["fuentes"] = [{
                    "nombre": row["fuente"], "url": row["url"],
                    "fecha_publicacion": row.get("fecha_publicacion"),
                    "fecha_fin": row.get("fecha_fin"), "categoria": row.get("categoria"),
                }]
            else:
                if same_post:
                    # RSS supplements the archive record without creating a duplicate.
                    if not existing.get("categoria") and row.get("categoria"):
                        existing["categoria"] = row["categoria"]
                    continue
                if any(source.get("url") == row.get("url") for source in existing.get("fuentes", [])):
                    continue
                existing.setdefault("fuentes", []).append({
                    "nombre": row["fuente"], "url": row["url"],
                    "fecha_publicacion": row.get("fecha_publicacion"),
                    "fecha_fin": row.get("fecha_fin"), "categoria": row.get("categoria"),
                })
                if row.get("descripcion") and len(row["descripcion"]) > len(existing.get("descripcion", "")):
                    existing["descripcion"] = row["descripcion"]
                existing["adjuntos"] = list({a["url"]: a for a in existing.get("adjuntos", []) + row.get("adjuntos", [])}.values())
        return BoardResult(board_url=board_url, anuncios=list(merged.values()),
                           clicks=self._visited, truncated=self._truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
