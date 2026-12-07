"""Public notice capture for Carnota's official sede and municipal mirror."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://sede.carnota.gal/sxc/es/informacion/tablon/"
MUNICIPAL_BOARD_URL = "https://www.carnota.gal/taboleiro-anuncios/"
SEDE_HOST = "sede.carnota.gal"
WEB_HOST = "www.carnota.gal"
USER_AGENT = "homes-municipio-carnota/1.0"
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_EXPEDIENTE = re.compile(r"\bEXP(?:EDIENTE)?\s*[:.]?\s*([A-Z0-9][A-Z0-9./_-]+)", re.I)
_MONTHS = {
    "jan": 1, "ene": 1, "xan": 1, "feb": 2, "mar": 3, "apr": 4, "abr": 4,
    "may": 5, "mai": 5, "jun": 6, "jul": 7, "aug": 8, "ago": 8,
    "sep": 9, "set": 9, "oct": 10, "out": 10, "nov": 11, "dec": 12, "dic": 12,
}


def _iso(value: str | None) -> str | None:
    match = _DATE.match((value or "").strip())
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_sede_listing(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str], int | None, bool]:
    """Return entries, numbered pages, reported result count, and cap indication."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for block in soup.select(".noticia"):
        link = block.select_one("h3 a[href]")
        date_el = block.select_one(".fecha")
        paragraphs = block.find_all("p", recursive=False)
        title_el = next((p for p in paragraphs if "fecha" not in p.get("class", [])), None)
        if not link or not title_el:
            continue
        source_url = urljoin(page_url, link.get("href", ""))
        parsed_url = urlparse(source_url)
        if parsed_url.hostname != SEDE_HOST or "/informacion/tablon/" not in parsed_url.path:
            continue
        title = title_el.get_text(" ", strip=True)
        if not title:
            continue
        rows.append({
            "fuente": "sede_carnota",
            "url": source_url,
            "titulo": title,
            "categoria": link.get_text(" ", strip=True) or None,
            "fecha_publicacion": _iso(date_el.get_text(" ", strip=True) if date_el else None),
        })
    pages = []
    for link in soup.select("#pagination a[href]"):
        href = urljoin(page_url, link["href"])
        if urlparse(href).hostname == SEDE_HOST and "/informacion/tablon/" in urlparse(href).path:
            pages.append(href)
    warning = soup.select_one(".avisoNoticia")
    warning_text = warning.get_text(" ", strip=True) if warning else ""
    count_match = re.search(r"(\d+)\s+resultados? encontrados?", warning_text, re.I)
    total = int(count_match.group(1)) if count_match else None
    capped = "50 resultados más recientes" in warning_text.lower()
    return rows, pages, total, capped


