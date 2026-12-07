"""Public notices and planning records for Ribera Baja / Erriberabeitia."""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

NEWS_URL = "https://www.riberabaja.eus/noticias/"
BOTHA_URL = "https://www.riberabaja.eus/botha/"
URBANISMO_URL = "https://www.riberabaja.eus/urbanismo/"
BOARD_URL = "https://udalenegoitza.araba.eus/erriberabeitia/web/tablonEdictos.do?opcion=0&entidad=RBAJA&idioma=1"
USER_AGENT = "homes-municipio-ribera-baja/1.0"
_SPANISH_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_WP_PAGE_PARAM = "query-14bf9e2f-page"
_BOTHA_FILE = re.compile(r"[?&]File=([^&]+\.xml)", re.I)
_JS_ROW = re.compile(r"listaJS\[j\]\s*=\s*\[(.*?)\];", re.S)
_JS_STRING = re.compile(r"'((?:\\.|[^'\\])*)'", re.S)
_EXPERTA_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}))?")
_HTML_TAG = re.compile(r"<[^>]+>")


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_HTML_TAG.sub(" ", value))).strip()


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    match = _EXPERTA_DATE.search(value)
    if match:
        day, month, year = (int(match.group(i)) for i in (1, 2, 3))
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    match = re.search(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", value.lower())
    if match and match.group(2) in _SPANISH_MONTHS:
        try:
            return date(int(match.group(3)), _SPANISH_MONTHS[match.group(2)], int(match.group(1))).isoformat()
        except ValueError:
            return None
    return None


def _stable_id(key: str) -> str:
    return "ribera-baja-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]


def _notice_tokens(title: str) -> set[str]:
    normalized = unicodedata.normalize("NFKD", title.lower()).encode("ascii", "ignore").decode("ascii")
    words = set(re.sub(r"[^a-z0-9]+", " ", normalized).split())
    return words - {
        "publicacion", "documentos", "expediente", "aprobacion", "inicial", "definitiva",
        "ayuntamiento", "municipio", "ribera", "baja", "erriberabeitia", "de", "del", "la",
        "el", "las", "los", "en", "por", "para", "sobre", "numero", "del", "pleno",
    }


def _same_botha_publication(board_record: dict[str, Any], mirror_record: dict[str, Any]) -> bool:
    if board_record.get("fuente_original") != "tablon_edictos_experta" or mirror_record.get("fuente_original") != "botha_municipal_mirror":
        return False
    if not board_record.get("fecha_publicacion") or board_record.get("fecha_publicacion") != mirror_record.get("fecha_publicacion"):
        return False
    board_issue = str(board_record.get("numero_boletin") or "")
    mirror_issue = str(mirror_record.get("numero_boletin") or "")
    if not board_issue or not mirror_issue.endswith("-" + board_issue):
        return False
    left, right = _notice_tokens(board_record.get("titulo", "")), _notice_tokens(mirror_record.get("titulo", ""))
    if not left or not right:
        return False
    return len(left & right) / min(len(left), len(right)) >= 0.65


def _merge_source_record(primary: dict[str, Any], secondary: dict[str, Any]) -> None:
    primary.setdefault("fuentes_adicionales", []).append({
        "fuente": secondary.get("fuente_original"),
        "url": secondary.get("url"),
        "fuente_url": secondary.get("fuente_url"),
    })
    for field in ("categoria", "procedimiento", "descripcion", "expediente", "procedencia", "organo", "fecha_fin"):
        if not primary.get(field) and secondary.get(field):
            primary[field] = secondary[field]
    for attachment in secondary.get("archivos", []):
        if attachment not in primary.setdefault("archivos", []):
            primary["archivos"].append(attachment)


def parse_news_page(page_html: str, page_url: str = NEWS_URL) -> tuple[list[dict[str, Any]], int]:
    """Parse all municipal news-list entries, without category or date filters."""
    soup = BeautifulSoup(page_html, "html.parser")
    page_number = 1
    max_page = 1
    for anchor in soup.select("a[href]"):
        query = parse_qs(urlparse(urljoin(page_url, anchor["href"])).query)
        raw_page = query.get(_WP_PAGE_PARAM, [None])[0]
        if raw_page and raw_page.isdigit():
            max_page = max(max_page, int(raw_page))
    current = parse_qs(urlparse(page_url).query).get(_WP_PAGE_PARAM, ["1"])[0]
    if current.isdigit():
        page_number = int(current)
    rows: list[dict[str, Any]] = []
    for card in soup.select(".post.type-post"):
        anchor = card.select_one("a[href]")
        title_node = card.select_one("h1, h2, h3, h4")
        if not anchor:
            continue
        title = _clean(title_node.decode_contents() if title_node else anchor.get_text(" ", strip=True))
        if not title:
            continue
        article_url = urljoin(page_url, anchor["href"]).split("#", 1)[0]
        time_node = card.select_one("time[datetime]")
        date_text = (time_node.get("datetime") if time_node else None) or card.get_text(" ", strip=True)
        publication_date = _iso_date(date_text)
        if time_node and time_node.get("datetime"):
            try:
                publication_date = datetime.fromisoformat(time_node["datetime"].replace("Z", "+00:00")).date().isoformat()
            except ValueError:
                pass
        category = None
        category_anchor = card.select_one("a[rel~='category'], .cat-links a")
        if category_anchor:
            category = _clean(category_anchor.get_text(" ", strip=True)) or None
        if not category:
            classes = [c.removeprefix("category-") for c in card.get("class", []) if c.startswith("category-")]
            category = ", ".join(classes) or None
        rows.append({
            "id": _stable_id("notice|" + article_url),
            "fuente_original": "noticias_municipales",
            "fuente_url": page_url,
            "url": article_url,
            "titulo": title,
            "fecha_publicacion": publication_date,
            "fecha_fin": None,
            "categoria": category,
            "procedimiento": None,
            "descripcion": None,
            "expediente": None,
            "archivos": [],
        })
    return rows, max_page


def _bopha_rows(page_html: str, page_url: str = BOTHA_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page_html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href*='Resultado.aspx?File=']"):
        match = _BOTHA_FILE.search(anchor["href"])
        if not match:
            continue
        file_path = match.group(1).replace("%2F", "/").replace("%2f", "/")
        if file_path in rows:
            continue
        section = anchor.parent
        for _ in range(2):
            if section.parent:
                section = section.parent
        text = section.get_text(" ", strip=True)
        title = _clean(anchor.get_text(" ", strip=True))
        if not title:
            continue
        date_match = re.search(r"\b(\d{2})-(\d{2})-(\d{4})\b", text)
        published = None
        if date_match:
            try:
                published = date(int(date_match.group(3)), int(date_match.group(2)), int(date_match.group(1))).isoformat()
            except ValueError:
                pass
        numbers = re.search(r"(\d{4})_(\d{3})_(\d{5})", file_path)
        issue = f"{numbers.group(1)}-{int(numbers.group(2))}" if numbers else None
        announcement = f"{numbers.group(1)}-{int(numbers.group(3))}" if numbers else None
        file_url = urljoin(page_url, anchor["href"])
        attachments = []
        for link in section.select("a[href]"):
            href = urljoin(page_url, link["href"])
            if ".pdf" in urlparse(href).path.lower():
                attachments.append({"titulo": "PDF BOTHA", "url": href})
        rows[file_path] = {
            "id": _stable_id("botha|" + file_path),
            "fuente_original": "botha_municipal_mirror",
            "fuente_url": page_url,
            "url": file_url,
            "titulo": title,
            "fecha_publicacion": published,
            "fecha_fin": None,
            "categoria": None,
            "procedimiento": None,
            "descripcion": None,
            "expediente": None,
            "numero_boletin": issue,
            "numero_anuncio": announcement,
            "archivos": attachments,
        }
    return list(rows.values())


def _js_values(payload: str) -> list[str]:
    """Decode the string fields emitted by the official eXperta JavaScript."""
    values = []
    for match in _JS_STRING.finditer(payload):
        raw = match.group(1)
        raw = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), raw)
        raw = raw.replace("\\/", "/").replace("\\'", "'").replace("\\\\", "\\")
        values.append(raw)
    return values


