"""Capture of the full municipal notice archive published by Santiurde de Toranzo."""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://www.ayto-santiurde.com/ayuntamiento/actualidad-municipal/tablon-de-anuncios/"
SITE_HOST = "www.ayto-santiurde.com"
SEDE_HOME_URL = "https://sedesantiurdedetoranzo.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/eMiservicio/41E6BF9D755E4825AF8E6B49E85B5079.asp"
SEDE_BOARD_LINK_URL = "https://sedesantiurdedetoranzo.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/Externos/ASP/enlacesPortada/EnlacesPortadaSede.asp?enlacePortada=tablon"
SEDE_HOSTS = {"sedesantiurdedetoranzo.simplificacloud.com", "simplicant01.simplificacloud.com"}
MAX_LISTING_PAGES = 100
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(r"(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s*,?\s*(\d{4})", re.I)
_EXPEDIENTE = re.compile(r"\b(?:expediente|expte\.?|exp\.?)\b(?:\s*n[úu]m(?:ero)?\.?)?\s*[:#]?\s*([A-Z0-9][A-Z0-9./-]{1,})", re.I)
_ACTA_NUMBER = re.compile(r"\bacta\s+n\s*(?:[úu]mero\s*)?([A-Z0-9][A-Z0-9./-]{1,})", re.I)
_PROCEDIMIENTO = re.compile(r"(?:procedimiento|tr[aá]mite)\s*:\s*([^.;\n]+)", re.I)
_SEDE_ROW = re.compile(r"window\.open\(['\"]([^'\"]+)['\"]", re.I)


