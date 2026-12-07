"""Public notice capture for Miguel Esteban's official board and archive."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://miguelesteban.sedelectronica.es/board/"
ARCHIVE_URL = "https://miguelesteban.es/informacion-de-relevancia-juridica/anuncios.html"
PLANNING_URL = "https://urbanismo.castillalamancha.es/acuerdos-expedientes"
USER_AGENT = "homes-municipio-miguel-esteban/1.0"


def _clean(text: str) -> str:
    return " ".join(text.split())


def _title_key(value: str) -> str:
    return _clean(value).casefold()


def _fetch(url: str, user_agent: str = USER_AGENT) -> str:
    request = Request(url, headers={"User-Agent": user_agent})
    with urlopen(request, timeout=35) as response:
        raw = response.read(3_000_001)
        if len(raw) > 3_000_000:
            raise ValueError(f"Respuesta supera 3 MB: {url}")
        return raw.decode(response.headers.get_content_charset() or "utf-8", "replace")


def parse_archive_page(source: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one Joomla archive page; each publication is a source article."""
    soup = BeautifulSoup(source, "html.parser")
    records: list[dict[str, Any]] = []
    for card in soup.select(".items-row .item"):
        link = card.select_one("h2 a[href]")
        if not link:
            continue
        title = _clean(link.get_text(" ", strip=True))
        article_url = urljoin(page_url, link["href"])
        if not title or urlparse(article_url).hostname != "miguelesteban.es":
            continue
        desc = card.select_one(".post-desc")
        description = _clean(desc.get_text(" ", strip=True)) if desc else None
        category = card.select_one(".post-tags a")
        attachments: dict[str, dict[str, str]] = {}
        for anchor in (desc.select("a[href]") if desc else []):
            attachment_url = urljoin(page_url, anchor["href"])
            path = urlparse(attachment_url).path.lower()
            if urlparse(attachment_url).hostname == "miguelesteban.es" and "/images/" in path:
                attachments.setdefault(attachment_url, {
                    "titulo": _clean(anchor.get_text(" ", strip=True)) or attachment_url.rsplit("/", 1)[-1],
                    "url": attachment_url,
                })
        key = hashlib.sha256(article_url.encode()).hexdigest()[:24]
        records.append({
            "id": f"miguel-esteban-web-{key}",
            "fuente": "miguel_esteban_web",
            "url": article_url,
            "titulo": title,
            "descripcion": description,
            "categoria": _clean(category.get_text(" ", strip=True)) if category else None,
            "fecha_publicacion": None,
            "expediente": None,
            "procedimiento": None,
            "adjuntos": list(attachments.values()),
        })

    next_url = None
    pager = soup.select_one(".pagination")
    if pager:
        for anchor in pager.select("a[href]"):
            if _clean(anchor.get("title", "")).casefold() == "siguiente":
                next_url = urljoin(page_url, anchor["href"])
                break
    return records, next_url


