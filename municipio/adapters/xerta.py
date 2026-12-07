"""Public Xerta municipal notice board and planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE = "43052"
EACAT_ID = "4305210007"
BOARD_URL = "https://tauler.seu-e.cat/api/rss?ens=4305210007&locale=ca"
BOARD_PAGE = "https://tauler.seu.cat/inici.do?idens=4305210007"
PLANNING_URL = (
    "https://seu-e.cat/ca/web/xerta/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"
)
USER_AGENT = "homes-municipio-xerta/1.0"
MAX_FEED_PAGES = 60
_OPEN_SEARCH = "http://a9.com/-/spec/opensearch/1.1/"


def _feed_text(item: ET.Element, name: str) -> str:
    node = item.find(name)
    return " ".join((node.text or "").split()) if node is not None else ""


def _iso_date(raw: str) -> str | None:
    if not raw:
        return None
    try:
        value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return value.date().isoformat()
    except ValueError:
        try:
            from email.utils import parsedate_to_datetime

            return parsedate_to_datetime(raw).date().isoformat()
        except (TypeError, ValueError, OverflowError):
            return None


def parse_rss_page(payload: str | bytes, feed_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], int, int, int]:
    """Return records plus RSS pagination metadata; dates come only from the feed."""
    root = ET.fromstring(payload)
    if root.tag.rsplit("}", 1)[-1].lower() != "rss":
        raise ValueError("La respuesta e-TAULER no es un RSS")
    channel = root.find("channel")
    if channel is None:
        raise ValueError("El RSS e-TAULER no contiene channel")
    total_node = channel.find(f"{{{_OPEN_SEARCH}}}totalResults")
    size_node = channel.find(f"{{{_OPEN_SEARCH}}}itemsPerPage")
    start_node = channel.find(f"{{{_OPEN_SEARCH}}}startIndex")
    total = int(total_node.text) if total_node is not None and total_node.text else 0
    page_size = int(size_node.text) if size_node is not None and size_node.text else len(channel.findall("item"))
    start = int(start_node.text) if start_node is not None and start_node.text else 1
    rows: list[dict[str, Any]] = []
    for item in channel.findall("item"):
        title = _feed_text(item, "title")
        guid = _feed_text(item, "guid") or _feed_text(item, "link")
        link = _feed_text(item, "link")
        if not title or not guid or not link:
            continue
        parsed_link = urlparse(link)
        query = parse_qs(parsed_link.query)
        edict_id = (query.get("idEdicte") or [None])[0]
        identity = f"tauler.seu-e.cat|{EACAT_ID}|{edict_id or guid}"
        date_raw = _feed_text(item, "date") or _feed_text(item, "pubDate")
        row: dict[str, Any] = {
            "id": "xerta-etauler-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente": "etauler_xerta",
            "sede": "tauler.seu-e.cat",
            "documento_id": edict_id,
            "url": link,
            "url_fuente": feed_url,
            "titulo": title,
            "descripcion": _feed_text(item, "description") or None,
            "fecha_publicacion": _iso_date(date_raw),
        }
        rows.append(row)
    return rows, total, page_size, start


def _fetch_text(url: str, timeout: float = 30) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/xml, text/xml"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(8_000_001).decode(response.headers.get_content_charset() or "utf-8")


def _indexed_url(url: str, start: int) -> str:
    parsed = urlparse(url)
    query = parse_qs(parsed.query, keep_blank_values=True)
    query["startIndex"] = [str(start)]
    return urlunparse(parsed._replace(query=urlencode(query, doseq=True)))


def read_etauler(
    board_url: str = BOARD_URL,
    *,
    fetch: Callable[[str], str] = _fetch_text,
    max_pages: int = MAX_FEED_PAGES,
) -> BoardResult:
    """Read the complete entity-scoped AOC RSS feed, paging when advertised."""
    first_url = board_url
    by_id: dict[str, dict[str, Any]] = {}
    pages = 0
    expected_total: int | None = None
    next_start = 1
    truncated = False
    while pages < max_pages:
        current_url = first_url if pages == 0 else _indexed_url(first_url, next_start)
        payload = fetch(current_url)
        rows, total, page_size, start = parse_rss_page(payload, current_url)
        pages += 1
        if total <= 0 or page_size <= 0:
            truncated = True
            break
        if expected_total is None:
            expected_total = total
        elif total != expected_total:
            truncated = True
            break
        previous_count = len(by_id)
        for row in rows:
            by_id.setdefault(row["id"], row)
        if start + page_size > total:
            break
        # A feed that ignores the requested offset cannot be safely called complete.
        if start <= next_start and pages > 1 or len(by_id) == previous_count:
            truncated = True
            break
        next_start = start + page_size
    else:
        truncated = True
    if expected_total is not None and len(by_id) < expected_total:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)


def _planning_rows(page: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    paragraphs = soup.find_all("p")
    rows: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for p in paragraphs:
        text = " ".join(p.get_text(" ", strip=True).split())
        if re.match(r"^APROVACI[ÓO]\s+(?:INICIAL|PROVISIONAL|DEFINITIVA)\b.*(?:POUM|PLANEJAMENT)", text, re.I):
            if current:
                rows.append(current)
            modification = re.search(r"MODIFICACI[ÓO](?:\s+PUNTUAL)?\s+(\d{1,3})", text, re.I)
            stable_key = (
                f"mod-{int(modification.group(1)):03d}"
                if modification
                else hashlib.sha256(text.casefold().encode("utf-8")).hexdigest()[:20]
            )
            current = {
                "id": "xerta-plan-" + stable_key,
                "municipio": "Xerta",
                "codigo_ine": INE,
                "titulo": text,
                "tipo": "planeamiento_urbanistico",
                "fase": "aprobación inicial" if re.search(r"APROVACI[ÓO]\s+INICIAL", text, re.I) else None,
                "fecha": None,
                "fecha_publicacion": None,
                "url": PLANNING_URL,
                "source": "ayuntamiento",
                "origen": "inventario_planeamiento_seu_e",
                "publication_ready": False,
                "geometry_status": "No se publica geometría verificable en el inventario",
                "documentos": [],
            }
            continue
        if current:
            for a in p.select("a[href]"):
                href = a.get("href", "").strip()
                if href.startswith("/documents/") or href.startswith("documents/"):
                    from urllib.parse import urljoin

                    target = urljoin(PLANNING_URL, href)
                    if urlparse(target).hostname == "seu-e.cat":
                        current["documentos"].append({"titulo": a.get_text(" ", strip=True) or text, "url": target})
    if current:
        rows.append(current)
    if not rows:
        raise ValueError("El inventario oficial de planeamiento no expone expedientes reconocibles")
    return rows


class XertaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.xerta.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_etauler(board_url)

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        page = _fetch_text(PLANNING_URL)
        rows = _planning_rows(page)
        return {**self._write_jsonl(out_jsonl, rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_jsonl(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
