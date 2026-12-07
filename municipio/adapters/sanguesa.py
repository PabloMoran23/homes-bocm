"""Public municipal notice board and SIUN planning capture for Sangüesa."""
from __future__ import annotations

import hashlib
import html
import json
import re
import struct
import urllib.parse
import urllib.request
import zipfile
import difflib
import unicodedata
from datetime import date
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sedeelectronica.sanguesa.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
SIUN_DATA = "https://idena.navarra.es/descargas/INFOTU_Pol_PlanUrbMun.zip"
SIUN_PLAN = "https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumento/10003"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _clean(value: str) -> str:
    return " ".join(html.unescape(value).split())


def _iso(value: str | None) -> str | None:
    m = _DATE.search(value or "")
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self.row: dict[str, str] | None = None
        self.cell = False
        self.parts: list[str] = []
        self.href = ""
        self.links: list[str] = []
        self.options: list[tuple[str, str]] = []
        self.option: tuple[str, list[str]] | None = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "tr" and ("repAnuncios" in (attrs.get("id") or "") or attrs.get("class") is not None):
            self.row = {"url": "", "fecha": "", "titulo": ""}
            self.links = []
        elif tag == "td" and self.row is not None:
            self.cell = True
            self.parts = []
        elif tag == "a" and self.row is not None and attrs.get("href"):
            self.links.append(attrs["href"])
        elif tag == "option":
            self.option = (attrs.get("value", ""), [])

    def handle_data(self, data):
        if self.cell:
            self.parts.append(data)
        if self.option is not None:
            self.option[1].append(data)

    def handle_endtag(self, tag):
        if tag == "td" and self.cell and self.row is not None:
            val = _clean(" ".join(self.parts))
            if not self.row["fecha"] and _DATE.search(val) and " - " in val:
                self.row["fecha"] = val
            elif val and not self.row["titulo"] and not _DATE.search(val):
                self.row["titulo"] = val
            self.cell = False
        elif tag == "tr" and self.row is not None:
            self.row["url"] = next((x for x in self.links if "anuncio.aspx?id=" in x), "")
            if self.row["url"] and self.row["titulo"]:
                self.rows.append(self.row)
            self.row = None
        elif tag == "option" and self.option is not None:
            self.options.append((self.option[0], _clean(" ".join(self.option[1]))))
            self.option = None


def parse_notice_page(page: str) -> tuple[list[dict[str, str]], list[tuple[str, str]]]:
    parser = _Rows()
    parser.feed(page)
    return parser.rows, parser.options


def _detail(html_text: str, listing: dict[str, str]) -> dict[str, Any]:
    p = _Detail()
    p.feed(html_text)
    soup = BeautifulSoup(html_text, "html.parser")
    documents = []
    for link in soup.select('a[href*="/tablondeanuncios/documento.aspx"]'):
        container = link.find_parent(class_="adjunto")
        title = container.select_one(".adjunto-titulo") if container else None
        documents.append({"titulo": _clean(title.get_text(" ", strip=True)) if title else "", "url": html.unescape(link["href"])})
    if documents:
        p.docs = documents
    result: dict[str, Any] = {
        "id": "sanguesa-sedipualba-" + urllib.parse.parse_qs(urllib.parse.urlparse(listing["url"]).query).get("id", [""])[0],
        "fuente": "sedipualba",
        "sede": "sedeelectronica.sanguesa.es",
        "url": listing["url"],
        "titulo": listing["titulo"],
        "fecha_publicacion": _iso(listing["fecha"].split(" - ")[0]),
        "fecha_fin": _iso(listing["fecha"].split(" - ")[1]) if " - " in listing["fecha"] else None,
        "documento_id": urllib.parse.parse_qs(urllib.parse.urlparse(listing["url"]).query).get("id", [None])[0],
    }
    result["codigo_anuncio"] = result["documento_id"]
    if result["fecha_fin"] == "9999-12-31":
        result["fecha_fin"] = None
    if p.description:
        result["descripcion"] = p.description
    if p.docs:
        result["adjuntos"] = p.docs
    if p.category:
        result["categoria"] = p.category
    return result


_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _wp_date(text: str) -> str | None:
    match = re.search(
        r"(?:BOLET[IÍ]N\s+(?:N[º°.]?\s*)?\d+\s*[–-]\s*|fecha de publicaci[oó]n\s*[:\-]?\s*|publicad[oa]\s+(?:el\s+)?)"
        r"(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})\b",
        text, re.I,
    )
    if not match:
        return None
    try:
        return date(int(match[3]), _MONTHS[match[2].lower()], int(match[1])).isoformat()
    except ValueError:
        return None


