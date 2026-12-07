"""Capture Almudévar's official Gestiona and municipal website notice boards."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

GESTIONA_BOARD = "https://almudevar.sedelectronica.es/board/"
MUNICIPAL_BOARD = "https://www.xn--almudvar-f1a.es/tabl%C3%B3n-de-anuncios"
SUBSIDY_BOARD = "https://www.xn--almudvar-f1a.es/ayudas-y-subvenciones"
USER_AGENT = "homes-municipio-almudevar/1.0"
MAX_MUNICIPAL_PAGES = 100
MONTHS_ES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    for fmt in ("%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    match = re.search(r"\b(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})\b", value.strip().lower())
    if match and match.group(2) in MONTHS_ES:
        try:
            return datetime(int(match.group(3)), MONTHS_ES[match.group(2)], int(match.group(1))).date().isoformat()
        except ValueError:
            return None
    return None


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(query="", fragment="").geturl()


def parse_municipal_page(document: str, page_url: str) -> list[dict[str, Any]]:
    """Parse all published entries on one municipal Liferay listing page."""
    soup = BeautifulSoup(document, "html.parser")
    records: list[dict[str, Any]] = []
    for article in soup.select(".journal-content-article"):
        title_node = article.select_one(".template-news .portlet-title, .template-news h1, .template-news h2")
        if not title_node:
            continue
        title = title_node.get_text(" ", strip=True)
        if not title:
            continue
        asset_id = article.get("data-analytics-asset-id")
        date_node = article.select_one(".template-news .date")
        date_text = date_node.get_text(" ", strip=True) if date_node else ""
        description_node = article.select_one(".template-news .description")
        description = description_node.get_text("\n", strip=True) if description_node else None
        category_node = article.select_one(".template-news .categories")
        category = category_node.get_text(" ", strip=True) if category_node else None
        attachments = []
        for link in article.select(".documents-wrapper a[href], .description a[href]"):
            target = urljoin(page_url, link.get("href", ""))
            if urlparse(target).scheme not in ("http", "https"):
                continue
            label = link.get("title") or link.get_text(" ", strip=True)
            attachments.append({"titulo": label or target, "url": target})
        # Liferay asset IDs are stable and globally unique within this official
        # source. The hash fallback is deterministic for pages without that ID.
        identity = str(asset_id or f"{_canonical(page_url)}|{title}|{date_text}")
        record: dict[str, Any] = {
            "id": "almudevar-web-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente": "web_municipal_almudevar",
            "sede": urlparse(MUNICIPAL_BOARD).hostname,
            "documento_id": asset_id,
            "url": _canonical(page_url),
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "descripcion": description,
            "adjuntos": attachments,
        }
        if category:
            record["categoria"] = category
        records.append(record)
    return records


def parse_subsidy_page(document: str, page_url: str = SUBSIDY_BOARD) -> list[dict[str, Any]]:
    """Parse all entries exposed by the municipality's separate aid archive."""
    soup = BeautifulSoup(document, "html.parser")
    records = []
    for card in soup.select(".template-abstract-cards .card"):
        link = card.select_one("a.card-title[href]")
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        detail_url = urljoin(page_url, link["href"])
        if not title or urlparse(detail_url).hostname != urlparse(page_url).hostname:
            continue
        match = re.search(r"/content/id/(\d+)", urlparse(detail_url).path)
        asset_id = match.group(1) if match else None
        date_node = card.select_one(".date")
        category = ", ".join(node.get_text(" ", strip=True) for node in card.select(".categories .category") if node.get_text(" ", strip=True))
        description_node = card.select_one(".card-text")
        description = description_node.get_text(" ", strip=True) if description_node else None
        identity = asset_id or detail_url
        records.append({
            "id": "almudevar-subv-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente": "web_subvenciones_almudevar",
            "sede": urlparse(SUBSIDY_BOARD).hostname,
            "documento_id": asset_id,
            "url": _canonical(detail_url),
            "titulo": title,
            "fecha_publicacion": _iso_date(date_node.get_text(" ", strip=True) if date_node else None),
            "categoria": category or None,
            "descripcion": description,
            "adjuntos": [],
        })
    return records