def parse_municipal_board(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for link in soup.select("a[href]"):
        href = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(href)
        if parsed.hostname != WEB_HOST or not parsed.path.startswith("/anuncios/"):
            continue
        title = link.get_text(" ", strip=True)
        if not title or href in seen:
            continue
        seen.add(href)
        rows.append({"fuente": "web_carnota", "url": href, "titulo": title})
    pages = []
    for link in soup.select("a[href]"):
        href = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(href)
        if parsed.hostname == WEB_HOST and parsed.path.rstrip("/") == "/taboleiro-anuncios":
            # Language switches render the same archive, not another page.
            if "lang=" not in parsed.query.lower() and href.split("#", 1)[0] != page_url.split("#", 1)[0]:
                pages.append(href)
    return rows, pages


def parse_municipal_notice(page: str, page_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    title = soup.select_one("h1.entry-title, h2.entry-title, article h1, article h2")
    article = soup.select_one("article") or soup
    title_text = title.get_text(" ", strip=True) if title else ""
    if not title_text:
        title_text = next((h.get_text(" ", strip=True) for h in article.select("h1,h2,h3") if h.get_text(strip=True)), "")
    time_el = article.select_one("time[datetime]")
    date_value = None
    if time_el:
        raw_date = time_el.get("datetime", "")
        try:
            date_value = datetime.fromisoformat(raw_date.replace("Z", "+00:00")).date().isoformat()
        except ValueError:
            date_value = _iso(raw_date)
    if not date_value:
        published = article.select_one(".published, .post-meta")
        match = re.search(r"\b([A-Za-zÁÉÍÓÚáéíóú]{3,})\s+(\d{1,2}),?\s+(\d{4})\b",
                          published.get_text(" ", strip=True) if published else "")
        if match:
            month = _MONTHS.get(match.group(1).casefold()[:3])
            if month:
                try:
                    date_value = date(int(match.group(3)), month, int(match.group(2))).isoformat()
                except ValueError:
                    pass
    description = article.get_text(" ", strip=True)
    attachments = []
    for link in article.select("a[href]"):
        href = urljoin(page_url, link["href"])
        if urlparse(href).hostname == WEB_HOST and ("/wp-content/uploads/" in urlparse(href).path or urlparse(href).path.lower().endswith((".pdf", ".doc", ".docx", ".odt"))):
            attachments.append({"titulo": link.get_text(" ", strip=True) or None, "url": href})
    return {"titulo": title_text or None, "fecha_publicacion": date_value,
            "descripcion": description or None, "adjuntos": attachments}


def _stable_id(source: str, url: str) -> str:
    path = urlparse(url).path.rstrip("/")
    token = path.rsplit("/", 1)[-1] or hashlib.sha256(url.encode()).hexdigest()[:20]
    return f"carnota-{source}-{token}"


class CarnotaAyuntamientoAdapter(AyuntamientoAdapter):
    """All entries from the official Diputación-hosted and municipal boards."""

    def __init__(self, slug: str = "carnota", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.carnota.gal")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(
        self,
        board_url: str = BOARD_URL,
        *,
        session: Any | None = None,
        today: date | None = None,
    ) -> BoardResult:
        """Read the sede archive and the dedicated municipal announcement mirror.

        The date search only displays 50 results at once. Oversized ranges are
        divided recursively until every result can be read without a cap.
        """
        http = session or requests.Session()
        headers = {"User-Agent": USER_AGENT}
        truncated = False
        clicks = 0
        self.coverage_report: dict[str, Any] = {"failures": [], "search_ranges": [], "sede_pages": [], "web_pages": []}
        records: dict[str, dict[str, Any]] = {}
        details: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()

        def remember(rows: list[dict[str, Any]]) -> None:
            for record in rows:
                records.setdefault(record["url"], record)

        def get_page(url: str) -> str:
            response = http.get(url, headers=headers, timeout=35)
            response.raise_for_status()
            return response.text

        # Follow every numbered list page shown by the official current board.
        queue = [board_url]
        while queue:
            url = queue.pop(0)
            if url in visited:
                truncated = True
                continue
            visited.add(url)
            self.coverage_report["sede_pages"].append(url)
            try:
                page = get_page(url)
                rows, pages, _, _ = parse_sede_listing(page, url)
                if not rows:
                    truncated = True
                remember(rows)
                clicks += 1
                queue.extend(next_url for next_url in pages if next_url not in visited and next_url not in queue)
            except Exception:
                truncated = True
                break

        # Search older archive entries in bounded date ranges. The first broad
        # query reports the total, while responses cap their payload at 50.
        end = today or date.today()

        def search_range(start: date, finish: date, depth: int = 0) -> None:
            nonlocal truncated, clicks
            payload = {"query": "", "search": "search", "startDate": start.strftime("%d/%m/%Y"),
                       "endDate": finish.strftime("%d/%m/%Y")}
            self.coverage_report["search_ranges"].append((payload["startDate"], payload["endDate"]))
            try:
                response = http.post(board_url, data=payload, headers=headers, timeout=35)
                response.raise_for_status()
                rows, _, total, capped = parse_sede_listing(response.text, board_url)
                clicks += 1
                if total is None:
                    truncated = True
                    self.coverage_report["failures"].append(f"search count missing: {payload['startDate']}–{payload['endDate']}")
                    return
                if capped or total > len(rows):
                    if start >= finish or depth >= 20:
                        truncated = True
                        self.coverage_report["failures"].append(f"search cap unresolved: {payload['startDate']}–{payload['endDate']}")
                        remember(rows)
                        return
                    midpoint = start + (finish - start) // 2
                    search_range(start, midpoint, depth + 1)
                    search_range(midpoint + timedelta(days=1), finish, depth + 1)
                    return
                remember(rows)
            except Exception:
                truncated = True
                self.coverage_report["failures"].append(f"search failed: {payload['startDate']}–{payload['endDate']}")

        search_range(date(1900, 1, 1), end)

        # Read details for the official sede records to capture description,
        # expediente and document links. Failed details leave the listing row
        # usable, and set the completeness flag.
        for url, record in list(records.items()):
            if urlparse(url).hostname != SEDE_HOST:
                continue
            try:
                detail_html = get_page(url)
                clicks += 1
                soup = BeautifulSoup(detail_html, "html.parser")
                article = soup.select_one(".article")
                title_el = soup.select_one("p.top40")
                heading = soup.select_one("h2")
                description = article.get_text(" ", strip=True) if article else None
                expediente_match = _EXPEDIENTE.search(description or "")
                attachments = []
                if article:
                    for anchor in article.select("a[href]"):
                        href = urljoin(url, anchor["href"])
                        if urlparse(href).hostname == SEDE_HOST and "/downloads/Tablon/" in urlparse(href).path:
                            attachments.append({"titulo": anchor.get("title") or anchor.get_text(" ", strip=True) or None,
                                                "url": href})
                record.update({
                    "titulo": title_el.get_text(" ", strip=True) if title_el else record["titulo"],
                    "categoria": heading.get_text(" ", strip=True) if heading else record.get("categoria"),
                    "descripcion": description,
                    "expediente": expediente_match.group(1).strip(" ./") if expediente_match else None,
                    "adjuntos": attachments,
                })
            except Exception:
                truncated = True
                self.coverage_report["failures"].append(f"sede detail failed: {url}")

        # The municipal website has a separate, official archive page. Its
        # post links add older and supplemental notices not in the sede board.
        web_queue = [MUNICIPAL_BOARD_URL]
        web_visited: set[str] = set()
        web_records: dict[str, dict[str, Any]] = {}
        while web_queue:
            url = web_queue.pop(0)
            if url in web_visited:
                truncated = True
                continue
            web_visited.add(url)
            self.coverage_report["web_pages"].append(url)
            try:
                page = get_page(url)
                rows, pages = parse_municipal_board(page, url)
                if not rows:
                    truncated = True
                for row in rows:
                    web_records.setdefault(row["url"], row)
                clicks += 1
                web_queue.extend(next_url for next_url in pages if next_url not in web_visited and next_url not in web_queue)
            except Exception:
                truncated = True
                self.coverage_report["failures"].append(f"web board failed: {url}")
                break
        for url, record in web_records.items():
            try:
                detail = parse_municipal_notice(get_page(url), url)
                clicks += 1
                record.update({key: value for key, value in detail.items() if value})
            except Exception:
                truncated = True
                self.coverage_report["failures"].append(f"web detail failed: {url}")
            record["id"] = _stable_id("web", url)
            record["fuente"] = "web_carnota"
            records.setdefault(url, record)

        # Deduplicate mirror copies when the official title and explicit date
        # agree, while keeping the sede record as the canonical metadata source.
        canonical: list[dict[str, Any]] = []
        groups: dict[tuple[str, str | None], dict[str, list[dict[str, Any]]]] = {}
        for record in records.values():
            record.setdefault("id", _stable_id("sede", record["url"]))
            key = (re.sub(r"\W+", " ", record.get("titulo", "").casefold()).strip(), record.get("fecha_publicacion"))
            by_source = groups.setdefault(key, {})
            other_source = "web_carnota" if record.get("fuente") == "sede_carnota" else "sede_carnota"
            prior_rows = by_source.get(other_source, [])
            if prior_rows:
                prior = prior_rows[0]
                if record.get("descripcion") and not prior.get("descripcion"):
                    prior.update({k: v for k, v in record.items() if v and k not in {"id", "url", "fuente"}})
                continue
            canonical.append(record)
            by_source.setdefault(record.get("fuente", ""), []).append(record)

        return BoardResult(board_url=board_url, anuncios=canonical, clicks=clicks, truncated=truncated)
