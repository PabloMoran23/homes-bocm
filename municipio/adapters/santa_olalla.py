"""Santa Olalla official notices: current Gestiona board and municipal bando archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://santaolalla.sedelectronica.es/board/"
BANDOS_URL = "https://www.santaolalla.es/index.php/tu-ayuntamiento/bandos-municipales"
PLANNING_INDEX = "https://www.santaolalla.es/index.php/areas-municipales/obras-publicas-y-urbanismo"
EMPLOYMENT_URL = "https://www.santaolalla.es/index.php/areas-municipales/educacion-y-empleo/oficina-municipal-de-ayuda-al-desempleado"
MUNICIPAL_HOST = "www.santaolalla.es"
MAX_ARCHIVE_PAGES = 100


def _download_id(url: str) -> str | None:
    value = parse_qs(urlparse(url).query).get("download", [""])[0]
    match = re.match(r"(\d+):", value)
    return match.group(1) if match else None


def _title_date(title: str) -> str | None:
    """Only use a full date explicitly printed in the listed document title."""
    match = re.match(r"^(\d{4})(\d{2})(\d{2})(?:[_ -])", title)
    if not match:
        return None
    try:
        return date(int(match[1]), int(match[2]), int(match[3])).isoformat()
    except ValueError:
        return None


def parse_bandos_page(html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official archive page and discover its next page, if present."""
    soup = BeautifulSoup(html, "html.parser")
    if not soup.title or "Bandos Municipales" not in soup.title.get_text(" ", strip=True):
        raise ValueError(f"Unexpected municipal bando archive page: {page_url}")
    by_document: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, unescape(anchor["href"]))
        parsed = urlparse(target)
        doc_id = _download_id(target)
        if parsed.hostname != MUNICIPAL_HOST or not parsed.path.endswith("/bandos-municipales") or not doc_id:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title or title.lower() == "descarga":
            continue
        current = by_document.get(doc_id)
        # Joomla repeats each attachment as a title link and a "Descarga" link.
        if current and len(current["titulo"]) >= len(title):
            continue
        canonical_target = target.split("&start=", 1)[0].split("&limitstart=", 1)[0]
        key = f"santaolalla-web-bando-{doc_id}"
        by_document[doc_id] = {
            "id": key,
            "fuente": "bandos_municipales",
            "feed": "archivo_bandos_municipales",
            "sede": MUNICIPAL_HOST,
            "documento_id": doc_id,
            "titulo": title,
            "categoria": "Bandos Municipales",
            "descripcion": title,
            "fecha_publicacion": _title_date(title),
            "url": canonical_target,
            "adjuntos": [{"titulo": title, "url": canonical_target}],
        }

    next_url = None
    for anchor in soup.select("a[href]"):
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        if label not in {"siguiente", "next", "›", "»"}:
            continue
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname == MUNICIPAL_HOST and parsed.path.endswith("/bandos-municipales"):
            next_url = href
            break
    return list(by_document.values()), next_url


