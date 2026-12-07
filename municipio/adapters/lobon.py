"""Public, topic-agnostic notice reader for Lobón's official boards."""

from __future__ import annotations

import hashlib
import html
import http.cookiejar
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


MUNICIPAL_BOARD = "https://lobon.es/tablon.php"
MUNICIPAL_ATOM = "https://lobon.es/atomtablon.php"
MUNICIPAL_BOP = "https://lobon.es/bop.php"
DIPUTATION_BOARD = "https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&ent_id=138&idioma=1"
DIPUTATION_AJAX = "https://accede.dip-badajoz.es/sede/tablonElectronico.do"
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_ISSUE = re.compile(r"\[(\d{1,5}/\d{4})\]")
_NEXT = {"siguiente", "next", "›", "»", "siguiente página"}


def _iso_dmy(value: str | None) -> str | None:
    if not value:
        return None
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


def _iso_spanish(value: str) -> str | None:
    m = re.search(r"(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})", html.unescape(value), re.I)
    if not m:
        return None
    month = _MONTHS.get(m[2].lower())
    if not month:
        return None
    try:
        return date(int(m[3]), month, int(m[1])).isoformat()
    except ValueError:
        return None


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self.current: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {k: v or "" for k, v in attrs}
        if tag.lower() == "a" and attrs_dict.get("href"):
            self.current = {"href": attrs_dict["href"], "text": "", "rel": attrs_dict.get("rel", "")}
            self.links.append(self.current)

    def handle_data(self, data: str) -> None:
        if self.current is not None:
            self.current["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a":
            self.current = None


def _dotted_text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def parse_municipal_board(page: str, board_url: str = MUNICIPAL_BOARD) -> list[dict[str, Any]]:
    """Parse visible municipal Tablón links. Atom parsing supplies full dates/content."""
    parser = _Links()
    parser.feed(page)
    rows = []
    for link in parser.links:
        absolute = urljoin(board_url, link["href"])
        if "ver_txt.php" not in urlparse(absolute).path:
            continue
        title = _dotted_text(link["text"])
        if not title:
            continue
        match = re.search(r"[?&]pag=(\d+)", absolute)
        key = match.group(1) if match else absolute
        rows.append({
            "id": f"lobon-web-{key}", "fuente_origen": "lobon_web_tablon", "sede": "lobon.es",
            "documento_id": key, "url": absolute, "titulo": title,
            "fecha_publicacion": None, "fecha_fin": None, "expediente": None,
            "categoria": None, "descripcion": None, "procedimiento": None,
            "adjuntos": [],
        })
    return rows


def parse_atom(feed: str) -> list[dict[str, Any]]:
    root = ET.fromstring(feed)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    rows = []
    for entry in root.findall("a:entry", ns):
        title = _dotted_text(entry.findtext("a:title", default="", namespaces=ns))
        if not title:
            continue
        entry_id = entry.findtext("a:id", default="", namespaces=ns)
        href = next((el.get("href") for el in entry.findall("a:link", ns)
                     if el.get("rel", "alternate") == "alternate" and el.get("href")), None)
        if not href:
            continue
        content = entry.findtext("a:content", default="", namespaces=ns)
        published = _iso_spanish(content)
        page_id = entry_id.rsplit(":", 1)[-1] or urllib.parse.urlparse(href).query
        docs = []
        parser = _Links()
        parser.feed(content)
        for link in parser.links:
            parsed_attachment = urlparse(link["href"])
            if parsed_attachment.scheme in {"https", "http"} and parsed_attachment.hostname and " " not in parsed_attachment.netloc:
                docs.append({"titulo": _dotted_text(link["text"]) or None, "url": link["href"]})
        desc = re.sub(r"<[^>]+>", " ", content)
        desc = _dotted_text(desc)
        rows.append({
            "id": f"lobon-web-{page_id}", "fuente_origen": "lobon_web_tablon", "sede": "lobon.es",
            "documento_id": page_id, "url": urljoin(MUNICIPAL_BOARD, href), "titulo": title,
            "fecha_publicacion": published, "fecha_fin": None, "expediente": None,
            "categoria": None, "descripcion": desc or None, "procedimiento": None,
            "adjuntos": docs,
        })
    return rows


def parse_bop_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    parser = _Links()
    parser.feed(page)
    rows: dict[str, dict[str, Any]] = {}
    next_url = None
    for link in parser.links:
        absolute = urljoin(page_url, html.unescape(link["href"]))
        title = _dotted_text(link["text"])
        if "dip-badajoz.es/bop/ventana_anuncio.php" in absolute:
            query = urllib.parse.parse_qs(urlparse(absolute).query)
            issue = _ISSUE.search(title)
            pubdate = None
            requested = (query.get("FechaSolicitada") or [""])[0]
            if re.fullmatch(r"\d{8}0000", requested):
                try:
                    pubdate = date(int(requested[:4]), int(requested[4:6]), int(requested[6:8])).isoformat()
                except ValueError:
                    pass
            ident = (query.get("id_anuncio") or [None])[0]
            if ident and title:
                rows[ident] = {
                    "id": f"lobon-bop-{ident}", "fuente_origen": "lobon_bop_municipal", "sede": "dip-badajoz.es",
                    "documento_id": ident, "url": absolute, "titulo": title,
                    "fecha_publicacion": pubdate, "fecha_fin": None,
                    "expediente": issue.group(1) if issue else None,
                    "categoria": None, "descripcion": None, "procedimiento": None, "adjuntos": [],
                }
        elif title.strip().lower() in _NEXT or link["rel"].lower() == "next":
            if absolute != page_url:
                next_url = absolute
    return list(rows.values()), next_url


def parse_diputacion_rows(payload: dict[str, Any], board_url: str) -> list[dict[str, Any]]:
    if payload.get("error"):
        raise ValueError(f"tablón Diputación: {payload.get('msgError') or 'respuesta con error'}")
    records = payload.get("listaExpedientes")
    if not isinstance(records, list):
        raise ValueError("tablón Diputación: respuesta sin listaExpedientes")
    rows = []
    for item in records:
        exp_id = str(item.get("idExp") or "").strip()
        title = _dotted_text(str(item.get("nombre") or ""))
        if not exp_id or not title:
            continue
        rows.append({
            "id": f"lobon-dip-badajoz-exp-{exp_id}", "fuente_origen": "lobon_tablon_virtual",
            "sede": "accede.dip-badajoz.es", "documento_id": exp_id, "url": board_url,
            "titulo": title, "fecha_publicacion": _iso_dmy(item.get("fechaPublicacion")),
            "fecha_fin": _iso_dmy(item.get("fechaCaducidad")),
            "fecha_creacion": _iso_dmy(item.get("fechaCreacion")),
            "expediente": f"{item.get('anno', '')}/{item.get('codigo', '')}".strip("/"),
            "categoria": item.get("tipoDes") or None,
            "descripcion": None, "procedimiento": item.get("estadoDes") or None, "adjuntos": [],
        })
    return rows


class LobonAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads municipal site Tablón + Atom archive, public Diputación board, and Lobón BOP mirror."""

    def backfill_licencias(self, out_jsonl):
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"status": "skipped", "rows": 0, "reason": "No se verificó una fuente municipal fiable de proyectos urbanísticos."}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def _open(self, url: str, opener: urllib.request.OpenerDirector) -> bytes:
        req = urllib.request.Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-lobon/1.0")})
        with opener.open(req, timeout=30) as response:
            return response.read()

    def _diputacion(self, opener: urllib.request.OpenerDirector) -> list[dict[str, Any]]:
        page = self._open(DIPUTATION_BOARD, opener).decode("ISO-8859-1")
        token_match = re.search(r"<input[^>]*name=['\"]CSRFToken['\"][^>]*>", page, re.I)
        if not token_match:
            raise ValueError("tablón Diputación: falta token público de sesión")
        token = re.search(r"value=['\"]([^'\"]+)", token_match.group(0), re.I)
        if not token:
            raise ValueError("tablón Diputación: token público vacío")
        data = urllib.parse.urlencode({
            "opcion": "consultar", "opc_id": "268", "ent_id": "138",
            "subseccion": "TABLONVIRTUAL", "CSRFToken": token.group(1),
        }).encode("ascii")
        req = urllib.request.Request(DIPUTATION_AJAX, data=data, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-lobon/1.0"),
            "Referer": DIPUTATION_BOARD, "X-Requested-With": "XMLHttpRequest",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        })
        with opener.open(req, timeout=30) as response:
            payload = json.loads(response.read().decode("ISO-8859-1"))
        return parse_diputacion_rows(payload, DIPUTATION_BOARD)

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        rows: dict[str, dict[str, Any]] = {}
        failures = []
        pages = 0

        # Website public board and its official feed are the same archive; merge
        # fields by stable municipal document ID, retaining Atom attachment links.
        try:
            page = self._open(board_url or MUNICIPAL_BOARD, opener).decode("utf-8", "replace")
            pages += 1
            for record in parse_municipal_board(page, board_url or MUNICIPAL_BOARD):
                rows[record["id"]] = record
            feed = self._open(MUNICIPAL_ATOM, opener).decode("utf-8", "replace")
            pages += 1
            for record in parse_atom(feed):
                rows[record["id"]] = {**rows.get(record["id"], {}), **record}
        except Exception as exc:  # each source is optional to preserve other official records
            failures.append(f"web/Atom: {type(exc).__name__}: {exc}")

        try:
            for record in self._diputacion(opener):
                rows.setdefault(record["id"], record)
            pages += 2  # public board page and its JSON listing request
        except Exception as exc:
            failures.append(f"tablón Diputación: {type(exc).__name__}: {exc}")

        # The municipality publishes its own BOP-filtered mirror, a separate
        # municipal issue archive. Follow an exposed next link and detect loops.
        next_url: str | None = MUNICIPAL_BOP
        seen: set[str] = set()
        bop_ok = False
        while next_url:
            if next_url in seen:
                failures.append(f"BOP municipal: pagination loop at {next_url}")
                break
            seen.add(next_url)
            try:
                page_bytes = self._open(next_url, opener)
                page_html = page_bytes.decode("utf-8", "replace")
                page_rows, following = parse_bop_page(page_html, next_url)
                pages += 1
                bop_ok = True
                for record in page_rows:
                    rows.setdefault(record["id"], record)
                next_url = following
            except Exception as exc:
                failures.append(f"BOP municipal: {type(exc).__name__}: {exc}")
                next_url = None

        if not rows:
            raise RuntimeError("no se capturaron anuncios de fuentes oficiales; " + "; ".join(failures or ["fuentes vacías/no verificadas"]))
        # Failures anywhere mean we cannot claim the union is complete.
        return BoardResult(board_url=board_url or MUNICIPAL_BOARD, anuncios=list(rows.values()),
                           clicks=max(0, pages - 1), truncated=bool(failures))
