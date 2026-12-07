"""Public notice capture for Cobeja's Gestiona board and municipal bando archive."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BANDOS_URL = "https://www.aytocobeja.es/index.php/el-ayuntamiento/bandos-municipales"
OFERTAS_URL = "https://www.aytocobeja.es/index.php/el-ayuntamiento/ofertas-de-empleo"
GESTIONA_HOST = "cobeja.sedelectronica.es"
MAX_BANDO_PAGES = 100


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(query="", fragment="").geturl()


def _documented_date(text: str) -> str | None:
    """Return dates explicitly written in a bando title, never infer from metadata."""
    match = re.search(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b", text)
    if match:
        day, month, year = (int(value) for value in match.groups())
    else:
        named = re.search(r"\b(\d{1,2})\s+([A-ZÁÉÍÓÚÑ]+)\s+(\d{4})\b", text, re.I)
        months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
        if not named or named.group(2).lower() not in months:
            return None
        day, month, year = int(named.group(1)), months[named.group(2).lower()], int(named.group(3))
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_bandos(html: str, page_url: str, *, feed_name: str = "bandos_municipales_ayuntamiento") -> list[dict[str, Any]]:
    """Parse all K2 notice cards from an official municipal notice archive."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for card in soup.select(".catItemView"):
        heading = card.select_one(".catItemTitle")
        if heading is None:
            continue
        title = heading.get_text(" ", strip=True)
        if not title:
            continue
        attachments = []
        for anchor in card.select(".catItemAttachments a[href]"):
            attachment_url = urljoin(page_url, anchor["href"])
            if urlparse(attachment_url).scheme not in {"http", "https"}:
                continue
            attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": _canonical(attachment_url)})
        detail = heading.select_one("a[href]")
        notice_url = _canonical(urljoin(page_url, detail["href"])) if detail else _canonical(page_url)
        identity = hashlib.sha256((notice_url + "|" + title + "|" + "|".join(a["url"] for a in attachments)).encode()).hexdigest()[:24]
        row: dict[str, Any] = {
            "id": f"cobeja-bando-{identity}",
            "fuente": feed_name,
            "fuente_origen": feed_name,
            "sede": "www.aytocobeja.es",
            "url": notice_url,
            "titulo": title,
            "categoria": "Ofertas de Empleo" if feed_name == "ofertas_empleo_ayuntamiento" else "Bandos Municipales",
            "url_listado": _canonical(page_url),
            "adjuntos": attachments,
            "fuentes_listado": [feed_name],
        }
        explicit_date = _documented_date(title)
        if explicit_date:
            row["fecha_documentada"] = explicit_date
        records[row["id"]] = row
    return list(records.values())


def _next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True).lower()
        if label in {"siguiente", "next", "›", "»"} or "next" in " ".join(anchor.get("class", [])).lower():
            target = urljoin(current_url, anchor["href"])
            if target != current_url and urlparse(target).hostname == "www.aytocobeja.es":
                return target
    return None


class CobejaAyuntamientoAdapter(AyuntamientoAdapter):
    """Gestiona captures use the shared reader; this adds the official bando archive."""

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[str], str] | None = None,
        board_reader: Callable[..., BoardResult] | None = None,
        max_pages: int = MAX_BANDO_PAGES,
    ) -> BoardResult:
        # Shared Gestiona pagination/cookie handling is retained for the current board.
        board = (board_reader or read_board)(board_url, delay_s=0)
        merged: dict[str, dict[str, Any]] = {}
        for row in board.anuncios:
            merged[row["id"]] = {**row, "fuente_origen": "gestiona_board"}
        visited: set[str] = set()
        pages = 0
        truncated = board.truncated
        archive_keys: dict[tuple[str, ...], str] = {}
        archive_title_keys: dict[str, str] = {}
        for feed_url, feed_name in ((BANDOS_URL, "bandos_municipales_ayuntamiento"), (OFERTAS_URL, "ofertas_empleo_ayuntamiento")):
            current: str | None = feed_url
            while current:
                if pages >= max_pages:
                    truncated = True
                    break
                page_key = urlparse(current)._replace(fragment="").geturl()
                if page_key in visited:
                    truncated = True
                    break
                visited.add(page_key)
                try:
                    if fetch:
                        body = fetch(current)
                    else:
                        response = requests.get(current, timeout=30, headers={"User-Agent": "homes-municipio-cobeja/1.0"})
                        response.raise_for_status()
                        if urlparse(response.url).hostname != "www.aytocobeja.es":
                            raise ValueError(f"Unexpected municipal archive redirect: {response.url}")
                        body = response.text
                except Exception:
                    truncated = True
                    break
                soup = BeautifulSoup(body, "html.parser")
                rows = parse_bandos(body, current, feed_name=feed_name)
                if not rows and not soup.select_one("#itemListPrimary, #itemListSecondary"):
                    # A layout or access page is not evidence that this archive is empty.
                    truncated = True
                    break
                for row in rows:
                    attachments = tuple(sorted(item["url"] for item in row.get("adjuntos", [])))
                    title_key = re.sub(r"\s+", " ", row.get("titulo", "")).casefold()
                    duplicate_id = archive_keys.get(attachments) if attachments else None
                    if duplicate_id is None and not attachments:
                        duplicate_id = archive_title_keys.get(title_key)
                    if duplicate_id is not None:
                        existing = merged[duplicate_id]
                        sources = set(existing.get("fuentes_listado", [])) | {feed_name}
                        existing["fuentes_listado"] = sorted(sources)
                        existing.setdefault("listados_alternativos", []).append(row["url_listado"])
                        continue
                    merged[row["id"]] = row
                    if attachments:
                        archive_keys[attachments] = row["id"]
                    else:
                        archive_title_keys[title_key] = row["id"]
                pages += 1
                current = _next_page(soup, current)
            if truncated:
                break
        return BoardResult(
            board_url=board_url,
            anuncios=list(merged.values()),
            clicks=board.clicks + max(0, pages - 2),
            truncated=truncated,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