def _wordpress_page(page: str, source_url: str) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for article in soup.select("article.entrada"):
        link = article.select_one(".list-title a[href]") or article.select_one("a[href]")
        if not link:
            continue
        title = _clean(link.get_text(" ", strip=True))
        url = urljoin(source_url, link["href"])
        excerpt = article.get_text(" ", strip=True)
        rows.append({"url": url, "titulo": title, "excerpt": excerpt, "categoria": "Tablón"})
    current_page = int(urllib.parse.parse_qs(urllib.parse.urlparse(source_url).query).get("paged", ["1"])[0])
    following = []
    for link in soup.select('a[href*="paged="]'):
        href = urljoin(source_url, link["href"])
        values = urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("paged", [])
        if values and values[0].isdigit() and int(values[0]) > current_page:
            following.append((int(values[0]), href))
    next_url = min(following)[1] if following else None
    return rows, next_url


def _wordpress_detail(page: str, listing: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one(".contenido") or soup.select_one("main") or soup.select_one("article") or soup
    text = _clean(main.get_text(" ", strip=True))
    docs = []
    for link in main.select("a[href]"):
        href = urljoin(listing["url"], link["href"])
        label = _clean(link.get_text(" ", strip=True))
        if href.startswith(("https://", "http://")) and href != listing["url"] and ("wp-content/uploads/" in href or re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods)(?:$|\?)", href, re.I)):
            docs.append({"titulo": label, "url": href})
    row: dict[str, Any] = {
        "id": "sanguesa-web-" + hashlib.sha256(listing["url"].encode()).hexdigest()[:20],
        "fuente": "web_municipal_tablon", "url": listing["url"], "titulo": listing["titulo"],
        "categoria": listing["categoria"], "fecha_publicacion": _wp_date(text), "fecha_fin": None,
        "descripcion": text[:12000],
    }
    code = re.search(r"(?:C[oó]digo del anuncio|expediente)\s*[:#]?\s*([A-Z0-9][A-Z0-9/-]{3,})", text, re.I)
    if code:
        row["expediente"] = code[1]
    if docs:
        row["adjuntos"] = docs
    return row


def _title_key(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.lower()).encode("ascii", "ignore").decode()
    value = re.sub(r"\bproyecto\s*:\s*", "", value)
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _deduplicate(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge identical cross-site mirrors while keeping both official URLs."""
    output: list[dict[str, Any]] = []
    for record in records:
        match = None
        key = _title_key(record.get("titulo", ""))
        if len(key) >= 45:
            for existing in output:
                if existing.get("fuente") == record.get("fuente"):
                    continue
                other = _title_key(existing.get("titulo", ""))
                if len(other) < 45 or difflib.SequenceMatcher(None, key, other).ratio() < 0.92:
                    continue
                left_years = set(re.findall(r"\b(?:19|20)\d{2}\b", existing.get("titulo", "")))
                right_years = set(re.findall(r"\b(?:19|20)\d{2}\b", record.get("titulo", "")))
                if left_years and right_years and left_years != right_years:
                    continue
                left, right = existing.get("fecha_publicacion"), record.get("fecha_publicacion")
                if left and right and left != right:
                    continue
                match = existing
                break
        if match is None:
            output.append(record)
            continue
        urls = set(match.get("fuentes_urls", [match["url"]]))
        urls.add(record["url"])
        match["fuentes_urls"] = sorted(urls)
        if record.get("categoria") and not match.get("categoria"):
            match["categoria"] = record["categoria"]
        if record.get("descripcion"):
            match["descripcion"] = "\n".join(filter(None, (match.get("descripcion"), record["descripcion"])))[:12000]
        if record.get("adjuntos"):
            attachments = {item["url"]: item for item in match.get("adjuntos", [])}
            attachments.update({item["url"]: item for item in record["adjuntos"]})
            match["adjuntos"] = list(attachments.values())
        match.setdefault("titulos_fuente", []).append(record["titulo"])
    return output


class _Detail(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.docs: list[dict[str, str]] = []
        self.description = ""
        self.category = ""
        self.anchor: tuple[str, list[str]] | None = None
        self.title_started = False
        self.text_parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "/tablondeanuncios/documento.aspx" in attrs.get("href", ""):
            self.anchor = (attrs["href"], [])
        if tag in ("p", "div", "span") and any(k in (attrs.get("id") or "").lower() for k in ("descripcion", "categoria", "area")):
            self.title_started = True

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor[1].append(data)
        if self.title_started:
            self.text_parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor is not None:
            self.docs.append({"titulo": _clean(" ".join(self.anchor[1])), "url": self.anchor[0]})
            self.anchor = None
        if tag in ("p", "div", "span") and self.title_started:
            text = _clean(" ".join(self.text_parts))
            if text:
                self.description = text
            self.text_parts = []
            self.title_started = False


def _form_values(page: str) -> dict[str, str]:
    p = _Form()
    p.feed(page)
    return p.values


class _Form(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.values: dict[str, str] = {}
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input" and a.get("name") and a.get("type", "text") == "hidden":
            self.values[a["name"]] = a.get("value", "")


def _archive_pages(first: str, fetch: Callable[[str, bytes | None], str], archive_url: str = ARCHIVE) -> tuple[list[dict[str, str]], int, bool]:
    """Follow the board's ASP.NET page selector; an incomplete page chain is a gap."""
    all_rows: dict[str, dict[str, str]] = {}
    page = first
    visited: set[str] = set()
    pages = 0
    truncated = False
    while True:
        rows, options = parse_notice_page(page)
        if not rows:
            source = html.unescape(page)
            selected = None
            for attrs in re.findall(r'<option\b([^>]*)>', source, re.I):
                if re.search(r"\bselected(?:\s*=|\s|$)", attrs, re.I):
                    match = re.search(r'\bvalue=["\']?(\d+)', attrs, re.I)
                    if match:
                        selected = int(match.group(1))
            total_match = re.search(r"P[aá]gina\s+\d+\s+de\s+(\d+)", source, re.I)
            empty_confirmed = "no se han encontrado anuncios" in source.lower()
            if empty_confirmed:
                return list(all_rows.values()), pages + 1, False
            return list(all_rows.values()), pages, True
        pages += 1
        for row in rows:
            all_rows.setdefault(row["url"], row)
        # Labels in this ASP.NET page are HTML-escaped and attribute order varies.
        source = html.unescape(page)
        selected = None
        for tag_attrs in re.findall(r'<option\b([^>]*)>', source, re.I):
            if re.search(r"\bselected(?:\s*=|\s|$)", tag_attrs, re.I):
                value_match = re.search(r'\bvalue=["\']?(\d+)', tag_attrs, re.I)
                if value_match:
                    selected = value_match.group(1)
        total_match = re.search(r"P[aá]gina\s+\d+\s+de\s+(\d+)", source, re.I)
        if not options or not total_match or selected is None:
            return list(all_rows.values()), pages, True
        total = int(total_match.group(1))
        if int(selected) + 1 >= total:
            return list(all_rows.values()), pages, False
        next_page = str(int(selected) + 1)
        if next_page in visited:
            return list(all_rows.values()), pages, True
        visited.add(next_page)
        form = _form_values(page)
        form.update({"__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios", "__EVENTARGUMENT": "", "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": next_page})
        body = urllib.parse.urlencode(form).encode("utf-8")
        try:
            page = fetch(archive_url, body)
        except Exception:
            return list(all_rows.values()), pages, True


def _fetch(url: str, body: bytes | None = None, opener=None) -> str:
    req = urllib.request.Request(url, data=body, headers={"User-Agent": "homes-municipio-sanguesa/1.0", "Content-Type": "application/x-www-form-urlencoded", "Referer": ARCHIVE})
    if opener is None:
        from urllib.request import build_opener
        from urllib.request import HTTPCookieProcessor
        from http.cookiejar import CookieJar
        opener = build_opener(HTTPCookieProcessor(CookieJar()))
    with opener.open(req, timeout=40) as response:
        return response.read(4_000_001).decode(response.headers.get_content_charset() or "utf-8", "replace")


def parse_siun_dbf(data: bytes) -> dict[str, str]:
    """Read the small DBF attribute table in Navarra's official SIUN dataset."""
    if len(data) < 33:
        raise ValueError("SIUN DBF is truncated")
    count, header_len, record_len = struct.unpack_from("<IHH", data, 4)
    fields = []
    pos = 32
    while pos < header_len and data[pos] != 0x0D:
        desc = data[pos:pos + 32]
        fields.append((desc[:11].split(b"\0", 1)[0].decode("ascii"), desc[16]))
        pos += 32
    for i in range(count):
        row = data[header_len + i * record_len:header_len + (i + 1) * record_len]
        if len(row) != record_len or row[:1] == b"*":
            continue
        vals: dict[str, str] = {}
        off = 1
        for name, width in fields:
            raw = row[off:off + width]
            off += width
            value = raw.decode("cp1252", "replace").strip()
            if value:
                vals[name] = value
        if vals.get("CMUNICIPIO") == "216" and vals.get("MUNICIPIO", "").startswith("Sangüesa"):
            return vals
    raise ValueError("Sangüesa absent from official SIUN municipal planning inventory")


class SanguesaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.sanguesa.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        from urllib.request import build_opener, HTTPCookieProcessor
        from http.cookiejar import CookieJar
        opener = build_opener(HTTPCookieProcessor(CookieJar()))
        fetch = lambda url, body=None: _fetch(url, body, opener)
        active_html = fetch(board_url)
        active_rows, _ = parse_notice_page(active_html)
        archive_url = ARCHIVE
        archive_html = fetch(archive_url)
        archived, archive_count, archive_truncated = _archive_pages(archive_html, fetch, archive_url)
        listings: dict[str, dict[str, str]] = {}
        for row in active_rows + archived:
            listings.setdefault(row["url"], row)
        records: list[dict[str, Any]] = []
        truncated = archive_truncated
        for listing in listings.values():
            try:
                records.append(_detail(fetch(listing["url"]), listing))
            except Exception:
                # Preserve the indexed notice and signal a partial capture.
                records.append(_detail("", listing))
                truncated = True
        if not active_rows or not archived:
            truncated = True

        # The municipal WordPress site links a dedicated Tablón category with its own
        # archived notice posts. Walk its public pagination and union these mirrors.
        wp_url = "https://www.sanguesa.es/tablon/"
        seen_wp_pages: set[str] = set()
        wp_posts: dict[str, dict[str, Any]] = {}
        current = wp_url
        wp_page_count = 0
        while current and current not in seen_wp_pages and wp_page_count < 30:
            seen_wp_pages.add(current)
            try:
                page_text = fetch(current)
                page_rows, next_url = _wordpress_page(page_text, current)
            except Exception:
                truncated = True
                break
            if not page_rows:
                truncated = True
                break
            wp_page_count += 1
            for listing in page_rows:
                wp_posts.setdefault(listing["url"], listing)
            current = next_url
        if current or wp_page_count >= 30:
            truncated = True
        for listing in wp_posts.values():
            try:
                records.append(_wordpress_detail(fetch(listing["url"]), listing))
            except Exception:
                records.append(_wordpress_detail("", listing))
                truncated = True
        records = _deduplicate(records)
        return BoardResult(board_url=board_url, anuncios=records, clicks=max(0, archive_count - 1) + max(0, wp_page_count - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def _planning(self) -> dict[str, Any]:
        req = urllib.request.Request(SIUN_DATA, headers={"User-Agent": "homes-municipio-sanguesa/1.0"})
        with urllib.request.urlopen(req, timeout=60) as response:
            raw = response.read(20_000_001)
        if len(raw) > 20_000_000:
            raise ValueError("SIUN dataset exceeds bounded response size")
        with zipfile.ZipFile(BytesIO(raw)) as zf:
            dbf = parse_siun_dbf(zf.read("INFOTU_Pol_PlanUrbMun.dbf"))
        return {
            "id": "sanguesa-siun-plan-municipal-10003", "municipio": "Sangüesa / Zangoza", "codigo_ine": "31216",
            "titulo": "Plan Municipal de Sangüesa / Zangoza", "tipo": "Plan Municipal", "fase": "vigente",
            "fecha": None, "fecha_publicacion": None, "url": SIUN_PLAN, "url_documento": SIUN_PLAN,
            "source": "Gobierno de Navarra SIUN", "origen": "inventario_planeamiento_urbanistico_vigente",
            "instrumento": dbf.get("INSTRUMENT"), "url_publicacion_bon": dbf.get("URLBON"),
            "fecha_actualizacion_inventario": "2026-04-15", "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "El inventario acredita el instrumento vigente, pero no aporta geometría del expediente.",
        }

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [self._planning()])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
