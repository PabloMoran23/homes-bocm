"""Public notice capture for Lanaja's Sedipualba and municipal web board."""

from __future__ import annotations

import hashlib
import html
import http.cookiejar
import re
import urllib.parse
import urllib.request
from datetime import timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SEDE = "https://lanaja.sedipualba.es/tablondeanuncios/"
ARCHIVE = SEDE + "default.aspx?pub=false"
MUNICIPAL_WEB_BOARD = "https://www.lanaja.es/tabl%C3%B3n-de-anuncios"
USER_AGENT = "homes-municipio-lanaja/1.0"
MAX_PAGES = 100


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value))).strip()


def _iso_dmy(value: str | None) -> str | None:
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value or "")
    if not match:
        return None
    day, month, year = (int(x) for x in match.groups())
    try:
        return f"{year:04d}-{month:02d}-{day:02d}"
    except ValueError:
        return None


def _request(opener: urllib.request.OpenerDirector, url: str, data: bytes | None = None) -> str:
    headers = {"User-Agent": USER_AGENT}
    if data is not None:
        headers.update({"Content-Type": "application/x-www-form-urlencoded", "Referer": ARCHIVE})
    with opener.open(urllib.request.Request(url, data=data, headers=headers), timeout=45) as response:
        raw = response.read()
    if re.search(br"encoding=[\"']iso-8859-1[\"']", raw[:120], re.I):
        return raw.decode("iso-8859-1")
    return raw.decode("utf-8", "replace")


def _hidden_fields(page: str) -> dict[str, str]:
    return {
        html.unescape(name): html.unescape(value)
        for name, value in re.findall(
            r'<input\b(?=[^>]*\btype=["\']hidden["\'])(?=[^>]*\bname=["\']([^"\']+)["\'])(?=[^>]*\bvalue=["\']([^"\']*)["\'])[^>]*>',
            page,
            re.I,
        )
    }


