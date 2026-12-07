"""Lezuza notice board and official municipal planning inventory."""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD = "https://lezuza.sedipualba.es/tablondeanuncios/default.aspx"
RSS = "https://lezuza.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
ARCHIVE = BOARD + "?pub=false"
PLANNING_PAGE = "https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal/instrumento-planeamiento-municipal"
POM_DOCUMENT = "https://urbanismo.castillalamancha.es/sites/default/files/expedientes/CPUAB2010_03_16.pdf"
USER_AGENT = "homes-municipio-lezuza/1.0 (public municipal notice capture)"
DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(value: str | None) -> str | None:
    match = DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_listing(page: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], int]:
    """Parse one list page and return records and the advertised archive pages."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="/tablondeanuncios/anuncio.aspx?id="]'):
        target = urljoin(page_url, anchor.get("href", ""))
        match = re.search(r"[?&]id=(\d+)", target)
        if not match:
            continue
        row = anchor.find_parent("tr")
        if row is None:
            continue
        cells = row.find_all("td", recursive=False)
        image = anchor.find("img", alt=True)
        title = image.get("alt", "").strip() if image else ""
        if not title and len(cells) >= 3:
            title = cells[-1].get_text(" ", strip=True)
        if not title:
            title = anchor.get("title", "").strip()
        dates = cells[1].get_text(" ", strip=True) if len(cells) > 1 else ""
        date_values = DATE.findall(dates)
        dates_iso = [_iso("/".join(value)) for value in date_values]
        dates_iso = [value for value in dates_iso if value]
        notice_id = match.group(1)
        rows[notice_id] = {
            "id": f"lezuza-sedipualba-{notice_id}",
            "fuente": "sedipualba_lezuza",
            "sede": "lezuza.sedipualba.es",
            "documento_id": notice_id,
            "url": target,
            "titulo": title,
            "fecha_publicacion": dates_iso[0] if dates_iso else None,
            "fecha_fin": dates_iso[1] if len(dates_iso) > 1 else None,
        }
    page_count = 0
    select = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
    if select:
        values = [int(option.get("value", "0")) for option in select.find_all("option")]
        if values:
            page_count = max(values) + 1
    return list(rows.values()), page_count


def parse_rss(xml: str) -> list[dict[str, Any]]:
    root = ElementTree.fromstring(xml)
    out = []
    for item in root.findall(".//item"):
        target = (item.findtext("link") or "").strip()
        match = re.search(r"[?&]id=(\d+)", target)
        if not match:
            continue
        pub_date = (item.findtext("pubDate") or "").strip()
        try:
            date = datetime.strptime(pub_date, "%a, %d %b %Y %H:%M:%S %Z").date().isoformat()
        except ValueError:
            date = None
        notice_id = match.group(1)
        out.append({
            "id": f"lezuza-sedipualba-{notice_id}", "fuente": "sedipualba_lezuza",
            "sede": "lezuza.sedipualba.es", "documento_id": notice_id,
            "url": target, "titulo": (item.findtext("title") or "").strip(),
            "fecha_publicacion": date, "fecha_fin": None,
        })
    return out


def enrich_notice(record: dict[str, Any], page: str) -> dict[str, Any]:
    """Extract details and attachment URLs when shown on the public notice page."""
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text(" ", strip=True)
    enriched = dict(record)
    if not enriched.get("titulo"):
        heading = soup.select_one("h1, h2")
        if heading:
            enriched["titulo"] = heading.get_text(" ", strip=True)
    published = re.search(r"Expuesto actualmente desde el d[ií]a\s+(\d{2}/\d{2}/\d{4})", text, re.I)
    if published:
        enriched["fecha_publicacion"] = _iso(published.group(1))
    code = re.search(r"C[oó]digo de anuncio:\s*(\d+)", text, re.I)
    if code:
        enriched["expediente"] = code.group(1)
    attachments = []
    for anchor in soup.select('a[href*="/tablondeanuncios/documento.aspx"]'):
        href = urljoin(record["url"], anchor["href"])
        if urlparse(href).hostname != "lezuza.sedipualba.es":
            continue
        wrapper = anchor.find_parent(class_="adjunto")
        title = wrapper.select_one(".adjunto-titulo") if wrapper else None
        attachments.append({
            "titulo": title.get_text(" ", strip=True) if title else anchor.get_text(" ", strip=True),
            "url": href,
        })
    enriched["adjuntos"] = attachments
    enriched["descripcion"] = text[:4000] if text else None
    return enriched


class LezuzaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.fetch = (config or {}).get("fetch")

    def _get(self, url: str) -> str:
        if self.fetch:
            return self.fetch(url)
        response = self.session.get(url, timeout=40)
        response.raise_for_status()
        return response.text

    def _archive_pages(self, initial: str, evidence: Path | None) -> tuple[list[dict[str, Any]], int, bool]:
        first_rows, page_count = parse_listing(initial, ARCHIVE)
        if page_count < 1:
            return first_rows, 0, False
        soup = BeautifulSoup(initial, "html.parser")
        form_data = {
            field.get("name"): field.get("value", "")
            for field in soup.select('input[type="hidden"][name]')
        }
        form_data["__EVENTTARGET"] = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
        form_data["__EVENTARGUMENT"] = ""
        form_data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] = "0"
        for field in soup.select("select[name]"):
            name = field.get("name")
            if name != "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios":
                selected = field.find("option", selected=True)
                form_data[name] = selected.get("value", "") if selected else ""
        all_rows = {row["id"]: row for row in first_rows}
        failed = False
        for page_no in range(1, page_count):
            form_data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] = str(page_no)
            if self.fetch:
                # Test fakes may expose page content by page URL; real reads use the
                # server's ordinary public ASP.NET postback to preserve view state.
                body = self.fetch(f"{ARCHIVE}#page={page_no + 1}")
            else:
                try:
                    response = self.session.post(ARCHIVE, data=form_data, timeout=40)
                    response.raise_for_status()
                    body = response.text
                except requests.RequestException:
                    failed = True
                    break
            if evidence:
                (evidence / f"archive-page-{page_no + 1:02d}.html").write_text(body, encoding="utf-8")
            rows, seen_pages = parse_listing(body, ARCHIVE)
            if not rows or seen_pages != page_count:
                failed = True
                break
            before = len(all_rows)
            all_rows.update((row["id"], row) for row in rows)
            if len(all_rows) == before:
                failed = True
                break
            # ASP.NET rotates ViewState and event validation on every response.
            soup = BeautifulSoup(body, "html.parser")
            for field in soup.select('input[type="hidden"][name]'):
                form_data[field["name"]] = field.get("value", "")
        return list(all_rows.values()), page_count - 1, failed

    def read_anuncios(self, board_url: str) -> BoardResult:
        root = Path(self.config.get("capture_evidence_dir", "")) if self.config.get("capture_evidence_dir") else None
        if root:
            root.mkdir(parents=True, exist_ok=True)
        active_html = self._get(board_url)
        active, _ = parse_listing(active_html, board_url)
        truncated = not bool(active)
        if root:
            (root / "active-board.html").write_text(active_html, encoding="utf-8")
        archive_html = self._get(ARCHIVE)
        if root:
            (root / "archive-page-01.html").write_text(archive_html, encoding="utf-8")
        archive, clicks, archive_failed = self._archive_pages(archive_html, root)
        truncated |= archive_failed
        try:
            rss_xml = self._get(RSS)
            rss_rows = parse_rss(rss_xml)
            if root:
                (root / "board.rss.xml").write_text(rss_xml, encoding="utf-8")
            if not rss_rows:
                truncated = True
        except Exception:
            rss_rows = []
            truncated = True
        union: dict[str, dict[str, Any]] = {}
        for row in [*active, *archive, *rss_rows]:
            old = union.get(row["id"], {})
            union[row["id"]] = {**old, **{k: v for k, v in row.items() if v not in (None, "")}}
        rows = list(union.values())

        def detail(row: dict[str, Any]) -> tuple[str, str | None]:
            try:
                if self.fetch:
                    return row["id"], self.fetch(row["url"])
                response = self.session.get(row["url"], timeout=40)
                response.raise_for_status()
                return row["id"], response.text
            except Exception:
                return row["id"], None

        details: dict[str, str | None] = {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(detail, row) for row in rows]
            for future in as_completed(futures):
                key, body = future.result()
                details[key] = body
        for row in rows:
            body = details.get(row["id"])
            if body is None:
                truncated = True
                continue
            row.update(enrich_notice(row, body))
            if root:
                (root / f"notice-{row['documento_id']}.html").write_text(body, encoding="utf-8")
        return BoardResult(board_url=board_url, anuncios=rows, clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "count": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = [{"id": "lezuza-pom-2010", "municipio": "Lezuza", "codigo_ine": "02043",
                 "titulo": "Plan de Ordenación Municipal de Lezuza", "tipo": "planeamiento_urbanistico",
                 "url": POM_DOCUMENT, "inventory_url": PLANNING_PAGE, "source": "Junta de Comunidades de Castilla-La Mancha",
                 "origen": "planeamiento_municipal_oficial", "fecha_publicacion": "2010-07-22",
                 "geometry_status": "unavailable", "publication_ready": False}]
        result = self._write(out_jsonl, rows)
        result.update({"publication_ready": False, "coverage": "instrumento_general_vigente_documentado; sin geometria"})
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
