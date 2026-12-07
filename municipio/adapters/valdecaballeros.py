"""Capture the official Valdecaballeros notice archive and Gestiona board."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


MUNICIPAL_BOARD = "https://valdecaballeros.es/tablon.php"
ATOM_BOARD = "https://valdecaballeros.es/atomtablon.php"
GESTIONA_BOARD = "https://valdecaballeros.sedelectronica.es/board/"
HOST = "valdecaballeros.es"
DATE = re.compile(r"(?<!\d)(\d{1,2})-(\d{1,2})-(\d{4})(?!\d)")


def _iso_date(value: str) -> str | None:
    match = DATE.search(value or "")
    if not match:
        return None
    try:
        return datetime(*(int(x) for x in reversed(match.groups()))).date().isoformat()
    except ValueError:
        return None


def _official_url(url: str, base: str) -> bool:
    parsed = urlparse(urljoin(base, url))
    return parsed.scheme in {"http", "https"} and parsed.hostname in {HOST, "www." + HOST}


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict], str | None]:
    """Return listed notice links and the explicit next-page URL, if present."""
    soup = BeautifulSoup(document, "html.parser")
    records: list[dict] = []
    for anchor in soup.select("a.abrirModal[href]"):
        target = urljoin(page_url, anchor["href"])
        if not _official_url(target, page_url) or "ver.php" not in urlparse(target).path:
            continue
        date_text = " ".join(anchor.stripped_strings)
        date_match = DATE.search(date_text) or DATE.search(anchor.get("title", ""))
        date = _iso_date(date_match.group(0)) if date_match else None
        title = anchor.get_text(" ", strip=True)
        if date_match:
            title = title.replace(date_match.group(0), " ")
        title = re.sub(r"\s+", " ", title).strip(" .\t\r\n")
        if not title:
            continue
        params = parse_qs(urlparse(target).query)
        document_id = (params.get("pag") or [None])[0]
        if not document_id:
            continue
        key = f"valdecaballeros-web-{document_id}"
        records.append({
            "id": key,
            "fuente": "valdecaballeros_web",
            "documento_id": document_id,
            "titulo": title,
            "fecha_publicacion": date,
            "url": target,
            "pagina_listado": page_url,
        })

    next_url = None
    for anchor in soup.select("a[href]"):
        if anchor.get_text(" ", strip=True).casefold() == "siguientes":
            candidate = urljoin(page_url, anchor["href"])
            if _official_url(candidate, page_url) and "tablon.php" in urlparse(candidate).path:
                next_url = candidate
            break
    return records, next_url


def archive_page_links(document: str, page_url: str) -> list[str]:
    """Collect every explicit archive page link; the «Siguientes» link skips pages."""
    soup = BeautifulSoup(document, "html.parser")
    links_by_offset: dict[int, str] = {}
    for anchor in soup.select('a[href*="tablon.php?ini="]'):
        candidate = urljoin(page_url, anchor["href"])
        if _official_url(candidate, page_url) and urlparse(candidate).path.endswith("/tablon.php"):
            query = parse_qs(urlparse(candidate).query)
            offset = int((query.get("ini") or ["0"])[0])
            previous = links_by_offset.get(offset)
            if previous is None or "pag" in query:
                links_by_offset[offset] = candidate
    return [links_by_offset[offset] for offset in sorted(links_by_offset)]


def _page_key(url: str) -> tuple[str, int]:
    parsed = urlparse(url)
    offset = int((parse_qs(parsed.query).get("ini") or ["0"])[0])
    return parsed.path, offset


def parse_notice_detail(document: str, detail_url: str) -> tuple[str | None, list[dict]]:
    soup = BeautifulSoup(document, "html.parser")
    for node in soup.select("header, nav, footer, script, style, .menu, .pie"):
        node.decompose()
    body = soup.select_one("#contenido, #contenidoPrincipal, main") or soup.body or soup
    text = re.sub(r"\s+", " ", body.get_text(" ", strip=True))
    description = text if text else None
    attachments: dict[str, dict] = {}
    for anchor in body.select("a[href]"):
        href = urljoin(detail_url, anchor["href"])
        path = urlparse(href).path.lower()
        if path.endswith((".pdf", ".doc", ".docx", ".odt", ".rtf", ".xls", ".xlsx")):
            attachments.setdefault(href, {"titulo": anchor.get_text(" ", strip=True) or href.rsplit("/", 1)[-1], "url": href})
    return description, list(attachments.values())


def parse_atom_board(document: str, feed_url: str = ATOM_BOARD) -> list[dict]:
    """Parse the municipality's public RSS-discovery Atom channel."""
    root = ElementTree.fromstring(document)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    rows: dict[str, dict] = {}
    for entry in root.findall("a:entry", ns):
        title = " ".join((entry.findtext("a:title", default="", namespaces=ns) or "").split())
        if not title:
            continue
        source_id = entry.findtext("a:id", default="", namespaces=ns) or ""
        match = re.search(r":(\d+)$", source_id)
        if not match:
            continue
        doc_id = match.group(1)
        updated = entry.findtext("a:updated", default="", namespaces=ns) or ""
        date = None
        try:
            date = datetime.fromisoformat(updated.replace("Z", "+00:00")).date().isoformat()
        except ValueError:
            pass
        alternate = next((node.get("href") for node in entry.findall("a:link", ns) if node.get("rel") == "alternate" and node.get("href")), None)
        url = urljoin(feed_url, alternate) if alternate else urljoin(feed_url, f"ver.php?pag={doc_id}")
        if not _official_url(url, feed_url):
            continue
        content = entry.find("a:content", ns)
        description = " ".join("".join(content.itertext()).split()) if content is not None else None
        row_id = f"valdecaballeros-web-{doc_id}"
        rows.setdefault(row_id, {
            "id": row_id,
            "fuente": "valdecaballeros_atom",
            "documento_id": doc_id,
            "titulo": title,
            "fecha_publicacion": date,
            "url": url,
            "pagina_listado": feed_url,
            "descripcion": description or None,
        })
    return list(rows.values())