def _iso_date(value: str) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = int(match[1]), MONTHS.get(match[2].lower()), int(match[3])
    if month is None:
        return None
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _same_site(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname == SITE_HOST


def parse_listing(html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Return every notice card on a listing page and its explicit next page."""
    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict[str, Any]] = []
    for article in soup.select("article.elementor-post"):
        title_link = article.select_one(".elementor-post__title a[href]")
        if not title_link:
            continue
        url = urljoin(page_url, unescape(title_link["href"]))
        if not _same_site(url):
            continue
        title = title_link.get_text(" ", strip=True)
        date_node = article.select_one(".elementor-post-date")
        date_value = _iso_date(date_node.get_text(" ", strip=True)) if date_node else None
        categories = sorted({
            cls.removeprefix("category-") for cls in article.get("class", [])
            if cls.startswith("category-")
        })
        identity = hashlib.sha256(url.split("#", 1)[0].encode("utf-8")).hexdigest()[:24]
        rows.append({
            "id": f"santiurde-notice-{identity}",
            "fuente": "web_municipal_tablon",
            "url": url,
            "titulo": title,
            "fecha_publicacion": date_value,
            "categorias_originales": categories,
            "categoria": categories[0] if categories else None,
            "expediente": None,
            "procedimiento": None,
            "descripcion": None,
            "adjuntos": [],
            "pagina_listado": page_url,
        })

    next_url = None
    for link in soup.select("a[href]"):
        label = link.get_text(" ", strip=True).lower()
        if "siguiente" in label:
            candidate = urljoin(page_url, unescape(link["href"]))
            if _same_site(candidate) and candidate != page_url:
                next_url = candidate
            break
    return rows, next_url


def enrich_notice(record: dict[str, Any], html: str) -> dict[str, Any]:
    """Attach the notice body, explicit expediente/procedure and document links."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".elementor-widget-theme-post-content") or soup.select_one(".entry-content")
    if not content:
        return record
    description = content.get_text("\n", strip=True)
    if description:
        record["descripcion"] = description
        match = _EXPEDIENTE.search(description)
        if match:
            record["expediente"] = match[1].rstrip(".,;")
        procedure = _PROCEDIMIENTO.search(description)
        if procedure:
            record["procedimiento"] = procedure[1].strip()
        # Preserve explicitly printed publication dates in addition to the
        # website's publication date; never infer a date from the title/URL.
        boc_date = re.search(r"Fecha\s+publicaci[oó]n\s+BOC\s*:\s*([^\n]+)", description, re.I)
        if boc_date:
            value = boc_date[1].strip()
            explicit = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
            if explicit:
                try:
                    record["fecha_publicacion_boc"] = date(int(explicit[3]), int(explicit[2]), int(explicit[1])).isoformat()
                except ValueError:
                    pass
        # Attach an explicit last day when an exhibition period gives a full
        # Spanish-language date (for example, "del 10 al 30 de junio de 2021").
        period = re.search(r"(?:plazo|exposici[oó]n)[^\n]{0,80}?\b(?:al|hasta el)\s+(\d{1,2}\s+de\s+[a-záéíóú]+\s*,?\s*\d{4})", description, re.I)
        if period:
            record["fecha_fin"] = _iso_date(period[1])
    attachments = []
    for link in content.select("a[href]"):
        target = urljoin(record["url"], unescape(link["href"]))
        parsed_target = urlparse(target)
        is_document = bool(re.search(r"\.(?:pdf|docx?|odt|xlsx?|zip)(?:$|\?)", parsed_target.path, re.I))
        is_boc_notice = parsed_target.hostname == "boc.cantabria.es" and "/boces/verAnuncioAction.do" in parsed_target.path
        if not (is_document and parsed_target.scheme == "https" or is_boc_notice and parsed_target.scheme == "https"):
            continue
        label = link.get_text(" ", strip=True)
        attachments.append({"titulo": label or target.rsplit("/", 1)[-1], "url": target})
    record["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    return record


class SantiurdeDeToranzoAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal archive scraper; no topic or date filters are applied."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ayto-santiurde.com")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "homes-municipio-santiurde-de-toranzo/1.0"})
        self.sede_session = requests.Session()
        self.sede_session.headers.update({"User-Agent": "homes-municipio-santiurde-de-toranzo/1.0"})
        self._evidence_dir = Path(os.environ["MUNICIPIO_EVIDENCE_DIR"]) if os.environ.get("MUNICIPIO_EVIDENCE_DIR") else None

    def _fetch(self, url: str, evidence_name: str) -> str:
        if not _same_site(url):
            raise ValueError(f"URL fuera del dominio municipal: {url}")
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        if not _same_site(response.url):
            raise ValueError(f"Redirección fuera del dominio municipal: {response.url}")
        if self._evidence_dir:
            self._evidence_dir.mkdir(parents=True, exist_ok=True)
            (self._evidence_dir / evidence_name).write_bytes(response.content)
        return response.text

    def _fetch_sede(self, url: str, evidence_name: str) -> tuple[str, str]:
        if urlparse(url).hostname not in SEDE_HOSTS or urlparse(url).scheme != "https":
            raise ValueError(f"URL fuera de la sede electrónica verificada: {url}")
        response = self.sede_session.get(url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname not in SEDE_HOSTS:
            raise ValueError(f"Redirección fuera de la sede electrónica verificada: {response.url}")
        if self._evidence_dir:
            self._evidence_dir.mkdir(parents=True, exist_ok=True)
            (self._evidence_dir / evidence_name).write_bytes(response.content)
        return response.text, response.url

    def _read_sede_board(self) -> tuple[list[dict[str, Any]], bool]:
        """Read the public SimplificaCloud board and each visible notice detail."""
        try:
            home, home_url = self._fetch_sede(SEDE_HOME_URL, "sede-home.html")
            soup = BeautifulSoup(home, "html.parser")
            link = next((a for a in soup.select("a[href]") if a.get_text(" ", strip=True).lower() == "tablón de anuncios"), None)
            if not link:
                return [], True
            board_url = urljoin(home_url, unescape(link["href"]))
            listing, final_board_url = self._fetch_sede(board_url, "sede-board.html")
        except Exception:
            return [], True

        soup = BeautifulSoup(listing, "html.parser")
        grid = soup.select_one("table#GridView")
        if not grid:
            return [], True
        records: list[dict[str, Any]] = []
        truncated = False
        for index, row in enumerate(grid.select("tr")[1:], start=1):
            cells = [cell.get_text(" ", strip=True) for cell in row.select("td")]
            if len(cells) < 4:
                truncated = True
                continue
            date_match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", cells[0])
            published = None
            if date_match:
                try:
                    published = date(int(date_match[3]), int(date_match[2]), int(date_match[1])).isoformat()
                except ValueError:
                    pass
            detail_match = _SEDE_ROW.search(unescape(row.get("onclick") or ""))
            detail_url = urljoin(final_board_url, unescape(detail_match[1])) if detail_match else final_board_url
            parsed_detail = urlparse(detail_url)
            query = dict(parse_qsl(parsed_detail.query))
            internal_id = query.get("numint")
            stable = internal_id or hashlib.sha256((cells[0] + "|" + cells[1] + "|" + cells[2]).encode("utf-8")).hexdigest()[:24]
            rec: dict[str, Any] = {
                "id": f"santiurde-sede-{stable.lower()}",
                "origen_fuente": "sede_electronica_tablon",
                "url": SEDE_BOARD_LINK_URL,
                "url_detalle": detail_url,
                "titulo": cells[1],
                "fecha_publicacion": published,
                "fecha_hora_fuente": cells[0],
                "procedencia": cells[2],
                "categoria": cells[3],
                "procedimiento": None,
                "expediente": None,
                "descripcion": None,
                "adjuntos": [],
            }
            try:
                detail_html, _ = self._fetch_sede(detail_url, f"sede-notice-{index:03d}.html")
                detail_soup = BeautifulSoup(detail_html, "html.parser")
                detail_text = detail_soup.get_text("\n", strip=True)
                rec["descripcion"] = detail_text
                acta = _ACTA_NUMBER.search(rec["titulo"])
                if acta:
                    rec["expediente"] = f"Acta {acta[1]}"
                for label, key in (("Anuncio válido desde:", "fecha_inicio"), ("Fecha fin:", "fecha_fin")):
                    match = re.search(re.escape(label) + r"\s*(\d{1,2})/(\d{1,2})/(\d{4})", detail_text, re.I)
                    if match:
                        try:
                            rec[key] = date(int(match[3]), int(match[2]), int(match[1])).isoformat()
                        except ValueError:
                            pass
                for label, key in (("Procedencia:", "procedencia"), ("Tipo de documento:", "categoria"), ("Origen:", "origen")):
                    match = re.search(re.escape(label) + r"\s*([^\n]+)", detail_text, re.I)
                    if match:
                        rec[key] = match[1].strip()
                rec["adjuntos"] = [
                    {"titulo": a.get_text(" ", strip=True), "url": urljoin(detail_url, unescape(a["href"]))}
                    for a in detail_soup.select("a[href]")
                    if "dlgDownloadFileAnnoncement.aspx" in a["href"]
                ]
            except Exception:
                truncated = True
            records.append(rec)
        # A header-only table may be a genuine empty list, but the live board
        # must visibly confirm that state; a generic shell is a coverage gap.
        if not records and not any(text in soup.get_text(" ", strip=True).lower() for text in ("no hay anuncios", "sin anuncios", "no se han encontrado")):
            truncated = True
        return records, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"Tablón municipal no reconocido: {board_url}")
        rows_by_id: dict[str, dict[str, Any]] = {}
        seen_pages: set[str] = set()
        listing_url: str | None = board_url
        pages = 0
        truncated = False
        while listing_url:
            canonical = listing_url.split("#", 1)[0]
            if canonical in seen_pages:
                truncated = True
                break
            if pages >= MAX_LISTING_PAGES:
                truncated = True
                break
            seen_pages.add(canonical)
            pages += 1
            try:
                page_html = self._fetch(canonical, f"listing-{pages:03d}.html")
            except Exception:
                truncated = True
                break
            page_rows, next_url = parse_listing(page_html, canonical)
            if not page_rows:
                page_text = BeautifulSoup(page_html, "html.parser").get_text(" ", strip=True).lower()
                if not any(marker in page_text for marker in ("no hay anuncios", "sin anuncios", "no se han encontrado")):
                    truncated = True
                break
            for record in page_rows:
                rows_by_id.setdefault(record["id"], record)
            listing_url = next_url

        # Detail pages carry the body text, attached documents and additional
        # explicitly labelled metadata. A failed detail is visible as a gap.
        for index, record in enumerate(rows_by_id.values(), start=1):
            try:
                detail = self._fetch(record["url"], f"notice-{index:03d}.html")
                enrich_notice(record, detail)
            except Exception:
                truncated = True
        sede_rows, sede_truncated = self._read_sede_board()
        combined = list(rows_by_id.values())
        # The same notice may be republished in both official surfaces. Merge
        # exact title/date matches and retain the metadata and links from both.
        keys = {(re.sub(r"\W+", " ", row.get("titulo", "")).strip().casefold(), row.get("fecha_publicacion")): row for row in combined}
        for row in sede_rows:
            key = (re.sub(r"\W+", " ", row.get("titulo", "")).strip().casefold(), row.get("fecha_publicacion"))
            existing = keys.get(key)
            if existing:
                existing.setdefault("fuentes_adicionales", []).append({"fuente": row["origen_fuente"], "url": row["url"], "url_detalle": row.get("url_detalle")})
                existing["adjuntos"] = list({item["url"]: item for item in existing.get("adjuntos", []) + row.get("adjuntos", [])}.values())
            else:
                combined.append(row)
                keys[key] = row
        return BoardResult(board_url=board_url, anuncios=combined, clicks=max(0, pages - 1), truncated=truncated or sede_truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
