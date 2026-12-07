"""Albalat dels Tarongers municipal notices and planning document inventory."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://albalatdelstarongers.sedelectronica.es/board/"
EXPOSICION_URL = "https://www.albalatdelstarongers.es/es/exposicion-publica/"
URBANISMO_URL = "https://www.albalatdelstarongers.es/es/urbanismo/"
MUNICIPAL_HOST = "www.albalatdelstarongers.es"
USER_AGENT = "homes-municipio-albalat-dels-tarongers/1.0"
_CALL_TO_ACTION = re.compile(r"\s*[-–—]*\s*(?:clica|click|ver el|puede consultar).*", re.I)


def _fetch(url: str) -> str:
    response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    if urlparse(response.url).hostname != urlparse(url).hostname:
        raise ValueError(f"Unexpected redirect from {url} to {response.url}")
    return response.text


def _clean(text: str) -> str:
    return " ".join(text.split())


def _valid_official_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname == MUNICIPAL_HOST


def _public_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def parse_exposicion(html: str, page_url: str = EXPOSICION_URL) -> list[dict[str, Any]]:
    """Parse each published title block from the municipality's exposure archive."""
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("main") or soup.select_one("#content") or soup
    rows: dict[str, dict[str, Any]] = {}
    # Fusion Builder uses separate text and title blocks; capture each block
    # independently so links from a later notice cannot bleed into an earlier one.
    blocks = main.select(".fusion-text, .fusion-title")
    for block in blocks:
        heading = block.select_one("h2, h3")
        paragraphs = block.find_all("p", recursive=True)
        title_node = heading or (paragraphs[0] if paragraphs else None)
        if title_node is None:
            continue
        raw_title = _clean(title_node.get_text(" ", strip=True))
        if raw_title.lower() in {"exposición pública", "exposicion publica"}:
            continue
        title = _CALL_TO_ACTION.sub("", raw_title).strip(" -–—") or raw_title
        links = list(block.select("a[href]"))
        attachments = []
        for link in links:
            target = urljoin(page_url, link.get("href", ""))
            if _public_http_url(target) and target not in {page_url, page_url + "#content"}:
                attachments.append({"titulo": _clean(link.get_text(" ", strip=True)), "url": target})
        attachment_urls = list(dict.fromkeys(item["url"] for item in attachments))
        identity = attachment_urls[0] if attachment_urls else f"{page_url}|{title}"
        record_id = "albalat-exposicion-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        descriptions = []
        for paragraph in paragraphs:
            text = _clean(paragraph.get_text(" ", strip=True))
            if text and text != raw_title and text != title and not re.fullmatch(r"[-–—\s]*(?:ver|clica|click|puede consultar).*", text, re.I):
                descriptions.append(text)
        rows.setdefault(record_id, {
            "id": record_id,
            "fuente_origen": "archivo_exposicion_municipal",
            "sede": MUNICIPAL_HOST,
            "titulo": title,
            "url": attachment_urls[0] if attachment_urls else page_url,
            "source_url": page_url,
            "descripcion": " ".join(descriptions) or None,
            "adjuntos": attachments,
            "fecha_publicacion": None,
        })
    return list(rows.values())


def parse_urbanismo(html: str, page_url: str = URBANISMO_URL) -> list[dict[str, Any]]:
    """Return the linked planning documents in the municipality's Urbanismo tab."""
    soup = BeautifulSoup(html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        title = _clean(anchor.get_text(" ", strip=True))
        target = urljoin(page_url, anchor.get("href", ""))
        path = urlparse(target).path.lower()
        if not title or not _valid_official_url(target) or not path.endswith((".pdf", ".zip")):
            continue
        if title.lower() in {"nueva ordenanza «tasa expedición documentos administrativos.", "instancia-y-autoliquidacion-informe-urbanistico-1"}:
            continue
        identity = target.split("#", 1)[0]
        record_id = "albalat-plan-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        rows.setdefault(record_id, {
            "id": record_id,
            "municipio": "Albalat dels Tarongers",
            "codigo_ine": "46010",
            "titulo": title,
            "tipo": "documento de planeamiento o gestión urbanística",
            "fecha": None,
            "fecha_publicacion": None,
            "url": page_url,
            "url_documento": target,
            "source": "ayuntamiento",
            "origen": "inventario_documental_urbanismo",
            "publication_ready": False,
            "geometry_status": "No se publica geometría verificable en la ficha municipal.",
        })
    if not rows:
        raise ValueError("The municipal Urbanismo page no longer exposes planning documents")
    return list(rows.values())


class AlbalatDelsTarongersAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for official Gestiona notices, exposure archive and planning files."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Reuse the shared Gestiona reader for the live board, plus the official
        # municipality's separate Exposición Pública archive.
        shared = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        archive_failed = False
        try:
            archive_html = _fetch(EXPOSICION_URL)
            archive_rows = parse_exposicion(archive_html)
        except Exception:  # noqa: BLE001 - preserve board data and signal partial coverage
            archive_rows = []
            archive_failed = True
        combined = {
            row["id"]: {**row, "source_url": board_url, "fuente_origen": "gestiona"}
            for row in shared.anuncios
        }
        combined.update({row["id"]: row for row in archive_rows})
        return BoardResult(
            board_url=board_url,
            anuncios=list(combined.values()),
            clicks=shared.clicks,
            truncated=shared.truncated or archive_failed,
        )

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_urbanismo(_fetch(URBANISMO_URL))
        return {**self._write(out_jsonl, rows), "source": URBANISMO_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
