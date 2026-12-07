"""Reader for the official municipal notice-board page and its linked archive."""
from __future__ import annotations

import hashlib
import re
import base64
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://campoodesuso.org/TABLON-DE-ANUNCIOS/"
PLANNING_URL = "https://campoodesuso.org/EL-AYUNTAMIENTO/Urbanismo/"
USER_AGENT = "homes-municipio-hermandad-de-campoo-de-suso/1.0"
_NEXT = re.compile(r"^(?:siguiente|next|»|›|>)$", re.I)
_SEDE_HOME = "https://sedehermandadcampoosuso.simplificacloud.com/"
_MONTHS = {
    "enero": "01", "febrero": "02", "marzo": "03", "abril": "04",
    "mayo": "05", "junio": "06", "julio": "07", "agosto": "08",
    "septiembre": "09", "octubre": "10", "noviembre": "11", "diciembre": "12",
}


def _reference_date(text: str) -> str | None:
    match = re.search(r"\b(\d{1,2})\s+(?:de\s+)?(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(?:de\s+)?(\d{4})\b", text, re.I)
    if not match:
        return None
    day, month, year = int(match.group(1)), _MONTHS[match.group(2).lower()], int(match.group(3))
    try:
        from datetime import date
        return date(year, int(month), day).isoformat()
    except ValueError:
        return None


def _canonical(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, "", ""))


def _page_key(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, parts.query, ""))


def _is_document(url: str) -> bool:
    path = urlsplit(url).path.lower()
    # The notice-board page also links official archive documents stored in
    # legacy /ORDENANZAS/ and /ordPASTOS/ folders. Their appearance on the board
    # page, rather than a path keyword, establishes their municipal scope.
    if "/contacto/" in path:
        return False
    return Path(path).suffix in {
        ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".doc", ".docx",
        ".odt", ".xls", ".xlsx", ".zip", ".txt",
    }