def parse_employment_page(html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all employment notices grouped by the official page's headings."""
    soup = BeautifulSoup(html, "html.parser")
    article = soup.select_one(".item-page [itemprop='articleBody']")
    if article is None:
        raise ValueError(f"Employment page structure changed: {page_url}")
    records: list[dict[str, Any]] = []
    headings = [h for h in article.select("h1, h2, h3, h4") if h.get_text(" ", strip=True)]
    for heading in headings:
        title = heading.get_text(" ", strip=True)
        documents: dict[str, dict[str, str]] = {}
        for sibling in heading.find_next_siblings():
            if sibling.name in {"h1", "h2", "h3", "h4"}:
                break
            for anchor in sibling.select("a[href]") if hasattr(sibling, "select") else []:
                target = urljoin(page_url, anchor["href"])
                parsed = urlparse(target)
                doc_title = anchor.get_text(" ", strip=True)
                doc_id = _download_id(target)
                if parsed.hostname != MUNICIPAL_HOST or not doc_id or not doc_title or doc_title.lower() == "descarga":
                    continue
                documents.setdefault(doc_id, {"titulo": doc_title, "url": target})
        if not documents:
            continue
        docs = list(documents.values())
        primary_id = next(iter(documents))
        publication_date = next(
            (_title_date(doc["titulo"]) for doc in docs if "publicaci" in doc["titulo"].lower() and _title_date(doc["titulo"])),
            None,
        )
        records.append({
            "id": f"santaolalla-web-empleo-{primary_id}",
            "fuente": "empleo_municipal",
            "feed": "archivo_empleo_municipal",
            "sede": MUNICIPAL_HOST,
            "documento_id": primary_id,
            "titulo": title,
            "categoria": "Empleo municipal",
            "descripcion": title,
            "fecha_publicacion": publication_date,
            "url": page_url,
            "adjuntos": docs,
        })

    next_url = None
    for anchor in soup.select("a[href]"):
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        if label not in {"siguiente", "next", "›", "»"}:
            continue
        href = urljoin(page_url, anchor["href"])
        if urlparse(href).hostname == MUNICIPAL_HOST:
            next_url = href
            break
    return records, next_url


def _write_empty(path: Path) -> dict[str, Any]:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")
    return {"status": "disabled", "rows": 0}


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return {"status": "ok", "rows": len(rows), "source": PLANNING_INDEX,
            "publication_ready": False, "geometry_status": "unavailable"}


def parse_planning_page(html: str, page_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    if not soup.title:
        raise ValueError(f"Planning page has no title: {page_url}")
    title = soup.title.get_text(" ", strip=True)
    prefix = "Ayuntamiento de Santa Olalla - "
    if not title.startswith(prefix):
        raise ValueError(f"Unexpected municipal planning page: {page_url}")
    parts = title[len(prefix):].split(" - ")
    if len(parts) < 2:
        raise ValueError(f"Planning page title changed: {page_url}")
    label = parts[0].strip()
    documents: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname != MUNICIPAL_HOST or "download=" not in parsed.query:
            continue
        doc_id = _download_id(target)
        doc_title = anchor.get_text(" ", strip=True)
        if not doc_id or not doc_title or doc_title.lower() == "descarga":
            continue
        download_target = target.split("&", 1)[0] if "&" in target else target
        documents.setdefault(doc_id, {"titulo": doc_title, "url": download_target})
    path_slug = urlparse(page_url).path.rstrip("/").rsplit("/", 1)[-1]
    digest = hashlib.sha256(path_slug.encode("utf-8")).hexdigest()[:14]
    upper = label.upper()
    tipo = "Programa de Actuación Urbanizadora" if "PAU" in upper else "planeamiento_urbanistico"
    return {
        "id": f"santaolalla-proy-{digest}",
        "municipio": "Santa Olalla",
        "codigo_ine": "45158",
        "titulo": label,
        "tipo": tipo,
        "fase": None,
        "fecha": None,
        "fecha_publicacion": None,
        "url": page_url,
        "source": "ayuntamiento",
        "origen": "inventario_urbanismo_municipal",
        "descripcion": "Página oficial del área municipal de Urbanismo; fechas y fases no indicadas fuera de sus documentos adjuntos.",
        "documentos": list(documents.values()),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se ha verificado geometría del expediente.",
    }


def _dedupe_announcements(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[str, dict[str, Any]] = {}
    for row in rows:
        document_id = row.get("documento_id")
        identity = f"{row.get('sede')}|{document_id}" if document_id else str(row["id"])
        current = unique.get(identity)
        if current is None:
            unique[identity] = dict(row)
            continue
        sources = current.setdefault("fuentes", [{"feed": current.get("feed"), "url": current.get("url")}])
        source = {"feed": row.get("feed"), "url": row.get("url")}
        if source not in sources:
            sources.append(source)
        attachments = current.setdefault("adjuntos", [])
        known_urls = {item.get("url") for item in attachments}
        for item in row.get("adjuntos", []):
            if item.get("url") not in known_urls:
                attachments.append(item)
                known_urls.add(item.get("url"))
    return list(unique.values())


class SantaOlallaAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # The live notice list is Gestiona and must use its shared session/AJAX reader.
        current = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            user_agent=str(self.config.get("user_agent", "homes-municipio-santa-olalla/1.0")),
        )
        session = requests.Session()
        session.headers.update({"User-Agent": str(self.config.get("user_agent", "homes-municipio-santa-olalla/1.0"))})
        rows: dict[str, dict[str, Any]] = {
            item["id"]: {**item, "feed": "sede_electronica_gestiona"}
            for item in current.anuncios
        }
        seen: set[str] = set()
        page_url: str | None = BANDOS_URL
        page_count = 0
        archive_truncated = False
        while page_url and page_count < MAX_ARCHIVE_PAGES:
            if page_url in seen:
                archive_truncated = True
                break
            seen.add(page_url)
            try:
                response = session.get(page_url, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                # Keep the board and any earlier archive pages, but report the gap.
                archive_truncated = True
                break
            if urlparse(response.url).hostname != MUNICIPAL_HOST:
                archive_truncated = True
                break
            try:
                page_rows, next_url = parse_bandos_page(response.text, response.url)
            except ValueError:
                archive_truncated = True
                break
            for item in page_rows:
                rows.setdefault(item["id"], item)
            page_url = next_url
            page_count += 1
        if page_url:
            archive_truncated = True

        # The municipal employment area is a dedicated public mirror with
        # process headings and attached announcements/bases/results.
        employment_url: str | None = EMPLOYMENT_URL
        employment_seen: set[str] = set()
        employment_pages = 0
        while employment_url and employment_pages < MAX_ARCHIVE_PAGES:
            if employment_url in employment_seen:
                archive_truncated = True
                break
            employment_seen.add(employment_url)
            try:
                response = session.get(employment_url, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                archive_truncated = True
                break
            if urlparse(response.url).hostname != MUNICIPAL_HOST:
                archive_truncated = True
                break
            try:
                page_rows, next_url = parse_employment_page(response.text, response.url)
            except ValueError:
                archive_truncated = True
                break
            for item in page_rows:
                rows.setdefault(item["id"], item)
            employment_url = next_url
            employment_pages += 1
        if employment_url:
            archive_truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=_dedupe_announcements(list(rows.values())),
            clicks=current.clicks + max(0, page_count - 1) + max(0, employment_pages - 1),
            truncated=current.truncated or archive_truncated,
        )

    # This municipality has no verified public planning or licence feed.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return _write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return _write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": str(self.config.get("user_agent", "homes-municipio-santa-olalla/1.0"))})
        response = session.get(PLANNING_INDEX, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname != MUNICIPAL_HOST:
            raise ValueError("Unexpected planning inventory redirect")
        soup = BeautifulSoup(response.text, "html.parser")
        page_urls: dict[str, str] = {}
        for anchor in soup.select("a[href]"):
            target = urljoin(response.url, anchor["href"])
            parsed = urlparse(target)
            if parsed.hostname == MUNICIPAL_HOST and (
                "/urbanismo/" in parsed.path or parsed.path.endswith("/normas-subsidiarias")
            ):
                canonical_page = target.split("?", 1)[0]
                page_urls.setdefault(parsed.path.rstrip("/").rsplit("/", 1)[-1], canonical_page)
        if not page_urls:
            raise ValueError("Official urbanism index no longer exposes planning pages")
        rows: dict[str, dict[str, Any]] = {}
        for page_url in sorted(page_urls.values()):
            page = session.get(page_url, timeout=30)
            page.raise_for_status()
            if urlparse(page.url).hostname != MUNICIPAL_HOST:
                raise ValueError(f"Unexpected planning page redirect: {page_url}")
            record = parse_planning_page(page.text, page.url)
            rows.setdefault(record["id"], record)
        return _write_rows(out_jsonl, list(rows.values()))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
