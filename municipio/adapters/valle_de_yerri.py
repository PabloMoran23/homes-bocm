"""Public Sedipualba notice board for Valle de Yerri / Deierri."""
from __future__ import annotations

import re
from datetime import date
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sedeelectronica.yerri.es/tablondeanuncios/default.aspx"
RSS = "https://sedeelectronica.yerri.es/tablondeanuncios/tablon_rss.aspx"
MUNICIPAL_BOARD = "https://www.yerri.es/actualidad/tablon/"
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_DATE_RANGE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})\s*-\s*(\d{1,2}/\d{1,2}/\d{4})")


def _iso(value: str | None) -> str | None:
    value = value or ""
    if len(value) >= 10 and value[4:5] == "-" and value[7:8] == "-":
        try:
            return date.fromisoformat(value[:10]).isoformat()
        except ValueError:
            pass
    m = _DMY.search(value)
    if m:
        d, month, year = map(int, m.groups())
        try:
            return date(year, month, d).isoformat()
        except ValueError:
            return None
    m = _ISO.search(value)
    if m:
        try:
            return date.fromisoformat("-".join(m.groups())).isoformat()
        except ValueError:
            return None
    return None


def parse_listing(page: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all rows and an optional next-page link from an official board page."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for row in soup.select("table.gridview tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            image = link.select_one("img[alt]")
            title = image.get("alt", "").strip() if image else ""
        cells = [cell.get_text(" ", strip=True) for cell in row.select("td")]
        if not title and cells:
            title = cells[-1]
        if not title:
            continue
        href = urljoin(page_url, link["href"])
        parsed = urlparse(href)
        if parsed.hostname != urlparse(BOARD).hostname:
            continue
        match = re.search(r"(?:^|[?&])id=(\d+)", parsed.query)
        if not match:
            continue
        date_range = next((_DATE_RANGE.search(cell) for cell in cells if _DATE_RANGE.search(cell)), None)
        rows.append({
            "id": f"sedipualba-yerri-{match.group(1)}",
            "fuente": "sedipualba-yerri",
            "fuente_registro": "sedipualba-yerri",
            "documento_id": match.group(1),
            "url": href,
            "titulo": title,
            "fecha_publicacion": _iso(date_range.group(1)) if date_range else None,
            "fecha_fin": _iso(date_range.group(2)) if date_range else None,
        })
    next_url = None
    for link in soup.select("a[href]"):
        label = " ".join((link.get("rel") or [])).lower() + " " + link.get_text(" ", strip=True).lower()
        if label.strip() in {"next", "siguiente", "hurrengoa", "»", "›"} or any(
            word in label.split() for word in ("next", "siguiente", "hurrengoa")
        ):
            href = urljoin(page_url, link["href"])
            if urlparse(href).hostname == urlparse(BOARD).hostname:
                next_url = href
                break
    return rows, next_url


def crawl_listing(
    fetch: Callable[[str], str], page_url: str = BOARD, *, max_pages: int = 100
) -> tuple[list[dict[str, Any]], int, bool]:
    """Follow exposed next-page links, stopping safely on loops or failed pages."""
    records: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    current: str | None = page_url
    pages = 0
    truncated = False
    while current:
        if pages >= max_pages:
            truncated = True
            break
        if current in seen:
            truncated = True
            break
        seen.add(current)
        try:
            body = fetch(current)
        except Exception:
            truncated = True
            break
        page_rows, next_url = parse_listing(body, current)
        pages += 1
        if not page_rows:
            # An empty body after a next link cannot prove completion.
            if pages == 1:
                raise ValueError(f"{current}: no se reconoce el listado oficial de anuncios")
            truncated = True
            break
        for item in page_rows:
            records.setdefault(item["id"], item)
        current = next_url
    return list(records.values()), pages, truncated


def parse_municipal_archive(page: str, page_url: str = MUNICIPAL_BOARD) -> tuple[list[dict[str, Any]], str | None]:
    """Parse the municipality's own Tablón archive (not the general news feed)."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for article in soup.select("article"):
        link = article.select_one("h2 a[href], h3 a[href]")
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        url = urljoin(page_url, link["href"])
        parsed = urlparse(url)
        if parsed.hostname != "www.yerri.es":
            continue
        slug = parsed.path.rstrip("/").rsplit("/", 1)[-1]
        if not slug:
            continue
        time_tag = article.select_one("time[datetime]")
        published = _iso(time_tag.get("datetime")) if time_tag else None
        rows.append({
            "id": f"yerri-tablon-{slug}", "fuente": "web-municipal-tablon",
            "fuente_registro": "web-municipal-tablon",
            "documento_id": slug, "url": url, "titulo": title,
            "fecha_publicacion": published, "fecha_fin": None,
        })
    next_url = None
    for link in soup.select('a[rel="next"][href], a.next[href], .pagination a[href]'):
        href = urljoin(page_url, link["href"])
        if urlparse(href).hostname == "www.yerri.es":
            next_url = href
            break
    return rows, next_url


def crawl_municipal_archive(
    fetch: Callable[[str], str], page_url: str = MUNICIPAL_BOARD, *, max_pages: int = 100
) -> tuple[list[dict[str, Any]], int, bool]:
    records: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    current: str | None = page_url
    pages = 0
    truncated = False
    while current:
        if current in seen or pages >= max_pages:
            truncated = True
            break
        seen.add(current)
        try:
            body = fetch(current)
        except Exception:
            truncated = True
            break
        rows, next_url = parse_municipal_archive(body, current)
        pages += 1
        if not rows:
            if pages == 1:
                raise ValueError(f"{current}: no se reconoce el tablón municipal")
            truncated = True
            break
        for row in rows:
            records.setdefault(row["id"], row)
        current = next_url
    return list(records.values()), pages, truncated


class ValleDeYerriAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.yerri.es")

    @staticmethod
    def _detail(session: requests.Session, record: dict[str, Any]) -> dict[str, Any]:
        response = session.get(record["url"], timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        content = soup.select_one("#contenido") or soup.select_one(".contenido-conmenu-derecha")
        text = content.get_text(" ", strip=True) if content else soup.get_text(" ", strip=True)
        record["descripcion"] = text or None
        code = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
        if code:
            record["codigo_anuncio"] = code.group(1)
        expediente = re.search(r"\bRef(?:erencia)?\.?\s*[:.]?\s*([A-Z]?\d{2,}[/-][A-Z]?\d+[/-]\d{4})", record["titulo"], re.I)
        if expediente:
            record["expediente"] = expediente.group(1)
        docs = []
        for link in soup.select('a[href*="documento.aspx"]'):
            href = urljoin(record["url"], link["href"])
            if urlparse(href).hostname != urlparse(BOARD).hostname:
                continue
            docs.append({"titulo": link.get_text(" ", strip=True) or "Descargar fichero adjunto", "url": href})
        record["adjuntos"] = docs
        return record

    @staticmethod
    def _municipal_detail(session: requests.Session, record: dict[str, Any]) -> dict[str, Any]:
        response = session.get(record["url"], timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        content = soup.select_one(".entry-content") or soup.select_one("article")
        if content:
            record["descripcion"] = content.get_text(" ", strip=True) or None
            categories = [a.get_text(" ", strip=True) for a in soup.select(".entry-meta .category a[rel~='category']")]
            if not categories:
                categories = [a.get_text(" ", strip=True) for a in content.select(".cat-links a")]
            if not categories:
                categories = [a.get_text(" ", strip=True) for a in soup.select(".cat-links a")]
            if categories:
                record["categoria"] = ", ".join(dict.fromkeys(categories))
            attachments = []
            for link in content.select("a[href]"):
                href = urljoin(record["url"], link["href"])
                if urlparse(href).hostname != "www.yerri.es":
                    continue
                if re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods)(?:$|\?)", urlparse(href).path, re.I):
                    attachments.append({"titulo": link.get_text(" ", strip=True) or "Documento adjunto", "url": href})
            record["adjuntos"] = attachments
        return record

    @staticmethod
    def _rss(session: requests.Session) -> list[dict[str, Any]]:
        response = session.get(RSS, timeout=30)
        response.raise_for_status()
        root = ElementTree.fromstring(response.content)
        records = []
        for item in root.findall("./channel/item"):
            title = (item.findtext("title") or "").strip()
            url = (item.findtext("link") or "").strip()
            if not title or urlparse(url).hostname != urlparse(BOARD).hostname:
                continue
            match = re.search(r"(?:^|[?&])id=(\d+)", urlparse(url).query)
            if not match:
                continue
            pubdate = item.findtext("pubDate")
            try:
                from email.utils import parsedate_to_datetime
                pub_iso = parsedate_to_datetime(pubdate).date().isoformat() if pubdate else None
            except (TypeError, ValueError, OverflowError):
                pub_iso = _iso(pubdate)
            records.append({
                "id": f"sedipualba-yerri-{match.group(1)}", "fuente": "sedipualba-yerri",
                "fuente_registro": "sedipualba-yerri",
                "documento_id": match.group(1), "url": url, "titulo": title,
                "fecha_publicacion": pub_iso, "fecha_fin": None,
            })
        return records

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-valle-de-yerri/1.0"})
        rows, pages, truncated = crawl_listing(lambda url: _get_text(session, url), board_url)
        try:
            municipal_rows, municipal_pages, municipal_partial = crawl_municipal_archive(
                lambda url: _get_text(session, url)
            )
            pages += municipal_pages
            truncated = truncated or municipal_partial
        except Exception:
            municipal_rows = []
            truncated = True
        try:
            rss_rows = self._rss(session)
        except Exception:
            rss_rows = []
            truncated = True
        by_id = {row["id"]: row for row in rows}
        for row in rss_rows:
            by_id.setdefault(row["id"], row)
        for row in municipal_rows:
            by_id.setdefault(row["id"], row)
        enriched = []
        for row in by_id.values():
            try:
                if row["fuente"] == "web-municipal-tablon":
                    enriched.append(self._municipal_detail(session, row))
                else:
                    enriched.append(self._detail(session, row))
            except Exception:
                truncated = True
                enriched.append(row)
        return BoardResult(board_url=board_url, anuncios=enriched, clicks=max(0, pages - 2), truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un inventario/feed oficial fiable de expedientes de planeamiento; la página municipal enlaza el plan vigente y normativa, pero no un registro de proyectos en curso."}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)


def _get_text(session: requests.Session, url: str) -> str:
    response = session.get(url, timeout=30)
    response.raise_for_status()
    return response.text