def parse_experta_results(response_html: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    matches = list(_JS_ROW.finditer(response_html))
    for position, match in enumerate(matches):
        fields = _js_values(match.group(1))
        if len(fields) < 13:
            continue
        document_id, reference, _, _, title, description, published, end_date, organ, department, bulletin, file_number, bulletin_url = fields[:13]
        segment_end = matches[position + 1].start() if position + 1 < len(matches) else len(response_html)
        segment = response_html[match.start():segment_end]
        id_doc_matches = re.findall(r"verDoc\((\d+)\)", segment)
        # Document labels are paired with IDs in the rendered public response.
        # A direct GET is supported by the read-only endpoint.
        attachment_labels = []
        decoded_segment = segment.replace(r'\"', '"')
        for doc_match in re.finditer(r"verDoc\((\d+)\)", decoded_segment):
            tail = decoded_segment[doc_match.end():]
            next_doc = re.search(r"verDoc\(\d+\)", tail)
            tail = tail[:next_doc.start()] if next_doc else tail
            label_match = re.search(r"</i>\s*([^<]+)", tail)
            attachment_labels.append(_clean(label_match.group(1)) if label_match else "Documento")
        attachments = []
        for index, doc_id in enumerate(id_doc_matches):
            label = _clean(attachment_labels[index]) if index < len(attachment_labels) else "Documento"
            doc_url = urljoin(board_url, "/erriberabeitia/web/tablonEdictos.do?" + urlencode({
                "opcion": "6", "idDoc": doc_id, "entidad": "RBAJA", "idioma": "1",
            }))
            attachments.append({"titulo": label or "Documento", "url": doc_url})
        publication_date = _iso_date(published)
        rows.append({
            "id": _stable_id("experta|" + (document_id or reference or title)),
            "fuente_original": "tablon_edictos_experta",
            "fuente_url": board_url,
            "url": bulletin_url if bulletin_url.startswith("https://") else board_url,
            "titulo": _clean(title),
            "fecha_publicacion": publication_date,
            "fecha_fin": _iso_date(end_date),
            "categoria": "Anuncio",
            "procedimiento": department or organ or None,
            "procedencia": department or None,
            "organo": organ or None,
            "descripcion": _clean(description) or None,
            "expediente": file_number or reference or None,
            "documento_id": document_id or None,
            "numero_boletin": bulletin or None,
            "archivos": attachments,
        })
    return rows


def parse_planning_page(page_html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page_html, "html.parser")
    main = soup.select_one("main") or soup
    paragraphs = [p.get_text(" ", strip=True) for p in main.select("p")]
    approval_text = next((p for p in paragraphs if "ha aprobado inicialmente el Plan General de Ordenación Urbana" in p), None)
    change_text = next((p for p in paragraphs if "Expediente modificación PGOU aprobado inicialmente" in p), None)
    if not approval_text or not change_text:
        raise ValueError("La página municipal ya no acredita la aprobación inicial del PGOU y su modificación")
    date_match = re.search(r"día\s+(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", approval_text.lower())
    agreement_date = None
    if date_match and date_match.group(2) in _SPANISH_MONTHS:
        agreement_date = date(int(date_match.group(3)), _SPANISH_MONTHS[date_match.group(2)], int(date_match.group(1))).isoformat()
    documents: dict[str, dict[str, str]] = {}
    for anchor in main.select("a[href]"):
        href = urljoin(URBANISMO_URL, anchor["href"])
        if "riberabaja.eus/wp-content/uploads/" not in href or not href.lower().endswith(".pdf"):
            continue
        label = _clean(anchor.get_text(" ", strip=True)) or href.rsplit("/", 1)[-1]
        documents.setdefault(href, {"titulo": label, "url": href})
    return [{
        "id": "ribera-baja-proy-pgou",
        "municipio": "Ribera Baja / Erriberabeitia",
        "codigo_ine": "01047",
        "titulo": "Plan General de Ordenación Urbana de Ribera Baja y modificación aprobada inicialmente",
        "tipo": "planeamiento_urbanistico",
        "fase": "aprobación inicial",
        "fecha": None,
        "fecha_acuerdo": agreement_date,
        "fecha_publicacion": None,
        "descripcion": approval_text + " " + change_text,
        "url": URBANISMO_URL,
        "documentos": list(documents.values()),
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "El expediente y sus documentos están publicados, sin geometría de actuación verificada.",
    }]


class RiberaBajaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.riberabaja.eus")
        self.last_source_stats: dict[str, Any] = {}

    @staticmethod
    def _fetch(session: requests.Session, url: str, *, data: dict[str, str] | None = None, timeout: int = 45) -> str:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = session.post(url, data=data, timeout=timeout, headers={"Referer": BOARD_URL}) if data else session.get(url, timeout=timeout)
                response.raise_for_status()
                raw = b"".join(response.iter_content(chunk_size=16384))
                encoding = response.encoding or response.apparent_encoding or "utf-8"
                return raw.decode(encoding, errors="replace")
            except (requests.RequestException, OSError) as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(0.5 * (attempt + 1))
        raise RuntimeError(f"No se pudo leer {url}: {last_error}")

    @staticmethod
    def _page_url(number: int) -> str:
        return NEWS_URL if number == 1 else NEWS_URL + "?" + urlencode({_WP_PAGE_PARAM: number})

    def _read_news(self, session: requests.Session) -> tuple[list[dict[str, Any]], int, bool]:
        rows: list[dict[str, Any]] = []
        page_number = 1
        pages_visited = 0
        truncated = False
        max_page = 1
        while page_number <= max_page:
            page_url = self._page_url(page_number)
            try:
                page = self._fetch(session, page_url)
            except Exception:
                truncated = True
                break
            page_rows, discovered_max = parse_news_page(page, page_url)
            if not page_rows:
                truncated = True
                break
            rows.extend(page_rows)
            pages_visited += 1
            max_page = max(max_page, discovered_max)
            if pages_visited >= 5000:
                truncated = True
                break
            page_number += 1
        return rows, pages_visited, truncated

    def _read_botha(self, session: requests.Session) -> tuple[list[dict[str, Any]], int, bool]:
        try:
            page = self._fetch(session, BOTHA_URL)
        except Exception:
            return [], 0, True
        rows = _bopha_rows(page)
        return rows, 1, not bool(rows)

    def _read_experta(self, session: requests.Session) -> tuple[list[dict[str, Any]], int, bool]:
        try:
            # The public search defaults to a rolling three-month window. Set an
            # explicitly broad range so the reader does not apply that date filter.
            self._fetch(session, BOARD_URL)
            search_url = BOARD_URL.split("?", 1)[0] + "?entidad=RBAJA&idioma=1"
            body = {
                "opcion": "5", "idDoc": "", "tip_pub": "", "procedencia": "",
                "fechaDesde": "01/01/1900", "fechaHasta": date.today().strftime("%d/%m/%Y"),
                "desc": "", "referencia": "",
            }
            result = self._fetch(session, search_url, data=body)
            rows = parse_experta_results(result)
            # An empty JS list is an explicit, successful empty response.
            confirmed_empty = "function cargarLista()" in result and "listaJS" in result
            return rows, 2, not bool(rows) and not confirmed_empty
        except Exception:
            return [], 0, True

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
        sources = [
            ("noticias_municipales", self._read_news),
            ("botha_municipal_mirror", self._read_botha),
            ("tablon_edictos_experta", self._read_experta),
        ]
        merged: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        stats: dict[str, Any] = {}
        for name, reader in sources:
            records, visited, source_truncated = reader(session)
            pages += visited
            truncated = truncated or source_truncated
            stats[name] = {"pages_visited": visited, "rows": len(records), "truncated": source_truncated}
            for record in records:
                identity = re.sub(r"[^a-z0-9]+", " ", record["titulo"].lower()).strip()
                key = identity + "|" + str(record.get("fecha_publicacion") or "")
                if record.get("fuente_original") == "tablon_edictos_experta":
                    duplicate = next((
                        current for current in merged.values()
                        if _same_botha_publication(record, current)
                    ), None)
                    if duplicate is not None:
                        _merge_source_record(duplicate, record)
                        continue
                if key not in merged:
                    merged[key] = record
                    continue
                existing = merged[key]
                _merge_source_record(existing, record)
        self.last_source_stats = stats
        if not merged:
            raise RuntimeError("No se obtuvo ningún registro de las fuentes oficiales verificadas")
        return BoardResult(board_url=board_url, anuncios=list(merged.values()), clicks=pages, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
        page = self._fetch(session, URBANISMO_URL)
        rows = parse_planning_page(page)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": URBANISMO_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias concedidas."}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