def _merge_records(groups: list[list[dict]]) -> list[dict]:
    """Deduplicate identical title/date notices across official mirrors."""
    merged: dict[tuple[str, str | None], dict] = {}
    for group in groups:
        for record in group:
            norm_title = re.sub(r"\W+", " ", record.get("titulo", "").casefold()).strip()
            key = (record.get("id") or norm_title, None if record.get("id") else record.get("fecha_publicacion"))
            existing = merged.get(key)
            if existing is None:
                merged[key] = {
                    **record,
                    "fuente_original": record.get("fuente"),
                    "url_fuente": record.get("url"),
                    "titulos_fuente": {record.get("fuente"): record.get("titulo")},
                    "fechas_fuente": {record.get("fuente"): record.get("fecha_publicacion")},
                }
                continue
            existing["fuentes"] = sorted(set(existing.get("fuentes", [existing.get("fuente_original")])) | {record.get("fuente")})
            existing["urls_fuente"] = sorted(set(existing.get("urls_fuente", [existing.get("url_fuente")])) | {record.get("url")})
            existing["titulos_fuente"][record.get("fuente")] = record.get("titulo")
            existing["fechas_fuente"][record.get("fuente")] = record.get("fecha_publicacion")
            if not existing.get("descripcion") and record.get("descripcion"):
                existing["descripcion"] = record["descripcion"]
            existing["adjuntos"] = list({item["url"]: item for item in existing.get("adjuntos", []) + record.get("adjuntos", [])}.values())
    return list(merged.values())


class ValdecaballerosAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal archive plus the dedicated public Gestiona notice board."""

    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self._get = (config or {}).get("get") or requests.get
        self._gestiona_read = (config or {}).get("gestiona_read") or read_board

    def read_anuncios(self, board_url: str) -> BoardResult:
        pages: list[str] = []
        seen_pages: set[tuple[str, int]] = set()
        pending_pages = [board_url]
        archive_records: dict[str, dict] = {}
        atom_records: list[dict] = []
        errors: list[str] = []
        truncated = False
        while pending_pages:
            current = pending_pages.pop(0)
            page_key = _page_key(current)
            if page_key in seen_pages:
                continue
            seen_pages.add(page_key)
            try:
                response = self._get(current, timeout=10)
                response.raise_for_status()
                if not _official_url(response.url, MUNICIPAL_BOARD):
                    raise ValueError(f"Unexpected archive redirect: {response.url}")
                found, _next_url = parse_archive_page(response.text, response.url)
                pages.append(response.url)
                if not found:
                    truncated = True
                    continue
                for record in found:
                    archive_records.setdefault(record["id"], record)
                candidates = archive_page_links(response.text, response.url)
                for candidate in candidates:
                    candidate_key = _page_key(candidate)
                    if candidate_key not in seen_pages and all(_page_key(item) != candidate_key for item in pending_pages):
                        pending_pages.append(candidate)
                if len(seen_pages) + len(pending_pages) > 50:
                    truncated = True
                    break
            except Exception as exc:
                errors.append(f"archive {current}: {type(exc).__name__}: {exc}"[:400])
                truncated = True
                break

        try:
            response = self._get(ATOM_BOARD, timeout=10)
            response.raise_for_status()
            if not _official_url(response.url, ATOM_BOARD):
                raise ValueError(f"Unexpected Atom redirect: {response.url}")
            atom_records = parse_atom_board(response.text, response.url)
        except Exception as exc:
            errors.append(f"Atom {ATOM_BOARD}: {type(exc).__name__}: {exc}"[:400])
            truncated = True

        # Detail pages carry the body text and document links omitted by the listing.
        for record in archive_records.values():
            try:
                response = self._get(record["url"], timeout=10)
                response.raise_for_status()
                if not _official_url(response.url, MUNICIPAL_BOARD):
                    raise ValueError(f"Unexpected notice redirect: {response.url}")
                description, attachments = parse_notice_detail(response.text, response.url)
                record["descripcion"] = description
                record["adjuntos"] = attachments
            except Exception as exc:
                errors.append(f"detail {record['url']}: {type(exc).__name__}: {exc}"[:400])
                record["detalle_inaccesible"] = True
                truncated = True

        gestiona_records: list[dict] = []
        try:
            result = self._gestiona_read(GESTIONA_BOARD, delay_s=float(self.config.get("request_delay_s", 0.4)))
            gestiona_records = result.anuncios
            truncated = truncated or result.truncated
        except Exception as exc:
            errors.append(f"Gestiona {GESTIONA_BOARD}: {type(exc).__name__}: {exc}"[:400])
            truncated = True

        combined = _merge_records([list(archive_records.values()), atom_records, gestiona_records])
        if not combined:
            # A failed reader must not claim a complete empty board.
            truncated = True
        self.last_capture = {"archive_pages": pages, "archive_count": len(archive_records), "atom_count": len(atom_records), "gestiona_count": len(gestiona_records), "errors": errors}
        return BoardResult(board_url=board_url, anuncios=combined, clicks=max(0, len(pages) - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No reliable public municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
