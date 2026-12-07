"""Public municipal news/notice archive and PGOU documents for Maruri-Jatabe."""

from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


NEWS_URL = "https://www.maruri-jatabe.eus/es-ES/Noticias/Paginas/default.aspx"
NEWS_URLS = (
    NEWS_URL,
    "https://www.maruri-jatabe.eus/eu-ES/Albisteak/Orriak/default.aspx",
)
PGOU_PAGES = (
    "https://www.maruri-jatabe.eus/es-ES/Ayuntamiento/pgou/Paginas/documento-inicial-estrategico-mayo-2024.aspx",
    "https://www.maruri-jatabe.eus/es-ES/Ayuntamiento/pgou/Paginas/documento-inicial-estrategico-avance-mayo-2024.aspx",
)
USER_AGENT = "homes-municipio-maruri-jatabe/1.0"
MAX_NEWS_PAGES = 200
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_ATTACHMENT_EXTENSIONS = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".odt", ".ods", ".zip")


def _iso_date(value: str) -> str | None:
    match = _DMY.fullmatch(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _stable_id(url: str) -> str:
    identity = unquote(urlparse(url).path.rsplit("/", 1)[-1]).casefold()
    return "maruri-jatabe-notice-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def parse_news_page(page_html: str, page_url: str = NEWS_URL) -> tuple[list[dict], int | None]:
    """Return every article card on one archive page and the next page number."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: dict[str, dict] = {}
    for block in soup.select(".link-item"):
        anchor = block.select_one("h4 a[href]") or block.select_one("a[href]")
        if anchor is None:
            continue
        article_url = urljoin(page_url, anchor.get("href", "")).split("#", 1)[0]
        parsed = urlparse(article_url)
        if parsed.hostname != "www.maruri-jatabe.eus" or not re.search(r"/(?:Noticias/Paginas|Albisteak/Orriak)/", parsed.path):
            continue
        title = anchor.get_text(" ", strip=True)
        if not title or parsed.path.rstrip("/").lower().endswith("default.aspx"):
            continue
        date_text = ""
        date_node = block.select_one(".CSPItemStyleGroup")
        if date_node:
            date_text = date_node.get_text(" ", strip=True)
        rec = {
            "id": _stable_id(article_url),
            "fuente": "maruri_jatabe_web",
            "url": article_url,
            "titulo": title,
        }
        date = _iso_date(date_text)
        if date:
            rec["fecha_publicacion"] = date
        description = block.select_one(".description")
        description_text = description.get_text(" ", strip=True) if description else ""
        if description_text:
            rec["descripcion"] = description_text
        records.setdefault(rec["id"], rec)

    current = parse_qs(urlparse(page_url).query).get("page", ["1"])[0]
    try:
        current_page = int(current)
    except ValueError:
        current_page = 1
    next_page: int | None = None
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True).lower()
        rel = " ".join(anchor.get("rel", [])).lower()
        if label not in {">", "›", "siguiente", "next"} and "next" not in rel:
            continue
        query = parse_qs(urlparse(urljoin(page_url, anchor["href"])).query)
        try:
            candidate = int(query.get("page", [""])[0])
        except ValueError:
            continue
        if candidate > current_page:
            next_page = candidate
            break
    # SharePoint's pager can expose only numbered links when it is on the first
    # page. In that case select the nearest greater page.
    if next_page is None:
        candidates = []
        for anchor in soup.select("a[href]"):
            query = parse_qs(urlparse(urljoin(page_url, anchor["href"])).query)
            try:
                candidate = int(query.get("page", [""])[0])
            except ValueError:
                continue
            if candidate > current_page:
                candidates.append(candidate)
        if candidates:
            next_page = min(candidates)
    return list(records.values()), next_page


def _page_url(base: str, number: int) -> str:
    parsed = urlparse(base)
    query = parse_qs(parsed.query)
    query["page"] = [str(number)]
    return urlunparse(parsed._replace(query=urlencode(query, doseq=True)))


def _read_article(record: dict) -> tuple[dict, Exception | None]:
    """Read exposed article content for descriptions and source attachments."""
    try:
        response = requests.get(record["url"], headers={"User-Agent": USER_AGENT}, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        content = soup.select_one("#ctl00_PlaceHolderMain_content__ControlWrapper_RichHtmlField")
        if content is None:
            content = soup.select_one("#ArticleContent .contentArticle")
        details = dict(record)
        if content is not None:
            description = content.get_text(" ", strip=True)
            if description:
                details["descripcion"] = description
            attachments: dict[str, dict[str, str]] = {}
            for anchor in content.select("a[href]"):
                url = urljoin(record["url"], anchor["href"])
                path = urlparse(url).path.lower()
                if path.endswith(_ATTACHMENT_EXTENSIONS):
                    attachments.setdefault(url, {"titulo": anchor.get_text(" ", strip=True) or path.rsplit("/", 1)[-1], "url": url})
            if attachments:
                details["adjuntos"] = list(attachments.values())
        return details, None
    except requests.RequestException as exc:
        return record, exc


def _extract_planning_page(page_html: str, page_url: str) -> dict:
    soup = BeautifulSoup(page_html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else page_url
    title = re.sub(r"^Ayuntamiento de Maruri-Jatabe\s*[-–|]\s*", "", title).strip()
    documents: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname != "www.maruri-jatabe.eus":
            continue
        if ".pdf" not in parsed.path.lower():
            continue
        documents.setdefault(href, {"titulo": anchor.get_text(" ", strip=True) or parsed.path.rsplit("/", 1)[-1], "url": href})
    name = urlparse(page_url).path.rsplit("/", 1)[-1].removesuffix(".aspx")
    return {
        "id": "maruri-jatabe-pgou-" + hashlib.sha256(name.encode("utf-8")).hexdigest()[:20],
        "municipio": "Maruri-Jatabe",
        "titulo": title,
        "tipo": "planeamiento_urbanistico",
        "url": page_url,
        "source": "ayuntamiento",
        "origen": "documentacion_oficial_pgou",
        "documentos": list(documents.values()),
    }


class MaruriJatabeAdapter(AyuntamientoAdapter):
    """Reads the complete public municipal news archive and official PGOU files."""

    slug = "maruri-jatabe"
    base_url = "https://www.maruri-jatabe.eus"

    def read_anuncios(self, board_url: str) -> BoardResult:
        found: dict[str, dict] = {}
        truncated = False
        total_clicks = 0

        def fetch_page(base_url: str, number: int) -> tuple[int, list[dict], int | None, Exception | None]:
            url = _page_url(base_url, number)
            try:
                response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
                response.raise_for_status()
                records, next_page = parse_news_page(response.text, url)
                return number, records, next_page, None
            except requests.RequestException as exc:
                return number, [], None, exc

        feeds = (board_url,) + tuple(url for url in NEWS_URLS if url.rstrip("/") != board_url.rstrip("/"))
        for feed_url in feeds:
            page = 1
            last_page_with_rows = 0
            while page <= MAX_NEWS_PAGES:
                batch_end = min(page + 7, MAX_NEWS_PAGES)
                responses: dict[int, tuple[int, list[dict], int | None, Exception | None]] = {}
                with ThreadPoolExecutor(max_workers=8) as pool:
                    futures = [pool.submit(fetch_page, feed_url, number) for number in range(page, batch_end + 1)]
                    for future in as_completed(futures):
                        result = future.result()
                        responses[result[0]] = result
                ended = False
                for number in range(page, batch_end + 1):
                    _, records, _, error = responses[number]
                    if error is not None:
                        if number == 1:
                            raise error
                        truncated = True
                        ended = True
                        break
                    if not records:
                        if number == 1:
                            raise ValueError(f"La página oficial no contiene entradas de Noticias: {_page_url(feed_url, number)}")
                        ended = True
                        break
                    last_page_with_rows = number
                    for record in records:
                        found.setdefault(record["id"], record)
                if ended:
                    break
                page = batch_end + 1
            if page > MAX_NEWS_PAGES and last_page_with_rows == MAX_NEWS_PAGES:
                truncated = True
            total_clicks += max(0, last_page_with_rows - 1)
        records = list(found.values())
        # Cards expose titles/dates; their corresponding official pages carry
        # full descriptions and attachment links. Keep all cards if a page has
        # disappeared, and mark the union incomplete.
        with ThreadPoolExecutor(max_workers=16) as pool:
            futures = [pool.submit(_read_article, record) for record in records]
            enriched = []
            for future in as_completed(futures):
                record, error = future.result()
                enriched.append(record)
                if error is not None:
                    truncated = True
        by_id = {record["id"]: record for record in enriched}
        ordered_records = [by_id[record["id"]] for record in records]
        return BoardResult(board_url=board_url, anuncios=ordered_records, clicks=total_clicks, truncated=truncated)

    def _planning_records(self) -> list[dict]:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        rows = []
        for url in PGOU_PAGES:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            row = _extract_planning_page(response.text, url)
            if not row["documentos"]:
                raise ValueError(f"La página oficial del PGOU no expone documentos: {url}")
            rows.append(row)
        return rows

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        temp.replace(path)
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
