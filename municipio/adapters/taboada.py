"""Reader for the public notice board published by the Concello de Taboada sede."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://taboada.sedelectronica.gal/"
BANDOS_URL = ("http://www.concellotaboada.es/portal_localweb/"
              "p_93_contenedor_ayto_taboada.jsp?seccion=s_fdes_d4_v1.jsp&"
              "codbusqueda=1019&language=gl&layout=p_93_contenedor_ayto_taboada.jsp&"
              "codAdirecto=309&codResi=5")
USER_AGENT = "homes-municipio-taboada/1.0"
MAX_PAGES = 100

_DATE_PATTERNS = (
    re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b"),
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
)
_NEXT = {"seguinte", "next", "mais publicacións", "máis publicacións", "ver máis", "mostrar máis", "older"}
_MONTHS = {
    "xaneiro": 1, "enero": 1, "febreiro": 2, "febrero": 2, "marzo": 3,
    "abril": 4, "maio": 5, "mayo": 5, "xuño": 6, "junio": 6,
    "xullo": 7, "julio": 7, "agosto": 8, "setembro": 9, "septiembre": 9,
    "outubro": 10, "octubre": 10, "novembro": 11, "noviembre": 11,
    "decembro": 12, "diciembre": 12,
}


def _iso_date(value: str) -> str | None:
    for index, pattern in enumerate(_DATE_PATTERNS):
        match = pattern.search(value)
        if not match:
            continue
        parts = [int(part) for part in match.groups()]
        if index == 0:
            day, month, year = parts
        else:
            year, month, day = parts
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    return None


def _pdf_document_date(url: str) -> str | None:
    """Read an explicitly printed Taboada signature date from a linked PDF."""
    try:
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=20) as response:
            data = response.read(5_000_001)
        if len(data) > 5_000_000:
            return None
        result = subprocess.run(["pdftotext", "-layout", "-", "-"], input=data, capture_output=True,
                                timeout=20, check=False)
        text = result.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return None
    match = re.search(r"\bTaboada\s*,?\s*a\s+(\d{1,2})\s+de\s+([a-záéíóúñ]+)\s+de\s+(\d{4})\b", text, re.I)
    if match:
        day, month_name, year = int(match.group(1)), match.group(2), int(match.group(3))
    else:
        # One older Taboada notice writes its signature date in Galician words.
        words = re.search(r"\bTaboada\s+a\s+(vinteun|veintiuno)\s+de\s+([a-záéíóúñ]+)\s+de\s+(dous mil once|dos mil once)\b", text, re.I)
        if not words:
            return None
        day, month_name, year = 21, words.group(2), 2011
    month = _MONTHS.get(month_name.casefold())
    if month is None:
        return None
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _clean(value: str) -> str:
    return " ".join(unescape(value or "").split())


def _is_next(anchor) -> bool:
    label = _clean(anchor.get_text(" ", strip=True)).casefold()
    rel = " ".join(anchor.get("rel", [])).casefold()
    return rel == "next" or label in _NEXT or label.startswith("máis publicacións")


def parse_notice_page(page: str, page_url: str) -> tuple[list[dict], str | None, bool]:
    """Return page notices, next-page URL, and whether an unlinked load-more exists."""
    soup = BeautifulSoup(page, "html.parser")
    next_url = None
    unlinked_more = False
    for anchor in soup.select("a[href]"):
        if _is_next(anchor):
            href = anchor.get("href", "").strip()
            if href and href not in {"#", "javascript:void(0)"}:
                next_url = urljoin(page_url, href)
            else:
                unlinked_more = True
    for button in soup.find_all(["button", "input"]):
        label = _clean(button.get_text(" ", strip=True) or button.get("value", "")).casefold()
        if label in _NEXT or label.startswith("máis publicacións"):
            unlinked_more = True

    # Sede cards have changed class names over time. Prefer semantic item nodes,
    # then use common list/card classes; rows and notice-specific containers are
    # kept broad so a new subject category is never excluded.
    is_town_archive = "concellotaboada.es" in urlparse(page_url).hostname
    candidates = [] if is_town_archive else soup.select(
        "article, tr, [class*=anuncio], [class*=publicacion], [class*=publication], "
        "[class*=notice], [class*=taboleiro], [class*=board-item]"
    )
    notices: list[dict] = []
    seen_urls: set[str] = set()
    for item in candidates:
        links = item.select("a[href]")
        if not links:
            continue
        if item.name == "li" and "pdf" in item.get("class", []):
            continue
        # A card may link to its detail page and to one or more attachments.
        primary = next((a for a in links if _clean(a.get_text(" ", strip=True))), None)
        if primary is None:
            continue
        title = _clean(primary.get_text(" ", strip=True))
        source_url = urljoin(page_url, primary.get("href", ""))
        if not title or source_url in seen_urls or urlparse(source_url).scheme not in {"http", "https"}:
            continue
        # Avoid treating pagination controls or broad navigation as notices.
        if _is_next(primary):
            continue
        seen_urls.add(source_url)
        text = _clean(item.get_text(" ", strip=True))
        attachments = []
        for link in links:
            href = urljoin(page_url, link.get("href", ""))
            if href != source_url and urlparse(href).scheme in {"http", "https"}:
                attachments.append({"titulo": _clean(link.get_text(" ", strip=True)) or None, "url": href})
        category = next((item.get(attr) for attr in ("data-category", "data-categoria", "data-category-name") if item.get(attr)), None)
        procedure = next((item.get(attr) for attr in ("data-procedure", "data-procedemento", "data-expediente") if item.get(attr)), None)
        notices.append({
            "id": "taboada-anuncio-" + hashlib.sha256(source_url.split("#", 1)[0].encode("utf-8")).hexdigest()[:24],
                "fuente": "bandos_municipales" if "concellotaboada.es" in urlparse(page_url).hostname else "tablon_municipal",
            "fuente_original": "Bandos municipais" if "concellotaboada.es" in urlparse(page_url).hostname else "Taboleiro de anuncios da sede",
            "sede": urlparse(page_url).netloc,
            "url": source_url,
            "url_fuente": page_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(text),
            "categoria": _clean(category) if category else None,
            "procedimiento": _clean(procedure) if procedure else None,
            "descripcion": text,
            "adjuntos": attachments,
        })
    # The town's separate official Bandos archive publishes each notice as a
    # direct PDF link in an ``li.pdf`` row, rather than a detail-page card.
    if is_town_archive:
        for item in soup.select("li.pdf"):
            link = item.select_one("a[href]")
            if not link:
                continue
            file_url = urljoin(page_url, link["href"])
            title = _clean(link.get_text(" ", strip=True))
            identity = file_url.split("#", 1)[0]
            if not title or identity in seen_urls:
                continue
            seen_urls.add(identity)
            text = _clean(item.get_text(" ", strip=True))
            notices.append({
                "id": "taboada-anuncio-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
                "fuente": "bandos_municipales",
                "fuente_original": "Bandos municipais",
                "sede": urlparse(page_url).netloc,
                "url": file_url,
                "url_fuente": page_url,
                "titulo": title,
                "fecha_publicacion": _iso_date(text),
                "categoria": None,
                "procedimiento": None,
                "descripcion": text,
                "adjuntos": [{"titulo": title, "url": file_url}],
                "fecha_documento": _pdf_document_date(file_url),
            })
    return notices, next_url, unlinked_more


class TaboadaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.concellotaboada.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        by_id: dict[str, dict] = {}
        truncated = False
        pages = 0
        for source in dict.fromkeys((board_url, BANDOS_URL)):
            current = source
            visited: set[str] = set()
            while current and current not in visited and pages < MAX_PAGES:
                visited.add(current)
                try:
                    request = Request(current, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
                    with urlopen(request, timeout=30) as response:
                        payload = response.read(4_000_001)
                        if len(payload) > 4_000_000:
                            truncated = True
                            break
                        charset = response.headers.get_content_charset() or "utf-8"
                        page_url = response.geturl()
                    body = payload.decode(charset, "replace")
                except Exception:
                    # Preserve any notices from available official mirrors while
                    # marking the capture incomplete if another source is down.
                    truncated = True
                    break
                rows, next_url, unlinked_more = parse_notice_page(body, page_url)
                for row in rows:
                    by_id.setdefault(row["id"], row)
                pages += 1
                if not rows and not re.search(r"sen (?:anuncios|publicacións|publicacions)|non hai (?:anuncios|publicacións)|no se encontraron (?:anuncios|publicaciones)", BeautifulSoup(body, "html.parser").get_text(" ", strip=True), re.I):
                    truncated = True
                if unlinked_more:
                    truncated = True
                if next_url in visited:
                    truncated = True
                    break
                current = next_url
            if current and pages >= MAX_PAGES:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path, rows):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl):
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
