"""Pradejón notice boards and published municipal planning instrument."""
from __future__ import annotations

import hashlib
import json
import re
import ssl
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL = "https://www.pradejon.es"
BANDO_URL = MUNICIPAL + "/bando-municipal"
BOR_URL = MUNICIPAL + "/bor"
PLAN_URL = MUNICIPAL + "/plan-general-municipal"
PLAN_FEED_URL = "https://www.larioja.org/territorio/es/ordenacion-territorio-urbanismo/siu-sistema-informacion-urbanistica"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", re.I)
MAX_BOR_PAGES = 300


def _iso_spanish(value: str) -> str | None:
    match = _DATE.search(value.lower())
    if not match:
        return None
    day, month, year = int(match[1]), MONTHS.get(match[2]), int(match[3])
    if not month:
        return None
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _get(url: str, *, timeout: float = 35, user_agent: str = "homes-municipio-pradejon/1.0") -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read(8_000_001)


def _identity(prefix: str, identity: str) -> str:
    return prefix + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


class PradejonAyuntamientoAdapter(AyuntamientoAdapter):
    """All current Gestiona notices plus the two municipal archive pages."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or MUNICIPAL)
        self.fetch = self.config.get("fetch") or _get

    @staticmethod
    def parse_bando(html: str, page_url: str = BANDO_URL) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        container = soup.select_one(".node-page .field-name-body")
        if container is None:
            raise ValueError("La página Bando Municipal no expone su listado")
        rows = []
        for link in container.select("a[href]"):
            href = urljoin(page_url, link["href"])
            if urlparse(href).hostname != "www.pradejon.es":
                continue
            previous = link.find_parent(["h2", "h3", "h4"])
            label = link.get("title") or link.get_text(" ", strip=True)
            heading = previous.find_previous_sibling(["h2", "h3", "h4"]) if previous else None
            title = heading.get_text(" ", strip=True) if heading and heading.get_text(" ", strip=True) else label
            if not title:
                continue
            rows.append({
                "id": _identity("pradejon-bando-", href),
                "source_system": "bando_municipal",
                "sede": "www.pradejon.es",
                "url": href,
                "source_url": page_url,
                "titulo": title,
                "categoria": "Bando Municipal",
                "adjuntos": [{"titulo": label, "url": href}],
            })
        if not rows:
            raise ValueError("Bando Municipal no contiene publicaciones/adjuntos reconocibles")
        return rows

    @staticmethod
    def parse_bor_page(html: str, page_url: str = BOR_URL) -> tuple[list[dict[str, Any]], str | None]:
        soup = BeautifulSoup(html, "html.parser")
        blocks = soup.select(".views-row")
        if not blocks:
            raise ValueError(f"El archivo B.O.R. no expone registros: {page_url}")
        rows = []
        for block in blocks:
            anchor = block.select_one(".field-name-title h2 a[href]")
            if not anchor:
                continue
            title = anchor.get_text(" ", strip=True)
            record_url = urljoin(page_url, anchor["href"])
            date_node = block.select_one(".field-name-field-document-date")
            published = _iso_spanish(date_node.get_text(" ", strip=True)) if date_node else None
            desc_node = block.select_one(".field-name-body")
            description = desc_node.get_text(" ", strip=True) if desc_node else None
            rows.append({
                "id": _identity("pradejon-bor-", urlparse(record_url).path),
                "source_system": "bor_municipal_mirror",
                "sede": "www.pradejon.es",
                "url": record_url,
                "source_url": page_url,
                "titulo": title,
                "fecha_publicacion": published,
                **({"descripcion": description} if description and description != title else {}),
            })
        if not rows:
            raise ValueError(f"B.O.R. page has no parseable records: {page_url}")
        next_link = None
        for anchor in soup.select(".pager a[href]"):
            label = anchor.get_text(" ", strip=True).lower()
            if "siguiente" in label or "next" in label:
                next_link = urljoin(page_url, anchor["href"])
                break
        return rows, next_link

    @staticmethod
    def _dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        merged: dict[tuple[str, str], dict[str, Any]] = {}
        for row in rows:
            title_key = re.sub(r"\s+", " ", row.get("titulo", "")).casefold()
            date_key = str(row.get("fecha_publicacion") or "")
            key = (title_key, date_key)
            source = row.get("source_system") or row.get("fuente", "")
            current = merged.get(key)
            # Repeated entries inside one archive may be separate publications.
            # Merge only across distinct official mirrors, never by title/date alone.
            if current is None or source in current.get("fuentes", [current.get("fuente")]):
                unique_key = (title_key, date_key + "|" + str(row.get("id", "")))
                merged[unique_key] = row
                row["source_urls"] = [row.get("url"), row.get("source_url")]
                row["source_urls"] = list(dict.fromkeys(x for x in row["source_urls"] if x))
                row["fuentes"] = [source]
                continue
            for value in (row.get("url"), row.get("source_url")):
                if value and value not in current["source_urls"]:
                    current["source_urls"].append(value)
            if row.get("adjuntos"):
                current.setdefault("adjuntos", []).extend(
                    item for item in row["adjuntos"] if item not in current.get("adjuntos", [])
                )
            if source and source not in current.get("fuentes", [current.get("source_system") or current.get("fuente")]):
                current.setdefault("fuentes", [current.get("source_system") or current.get("fuente")]).append(source)
        return list(merged.values())

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: list[dict[str, Any]] = []
        pages = 0
        truncated = False
        failures = []

        try:
            result = read_board(
                board_url,
                insecure_ssl=self.config.get("insecure_ssl") is True,
                delay_s=float(self.config.get("request_delay_s") or 0.4),
                user_agent=str(self.config.get("user_agent") or "homes-municipio-pradejon/1.0"),
            )
            rows.extend(result.anuncios)
            for row in result.anuncios:
                row.setdefault("source_system", "gestiona")
                row.setdefault("source_url", board_url)
            pages += result.clicks + 1
            truncated = truncated or result.truncated
        except Exception as exc:  # each official source contributes independently
            truncated = True
            failures.append(f"Gestiona {board_url}: {type(exc).__name__}: {exc}")

        try:
            bando_bytes = self.fetch(BANDO_URL)
            rows.extend(self.parse_bando(bando_bytes.decode("utf-8", "replace")))
            pages += 1
        except Exception as exc:
            truncated = True
            failures.append(f"Bando Municipal {BANDO_URL}: {type(exc).__name__}: {exc}")

        seen_pages: set[str] = set()
        next_url: str | None = BOR_URL
        bor_rows = 0
        bor_pages = 0
        while next_url and bor_pages < MAX_BOR_PAGES:
            if next_url in seen_pages:
                truncated = True
                failures.append(f"B.O.R. paginación repetida en {next_url}")
                break
            seen_pages.add(next_url)
            try:
                html = self.fetch(next_url).decode("utf-8", "replace")
                page_rows, following = self.parse_bor_page(html, next_url)
            except Exception as exc:
                truncated = True
                failures.append(f"B.O.R. {next_url}: {type(exc).__name__}: {exc}")
                break
            rows.extend(page_rows)
            bor_rows += len(page_rows)
            pages += 1
            bor_pages += 1
            if following and following in seen_pages:
                truncated = True
                failures.append(f"B.O.R. la página siguiente ya se visitó: {following}")
                break
            next_url = following
        if next_url and bor_pages >= MAX_BOR_PAGES:
            truncated = True
            failures.append(f"B.O.R. supera el tope de {MAX_BOR_PAGES} páginas")
        if not rows:
            detail = "; ".join(failures) or "las fuentes públicas no devolvieron anuncios"
            raise RuntimeError(detail)
        unique = self._dedupe(rows)
        for rec in unique:
            if failures:
                rec["cobertura_parcial"] = failures
        return BoardResult(board_url=board_url, anuncios=unique, clicks=max(0, pages - 3), truncated=truncated)

    @staticmethod
    def parse_projects(html: str, page_url: str = PLAN_URL) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        links = []
        for anchor in soup.select("a[href]"):
            href = urljoin(page_url, anchor["href"])
            if urlparse(href).hostname == "www.pradejon.es" and "/sites/default/files/" in urlparse(href).path and ".pdf" in urlparse(href).path.lower():
                links.append({"titulo": anchor.get("title") or anchor.get_text(" ", strip=True), "url": href})
        if not links or "plan general municipal" not in soup.get_text(" ", strip=True).lower():
            raise ValueError("La página municipal ya no expone el Plan General Municipal y sus documentos")
        # The municipal archive verifies definitive approval publication on 2015-12-17.
        record_url = "https://www.pradejon.es/sites/default/files/documents/bor_17diceimbre2015.pdf"
        return [{
            "id": "pradejon-pgm-2015",
            "municipio": "Pradejón",
            "codigo_ine": "26117",
            "titulo": "Plan General Municipal de Pradejón",
            "tipo": "planeamiento_urbanistico",
            "fecha": None,
            "fecha_publicacion": "2015-12-17",
            "url": page_url,
            "url_documento": record_url,
            "documentos": links,
            "source": "ayuntamiento",
            "origen": "plan_general_municipal",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El visor regional SIU ofrece geometrías, pero no se verificó un vínculo al PGM descargable.",
        }]

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        html = self.fetch(PLAN_URL).decode("utf-8", "replace")
        rows = self.parse_projects(html)
        return {**self._write(out_jsonl, rows), "source": PLAN_URL, "planning_feed": PLAN_FEED_URL}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "status": "disabled", "reason": "No se verificó un registro público de concesiones"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
