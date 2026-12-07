"""Remolinos official notice and planning sources."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://remolinos.sedelectronica.es/board/"
MUNICIPAL_ARCHIVE = "https://remolinos.net/ayuntamiento/tablon-municipal/"
PLANNING_ARCHIVE = "https://idearagon.aragon.es/SIUa/archivo/buscador?CARPETA=50223_Remolinos&CMUNIINE=50223"
SIUA_DOCUMENT = "https://idearagon.aragon.es/archivoSIUa/ConsultaDocumento?CODEXP=COT-50%2F1993%2F254&FECHA=13%2F05%2F1993"
USER_AGENT = "homes-municipio-remolinos/1.0"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
DATE_TEXT = re.compile(r"\b(\d{1,2})\s+([a-záéíóú]+),?\s+(\d{4})\b", re.I)


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        match = DATE_TEXT.search(raw)
        if not match:
            return None
        month = MONTHS.get(match.group(2).lower())
        if not month:
            return None
        try:
            return date(int(match.group(3)), month, int(match.group(1))).isoformat()
        except ValueError:
            return None


def parse_municipal_archive_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one public WordPress archive page and its advertised next page."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for heading in soup.select("h2 a[href], h3 a[href]"):
        title = heading.get_text(" ", strip=True)
        target = urljoin(page_url, heading.get("href", ""))
        parsed = urlparse(target)
        if not title or parsed.hostname != "remolinos.net" or not parsed.path.strip("/"):
            continue
        canonical = target.split("#", 1)[0].rstrip("/") + "/"
        key = "remolinos-web-" + hashlib.sha256(canonical.encode()).hexdigest()[:20]
        excerpt = ""
        published = None
        node = heading
        for _ in range(6):
            if node is None:
                break
            text = node.get_text(" ", strip=True)
            if text:
                excerpt = text
                match = DATE_TEXT.search(text)
                if match:
                    published = _iso_date(match.group(0))
                    break
            node = node.parent
        records.setdefault(key, {
            "id": key, "fuente": "remolinos_web_tablon", "url": canonical,
            "fuente_url": page_url, "titulo": title,
            "descripcion": excerpt or None, "fecha_publicacion": published,
            "adjuntos": [],
        })
    next_url = None
    for anchor in soup.select("a.page-numbers[href]"):
        if "siguiente" in anchor.get_text(" ", strip=True).lower():
            next_url = urljoin(page_url, anchor["href"])
            break
    return list(records.values()), next_url


def enrich_municipal_item(record: dict, page: str) -> dict:
    """Read explicit article date, full description and attachments, if exposed."""
    soup = BeautifulSoup(page, "html.parser")
    published = soup.select_one('meta[property="article:published_time"]')
    if published:
        record["fecha_publicacion"] = _iso_date(published.get("content"))
    article = soup.select_one("article")
    if article:
        body = article.get_text(" ", strip=True)
        record["descripcion"] = body or record.get("descripcion")
        links = []
        for anchor in article.select("a[href]"):
            url = urljoin(record["url"], anchor["href"])
            if urlparse(url).scheme in {"http", "https"} and url != record["url"]:
                links.append({"titulo": anchor.get_text(" ", strip=True) or None, "url": url})
        record["adjuntos"] = links
    return record


def crawl_municipal_archive(fetch: Callable[[str], str], start_url: str = MUNICIPAL_ARCHIVE) -> tuple[list[dict], list[str], bool]:
    """Walk every linked archive page; repeated links, failed pages and caps are gaps."""
    by_id: dict[str, dict] = {}
    visited: list[str] = []
    seen_page_fingerprints: set[tuple[str, ...]] = set()
    next_url: str | None = start_url
    truncated = False
    while next_url and len(visited) < 100:
        current = next_url
        if current in visited:
            truncated = True
            break
        visited.append(current)
        try:
            content = fetch(current)
        except Exception:  # noqa: BLE001 - retain rows already read and expose the gap
            truncated = True
            break
        rows, following = parse_municipal_archive_page(content, current)
        fingerprint = tuple(sorted(row["id"] for row in rows))
        if fingerprint in seen_page_fingerprints:
            # Follow further advertised page links so every exposed page is
            # checked, but do not claim a complete archive when pages repeat.
            truncated = True
        seen_page_fingerprints.add(fingerprint)
        for row in rows:
            by_id.setdefault(row["id"], row)
        if following and following in visited:
            truncated = True
            break
        if following and not rows:
            truncated = True
            break
        next_url = following
    if next_url and len(visited) >= 100:
        truncated = True
    return list(by_id.values()), visited, truncated


class RemolinosAyuntamientoAdapter(AyuntamientoAdapter):
    """Combines the shared Gestiona reader and the municipality's own archive."""

    def _fetch(self, url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"remolinos.net", "www.remolinos.net"}:
            raise ValueError(f"Unexpected municipal archive redirect: {response.url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict] = {}
        clicks = 0
        truncated = False
        errors: list[str] = []
        try:
            result = read_board(board_url)
            clicks += result.clicks
            truncated |= result.truncated
            rows.update({row["id"]: row for row in result.anuncios})
        except Exception as exc:  # noqa: BLE001 - the municipal website remains a second source
            errors.append(f"Gestiona: {type(exc).__name__}: {exc}")
            truncated = True

        archive_rows, pages, archive_truncated = crawl_municipal_archive(self._fetch)
        clicks += max(0, len(pages) - 1)
        truncated |= archive_truncated
        for row in archive_rows:
            try:
                row = enrich_municipal_item(row, self._fetch(row["url"]))
            except Exception as exc:  # noqa: BLE001 - keep archive summary as source evidence
                errors.append(f"{row['url']}: {type(exc).__name__}: {exc}")
                truncated = True
            rows.setdefault(row["id"], row)
        if not rows and errors:
            raise RuntimeError("; ".join(errors)[:500])
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        # SIUa's official Remolinos archive identifies this dated municipal plan
        # modification; the live SPA currently serves only its application shell
        # to non-browser clients, so do not claim a complete historic inventory.
        row = {
            "id": "remolinos-planeamiento-cot-50-1993-254",
            "municipio": "Remolinos", "codigo_ine": "50223",
            "titulo": "Modificación parcial nº 1 de las Normas Subsidiarias de Planeamiento",
            "tipo": "planeamiento_urbanistico", "fecha_publicacion": "1993-05-13",
            "expediente": "COT-50/1993/254", "url": SIUA_DOCUMENT,
            "inventory_url": PLANNING_ARCHIVE, "source": "Gobierno de Aragón - SIUa",
            "origen": "archivo_planeamiento_municipal", "publication_ready": False,
            "geometry_status": "unavailable",
        }
        self._write(out_jsonl, [row])
        return {"count": 1, "written": 1, "publication_ready": False,
                "coverage": "verified_siua_record; historic_inventory_incomplete"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        self._write(out_jsonl, [])
        return {"count": 0, "disabled": True, "reason": "Licencias disabled by municipal manifest"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> None:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