def crawl_subsidy_board(
    board_url: str = SUBSIDY_BOARD,
    *,
    fetch: Callable[[str], str] | None = None,
) -> tuple[list[dict[str, Any]], list[tuple[str, str]], bool]:
    """Read the exposed aid archive and each linked official publication page."""
    if fetch is None:
        def fetch(url: str) -> str:
            response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(board_url).hostname:
                raise ValueError(f"Unexpected subsidy archive redirect: {response.url}")
            return response.text

    snapshots: list[tuple[str, str]] = []
    try:
        listing = fetch(board_url)
    except Exception:
        return [], snapshots, True
    snapshots.append((board_url, listing))
    records = parse_subsidy_page(listing, board_url)
    if not records:
        return [], snapshots, True
    truncated = False
    for record in records:
        try:
            detail = fetch(record["url"])
        except Exception:
            truncated = True
            continue
        snapshots.append((record["url"], detail))
        soup = BeautifulSoup(detail, "html.parser")
        article = soup.select_one(".journal-content-article")
        if article:
            description = article.select_one(".template .text")
            if description:
                record["descripcion"] = description.get_text("\n", strip=True)
            links = []
            for link in article.select(".documents-wrapper a[href]"):
                target = urljoin(record["url"], link.get("href", ""))
                if urlparse(target).scheme in ("http", "https"):
                    links.append({"titulo": link.get("title") or link.get_text(" ", strip=True) or target, "url": target})
            record["adjuntos"] = links
        else:
            truncated = True
    return records, snapshots, truncated


