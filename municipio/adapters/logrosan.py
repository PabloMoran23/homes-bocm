"""Logrosán official notices and SITEX planning records."""
from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SEDE_BOARD = "https://logrosan.sedelectronica.es/board/"
MUNICIPAL_ARCHIVE = "https://www.logrosan.es/tablon-de-anuncios"
SITEX_URLS = (
    "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37076",
    "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/35410",
)
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_SPANISH_DATE = re.compile(r"^(\d{1,2})\s+(?:de\s+)?(\w+)\s+(?:de\s+)?(\d{4})$", re.I)
_BOP_CODE = re.compile(r"\bBOP[- ](\d{4})[- ](\d+)\b", re.I)
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    try:
        day, month, year = (int(part) for part in match.groups())
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _spanish_iso(value: str) -> str | None:
    match = _SPANISH_DATE.match(value.strip().lower())
    if not match or match[2] not in _MONTHS:
        return None
    try:
        return date(int(match[3]), _MONTHS[match[2]], int(match[1])).isoformat()
    except ValueError:
        return None


class _ArchiveParser(HTMLParser):
    """Extract archive cards and the next page link from the official Liferay list."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, str]] = []
        self.next_url: str | None = None
        self._active: dict[str, str] | None = None
        self._text_depth = 0
        self._text: list[str] = []
        self._next_anchor = False
        self._next_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if tag == "a" and "card-title" in classes and attrs.get("href"):
            self._active = {"url": attrs["href"] or ""}
            self._text, self._text_depth = [], 0
        if tag == "a" and "href" in attrs and "next" in " ".join(classes).lower():
            self._next_anchor = True
            self._next_text = []
            self._pending_next = attrs["href"] or ""
        elif tag == "a" and attrs.get("href") and not self.next_url:
            # Liferay marks the next page with its localized visible label.
            self._candidate_href = attrs["href"]
            self._candidate_text = []
            self._candidate = True
        if self._active is not None and tag in {"span", "div", "p"}:
            self._text_depth += 1

    def handle_data(self, data: str) -> None:
        if self._active is not None:
            self._text.append(data)
        if getattr(self, "_candidate", False):
            self._candidate_text.append(data)
        if self._next_anchor:
            self._next_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._active is not None:
            title = " ".join("".join(self._text).split())
            if title:
                self._active["title"] = title
                self.cards.append(self._active)
            self._active = None
        if tag == "a" and getattr(self, "_candidate", False):
            if "siguiente" in " ".join(self._candidate_text).lower() or "next" == " ".join(self._candidate_text).strip().lower():
                self.next_url = self._candidate_href
            self._candidate = False
        if tag == "a" and self._next_anchor:
            self.next_url = getattr(self, "_pending_next", None)
            self._next_anchor = False


def parse_archive_page(source: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    parser = _ArchiveParser()
    parser.feed(source)
    rows = []
    for card in parser.cards:
        url = urljoin(page_url, card["url"])
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "www.logrosan.es":
            continue
        asset_id = re.search(r"/content/id/(\d+)", parsed.path)
        if not asset_id:
            continue
        title = card["title"]
        bop = _BOP_CODE.search(title)
        key = f"bop-{bop[1]}-{bop[2]}" if bop else f"asset-{asset_id[1]}"
        rows.append({
            "id": "logrosan-mirror-" + hashlib.sha256(key.encode()).hexdigest()[:20],
            "fuente": "logrosan_web_tablon",
            "fuente_urls": [page_url, url],
            "url": url,
            "titulo": title,
            "documento_id": asset_id[1],
            "referencia": bop.group(0) if bop else None,
            "adjuntos": [],
        })
    next_url = urljoin(page_url, parser.next_url) if parser.next_url else None
    if next_url and urlparse(next_url).hostname != "www.logrosan.es":
        next_url = None
    return rows, next_url


def parse_sitex(source: str, url: str) -> dict[str, Any]:
    """Parse one SITEX figure page, retaining only explicitly shown values."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(source, "html.parser")
    tables = [" ".join(table.stripped_strings) for table in soup.select("table")]
    body = " ".join(soup.stripped_strings)
    if "Logrosán" not in body or "Figura urbanística" not in body:
        raise ValueError(f"SITEX page does not identify a Logrosán planning record: {url}")
    values: dict[str, str] = {}
    for tr in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all(["th", "td"], recursive=False)]
        if len(cells) >= 2:
            values[cells[0].rstrip(" :")] = " | ".join(cells[1:])
    name = values.get("Figura urbanística")
    if not name:
        match = re.search(r"Figura urbanística\s+(.+?)\s+Ámbito territorial", body)
        name = match.group(1).strip() if match else None
    if not name:
        raise ValueError(f"SITEX figure name missing: {url}")
    record_id = url.rstrip("/").rsplit("/", 1)[-1]
    # Keep procedural dates attached to their source labels, without deriving a
    # generic project date from them.
    procedures = []
    in_procedures = False
    for tr in soup.select("tr"):
        text = " ".join(tr.stripped_strings)
        if text == "TRÁMITES":
            in_procedures = True
            continue
        if in_procedures and text == "MÁS INFORMACIÓN":
            break
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all(["th", "td"], recursive=False)]
        if in_procedures and len(cells) >= 2 and _iso(cells[0]):
            procedures.append({"fecha": _iso(cells[0]), "procedimiento": " | ".join(cells[1:])})
    return {
        "id": f"logrosan-sitex-{record_id}",
        "municipio": "Logrosán",
        "codigo_ine": "10109",
        "titulo": name,
        "tipo": "planeamiento urbanístico",
        "estado": values.get("Estado"),
        "referencia": values.get("Referencia"),
        "url": url,
        "source": "ayuntamiento",
        "origen": "sitex_junta_extremadura",
        "fecha": None,
        "procedimientos": procedures,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría en esta ficha SITEX",
    }


class LogrosanAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://logrosan.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union del tablón Gestiona y del archivo oficial municipal Liferay."""
        result = read_board(board_url, delay_s=0.1)
        notices: dict[str, dict[str, Any]] = {}
        for row in result.anuncios:
            row = dict(row)
            row["fuente_urls"] = [board_url, row.get("url", board_url)]
            # Harmonize BOP identities where the official mirror exposes the same issue.
            identity = row.get("id", "")
            notices[identity] = row
        truncated = result.truncated
        clicks = result.clicks
        archive_rows: list[dict[str, Any]] = []
        visited: set[str] = set()
        current: str | None = MUNICIPAL_ARCHIVE
        for _ in range(500):
            if not current:
                break
            if current in visited:
                truncated = True
                break
            visited.add(current)
            try:
                page = self._get(current)
                rows, next_url = parse_archive_page(page, current)
            except Exception:
                truncated = True
                break
            for row in rows:
                # The Liferay mirror and Gestiona can repeat one BOP publication.
                match = _BOP_CODE.search(row.get("titulo", ""))
                existing = next((key for key, item in notices.items()
                                 if match and match.group(0).lower() in str(item.get("titulo", "")).lower()), None)
                if existing:
                    item = notices[existing]
                    item["fuente_urls"] = sorted(set(item.get("fuente_urls", []) + row["fuente_urls"]))
                    archive_rows.append(item)
                    continue
                notices.setdefault(row["id"], row)
                archive_rows.append(notices[row["id"]])
            clicks += 1
            current = next_url
        else:
            truncated = True
        if current and current not in visited:
            truncated = True
        # Detail pages publish the issue date and document links. Fetch every
        # unique article page; failed records remain in the capture by URL.
        unique_articles = list({row["id"]: row for row in archive_rows}.values())
        with ThreadPoolExecutor(max_workers=4) as pool:
            details = list(pool.map(self._read_archive_detail, unique_articles))
        for row, detail in zip(unique_articles, details):
            if detail is None:
                row["detalle_archivo_disponible"] = False
                truncated = True
                continue
            row.update(detail)
            row["detalle_archivo_disponible"] = True
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=truncated)

    def _read_archive_detail(self, row: dict[str, Any]) -> dict[str, Any] | None:
        for attempt in range(3):
            try:
                page = self._get(row["url"])
                return parse_archive_detail(page, row["url"])
            except Exception:
                if attempt < 2:
                    time.sleep(0.25)
        return None

    def _get(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-logrosan/1.0")})
        with urlopen(request, timeout=30) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError(f"Response exceeded limit: {url}")
            return raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

    @staticmethod
    def parse_archive_detail(source: str, url: str) -> dict[str, Any]:
        return parse_archive_detail(source, url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        urls = tuple(self.config.get("sitex_planning_urls") or SITEX_URLS)
        rows = [parse_sitex(self._get(url), url) for url in urls]
        self._write(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": list(urls), "publication_ready": False}

    update_proyectos = backfill_proyectos

    def _write(self, output: Path, rows: list[dict[str, Any]]) -> None:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No public comprehensive licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)


def parse_archive_detail(source: str, article_url: str) -> dict[str, Any]:
    """Extract dates and document URLs shown on one municipal mirror article."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(source, "html.parser")
    article = soup.select_one(".journal-content-article, .asset-full-content")
    if article is None:
        raise ValueError(f"Municipal archive detail content missing: {article_url}")
    dates = [value for element in article.select(".date, time")
             if (value := _spanish_iso(element.get_text(" ", strip=True)))]
    attachments: dict[str, dict[str, str]] = {}
    for anchor in article.select("a[href]"):
        target = urljoin(article_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"https", "http"}:
            continue
        label = anchor.get_text(" ", strip=True) or target
        attachments.setdefault(target, {"titulo": label, "url": target})
    out: dict[str, Any] = {"adjuntos": list(attachments.values())}
    if dates:
        out["fecha_publicacion"] = dates[0]
    return out