def _dedupe_union(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    by_title: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        title = _title_key(str(row.get("titulo") or ""))
        source = str(row.get("fuente") or "")
        existing = next((candidate for candidate in by_title.get(title, [])
                         if source and source not in candidate.get("fuentes", [])), None) if title else None
        if existing is None:
            row.setdefault("fuentes", [row.get("fuente")])
            row.setdefault("adjuntos", [])
            output.append(row)
            if title:
                by_title.setdefault(title, []).append(row)
            continue
        existing["fuentes"] = sorted(set((existing.get("fuentes") or []) + [source]))
        urls = {a.get("url") for a in existing.get("adjuntos", [])}
        existing["adjuntos"].extend(a for a in row.get("adjuntos", []) if a.get("url") not in urls)
        for key in ("descripcion", "categoria", "expediente", "procedimiento", "fecha_publicacion"):
            if not existing.get(key) and row.get(key):
                existing[key] = row[key]
    return output


class MiguelEstebanAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads the Gestiona active board and all pages of the municipal archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://miguelesteban.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        combined = list(board.anuncios)
        visited: set[str] = set()
        page_url: str | None = ARCHIVE_URL
        truncated = board.truncated
        pages = 0
        while page_url:
            canonical = page_url.split("#", 1)[0]
            if canonical in visited:
                truncated = True
                break
            visited.add(canonical)
            try:
                page = _fetch(canonical, str(self.config.get("user_agent") or USER_AGENT))
                records, next_url = parse_archive_page(page, canonical)
            except (OSError, URLError, ValueError):
                truncated = True
                break
            if not records and pages == 0:
                truncated = True
                break
            combined.extend(records)
            pages += 1
            page_url = next_url
            if page_url and urlparse(page_url).hostname != "miguelesteban.es":
                truncated = True
                break
            if page_url:
                time.sleep(float(self.config.get("request_delay_s", 0.4)))
        return BoardResult(
            board_url=board_url,
            anuncios=_dedupe_union(combined),
            clicks=board.clicks + max(0, pages - 1),
            truncated=truncated,
        )

    @staticmethod
    def parse_planning_page(source: str) -> list[dict[str, Any]]:
        """Extract evidenced planning decisions for Miguel Esteban only."""
        soup = BeautifulSoup(source, "html.parser")
        records: list[dict[str, Any]] = []
        for row in soup.select(".views-row"):
            text = _clean(row.get_text(" ", strip=True))
            if "miguel esteban" not in text.casefold() or not re.search(r"(?:POM|NNSS|planeamiento|urban[ií]stic)", text, re.I):
                continue
            anchor = row.select_one("a[href]")
            if not anchor:
                continue
            title = re.sub(r"\s+\d+(?:\.\d+)?\s*(?:KB|MB)\s*$", "", _clean(anchor.get_text(" ", strip=True)), flags=re.I)
            document_url = urljoin(PLANNING_URL, anchor["href"])
            date_match = re.search(r"\b(\d{2})/(\d{2})/(\d{4})\b", text)
            pubdate = None
            if date_match:
                day, month, year = date_match.groups()
                pubdate = f"{year}-{month}-{day}"
            digest = hashlib.sha256(document_url.encode()).hexdigest()[:24]
            records.append({
                "id": f"miguel-esteban-plan-{digest}",
                "municipio": "Miguel Esteban",
                "codigo_ine": "45101",
                "titulo": title,
                "tipo": "planeamiento_urbanistico",
                "fase": None,
                "fecha": pubdate,
                "fecha_publicacion": pubdate,
                "url": PLANNING_URL,
                "url_documento": document_url,
                "documentos": [{"titulo": title, "url": document_url}],
                "source": "ayuntamiento",
                "origen": "jccm_acuerdos_expedientes_urbanismo",
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El feed documental no proporciona geometría municipal verificable",
            })
        return records

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Feed pages are walked until the official pager ends. Each page is
        # bounded and deduplicated by the official document URL.
        rows: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        page_url = PLANNING_URL
        pages = 0
        while page_url:
            if page_url in visited:
                raise ValueError("El paginador JCCM repitió una URL")
            visited.add(page_url)
            source = _fetch(page_url, str(self.config.get("user_agent") or USER_AGENT))
            parsed = self.parse_planning_page(source)
            for record in parsed:
                rows.setdefault(record["url_documento"], record)
            soup = BeautifulSoup(source, "html.parser")
            next_url = next((urljoin(page_url, a["href"]) for a in soup.select("a[href]")
                             if "siguiente página" in _clean(a.get_text(" ", strip=True)).casefold()), None)
            page_url = next_url
            pages += 1
            if page_url:
                time.sleep(float(self.config.get("request_delay_s", 0.15)))
        result = self._write(out_jsonl, list(rows.values()))
        return {**result, "source": PLANNING_URL, "pages": pages, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "No se verificó un registro público completo"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
