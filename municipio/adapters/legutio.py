"""Public notice boards and planning pages for Legutio."""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import unquote, urlencode, urljoin
from urllib.request import HTTPCookieProcessor, Request, build_opener
import http.cookiejar

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://www.legutio.eus/es/ayuntamiento/bandos-y-anuncios"
BOARD_EU_URL = "https://www.legutio.eus/eu/udala/bandoak-eta-iragarkiak"
SEAT_URL = "https://udalenegoitza.araba.eus/legutio/web/tablonEdictos.do?entidad=LEGUTIANO&idioma=1&opcion=0"
PLANNING_URL = "https://www.legutio.eus/es/servicios-municipales/urbanismo"
PGOU_URL = "https://www.legutio.eus/es/ayuntamiento/pgou-repensemos-legutio"
UA = "homes-municipio-legutio/1.0"


def _iso_dmy(value: str | None, *, short_year_first: bool = False) -> str | None:
    year_first = re.search(r"(?<!\d)(\d{4})[./-](\d{1,2})[./-](\d{1,2})(?!\d)", value or "")
    if year_first:
        try:
            return date(int(year_first[1]), int(year_first[2]), int(year_first[3])).isoformat()
        except ValueError:
            return None
    if short_year_first:
        short = re.search(r"(?<!\d)(\d{2})[./-](\d{1,2})[./-](\d{1,2})(?!\d)", value or "")
        if short:
            try:
                return date(2000 + int(short[1]), int(short[2]), int(short[3])).isoformat()
            except ValueError:
                return None
    match = re.search(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})(?!\d)", value or "")
    if not match:
        return None
    try:
        year = int(match[3])
        if year < 100:
            year += 2000
        return date(year, int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


class _NoticeRows(HTMLParser):
    """Extract link rows from the municipal Drupal attachment archive."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self._row: dict[str, str] | None = None
        self._in_link = False
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "tr":
            self._row = {}
        elif tag == "a" and self._row is not None and (attrs.get("href") or "").startswith("/sites/default/files/"):
            self._in_link = True
            self._row["href"] = str(attrs["href"])
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._in_link:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_link and self._row is not None:
            self._row["title"] = " ".join("".join(self._text).split())
            self._in_link = False
        elif tag == "tr" and self._row is not None:
            if self._row.get("href") and self._row.get("title"):
                self.rows.append(self._row)
            self._row = None


class _PageLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href: str | None = None
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((" ".join("".join(self.parts).split()), self.href))
            self.href = None
            self.parts = []


def parse_municipal_archive(page: str, source_url: str = BOARD_URL) -> list[dict[str, Any]]:
    parsed = _NoticeRows()
    parsed.feed(page)
    if not any(label in html.unescape(page) for label in ("Bandos y anuncios", "Bandoak eta Iragarkiak")) or not parsed.rows:
        raise ValueError("El archivo municipal no muestra la tabla oficial de bandos y anuncios")
    result = []
    for row in parsed.rows:
        url = urljoin(source_url, row["href"])
        title = row["title"]
        doc_identity = _archive_document_identity(row["href"], title)
        result.append({
            "id": "legutio-web-" + hashlib.sha256(doc_identity.encode()).hexdigest()[:20],
            "fuente_origen": "web_municipal_eu" if "/eu/" in source_url else "web_municipal_es",
            "identidad_documento": doc_identity,
            "url": source_url,
            "titulo": title,
            "fecha_publicacion": None,
            "fecha_indicada": _iso_dmy(title, short_year_first="/eu/" in source_url),
            "url_documento": url,
            "adjuntos": [{"titulo": title, "url": url}],
        })
    return result


_TRANSLATED_ARCHIVE_FILES = {
    "etxebizitzak birgaitzeko (pertsona fisikoak) afaren dirulaguntza.pdf":
        "ayudas dfa rehabilitación viviendas (personas físicas).pdf",
    "bake epaile titularraren eta ordezkoaren karguak betetzeko eskaera.doc":
        "solicitud cobertura cargo juez de paz.doc",
    "bake epaile titularraren eta ordezkoaren karguak betetzeko deialdia.pdf":
        "convocatoria para la cobertura de los cargos de juez de paz titular y sustituto.pdf",
    "bandoa jai batzordea [25-02-12].pdf": "bando comisión de fiestas[12-02-25].pdf",
}


def _archive_document_identity(href: str, title: str) -> str:
    filename = unquote(html.unescape(href.rsplit("/", 1)[-1]))
    filename = re.sub(r"(?:_\d+)+(?=\.[^.]+$)", "", filename)
    filename = filename.casefold()
    filename = _TRANSLATED_ARCHIVE_FILES.get(filename, filename)
    return "legutio-archive:" + filename


def _next_archive_page(page: str, current_url: str) -> str | None:
    # Drupal's pager uses rel=next (and the standard pager__item--next class).
    match = re.search(
        r'<a(?=[^>]*\brel=["\']next["\'])(?=[^>]*\bhref=["\']([^"\']+))[^>]*>',
        page, re.I,
    )
    if not match:
        match = re.search(
            r'<li[^>]*pager__item--next[^>]*>\s*<a[^>]*href=["\']([^"\']+)', page, re.I | re.S
        )
        if not match:
            return None
        href = match.group(1)
    else:
        href = match.group(1)
    return urljoin(current_url, html.unescape(href))


def _decode_js_array(raw: str) -> list[str]:
    # Each array item in this official response is a simple JS quoted string.
    values = re.findall(r"(?:'((?:\\.|[^'\\])*)'|\"((?:\\.|[^\"\\])*)\")", raw, re.S)
    decoded = []
    for single, double in values:
        token = single if single else double
        token = token.replace("\\/", "/")
        try:
            decoded.append(json.loads('"' + token.replace('"', '\\"') + '"'))
        except json.JSONDecodeError:
            decoded.append(token.replace("\\'", "'").replace("\\n", " "))
    return decoded


def _decode_js_string(value: str) -> str:
    try:
        return json.loads('"' + value.replace('"', '\\"') + '"')
    except json.JSONDecodeError:
        return value.replace("\\u", "u").replace("\\'", "'")


def parse_seat_results(response: str, board_url: str = SEAT_URL) -> list[dict[str, Any]]:
    """Parse all edicts emitted by the eXperta public search response."""
    rows = []
    for match in re.finditer(r"listaJS\[j\]\s*=\s*\[(.*?)\]\s*;", response, re.S):
        fields = _decode_js_array(match.group(1))
        if len(fields) < 10:
            continue
        record_id, expediente, _unused2, _unused3, category, _unused5, pub, end, description, origin = fields[:10]
        # Official eXperta date strings use D/M/Y H:M; keep the dated fields only.
        title = html.unescape(category).strip()
        if not title:
            continue
        stable = f"{record_id}|{expediente}|{title}"
        attachments = []
        # Supporting document links are rendered through verDoc(id); preserve
        # the official document identifiers without inventing a GET URL.
        block_start = match.start()
        next_start = response.find("listaJS[j]", match.end())
        block = response[block_start: next_start if next_start >= 0 else len(response)]
        docs = re.findall(r"verDoc\((\d+)\);.*?>(.*?)</a>", block, re.S)
        for doc_id, label in docs:
            label = re.sub(r"<[^>]+>", " ", label)
            label = " ".join(_decode_js_string(html.unescape(label)).split())
            attachments.append({
                "documento_id": doc_id,
                "titulo": label,
                "url": "https://udalenegoitza.araba.eus/legutio/web/tablonEdictos.do?" +
                       urlencode({"entidad": "LEGUTIANO", "idioma": "1", "opcion": "6", "idDoc": doc_id}),
            })
        rec: dict[str, Any] = {
            "id": "legutio-experta-" + hashlib.sha256(stable.encode()).hexdigest()[:20],
            "fuente_origen": "sede_electronica_diputacion",
            "sede": "udalenegoitza.araba.eus",
            "documento_id": record_id,
            "expediente": expediente or None,
            "titulo": title,
            "procedencia": origin or None,
            "descripcion": html.unescape(description).strip() or None,
            "url": board_url,
            "fecha_publicacion": _iso_dmy(pub),
            "fecha_fin": _iso_dmy(end),
            "adjuntos": attachments,
            "metadatos_sede": {f"campo_{i}": value for i, value in enumerate(fields) if value},
        }
        # The response exposes no distinct publication category; retain any
        # source values in metadatos_sede instead of guessing one from the title.
        if fields[2] or fields[3]:
            rec["categoria"] = fields[2] or fields[3]
        rows.append(rec)
    if not rows:
        raise ValueError("La respuesta de eXperta no confirma avisos ni una lista vacía explícita")
    return rows


def _dedupe_notices(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    by_content: dict[tuple[str, str, str], str] = {}
    for item in items:
        title = " ".join(str(item.get("titulo") or "").casefold().split())
        pub = str(item.get("fecha_publicacion") or "")
        file_url = str(item.get("url_documento") or "")
        expediente = str(item.get("expediente") or "").casefold()
        archive_identity = str(item.get("identidad_documento") or "")
        key = ("archive", archive_identity, "") if archive_identity else (
            (title, pub, expediente) if title and (pub or expediente) else ("", "", "")
        )
        if not any(key) and file_url:
            key = ("", "", file_url)
        duplicate = by_content.get(key) if any(key) else None
        if duplicate:
            current = by_id[duplicate]
            for field, value in item.items():
                if field in {"adjuntos"}:
                    existing = current.setdefault(field, [])
                    seen = {(a.get("url"), a.get("documento_id"), a.get("titulo")) for a in existing}
                    existing.extend(a for a in value if (a.get("url"), a.get("documento_id"), a.get("titulo")) not in seen)
                elif field == "titulo" and value != current.get(field):
                    alternatives = current.setdefault("titulos_alternativos", [])
                    if value not in alternatives:
                        alternatives.append(value)
                elif field == "fecha_indicada" and value and value != current.get(field):
                    alternatives = current.setdefault("fechas_indicadas_alternativas", [])
                    entry = {"fecha": value, "fuente": item.get("fuente_origen"), "titulo": item.get("titulo")}
                    if entry not in alternatives:
                        alternatives.append(entry)
                elif field == "fuente_origen":
                    sources = current.setdefault("fuentes_origen", [current[field]])
                    if value not in sources:
                        sources.append(value)
                elif not current.get(field) and value:
                    current[field] = value
            continue
        by_id[item["id"]] = item
        if any(key):
            by_content[key] = item["id"]
    return list(by_id.values())


def _fetch(opener: Any, url: str, *, data: bytes | None = None, referer: str | None = None) -> str:
    headers = {"User-Agent": UA}
    if referer:
        headers["Referer"] = referer
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
    request = Request(url, data=data, headers=headers)
    with opener.open(request, timeout=40) as response:
        body = response.read(8_000_001)
        if len(body) > 8_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        charset = response.headers.get_content_charset() or "utf-8"
        return body.decode(charset, "replace")


def _read_sources(fetch: Callable[[str, bytes | None, str | None], str] | None = None) -> BoardResult:
    if fetch is None:
        opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        fetch = lambda url, data, referer: _fetch(opener, url, data=data, referer=referer)
    archive: list[dict[str, Any]] = []
    truncated = False
    visited: set[str] = set()
    for archive_url in (BOARD_URL, BOARD_EU_URL):
        page_url: str | None = archive_url
        while page_url and page_url not in visited and len(visited) < 60:
            visited.add(page_url)
            try:
                archive_html = fetch(page_url, None, None)
                archive.extend(parse_municipal_archive(archive_html, page_url))
                page_url = _next_archive_page(archive_html, page_url)
            except Exception:  # noqa: BLE001 - preserve other official source results
                truncated = True
                break
        if page_url:
            truncated = True

    # Open a public session, then submit every search field blank. The default
    # date window on the seat is only a UI convenience and would omit older
    # public edicts; the blank filter captures its complete exposed register.
    seat: list[dict[str, Any]] = []
    try:
        fetch(SEAT_URL, None, None)
        form = urlencode({
            "opcion": "5", "idDoc": "", "tip_pub": "", "procedencia": "",
            "fechaDesde": "", "fechaHasta": "", "desc": "", "referencia": "",
        }).encode()
        seat_html = fetch(SEAT_URL.split("?", 1)[0] + "?entidad=LEGUTIANO&idioma=1", form, SEAT_URL)
        seat = parse_seat_results(seat_html)
    except Exception:  # noqa: BLE001 - keep the municipal archive union
        truncated = True

    return BoardResult(board_url=BOARD_URL, anuncios=_dedupe_notices(archive + seat), clicks=len(visited) + 1, truncated=truncated)


class LegutioAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.legutio.eus")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # board_url is fixed to the official municipal archive by the manifest;
        # the dedicated Diputación-hosted municipal edict board is also included.
        return _read_sources()

    @staticmethod
    def parse_planning(page: str) -> list[dict[str, Any]]:
        if "Planeamiento vigente" not in page or "NORMAS SUBSIDIARIAS DE PLANEAMIENTO" not in page:
            raise ValueError("La página municipal ya no acredita el planeamiento vigente")
        if "Nuevo PGOU" not in page or "Avance de planeamiento" not in page:
            raise ValueError("La página municipal ya no expone el proceso de revisión del PGOU")
        page_links = _PageLinks()
        page_links.feed(page)
        docs = []
        for desired in ("Avance de planeamiento", "Documento de inicio de evaluación ambiental"):
            link = next((href for title, href in page_links.links if title.casefold() == desired.casefold()), None)
            if not link:
                raise ValueError(f"La fuente municipal no expone el documento {desired}")
            docs.append({"titulo": desired, "url": urljoin(PLANNING_URL, link)})
        return [{
            "id": "legutio-proy-" + hashlib.sha256(PGOU_URL.encode()).hexdigest()[:14],
            "municipio": "Legutio", "codigo_ine": "01058",
            "titulo": "Nuevo Plan General de Ordenación Urbana de Legutio (PGOU)",
            "tipo": "PGOU", "fase": "avance de planeamiento",
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": PGOU_URL, "url_documento": docs[0]["url"],
            "source": "ayuntamiento", "origen": "planeamiento_municipal",
            "descripcion": "La página municipal identifica las Normas Subsidiarias vigentes y documenta el proceso de revisión del PGOU, incluido el Avance de planeamiento. No asigna fecha de aprobación/publicación al Avance.",
            "documentos": docs,
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se publican geometrías del expediente en la página municipal consultada",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        page = _fetch(build_opener(), PLANNING_URL)
        rows = self.parse_planning(page)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