def _page_choices(page: str) -> list[tuple[str, str]]:
    select = re.search(r'<select[^>]+id="[^"]*ddlPaginaAnuncios[^"]*"[^>]*>(.*?)</select>', page, re.I | re.S)
    if not select:
        return [("0", "Página 1")]
    return [(v, _clean(label)) for v, label in re.findall(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>', select.group(1), re.I | re.S)]


def _rows(page: str) -> list[dict[str, Any]]:
    out = []
    for row in re.findall(r'<tr\b[^>]*>.*?</tr>', page, re.I | re.S):
        link = re.search(r'href="([^"]*anuncio\.aspx\?id=\d+[^"]*)"', row, re.I)
        if not link:
            continue
        cells = re.findall(r'<td\b[^>]*>(.*?)</td>', row, re.I | re.S)
        title_match = re.search(r'<img[^>]+alt="([^"]+)"', row, re.I)
        title = html.unescape(title_match.group(1)) if title_match else (_clean(cells[-1]) if cells else "")
        dates = re.search(r'(\d{1,2}/\d{1,2}/\d{4})\s*(?:-|–)\s*(\d{1,2}/\d{1,2}/\d{4})?', _clean(" ".join(cells)))
        href = urljoin(ARCHIVE, html.unescape(link.group(1)))
        doc_id = re.search(r"[?&]id=(\d+)", href).group(1)
        rec: dict[str, Any] = {
            "id": f"lanaja-sedipualba-{doc_id}", "fuente": "sedipualba", "documento_id": doc_id,
            "url": href, "titulo": title, "categoria": "Secretaría",
        }
        if dates:
            rec["fecha_publicacion"] = _iso_dmy(dates.group(1))
            end = _iso_dmy(dates.group(2))
            if end:
                rec["fecha_fin"] = end
        out.append(rec)
    return out


def _read_archive_pages(fetch, list_url: str) -> tuple[list[str], bool]:
    """Fetch every ASP.NET selector page, returning incomplete on any gap."""
    page = fetch(list_url, None)
    pages = [page]
    choices = _page_choices(page)
    truncated = len(choices) > MAX_PAGES
    signatures = {hashlib.sha1(page.encode()).hexdigest()}
    for value, _label in choices[1:MAX_PAGES]:
        fields = _hidden_fields(page)
        fields.update({
            "__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios",
            "__EVENTARGUMENT": "",
            "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": value,
        })
        try:
            page = fetch(list_url, urllib.parse.urlencode(fields).encode("utf-8"))
        except (OSError, urllib.error.URLError):
            truncated = True
            break
        signature = hashlib.sha1(page.encode()).hexdigest()
        if signature in signatures:
            truncated = True
            break
        signatures.add(signature)
        pages.append(page)
    return pages, truncated


def _mirror_items(page: str) -> list[dict[str, Any]]:
    month_names = {
        "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
        "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
    }
    links = list(re.finditer(r'<a href="([^"]*/content/id/(\d+)[^"]*)" class="card-title">(.*?)</a>', page, re.I | re.S))
    records = []
    for index, match in enumerate(links):
        start = page.rfind('<div class="col-lg-4', 0, match.start())
        end = page.find('<div class="col-lg-4', match.end())
        card = page[start:end if end >= 0 else len(page)] if start >= 0 else page[max(0, match.start() - 3000):match.end() + 1000]
        item: dict[str, Any] = {
            "id": f"lanaja-web-{match.group(2)}", "fuente": "web_municipal", "documento_id": match.group(2),
            "url": urljoin(MUNICIPAL_WEB_BOARD, html.unescape(match.group(1))), "titulo": _clean(match.group(3)),
        }
        date = re.search(r'class="date"[^>]*>\s*(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo),?\s*(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})', card, re.I)
        if date:
            month = month_names.get(date.group(2).lower())
            if month:
                item["fecha_publicacion"] = f"{int(date.group(3)):04d}-{month:02d}-{int(date.group(1)):02d}"
        category = re.search(r'class="category[^\"]*"[^>]*>(.*?)</span>', card, re.I | re.S)
        if category and _clean(category.group(1)):
            item["categoria"] = _clean(category.group(1))
        description = re.search(r'class="card-text"[^>]*>(.*?)</p>', card, re.I | re.S)
        if description and _clean(description.group(1)):
            item["descripcion"] = _clean(description.group(1))
        records.append(item)
    return records


class LanajaAyuntamientoAdapter(AyuntamientoAdapter):
    slug = "lanaja"

    def __init__(self, slug: str = "lanaja", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.lanaja.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        list_url = board_url.rstrip("/") + "/default.aspx?pub=false"
        def fetch_page(url: str, data: bytes | None) -> str:
            return _request(opener, url, data)

        archive_pages, truncated = _read_archive_pages(fetch_page, list_url)
        evidence_dir = Path(str(self.config.get("evidence_dir") or "")) if self.config.get("evidence_dir") else None
        if evidence_dir:
            evidence_dir.mkdir(parents=True, exist_ok=True)
            for number, archive_page in enumerate(archive_pages, start=1):
                (evidence_dir / f"lanaja-board-page-{number}.html").write_text(archive_page, encoding="utf-8")

        rows_by_id: dict[str, dict[str, Any]] = {}
        for archive_page in archive_pages:
            for record in _rows(archive_page):
                rows_by_id.setdefault(record["id"], record)

        # The default published list is separate from the historical archive
        # view and may contain recently exposed notices not yet archived.
        current_url = board_url.rstrip("/") + "/default.aspx"
        try:
            current_page = _request(opener, current_url)
            if evidence_dir:
                (evidence_dir / "lanaja-board-current.html").write_text(current_page, encoding="utf-8")
            for record in _rows(current_page):
                rows_by_id.setdefault(record["id"], record)
        except (OSError, urllib.error.URLError):
            truncated = True

        # Detail pages expose files and exact exposure dates, which are kept as
        # source metadata. A failed detail is a coverage gap, not a clean read.
        for record in rows_by_id.values():
            if record.get("fuente") != "sedipualba":
                continue
            try:
                detail = _request(opener, record["url"])
            except (OSError, urllib.error.URLError):
                truncated = True
                continue
            if evidence_dir:
                (evidence_dir / f"lanaja-detail-{record['documento_id']}.html").write_text(detail, encoding="utf-8")
            exposure = re.search(r'class="fechas-exposicion"[^>]*>(.*?)</div>', detail, re.I | re.S)
            if exposure:
                dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", _clean(exposure.group(1)))
                if dates:
                    record.setdefault("fecha_publicacion", _iso_dmy(dates[0]))
                if len(dates) > 1:
                    record["fecha_fin"] = _iso_dmy(dates[1])
            code = re.search(r"Código de anuncio:\s*(\d+)", _clean(detail), re.I)
            if code:
                record["codigo_anuncio"] = code.group(1)
            desc = re.search(r'<div style="padding:\s*10px;[^>]*>(.*?)</div>', detail, re.I | re.S)
            if desc:
                description = _clean(desc.group(1))
                if description:
                    record["descripcion"] = description
            attachments = []
            for box in re.findall(r'<div\b[^>]*class="adjunto[^>]*>.*?</div>\s*</div>', detail, re.I | re.S):
                title = re.search(r'class="adjunto-titulo"[^>]*>(.*?)</div>', box, re.I | re.S)
                url = re.search(r'href="([^"]*documento\.aspx\?id=\d+(?:&amp;|&)modo=guardar[^"]*)"', box, re.I)
                if title and url:
                    attachments.append({"titulo": _clean(title.group(1)), "url": html.unescape(url.group(1))})
            if attachments:
                record["adjuntos"] = attachments

        # Preserve the board's advertised RSS endpoint as a second official
        # list. It normally overlaps the newest entries in the archive.
        rss_url = urljoin(board_url, "tablon_rss.aspx")
        try:
            rss = _request(opener, rss_url)
            if evidence_dir:
                (evidence_dir / "lanaja-board-rss.xml").write_text(rss, encoding="utf-8")
            for item in re.findall(r"<item>(.*?)</item>", rss, re.I | re.S):
                link = re.search(r"<link>(.*?)</link>", item, re.I | re.S)
                if not link:
                    continue
                url = html.unescape(_clean(link.group(1)))
                doc_id = re.search(r"[?&]id=(\d+)", url)
                title = re.search(r"<title>(.*?)</title>", item, re.I | re.S)
                if doc_id and title:
                    ident = f"lanaja-sedipualba-{doc_id.group(1)}"
                    record = {
                        "id": ident, "fuente": "sedipualba", "documento_id": doc_id.group(1),
                        "url": url, "titulo": _clean(title.group(1)), "categoria": "Secretaría",
                    }
                    pub_date = re.search(r"<pubDate>(.*?)</pubDate>", item, re.I | re.S)
                    if pub_date:
                        try:
                            record["fecha_publicacion"] = parsedate_to_datetime(_clean(pub_date.group(1))).astimezone(timezone.utc).date().isoformat()
                        except (TypeError, ValueError, OverflowError):
                            pass
                    rows_by_id.setdefault(ident, record)
        except (OSError, urllib.error.URLError):
            truncated = True

        # The RSS feed may expose newer announcements than the archive listing.
        # Enrich those records from their public detail pages as well.
        for record in rows_by_id.values():
            if record.get("fuente") != "sedipualba" or record.get("codigo_anuncio"):
                continue
            try:
                detail = _request(opener, record["url"])
            except (OSError, urllib.error.URLError):
                truncated = True
                continue
            if evidence_dir:
                (evidence_dir / f"lanaja-detail-{record['documento_id']}.html").write_text(detail, encoding="utf-8")
            code = re.search(r"Código de anuncio:\s*(\d+)", _clean(detail), re.I)
            if code:
                record["codigo_anuncio"] = code.group(1)
            desc = re.search(r'<div style="padding:\s*10px;[^>]*>(.*?)</div>', detail, re.I | re.S)
            if desc and _clean(desc.group(1)):
                record["descripcion"] = _clean(desc.group(1))
            attachments = []
            for box in re.findall(r'<div\b[^>]*class="adjunto[^>]*>.*?</div>\s*</div>', detail, re.I | re.S):
                title = re.search(r'class="adjunto-titulo"[^>]*>(.*?)</div>', box, re.I | re.S)
                file_url = re.search(r'href="([^"]*documento\.aspx\?id=\d+(?:&amp;|&)modo=guardar[^"]*)"', box, re.I)
                if title and file_url:
                    attachments.append({"titulo": _clean(title.group(1)), "url": html.unescape(file_url.group(1))})
            if attachments:
                record["adjuntos"] = attachments

        # Official municipal website's section explicitly named Tablón de anuncios.
        try:
            mirror_html = _request(opener, MUNICIPAL_WEB_BOARD)
            if evidence_dir:
                (evidence_dir / "lanaja-municipal-web-board.html").write_text(mirror_html, encoding="utf-8")
            for record in _mirror_items(mirror_html):
                rows_by_id.setdefault(record["id"], record)
        except (OSError, urllib.error.URLError):
            truncated = True

        return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()), clicks=max(0, len(archive_pages) - 1), truncated=truncated)

    # Lanaja has no verified public planning feed; these methods satisfy the
    # portal contract while the manifest keeps project capture disabled.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}