def _page_links(html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Return every municipal board/gazette file and a supported next page."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict] = {}
    host = urlsplit(page_url).hostname
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parts = urlsplit(href)
        if parts.scheme not in {"http", "https"} or parts.hostname != host:
            continue
        if _is_document(href):
            key = _canonical(href)
            title = anchor.get_text(" ", strip=True)
            if not title:
                title = Path(parts.path).name
            heading = anchor.find_previous(["h1", "h2", "h3", "h4", "h5", "h6"])
            category = heading.get_text(" ", strip=True) if heading else "Tablón de anuncios municipal"
            record = {
                "id": "campoo-suso-anuncio-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:24],
                "fuente": "tablon_municipal",
                "url": href,
                "url_fuente": page_url,
                "titulo": title,
                "categoria": category,
                "adjuntos": [{"titulo": title, "url": href}],
                "archivo": Path(parts.path).name,
            }
            reference_date = _reference_date(category)
            if reference_date:
                record["fecha_referencia"] = reference_date
            existing = records.get(key)
            if existing is None:
                records[key] = record
            elif title != Path(parts.path).name and existing["titulo"] == Path(parts.path).name:
                existing["titulo"] = title
                existing["adjuntos"] = record["adjuntos"]

    next_page = None
    for anchor in soup.select("a[href]"):
        label = re.sub(r"\s+", " ", anchor.get_text(" ", strip=True))
        rel = anchor.get("rel", [])
        if isinstance(rel, str):
            rel = rel.split()
        if "next" not in [str(item).lower() for item in rel] and not _NEXT.match(label):
            continue
        candidate = urljoin(page_url, anchor["href"])
        parts = urlsplit(candidate)
        if parts.scheme in {"http", "https"} and parts.hostname == host and _page_key(candidate) != _page_key(page_url):
            next_page = candidate
            break
    return list(records.values()), next_page


def _electronic_rows(page_html: str, page_url: str) -> tuple[list[dict], str | None, bool]:
    """Parse the public ABSIS board; the last flag indicates a verified board page."""
    soup = BeautifulSoup(page_html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    verified = "Tablón de edictos electrónico" in title and soup.find("form", id="frmTablon") is not None
    rows: dict[str, dict] = {}
    next_page = None
    for table_row in soup.select("table tr"):
        cells = table_row.find_all(["td", "th"], recursive=False)
        if not cells or all(cell.name == "th" for cell in cells):
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        if not any(values):
            continue
        labels = [th.get_text(" ", strip=True).lower() for th in table_row.find_all("th")]
        if any("número interno" in label or "titulo del anuncio" in label for label in labels):
            continue
        attachments = []
        for anchor in table_row.select("a[href]"):
            href = urljoin(page_url, anchor["href"])
            if urlsplit(href).scheme in {"http", "https"}:
                attachments.append({"titulo": anchor.get_text(" ", strip=True) or "Documento", "url": href})
        visible_title = next((value for value in values if value), "")
        if not visible_title:
            continue
        doc_url = attachments[0]["url"] if attachments else page_url
        key = _canonical(doc_url) if attachments else "|".join(values)
        record_id = "campoo-suso-electronico-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
        # Grid columns may change; retain their source values instead of assigning
        # dates or procedure fields based on position guesses.
        rows.setdefault(record_id, {
            "id": record_id,
            "fuente": "tablon_electronico_municipal",
            "url": doc_url,
            "url_fuente": page_url,
            "titulo": visible_title,
            "categoria": "Tablón de edictos electrónico",
            "descripcion": " | ".join(values),
            "adjuntos": attachments,
        })
    for anchor in soup.select("a[href]"):
        label = re.sub(r"\s+", " ", anchor.get_text(" ", strip=True))
        rel = anchor.get("rel", [])
        if isinstance(rel, str):
            rel = rel.split()
        if "next" in [str(item).lower() for item in rel] or _NEXT.match(label):
            candidate = urljoin(page_url, anchor["href"])
            if urlsplit(candidate).hostname == urlsplit(page_url).hostname and _page_key(candidate) != _page_key(page_url):
                next_page = candidate
                break
    # ABSIS publishes an empty GridView without a table when there are no
    # current notices. A valid form plus its GridView state is the empty marker.
    if verified and not rows:
        state = soup.find("input", id="__VIEWSTATE")
        try:
            state_bytes = base64.b64decode(state.get("value", ""), validate=True) if state else b""
        except (ValueError, TypeError):
            state_bytes = b""
        verified = b"GridView" in state_bytes and b"ItemCount" in state_bytes
    return list(rows.values()), next_page, verified


def _read_electronic_board(user_agent: str, max_pages: int = 100) -> tuple[list[dict], int, bool]:
    """Follow the municipal site's official link into the public ABSIS board."""
    session = requests.Session()
    session.headers.update({"User-Agent": user_agent})
    home = session.get(_SEDE_HOME, timeout=30)
    home.raise_for_status()
    landing = BeautifulSoup(home.content, "html.parser")
    refresh = landing.find("meta", attrs={"http-equiv": re.compile("refresh", re.I)})
    if refresh:
        target = re.search(r"url\s*=\s*([^;]+)", refresh.get("content", ""), re.I)
        if target:
            home = session.get(urljoin(home.url, target.group(1).strip(" '\"")), timeout=30)
            home.raise_for_status()
            landing = BeautifulSoup(home.content, "html.parser")
    link = next((a for a in landing.select("a[href]") if "enlaceportada=tablon" in a["href"].lower()), None)
    if link is None:
        raise ValueError("La sede oficial no publica el enlace al tablón electrónico")
    entry = session.get(urljoin(home.url, link["href"]), timeout=30)
    entry.raise_for_status()
    page_url = entry.url
    initial_html = entry.text
    pending = [page_url]
    seen: set[str] = set()
    rows: dict[str, dict] = {}
    verified = False
    while pending and len(seen) < max_pages:
        current = pending.pop(0)
        key = _page_key(current)
        if key in seen:
            return list(rows.values()), max(0, len(seen) - 1), False
        seen.add(key)
        if current == page_url:
            response_url, page_html = entry.url, initial_html
        else:
            response = session.get(current, timeout=30)
            response.raise_for_status()
            response_url, page_html = response.url, response.text
        page_rows, next_page, page_verified = _electronic_rows(page_html, response_url)
        verified = verified or page_verified
        for row in page_rows:
            rows.setdefault(row["id"], row)
        if next_page:
            pending.append(next_page)
    if pending:
        return list(rows.values()), max(0, len(seen) - 1), False
    return list(rows.values()), max(0, len(seen) - 1), verified


class HermandadDeCampooDeSusoAdapter(AyuntamientoAdapter):
    """Capture all linked documents on the municipality's public notice index."""

    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.user_agent = str(self.config.get("user_agent") or USER_AGENT)

    def read_anuncios(self, board_url: str, *, fetch=None, max_pages: int = 100) -> BoardResult:
        if not board_url.startswith(("https://campoodesuso.org/", "https://www.campoodesuso.org/")):
            raise ValueError(f"URL de tablón municipal no reconocida: {board_url}")
        live_capture = fetch is None
        if fetch is None:
            session = requests.Session()
            session.headers.update({"User-Agent": self.user_agent})

            def fetch(url: str) -> str:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                if urlsplit(response.url).hostname not in {"campoodesuso.org", "www.campoodesuso.org"}:
                    raise ValueError(f"Redirección fuera del sitio municipal: {response.url}")
                return response.text

        pending = [board_url]
        seen_pages: set[str] = set()
        records: dict[str, dict] = {}
        truncated = False
        while pending:
            if len(seen_pages) >= max_pages:
                truncated = True
                break
            page_url = pending.pop(0)
            page_key = _page_key(page_url)
            if page_key in seen_pages:
                truncated = True
                break
            seen_pages.add(page_key)
            try:
                page_html = fetch(page_url)
            except Exception:
                truncated = True
                break
            page_records, next_page = _page_links(page_html, page_url)
            for record in page_records:
                records.setdefault(record["id"], record)
            if next_page:
                if _page_key(next_page) in seen_pages or any(_page_key(item) == _page_key(next_page) for item in pending):
                    truncated = True
                    break
                pending.append(next_page)
        clicks = max(0, len(seen_pages) - 1)
        if live_capture:
            try:
                electronic_rows, electronic_clicks, verified = _read_electronic_board(self.user_agent, max_pages=max_pages)
                for record in electronic_rows:
                    records.setdefault(record["id"], record)
                clicks += electronic_clicks
                if not verified:
                    truncated = True
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    # This municipality does not expose a verified project inventory or a public
    # licence register. Keep the adapter contract deterministic if called manually.
    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
