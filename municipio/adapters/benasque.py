"""Read the Benasque municipal notice board and its public archive."""
from __future__ import annotations

import re
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://benasque.sedipualba.es/tablondeanuncios/"
CURRENT = BASE + "default.aspx"
ARCHIVE = CURRENT + "?pub=false"
RSS = BASE + "tablon_rss.aspx"
HOST = "benasque.sedipualba.es"
MAX_ARCHIVE_PAGES = 1000
USER_AGENT = "homes-municipio-benasque/1.0 (public notice capture)"


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_listing(html: str, source_url: str) -> list[dict[str, Any]]:
    """Parse one Sedipualba listing page without applying subject filters."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.select("table.gridview tbody tr"):
        link = tr.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        url = urljoin(source_url, link.get("href", ""))
        parsed = urlparse(url)
        match = re.search(r"(?:^|&)id=(\d+)", parsed.query)
        if parsed.hostname != HOST or not match:
            continue
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        title = " ".join(cells[2].stripped_strings)
        date_text = " ".join(cells[1].stripped_strings)
        dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", date_text)
        notice_id = match.group(1)
        rows.append({
            "id": f"benasque-sedipualba-{notice_id}",
            "fuente": "sedipualba-benasque",
            "documento_id": notice_id,
            "titulo": title,
            "url": url,
            "source_url": source_url,
            "fecha_publicacion": _iso(dates[0]) if dates else None,
            "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None,
        })
    return rows


def _hidden_fields(soup: BeautifulSoup) -> dict[str, str]:
    return {str(node["name"]): str(node.get("value") or "")
            for node in soup.select('input[type="hidden"][name]')}


def _page_options(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    select = soup.select_one("#ctl00_ctl00_cphM_cph_ddlPaginaAnuncios")
    return [str(x.get("value")) for x in select.select("option") if x.get("value") is not None] if select else []


def parse_detail(html: str, record: dict[str, Any], detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one("#ctl00_ctl00_cphM_cph_contenido, #contenido, .contenido-conmenu-derecha") or soup
    heading = container.select_one("h1, h2")
    if heading:
        record["titulo"] = heading.get_text(" ", strip=True)
    publication = container.select_one("#ctl00_ctl00_cphM_cph_lblFechaHoraSello")
    if publication:
        record["fecha_sello"] = _iso(publication.get_text(" ", strip=True))
    attachments = []
    for anchor in container.select('a[href*="documento.aspx"]'):
        href = urljoin(detail_url, anchor.get("href", ""))
        if urlparse(href).hostname != HOST:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            img = anchor.select_one("img[alt]")
            title = img.get("alt", "") if img else ""
        attachments.append({"titulo": title, "url": href})
    record["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    record["detalle_url"] = detail_url
    if not record.get("fecha_publicacion"):
        scope = container.select_one(".fechas-exposicion") or container
        match = re.search(r"desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", scope.get_text(" ", strip=True), re.I)
        record["fecha_publicacion"] = _iso(match.group(1)) if match else None
    return record


class BenasqueAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.benasque.es")

    @staticmethod
    def _read_pages(session: Any, url: str, source_name: str,
                    evidence_dir: Path | None = None) -> tuple[list[dict[str, Any]], int, bool]:
        response = session.get(url, timeout=40)
        response.raise_for_status()
        html = response.text
        if evidence_dir:
            (evidence_dir / "pages").mkdir(parents=True, exist_ok=True)
            (evidence_dir / "pages" / f"{source_name}-0.html").write_text(html, encoding="utf-8")
        rows = parse_listing(html, url)
        options = _page_options(html)
        if not options:
            if not rows and not re.search(r"no se han encontrado|no hay anuncios", html, re.I):
                raise ValueError(f"No se reconoció el listado oficial: {url}")
            return rows, 0, False
        if len(options) > MAX_ARCHIVE_PAGES:
            return rows, 0, True
        clicks = 0
        truncated = False
        by_id = {row["id"]: row for row in rows}
        previous = html
        seen_page_ids = {frozenset(row["id"] for row in rows)}
        for page_value in options[1:]:
            soup = BeautifulSoup(previous, "html.parser")
            data = _hidden_fields(soup)
            data.update({"__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios",
                         "__EVENTARGUMENT": "",
                         "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": page_value})
            try:
                page = session.post(url, data=data, timeout=40)
                page.raise_for_status()
            except Exception:
                truncated = True
                break
            previous = page.text
            clicks += 1
            if evidence_dir:
                (evidence_dir / "pages" / f"{source_name}-{page_value}.html").write_text(previous, encoding="utf-8")
            page_rows = parse_listing(previous, url)
            page_ids = frozenset(row["id"] for row in page_rows)
            if not page_rows or page_ids in seen_page_ids or not (page_ids - by_id.keys()):
                truncated = True
                break
            seen_page_ids.add(page_ids)
            for row in page_rows:
                by_id.setdefault(row["id"], row)
        return list(by_id.values()), clicks, truncated

    @staticmethod
    def _read_rss(session: Any, evidence_dir: Path | None = None) -> list[dict[str, Any]]:
        response = session.get(RSS, timeout=40)
        response.raise_for_status()
        if evidence_dir:
            (evidence_dir / "pages").mkdir(parents=True, exist_ok=True)
            (evidence_dir / "pages" / "current-rss.xml").write_text(response.text, encoding="utf-8")
        root = ElementTree.fromstring(response.content)
        if root.tag != "rss":
            raise ValueError("La suscripción RSS oficial no devolvió un feed RSS")
        rows = []
        for item in root.findall("./channel/item"):
            title = (item.findtext("title") or "").strip()
            url = (item.findtext("link") or "").strip()
            parsed = urlparse(url)
            match = re.search(r"(?:^|&)id=(\d+)", parsed.query)
            if not title or parsed.hostname != HOST or not match:
                continue
            pub = item.findtext("pubDate")
            try:
                date = parsedate_to_datetime(pub).date().isoformat() if pub else None
            except (TypeError, ValueError, OverflowError):
                date = None
            rows.append({"id": f"benasque-sedipualba-{match.group(1)}", "fuente": "sedipualba-benasque-rss",
                         "documento_id": match.group(1), "titulo": title, "url": url,
                         "source_url": RSS, "fecha_publicacion": date, "fecha_fin": None})
        if not rows and not root.findall("./channel/item"):
            return rows
        if not rows:
            raise ValueError("El RSS oficial contiene items pero no avisos reconocibles")
        return rows

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST:
            raise ValueError(f"El tablón debe ser una URL oficial de {HOST}")
        evidence = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        rows = []
        clicks = 0
        truncated = False
        for url, name in ((CURRENT, "current"), (ARCHIVE, "archive")):
            found, page_clicks, gap = self._read_pages(session, url, name, evidence)
            rows.extend(found)
            clicks += page_clicks
            truncated = truncated or gap
        rows.extend(self._read_rss(session, evidence))
        by_id: dict[str, dict[str, Any]] = {}
        for row in rows:
            existing = by_id.get(row["id"])
            if existing is None:
                by_id[row["id"]] = {**row, "fuentes": [row["fuente"]]}
                continue
            if row["fuente"] not in existing["fuentes"]:
                existing["fuentes"].append(row["fuente"])
            for key, value in row.items():
                if existing.get(key) in (None, "") and value not in (None, ""):
                    existing[key] = value
        detail_urls = [(key, row["url"]) for key, row in by_id.items()]

        def fetch_detail(pair: tuple[str, str]):
            key, url = pair
            response = session.get(url, timeout=40)
            response.raise_for_status()
            if evidence:
                (evidence / "pages" / f"notice-{key.rsplit('-', 1)[-1]}.html").write_text(response.text, encoding="utf-8")
            return key, response.text

        try:
            with ThreadPoolExecutor(max_workers=4) as pool:
                for key, detail_html in pool.map(fetch_detail, detail_urls):
                    by_id[key] = parse_detail(detail_html, by_id[key], by_id[key]["url"])
        except Exception:
            truncated = True
        for row in by_id.values():
            row.setdefault("categoria", None)
            row.setdefault("procedimiento", None)
            row.setdefault("expediente", None)
            row.setdefault("descripcion", None)
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "El archivo de planeamiento de Aragón está verificado como catálogo documental, pero no ofrece un feed municipal de expedientes con publicaciones fiables para captura incremental."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público y fiable de licencias municipales concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