def crawl_municipal_board(
    board_url: str = MUNICIPAL_BOARD,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = MAX_MUNICIPAL_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Walk every exposed Liferay page, returning records, page count, truncation."""
    if fetch is None:
        def fetch(url: str) -> str:
            response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(board_url).hostname:
                raise ValueError(f"Unexpected municipal board redirect: {response.url}")
            return response.text

    seen_urls: set[str] = set()
    seen_records: dict[str, dict[str, Any]] = {}
    current = board_url
    pages = 0
    truncated = False
    while current and pages < max_pages:
        # Liferay page numbers live in the query string, so retain it for loop
        # detection even though source record URLs omit page parameters.
        canonical_page = urlparse(current)._replace(fragment="").geturl()
        if canonical_page in seen_urls:
            truncated = True
            break
        seen_urls.add(canonical_page)
        try:
            document = fetch(current)
        except Exception:  # noqa: BLE001 - retain rows from earlier archive pages
            truncated = True
            break
        pages += 1
        soup = BeautifulSoup(document, "html.parser")
        records = parse_municipal_page(document, current)
        for record in records:
            seen_records.setdefault(record["id"], record)
        if not records:
            # A listing page should expose at least an article or an explicit
            # empty-state marker. Unrecognized markup cannot prove completeness.
            text = soup.get_text(" ", strip=True).lower()
            if not any(marker in text for marker in ("no hay anuncios", "no se han encontrado", "no hay resultados")):
                truncated = True
            break
        next_link = next((
            a for a in soup.select(".lfr-pagination-buttons a[href]")
            if a.get_text(" ", strip=True).lower() in {"siguiente", "next"}
            and "disabled" not in (a.parent.get("class") or [])
            and a.get("href") not in ("", "javascript:;")
        ), None)
        current = urljoin(current, next_link["href"]) if next_link else ""
    if current and pages >= max_pages:
        truncated = True
    return list(seen_records.values()), pages, truncated


_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)


def deduplicate_union(sources: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Union source rows, merging exact shared preview-document identifiers."""
    merged: dict[str, dict[str, Any]] = {}
    by_document: dict[str, str] = {}
    for source_rows in sources:
        for incoming in source_rows:
            links = [str(incoming.get("url") or "")]
            links.extend(str(item.get("url") or "") for item in incoming.get("adjuntos", []))
            document_ids = {match.lower() for value in links for match in _UUID.findall(value)}
            if incoming.get("documento_id"):
                document_ids.add(str(incoming["documento_id"]).lower())
            origin = str(incoming.get("fuente") or "desconocida")
            match_id = next((
                by_document[doc] for doc in document_ids
                if doc in by_document
                and origin not in merged[by_document[doc]].get("fuente_original", [])
            ), None)
            key = match_id or str(incoming["id"])
            if key not in merged:
                record = dict(incoming)
                record["fuente_original"] = [str(incoming.get("fuente") or "desconocida")]
                record.setdefault("adjuntos", [])
                merged[key] = record
            else:
                record = merged[key]
                origins = record.setdefault("fuente_original", [])
                if origin not in origins:
                    origins.append(origin)
                # Prefer the fuller published heading where one board only has
                # the attached document label (for example, "BOPHU").
                title = str(incoming.get("titulo") or "")
                if title and (not record.get("titulo") or len(title) > len(str(record["titulo"]))):
                    record["titulo"] = title
                for field in ("descripcion", "fecha_publicacion", "fecha_fin", "expediente", "procedimiento", "categoria"):
                    if not record.get(field) and incoming.get(field):
                        record[field] = incoming[field]
                attachments = record.setdefault("adjuntos", [])
                known_urls = {item.get("url") for item in attachments}
                attachments.extend(item for item in incoming.get("adjuntos", []) if item.get("url") not in known_urls)
            for doc in document_ids:
                by_document.setdefault(doc, key)
    return list(merged.values())


class AlmudevarAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Almudévar's two official notice lists and planning status."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        sources: list[list[dict[str, Any]]] = []
        failures = []
        clicks = 0
        truncated = False
        try:
            gestiona = read_board(
                board_url,
                delay_s=float(self.config.get("request_delay_s") or 0.4),
                insecure_ssl=self.config.get("insecure_ssl") is True,
                user_agent=USER_AGENT,
            )
            clicks += gestiona.clicks
            truncated |= gestiona.truncated
            sources.append([{**record, "fuente": "gestiona"} for record in gestiona.anuncios])
        except Exception as exc:  # noqa: BLE001 - preserve the other official feed
            failures.append(f"Gestiona {board_url}: {type(exc).__name__}: {exc}")
            truncated = True
        try:
            municipal, _pages, municipal_truncated = crawl_municipal_board()
            truncated |= municipal_truncated
            sources.append(municipal)
        except Exception as exc:  # noqa: BLE001 - include partial union when possible
            failures.append(f"Tablón municipal {MUNICIPAL_BOARD}: {type(exc).__name__}: {exc}")
            truncated = True
        try:
            subsidies, _snapshots, subsidy_truncated = crawl_subsidy_board()
            truncated |= subsidy_truncated
            sources.append(subsidies)
        except Exception as exc:  # noqa: BLE001 - include other lists if this one fails
            failures.append(f"Ayudas y subvenciones {SUBSIDY_BOARD}: {type(exc).__name__}: {exc}")
            truncated = True
        records = deduplicate_union(sources)
        if failures and not records:
            raise RuntimeError("; ".join(failures))
        if failures:
            # BoardResult has no diagnostics field; make the partial state visible
            # in the returned records while keeping the standard shared contract.
            for record in records:
                record.setdefault("cobertura_parcial", failures)
        return BoardResult(board_url=board_url, anuncios=records, clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No se verificó un feed municipal de expedientes de planeamiento; la página de urbanismo solo ofrece información e impresos y el SIUa consultado no presentó un inventario municipal navegable reproducible."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No se verificó un registro público fiable de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
