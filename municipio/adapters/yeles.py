"""Official Yeles portal adapter and regional urban-planning archive reader."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://urbanismo.castillalamancha.es/acuerdos-expedientes"
PLANNING_HOST = "urbanismo.castillalamancha.es"
MAX_PLANNING_PAGES = 300
USER_AGENT = "homes-municipio-yeles/1.0"


def _norm(value: str) -> str:
    value = unicodedata.normalize("NFD", value or "")
    return "".join(c for c in value if unicodedata.category(c) != "Mn").strip().casefold()


def _iso_date(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_planning_page(page: str, page_url: str = PLANNING_URL) -> tuple[list[dict], str | None]:
    """Return Yeles records and the official next-page URL, if exposed."""
    soup = BeautifulSoup(page, "html.parser")
    rows = {}
    for article in soup.select("article.node--type-acuerdo-expediente-urbanistico"):
        population = article.select_one(".field--name-field-poblacion")
        title_node = article.select_one("h3.article__title")
        if not population or not title_node or _norm(population.get_text(" ", strip=True)) != "yeles":
            continue
        title = title_node.get_text(" ", strip=True)
        detail = urljoin(page_url, article.get("about", ""))
        if urlparse(detail).hostname != PLANNING_HOST:
            continue
        date_node = article.select_one(".field--name-field-expediente-fecha")
        document = article.select_one("a.article__download[href]")
        document_url = urljoin(page_url, document.get("href", "")) if document else None
        if document_url and urlparse(document_url).hostname != PLANNING_HOST:
            document_url = None
        key = "yeles-plan-" + hashlib.sha256(detail.encode("utf-8")).hexdigest()[:20]
        rec = {
            "id": key,
            "municipio": "Yeles",
            "codigo_ine": "45201",
            "titulo": title,
            "tipo": "expediente urbanístico regional",
            "fecha": _iso_date(date_node.get_text(" ", strip=True)) if date_node else None,
            "url": detail,
            "url_documento": document_url,
            "source": "Junta de Comunidades de Castilla-La Mancha",
            "origen": "archivo_expedientes_urbanismo",
            "inventory_url": page_url,
            "publication_ready": False,
            "geometry_status": "No se encontró geometría verificable en el archivo",
        }
        rows[key] = rec
    next_link = soup.select_one('a[rel="next"][href]')
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    if next_url and urlparse(next_url).hostname != PLANNING_HOST:
        next_url = None
    return list(rows.values()), next_url


class YelesAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://yeles.sedelectronica.es")

    @staticmethod
    def _fetch(url: str) -> str:
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.url).hostname != PLANNING_HOST:
                raise ValueError("Unexpected redirect from official planning archive")
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Planning archive page exceeded response limit")
            return raw.decode(response.headers.get_content_charset() or "utf-8")

    def backfill_proyectos(self, out_jsonl: Path):
        records = {}
        visited = set()
        url = PLANNING_URL
        while url and url not in visited and len(visited) < MAX_PLANNING_PAGES:
            visited.add(url)
            page = self._fetch(url)
            rows, next_url = parse_planning_page(page, url)
            records.update((row["id"], row) for row in rows)
            url = next_url
        if url and url not in visited:
            raise ValueError("Planning archive page limit reached before archive end")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(records), "pages": len(visited), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
