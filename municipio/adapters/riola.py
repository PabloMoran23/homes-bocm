"""Riola public notice and municipal planning sources."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_INDEX = (
    "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/"
    "4%20VALENCIA/46215%20RIOLA/"
)
PLANNING_INVENTORY = "https://riola.sedelectronica.es/transparency/c4e33a97-b207-4465-8c28-434ab32642d0"
PLAN_PATH = (
    "1%20PLANEAMIENTO%20GENERAL/46215%201000%20PLAN%20GENERAL%202002%200714/"
)
USER_AGENT = "homes-municipio-riola/1.0"
MAX_DIRECTORY_PAGES = 80
MUNICIPAL_LISTINGS = (
    "https://ajuntamentderiola.es/processos-selectius/",
    "https://ajuntamentderiola.es/licitacions/",
)


def _links(page: str, page_url: str) -> list[tuple[str, str, bool]]:
    """Return directory entries as (label, absolute URL, is_directory)."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("#indexlist")
    if table is None:
        raise ValueError(f"Not an official GVA directory index: {page_url}")
    entries = []
    for anchor in table.select("a[href]"):
        href = anchor.get("href", "")
        label = anchor.get_text(" ", strip=True)
        if not href or href.startswith("?") or label in {"Parent Directory", "Name"}:
            continue
        absolute = urljoin(page_url, href)
        parsed = urlparse(absolute)
        if parsed.hostname != "mediambient.gva.es" or not parsed.path.startswith(urlparse(PLANNING_INDEX).path):
            continue
        entries.append((label, absolute, parsed.path.endswith("/")))
    return entries


def crawl_planning_documents(fetch_page) -> list[dict[str, str]]:
    """Walk the municipality's published GVA plan directory and retain all files."""
    root = urljoin(PLANNING_INDEX, PLAN_PATH)
    queue = [root]
    visited: set[str] = set()
    documents: dict[str, dict[str, str]] = {}
    while queue:
        page_url = queue.pop(0)
        if page_url in visited:
            continue
        if len(visited) >= MAX_DIRECTORY_PAGES:
            raise ValueError("GVA planning directory page cap reached")
        visited.add(page_url)
        page = fetch_page(page_url)
        for label, target, is_directory in _links(page, page_url):
            if is_directory:
                if target not in visited:
                    queue.append(target)
            else:
                name = unquote(urlparse(target).path.rsplit("/", 1)[-1])
                documents.setdefault(target, {"titulo": label or name, "url": target})
    if not documents:
        raise ValueError("The GVA Plan General directory exposed no documents")
    return list(documents.values())


def parse_municipal_listing(page: str, page_url: str) -> list[dict]:
    """Parse the municipality's explicit employment and tender publication lists."""
    parsed = urlparse(page_url)
    if parsed.hostname != "ajuntamentderiola.es" or parsed.path not in {
        "/processos-selectius/", "/licitacions/"
    }:
        raise ValueError(f"Not a reviewed Riola publication list: {page_url}")
    soup = BeautifulSoup(page, "html.parser")
    title_node = soup.select_one("#main h1, #main .entry-title")
    content = soup.select_one("#main .post-content")
    if title_node is None or content is None:
        raise ValueError(f"Publication list did not expose its content: {page_url}")
    title = title_node.get_text(" ", strip=True)
    body = content.get_text(" ", strip=True)
    links: dict[str, dict[str, str]] = {}
    procedure_url = None
    for anchor in content.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        label = anchor.get_text(" ", strip=True)
        if "contrataciondelestado.es" in (urlparse(target).hostname or ""):
            procedure_url = target
        elif urlparse(target).scheme in {"http", "https"} and urlparse(target).path.lower().endswith(".pdf"):
            links.setdefault(target, {"titulo": label or target.rsplit("/", 1)[-1], "url": target})
    if not body or not links:
        raise ValueError(f"Publication list has no exposed published document: {page_url}")
    if parsed.path == "/processos-selectius/":
        # Preserve the source's named selection process; the attached file is
        # labelled AVALEM JOVES PLUS 2019 on the official page.
        record_title = body.split(":", 1)[0].strip()
        category = title
    else:
        record_title = body.split("Enllaç directe:", 1)[0].split("Descarregar:", 1)[0].strip()
        category = title
    date_match = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})T", soup.select_one("#main").get_text(" ", strip=True))
    published = f"{date_match.group(1)}-{date_match.group(2)}-{date_match.group(3)}" if date_match else None
    identity = hashlib.sha256((page_url + "|" + "|".join(sorted(links))).encode()).hexdigest()[:20]
    record = {
        "id": f"riola-web-{identity}",
        "fuente": "ajuntamentderiola_web",
        "sede": "ajuntamentderiola.es",
        "titulo": record_title,
        "categoria": category,
        "descripcion": body,
        "url": page_url,
        "adjuntos": list(links.values()),
    }
    if published:
        record["fecha_publicacion"] = published
    if procedure_url:
        record["url_procedimiento"] = procedure_url
    return [record]


