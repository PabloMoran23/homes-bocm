"""Official Montuïri notice boards: Gestiona and the municipal archive."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://ajmontuiri.net/ca/sections/tauler-danuncis?field_section_target_id=272&page=0"
USER_AGENT = "homes-municipio-montuiri/1.0"
MAX_ARCHIVE_PAGES = 100
DATE_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
PLANNING_URL = "https://ajmontuiri.net/ca/noticies/aprovacio-inicial-del-pla-general-de-montuiri"


def _iso_date(text: str) -> str | None:
    match = DATE_RE.search(text or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _norm(text: str) -> str:
    value = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\W+", " ", value).strip()


def _stable_id(source: str, document: str) -> str:
    return f"montuiri-{source}-" + hashlib.sha256(document.encode("utf-8")).hexdigest()[:20]


def _archive_page_url(url: str, page: int) -> str:
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    query["page"] = [str(page)]
    return urlunparse(parsed._replace(query=urlencode(query, doseq=True)))


def parse_archive_page(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official Drupal archive page and its advertised next page."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: list[dict[str, Any]] = []
    for block in soup.select(".views-row"):
        link = next((a for a in block.select("a[href]")
                     if urlparse(urljoin(page_url, a.get("href", ""))).path.startswith("/ca/noticies/")), None)
        if not link:
            continue
        article_url = urljoin(page_url, link["href"])
        raw_text = block.get_text(" ", strip=True)
        published = _iso_date(raw_text)
        heading = link.select_one("h3") or block.select_one("h3")
        title = heading.get_text(" ", strip=True) if heading else link.get_text(" ", strip=True)
        title = re.sub(r"^calendar_today\s+\d{1,2}/\d{1,2}/\d{4}\s*", "", title).strip()
        summary = block.select_one("p")
        description = summary.get_text(" ", strip=True) if summary else ""
        if not description:
            description = raw_text
            description = re.sub(r"^calendar_today\s+\d{1,2}/\d{1,2}/\d{4}\s*", "", description).strip()
            if title and description.startswith(title):
                description = description[len(title):].strip()
        rows.append({
            "id": _stable_id("web", article_url), "fuente": "web_municipal_tauler",
            "documento_id": article_url.rstrip("/").rsplit("/", 1)[-1],
            "url": article_url, "titulo": title, "fecha_publicacion": published,
            "categoria": "Tauler d'anuncis", "descripcion": description or None,
            "adjuntos": [],
        })

    next_url = None
    for link in soup.select("a[href]"):
        label = link.get_text(" ", strip=True).lower()
        if "pàgina següent" in label or "pagina seguent" in _norm(label):
            candidate = urljoin(page_url, link["href"])
            if candidate != page_url:
                next_url = candidate
                break
    return rows, next_url


def parse_article(page_html: str, article_url: str, row: dict[str, Any]) -> dict[str, Any]:
    """Enrich an archive item with the official detail text and attachment links."""
    soup = BeautifulSoup(page_html, "html.parser")
    article = soup.select_one("article")
    if not article:
        raise ValueError(f"Municipal article page has no article element: {article_url}")
    heading = article.select_one("h1")
    prose = article.select_one(".prose")
    if heading and heading.get_text(" ", strip=True):
        row["titulo"] = heading.get_text(" ", strip=True)
    if prose:
        row["descripcion"] = prose.get_text("\n", strip=True) or row.get("descripcion")
        attachments = []
        for anchor in article.select("a[href]"):
            href = urljoin(article_url, anchor["href"])
            path = urlparse(href).path.lower()
            if (urlparse(href).scheme in ("http", "https")
                    and ("/sites/" in path or path.endswith((".pdf", ".doc", ".docx", ".xls", ".xlsx", ".odt")) )):
                attachments.append({"titulo": anchor.get_text(" ", strip=True) or href, "url": href})
        row["adjuntos"] = attachments
    return row


def parse_planning_record(page_html: str) -> dict[str, Any]:
    """Extract the published initial-approval municipal general plan record."""
    soup = BeautifulSoup(page_html, "html.parser")
    article = soup.select_one("article")
    heading = soup.select_one("main h1") or soup.select_one("h1")
    title = heading.get_text(" ", strip=True) if heading else ""
    if not article or "pla general" not in _norm(title) or "aprovacio inicial" not in _norm(title):
        raise ValueError("Montuïri official planning page no longer identifies the initial general plan")
    date_text = article.get_text(" ", strip=True)
    published = _iso_date(date_text)
    if not published:
        raise ValueError("Montuïri general plan page has no explicit publication date")
    prose = article.select_one(".prose")
    description = prose.get_text("\n", strip=True) if prose else ""
    documents = []
    if article:
        for anchor in article.select("a[href]"):
            url = urljoin(PLANNING_URL, anchor["href"])
            if urlparse(url).hostname == "ajmontuiri.net" and "/sites/" in urlparse(url).path:
                documents.append({"titulo": anchor.get_text(" ", strip=True) or url, "url": url})
    return {
        "id": _stable_id("proyecto", PLANNING_URL), "municipio": "Montuïri",
        "codigo_ine": "07038", "titulo": title, "tipo": "planeamiento_urbanistico",
        "fase": "aprobación inicial", "fecha": None, "fecha_publicacion": published,
        "url": PLANNING_URL, "source": "ayuntamiento", "origen": "planeamiento_municipal",
        "descripcion": description, "documentos": documents,
        "lat": None, "lon": None, "geometry": None, "publication_ready": False,
        "geometry_status": "No verified project geometry available from this source",
    }


def _merge_union(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[tuple[str, str], dict[str, Any]] = {}
    for item in items:
        key = (_norm(item.get("titulo", "")), str(item.get("fecha_publicacion") or ""))
        if not key[0]:
            key = (str(item.get("url") or ""), "")
        if key not in merged:
            merged[key] = dict(item)
            merged[key]["fuentes"] = [{"fuente": item.get("fuente"), "url": item.get("url")}]
            continue
        current = merged[key]
        current["fuentes"].append({"fuente": item.get("fuente"), "url": item.get("url")})
        for field in ("expediente", "procedimiento", "categoria", "descripcion"):
            if not current.get(field) and item.get(field):
                current[field] = item[field]
        attachments = {a.get("url"): a for a in current.get("adjuntos", [])}
        attachments.update({a.get("url"): a for a in item.get("adjuntos", [])})
        current["adjuntos"] = list(attachments.values())
    return list(merged.values())


class MontuiriAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ajmontuiri.net")

    def _get(self, url: str) -> str:
        response = requests.get(url, timeout=35, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The supplied URL is the official Gestiona board; the linked municipal
        # transparency board is a separately paginated public archive.
        live = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        combined = list(live.anuncios)
        truncated = live.truncated
        pages = 0
        visited: set[str] = set()
        url: str | None = ARCHIVE_URL
        archive_rows: list[dict[str, Any]] = []
        while url and pages < MAX_ARCHIVE_PAGES:
            if url in visited:
                truncated = True
                break
            visited.add(url)
            pages += 1
            page_html = self._get(url)
            page_rows, next_url = parse_archive_page(page_html, url)
            archive_rows.extend(page_rows)
            url = next_url
        if url:
            truncated = True

        for row in archive_rows:
            try:
                detail_html = self._get(row["url"])
                combined.append(parse_article(detail_html, row["url"], row))
            except Exception:
                truncated = True
                combined.append(row)
        result = _merge_union(combined)
        return BoardResult(board_url=board_url, anuncios=result,
                           clicks=live.clicks + max(0, pages - 1), truncated=truncated)

    # This municipality does not expose a verified public project/permit feed;
    # the notice capture above remains independent from those inventories.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        import json

        response = requests.get(PLANNING_URL, timeout=35, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        response.raise_for_status()
        row = parse_planning_record(response.text)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
