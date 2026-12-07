"""Municipal notices and official urban-planning inventories for Sahagún."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


MUNICIPAL_BOARD = "https://www.aytosahagun.es/ayuntamiento/tablon-de-anuncios/index1.html"
PLANNING_ARCHIVE = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?"
    "bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=139"
)
PLANNING_PUBLIC = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?"
    "bInfoPublica=S&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=139"
)
USER_AGENT = "homes-municipio-sahagun/1.0 (public municipal records)"
DATE_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
DATE_EN = re.compile(r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})\s+\d\d:\d\d:\d\d\s+(?:CEST|CET)\s+(\d{4})\b")
MONTHS = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}


def _iso_dmy(value: str) -> str | None:
    match = DATE_DMY.match(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _iso_english(value: str) -> str | None:
    match = DATE_EN.search(value)
    if not match:
        return None
    month, day, year = match.groups()
    try:
        return datetime(int(year), MONTHS[month], int(day)).date().isoformat()
    except (ValueError, KeyError):
        return None


def _stable_id(source: str, identity: str) -> str:
    return f"sahagun-{source}-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def parse_municipal_archive(page: str, page_url: str) -> tuple[list[dict], list[str]]:
    """Parse one official municipal archive page, including its exposed page links."""
    soup = BeautifulSoup(page, "html.parser")
    rows = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname != "www.aytosahagun.es" or "/_contenidos/tablon-de-anuncios/" not in parsed.path:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        block = anchor.find_parent(class_=re.compile(r"^(?:par|impar)$")) or anchor.parent
        block_text = block.get_text(" ", strip=True)
        published = None
        if "Fecha de publicación:" in block_text:
            published = _iso_english(block_text.split("Fecha de publicación:", 1)[1])
        attachments = []
        for link in block.select("a[href]"):
            attachment_url = urljoin(page_url, link["href"])
            if attachment_url != href:
                attachments.append({"titulo": link.get_text(" ", strip=True), "url": attachment_url})
        canonical = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        rec = {
            "id": _stable_id("web", canonical),
            "fuente": "web_municipal",
            "url": canonical,
            "titulo": title,
            "fecha_publicacion": published,
            "adjuntos": attachments,
            "pagina_listado": page_url,
        }
        rows[canonical] = rec

    next_pages = []
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True).casefold()
        rel = " ".join(anchor.get("rel", [])).casefold()
        if label in {"siguiente", "next", "»", "›"} or "next" in rel:
            target = urljoin(page_url, anchor["href"])
            if urlparse(target).hostname == "www.aytosahagun.es" and target not in {page_url, "#"}:
                next_pages.append(target)
    return list(rows.values()), next_pages


def parse_planning_inventory(page: str, page_url: str) -> list[dict]:
    """Parse the official PLAU municipality inventory, retaining source fields."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.cuadroAplicacion")
    if table is None:
        raise ValueError(f"PLAU municipality inventory table missing: {page_url}")
    records = {}
    for row in table.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        book = (cells[0].get_text(" ", strip=True) or "")
        instrument = (cells[1].get_text(" ", strip=True) or "")
        publication = _iso_dmy(cells[2].get_text(" ", strip=True))
        agreement = _iso_dmy(cells[3].get_text(" ", strip=True))
        title = cells[4].get_text(" ", strip=True)
        if not title:
            continue
        links = []
        for link in row.select("a[href]"):
            target = urljoin(page_url, link["href"])
            if "cDocId=" in target:
                links.append({"titulo": link.select_one("img").get("title", "Documento") if link.select_one("img") else "Documento", "url": target})
        identity = "|".join((book, instrument, publication or "", agreement or "", title))
        rec = {
            "id": _stable_id("planeamiento", identity),
            "municipio": "Sahagún",
            "codigo_ine": "24139",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fecha_publicacion": publication,
            "fecha_acuerdo": agreement,
            "instrumento": instrument,
            "libro": book,
            "url": page_url,
            "documentos": links,
            "source": "PLAU Castilla y León",
            "origen": "inventario_planeamiento_oficial",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        records[rec["id"]] = rec
    return list(records.values())


class SahagunAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.delay = float((config or {}).get("request_delay_s", 0.25))

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=40)
        response.raise_for_status()
        if urlparse(response.url).hostname not in {urlparse(url).hostname, "servicios.jcyl.es"}:
            raise ValueError(f"Unexpected redirect while reading {url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona remains on the shared, session-aware Wicket reader.
        board = read_board(board_url, delay_s=self.delay)
        web_records = {}
        visited = set()
        queue = [str(self.config.get("municipal_board_url") or MUNICIPAL_BOARD)]
        truncated = bool(board.truncated)
        while queue:
            page_url = queue.pop(0)
            if page_url in visited:
                truncated = True
                continue
            visited.add(page_url)
            try:
                page_rows, next_pages = parse_municipal_archive(self._get(page_url), page_url)
            except Exception:
                truncated = True
                continue
            for record in page_rows:
                try:
                    detail = BeautifulSoup(self._get(record["url"]), "html.parser")
                    for link in detail.select("a[href]"):
                        target = urljoin(record["url"], link["href"])
                        parsed_target = urlparse(target)
                        is_document = ("/galerias/descargas/" in parsed_target.path
                                       or parsed_target.path.lower().endswith((".pdf", ".doc", ".docx", ".odt")))
                        if parsed_target.hostname == "www.aytosahagun.es" and is_document:
                            record["adjuntos"].append({"titulo": link.get_text(" ", strip=True), "url": target})
                except Exception:
                    # The notice remains usable, but inaccessible detail attachments make this list partial.
                    truncated = True
                web_records[record["id"]] = record
            for next_url in next_pages:
                if next_url in visited:
                    truncated = True
                elif len(visited) + len(queue) >= 100:
                    truncated = True
                else:
                    queue.append(next_url)
            if self.delay:
                time.sleep(self.delay)

        # Merge any identical publication exposed on both official boards.
        union = {}
        published_in_source = set()
        cross_source_keys: dict[str, set[str]] = {}
        for record in [*board.anuncios, *web_records.values()]:
            source = record.get("fuente")
            source_identity = (source, record.get("id"))
            if source_identity in published_in_source:
                continue
            published_in_source.add(source_identity)
            semantic = "|".join(
                re.sub(r"\s+", " ", str(record.get(key) or "")).strip().casefold()
                for key in ("titulo", "fecha_publicacion")
            )
            # Keep same-source records distinct by their source IDs. Only collapse
            # an exact title/date mirror across the electronic and municipal boards.
            sources_for_semantic = cross_source_keys.setdefault(semantic, set()) if semantic != "|" else set()
            if semantic != "|" and sources_for_semantic and source not in sources_for_semantic:
                continue
            if semantic != "|":
                sources_for_semantic.add(source)
            union[record["id"]] = record
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=board.clicks + max(0, len(visited) - 1),
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path):
        rows = []
        for url in (str(self.config.get("planning_archive_url") or PLANNING_ARCHIVE),
                    str(self.config.get("planning_public_url") or PLANNING_PUBLIC)):
            rows.extend(parse_planning_inventory(self._get(url), url))
            if self.delay:
                time.sleep(self.delay)
        unique = {row["id"]: row for row in rows}
        return self._write(out_jsonl, list(unique.values()))

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps({"status": "ok", **result}, ensure_ascii=False, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        result = self.backfill_licencias(out_jsonl)
        Path(state_path).write_text(json.dumps({"disabled": True, **result}, ensure_ascii=False), encoding="utf-8")
        return result

    @staticmethod
    def _write(path: Path, rows: list[dict]):
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "status": "ok"}
