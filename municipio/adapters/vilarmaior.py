"""Read Vilarmaior's public notice board on the A Coruña e-sede platform."""

from __future__ import annotations

import hashlib
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_EXPEDIENTE = re.compile(r"\bEXP(?:EDIENTE)?\s*:\s*([^\s,;]+)", re.I)
_NOTICE_PATH = re.compile(r"/informacion/tablon/(\d{4})/([^/?#]+\.html)$", re.I)


def _iso(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _text(node: Any) -> str:
    return " ".join(node.stripped_strings)


def _notice_links(soup: BeautifulSoup, page_url: str) -> list[str]:
    found: list[str] = []
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        path = urlparse(href).path
        if _NOTICE_PATH.search(path) and href not in found:
            found.append(href)
    return found


def parse_notice(html: str, url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".fondoContendor")
    if content is None:
        raise ValueError(f"No se encontró el contenido del anuncio: {url}")
    title_node = content.find("h2")
    if title_node is None:
        raise ValueError(f"No se encontró el título del anuncio: {url}")
    category = _text(title_node)
    title_content = content.select_one("p.top40")
    title = _text(title_content) if title_content else category
    date_node = title_node.parent
    published = _iso(_text(date_node)) if date_node else None

    description_paragraphs = content.select(".article p")
    description = " ".join(_text(node) for node in description_paragraphs) or None
    expediente_match = _EXPEDIENTE.search(description or "")
    if expediente_match:
        description = re.sub(r"\s*EXP(?:EDIENTE)?\s*:\s*[^\s,;]+", "", description or "", count=1, flags=re.I).strip()

    attachments = []
    for anchor in content.select(".article .listado-pag a[href]"):
        href = urljoin(url, anchor["href"])
        if "/downloads/Tablon/" in urlparse(href).path:
            attachments.append({"titulo": anchor.get("title") or _text(anchor), "url": href})

    identity = urlparse(url).path.lower()
    stable_id = "vilarmaior-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
    result: dict[str, Any] = {
        "id": stable_id,
        "fuente": "vilarmaior_sede",
        "sede": urlparse(url).netloc.lower(),
        "url": url,
        "titulo": title,
        "categoria": category,
        "adjuntos": attachments,
    }
    if published:
        result["fecha_publicacion"] = published
    if expediente_match:
        result["expediente"] = expediente_match.group(1).rstrip(".")
    if description:
        result["descripcion"] = description
    if not attachments:
        result.pop("adjuntos")
    return result


class VilarmaiorAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the council's public board; project/licence feeds unverified."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.timeout = float(self.config.get("timeout", 40))
        self.delay = float(self.config.get("request_delay_s", 0.1))
        self.evidence_dir = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "No se verificó un feed público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "No se verificó un inventario municipal de proyectos urbanísticos."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def _save_evidence(self, name: str, body: str) -> None:
        if self.evidence_dir is not None:
            self.evidence_dir.mkdir(parents=True, exist_ok=True)
            (self.evidence_dir / name).write_text(body, encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-vilarmaior/1.0"})
        board_url = urljoin(board_url, "/sxc/es/informacion/tablon/index.html")
        first = session.get(board_url, timeout=self.timeout)
        first.raise_for_status()
        pagesoup = BeautifulSoup(first.text, "html.parser")
        if not pagesoup.select_one(".listado-tabon, .listado-tablon, #pagination"):
            if "Tablón de anuncios" not in first.text and "Taboleiro de anuncios" not in first.text:
                raise ValueError(f"La respuesta no parece el tablón de Vilarmaior: {board_url}")
        self._save_evidence("tablon-page-01.html", first.text)

        page_links = pagesoup.select("#pagination a[href]")
        pages = sorted({int(m.group(1)) for a in page_links if (m := re.search(r"[?&]page=(\d+)", a["href"]))})
        if not pages:
            raise ValueError(f"No se encontró la paginación del tablón: {board_url}")
        last_page = max(pages)
        links: list[str] = []
        seen_links: set[str] = set()
        truncated = False
        for page in range(1, last_page + 1):
            if page == 1:
                soup = pagesoup
            else:
                if self.delay > 0:
                    time.sleep(self.delay)
                page_url = f"{board_url}?page={page}"
                response = session.get(page_url, timeout=self.timeout)
                try:
                    response.raise_for_status()
                except requests.RequestException:
                    truncated = True
                    break
                soup = BeautifulSoup(response.text, "html.parser")
                self._save_evidence(f"tablon-page-{page:02d}.html", response.text)
            page_links_found = _notice_links(soup, board_url)
            if not page_links_found:
                truncated = True
                break
            for link in page_links_found:
                if link not in seen_links:
                    links.append(link)
                    seen_links.add(link)
        # The platform explicitly limits the public board to its 100 most recent
        # notices and directs users to a search form for older material.
        truncated = truncated or last_page >= 10

        notices: dict[str, dict[str, Any]] = {}
        for index, url in enumerate(links, start=1):
            try:
                if self.delay > 0:
                    time.sleep(self.delay)
                response = session.get(url, timeout=self.timeout)
                response.raise_for_status()
                name = _NOTICE_PATH.search(urlparse(url).path)
                filename = f"notice-{name.group(1)}-{name.group(2)}" if name else f"notice-{index:04d}.html"
                self._save_evidence(filename, response.text)
                notice = parse_notice(response.text, url)
            except (requests.RequestException, ValueError):
                truncated = True
                continue
            notices.setdefault(notice["id"], notice)
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=max(0, last_page - 1), truncated=truncated)
