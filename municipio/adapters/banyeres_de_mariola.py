"""Public notice board and current planning record for Banyeres de Mariola."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import HTTPCookieProcessor, Request, build_opener
from http.cookiejar import CookieJar
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://banyeresdemariola.sedipualba.es/tablondeanuncios/"
LIST = urljoin(BOARD, "default.aspx")
ARCHIVE = LIST + "?pub=false"
RSS = urljoin(BOARD, "tablon_rss.aspx")
PLAN_SOURCE = "https://www.portademariola.com/planeamiento-municipal/?lang=es"
PLAN_APPROVAL_SOURCE = "https://dogv.gva.es/datos/2024/09/17/pdf/2024_9155_es.pdf"
INE = "03021"
USER_AGENT = "homes-municipio-banyeres-de-mariola/1.0"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


class _Listing(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.row: dict[str, Any] | None = None
        self.in_date = False
        self.in_title = False
        self.text: list[str] = []
        self.options: list[str] = []
        self.hidden: dict[str, str] = {}
        self.in_page_select = False
        self.in_option = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = [(key, value or "") for key, value in attrs]
        attr = dict(attrs)
        if tag == "input" and attr.get("type", "").lower() == "hidden":
            if attr.get("name"):
                self.hidden[attr["name"]] = attr.get("value", "")
        if tag == "select" and attr.get("name") == _PAGE_SELECT:
            self.in_page_select = True
        if tag == "option" and self.in_page_select:
            self.in_option = True
        if tag == "tr":
            self.row = {"_text": [], "_date": "", "_href": "", "_alt": ""}
        elif self.row is not None:
            if tag == "a" and "anuncio.aspx?id=" in attr.get("href", ""):
                self.row["_href"] = attr["href"]
            if tag == "span" and "lblFecha" in attr.get("id", ""):
                self.in_date = True
            if tag == "img" and attr.get("alt"):
                self.row["_alt"] = attr["alt"]

    def handle_data(self, data: str) -> None:
        if self.in_option:
            self.options.append(data.strip())
        if self.row is not None:
            self.row["_text"].append(data)
            if self.in_date:
                self.row["_date"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "span":
            self.in_date = False
        if tag == "option":
            self.in_option = False
        if tag == "select":
            self.in_page_select = False
        if tag == "tr" and self.row is not None:
            row = self.row
            self.row = None
            href = html.unescape(row["_href"])
            if not href:
                return
            title = " ".join(" ".join(row["_text"]).split())
            title = re.sub(r"^\d{1,2}/\d{1,2}/\d{4}(?:\s*-\s*\d{1,2}/\d{1,2}/\d{4})?\s*", "", title)
            title = title or row["_alt"].strip()
            if not title:
                return
            dates = _DATE.findall(row["_date"])
            start = _iso("/".join(dates[0][0:2]) + "/" + dates[0][2]) if dates else None
            end = _iso("/".join(dates[1][0:2]) + "/" + dates[1][2]) if len(dates) > 1 else None
            self.rows.append({"href": href, "titulo": title, "fecha_publicacion": start, "fecha_fin": end})


class _Detail(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.description_parts: list[str] = []
        self.attachments: list[dict[str, str]] = []
        self.code = ""
        self.exposure = ""
        self._h2 = False
        self._code = False
        self._in_attachment = False
        self._attachment_title = ""
        self._attachment_url = ""
        self._p = False
        self._p_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {k: v or "" for k, v in attrs}
        if tag == "h2" and not self.title:
            self._h2 = True
        if tag == "span" and "lblCodigo" in attr.get("id", ""):
            self._code = True
        if tag == "div" and "adjunto-titulo" in attr.get("class", ""):
            self._in_attachment = True
            self._attachment_title = ""
        if tag == "a" and "adjunto-descargar" in attr.get("class", ""):
            if self.attachments:
                self.attachments[-1]["url"] = attr.get("href", "")
        if tag == "p":
            self._p = True
            self._p_parts = []

    def handle_data(self, data: str) -> None:
        if self._h2:
            self.title += data
        if self._code:
            self.code += data
        if self._in_attachment:
            self._attachment_title += data
        if self._p:
            self._p_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2":
            self._h2 = False
        if tag == "span":
            self._code = False
        if tag == "div" and self._in_attachment:
            title = " ".join(self._attachment_title.split())
            if title:
                self.attachments.append({"titulo": title, "url": ""})
            self._in_attachment = False
        if tag == "p" and self._p:
            text = " ".join(" ".join(self._p_parts).split())
            if text:
                self.description_parts.append(text)
            self._p = False


def parse_listing(page: str, board_url: str = LIST) -> tuple[list[dict[str, Any]], dict[str, str], list[str]]:
    """Return notice rows, WebForms hidden values, and archive page labels."""
    parser = _Listing()
    parser.feed(page)
    records = []
    for row in parser.rows:
        row["url"] = urljoin(board_url, row.pop("href"))
        row["id"] = "sedipualba-03021-" + row["url"].rsplit("id=", 1)[-1]
        row["fuente"] = "sedipualba"
        records.append(row)
    return records, parser.hidden, parser.options


def _rss_rows(xml: str) -> list[dict[str, Any]]:
    root = ElementTree.fromstring(xml)
    records = []
    for item in root.findall(".//item"):
        url = (item.findtext("link") or "").strip()
        title = (item.findtext("title") or "").strip()
        published = (item.findtext("pubDate") or "").strip()
        if not url or not title:
            continue
        try:
            from email.utils import parsedate_to_datetime
            posted = parsedate_to_datetime(published).date().isoformat() if published else None
        except (TypeError, ValueError, OverflowError):
            posted = None
        records.append({"id": "sedipualba-03021-" + url.rsplit("id=", 1)[-1], "url": url,
                        "titulo": title, "fecha_publicacion": posted, "fecha_fin": None,
                        "fuente": "sedipualba"})
    return records


def _plan_links(page: str) -> list[dict[str, str]]:
    parser = _PlanLinks()
    parser.feed(page)
    return parser.links


class _PlanLinks(HTMLParser):
    LABELS = ("Texto Normas Subsidiarias", "Plano Normativa", "Edicto Aprobación Definitiva BOP",
              "Clasificación de Suelo", "Situación de Vías Pecuarias", "Estructura General", "Fichas UE")

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self.href = ""
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {k: v or "" for k, v in attrs}
        if tag == "a" and attr.get("href"):
            self.href, self.parts = attr["href"], []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            title = " ".join(" ".join(self.parts).split())
            if any(label.lower() in title.lower() for label in self.LABELS):
                self.links.append({"titulo": title, "url": self.href.replace("http://", "https://", 1)})
            self.href, self.parts = "", []


class BanyeresDeMariolaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.portademariola.com")

    def read_anuncios(self, board_url: str, *, fetch: Callable[[str, bytes | None], str] | None = None) -> BoardResult:
        opener = build_opener(HTTPCookieProcessor(CookieJar()))

        def live_fetch(url: str, data: bytes | None = None) -> str:
            request = Request(url, data=data, headers={"User-Agent": USER_AGENT,
                "Content-Type": "application/x-www-form-urlencoded" if data is not None else "text/html"})
            with opener.open(request, timeout=40) as response:
                body = response.read(5_000_001)
                if len(body) > 5_000_000:
                    raise ValueError("Respuesta Sedipualb@ supera 5 MB")
                return body.decode(response.headers.get_content_charset() or "utf-8", "replace")
        fetch_page = fetch or live_fetch

        first_url = board_url.rstrip("/") + "/default.aspx"
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        try:
            current, _, _ = parse_listing(fetch_page(first_url, None), first_url)
            for rec in current:
                records.setdefault(rec["id"], rec)
        except Exception:
            truncated = True
        # Official RSS is another exposed view of currently published notices.
        try:
            for rec in _rss_rows(fetch_page(urljoin(first_url, "tablon_rss.aspx"), None)):
                records.setdefault(rec["id"], rec)
        except Exception:
            truncated = True

        archive_url = first_url + "?pub=false"
        page_count = 0
        try:
            archive_page = fetch_page(archive_url, None)
            page_rows, hidden, page_labels = parse_listing(archive_page, archive_url)
            if not page_rows or not page_labels:
                raise ValueError("El archivo público Sedipualb@ no expone anuncios o selector de páginas")
            page_count = len(page_labels)
            if page_count > 100:
                raise ValueError(f"Número de páginas del archivo inesperado: {page_count}")
            seen_pages = {frozenset(rec["id"] for rec in page_rows)}
            for rec in page_rows:
                records.setdefault(rec["id"], rec)
            # WebForms posts each page selector value with the latest view state and
            # cookie. This is the site's public pagination, not a guessed page URL.
            for index in range(1, page_count):
                fields = dict(hidden)
                fields.update({"__EVENTTARGET": _PAGE_SELECT, "__EVENTARGUMENT": "", _PAGE_SELECT: str(index)})
                try:
                    page = fetch_page(archive_url, urlencode(fields).encode("utf-8"))
                except Exception:
                    truncated = True
                    break
                rows, next_hidden, _ = parse_listing(page, archive_url)
                fingerprint = frozenset(rec["id"] for rec in rows)
                if not rows or fingerprint in seen_pages:
                    truncated = True
                    break
                seen_pages.add(fingerprint)
                for rec in rows:
                    records.setdefault(rec["id"], rec)
                hidden = next_hidden
        except Exception:
            truncated = True

        if not records:
            raise ValueError("El tablón, RSS y archivo no proporcionaron anuncios verificables")

        # Detail pages carry official descriptions, publication code, and direct
        # downloadable files. Keep each listing item if detail enrichment fails.
        enriched: list[dict[str, Any]] = []
        for rec in records.values():
            try:
                detail_html = fetch_page(rec["url"], None)
                detail = _Detail()
                detail.feed(detail_html)
                code_match = re.search(r"(\d+)", detail.code)
                if code_match:
                    rec["codigo_anuncio"] = code_match.group(1)
                if detail.title:
                    rec["titulo"] = " ".join(detail.title.split())
                description = " ".join(detail.description_parts)
                if description:
                    rec["descripcion"] = description
                attachments = [{**item, "url": urljoin(rec["url"], item["url"])} for item in detail.attachments]
                if attachments:
                    rec["adjuntos"] = attachments
                rec["url_fuente"] = rec["url"]
            except Exception:
                truncated = True
                rec["url_fuente"] = rec["url"]
            enriched.append(rec)
        return BoardResult(board_url=first_url, anuncios=enriched, clicks=max(page_count - 1, 0), truncated=truncated)

    @staticmethod
    def parse_projects(page: str) -> list[dict[str, Any]]:
        links = _plan_links(page)
        base_documents = [item for item in links if item["titulo"].startswith(("Texto Normas", "Plano Normativa", "Edicto"))]
        if len(base_documents) != 3:
            raise ValueError("La página municipal ya no acredita las NNSS y sus documentos base")
        source_links = [*links, {"titulo": "DOGV 9938: antecedentes y aprobación de las NNSS", "url": PLAN_APPROVAL_SOURCE}]
        identity = "https://www.portademariola.com/planeamiento-municipal/|NNSS-1997"
        return [{"id": "banyeres-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
                 "municipio": "Banyeres de Mariola", "codigo_ine": INE,
                 "titulo": "Normas Subsidiarias de Planeamiento de Banyeres de Mariola",
                 "tipo": "Normas Subsidiarias", "fase": "vigente",
                 "fecha": None, "fecha_publicacion": "1997-11-05", "fecha_aprob": "1997-07-28",
                 "url": PLAN_SOURCE, "url_documento": base_documents[0]["url"],
                 "documentos": source_links, "source": "ayuntamiento", "origen": "planeamiento_municipal",
                 "descripcion": "Planeamiento general municipal vigente. El DOGV 9938 identifica la aprobación por la Comisión Territorial de Urbanismo el 28/07/1997 y su publicación en BOP n.º 254 el 05/11/1997.",
                 "lat": None, "lon": None, "geometry": None,
                 "publication_ready": False,
                 "geometry_status": "La fuente publica documentos e instrumentos, sin geometría vectorial verificada."}]

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLAN_SOURCE, headers={"User-Agent": USER_AGENT})
        from urllib.request import urlopen
        with urlopen(request, timeout=40) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Página de planeamiento supera 2 MB")
            rows = self.parse_projects(body.decode(response.headers.get_content_charset() or "utf-8", "replace"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLAN_SOURCE, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