def merge_notices(*groups: list[dict]) -> list[dict]:
    """Union source rows while deduplicating repeated canonical document URLs."""
    merged: list[dict] = []
    seen: set[str] = set()

    def canonical(value: str) -> str:
        parsed = urlparse(value)
        return f"{parsed.scheme.lower()}://{(parsed.hostname or '').lower()}{parsed.path}" if parsed.scheme else value

    for group in groups:
        for record in group:
            refs = []
            if record.get("url"):
                refs.append(canonical(str(record["url"])))
            if record.get("documento_id"):
                refs.append(f"documento:{record['documento_id']}")
            refs.extend(canonical(str(item["url"])) for item in record.get("adjuntos", []) if item.get("url"))
            if not refs:
                refs.append(f"id:{record.get('id', '')}")
            if any(ref in seen for ref in refs):
                continue
            merged.append(record)
            seen.update(refs)
    return merged


class RiolaAyuntamientoAdapter(AyuntamientoAdapter):
    def _fetch(self, url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(url).hostname:
            raise ValueError(f"Unexpected redirect while reading {url}")
        return response.text

    def _write(self, output: Path, records: list[dict]) -> dict:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records),
            encoding="utf-8",
        )
        return {"count": len(records), "written": len(records)}

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the full Gestiona board with the town's dedicated publication lists."""
        board = read_board(board_url)
        supplemental: list[dict] = []
        truncated = board.truncated
        for source_url in MUNICIPAL_LISTINGS:
            try:
                records_html = self._fetch(source_url)
                supplemental.extend(parse_municipal_listing(records_html, source_url))
            except Exception:  # noqa: BLE001 - keep readable sources, mark union incomplete
                truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=merge_notices(board.anuncios, supplemental),
            clicks=board.clicks,
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        index_url = str(self.config.get("planning_index_url") or PLANNING_INDEX)
        if index_url != PLANNING_INDEX:
            raise ValueError("Unexpected planning inventory URL")
        documents = crawl_planning_documents(self._fetch)
        identity = hashlib.sha256(index_url.encode()).hexdigest()[:16]
        row = {
            "id": f"riola-plan-general-{identity}",
            "municipio": "Riola",
            "codigo_ine": "46215",
            "titulo": "Plan General de Riola",
            "tipo": "planeamiento_urbanistico",
            "url": urljoin(PLANNING_INDEX, PLAN_PATH),
            "inventory_url": PLANNING_INVENTORY,
            "source": "generalitat_valenciana",
            "origen": "registro_autonomico_planeamiento",
            "documentos": documents,
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        return {**self._write(out_jsonl, [row]), "coverage": "gva_plan_directory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)


__all__ = ["RiolaAyuntamientoAdapter", "crawl_planning_documents", "merge_notices"]
