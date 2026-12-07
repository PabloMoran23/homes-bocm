"""Public Abla notice capture from its Gestiona board and Diputación mirror."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BASE_URL = "https://ayuntamientodeabla.sedelectronica.es"
GESTIONA_BOARD = BASE_URL + "/board/"
DIPALME_ACTIVE = (
    "https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/"
    "VporEntidadCategoria?OpenView&Count=5000&ExpandView&"
    "RestrictToCategory=Ayuntamiento%20de%20Abla&Id=04001"
)
DIPALME_ARCHIVE = (
    "https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/"
    "VporEntidadCategoria/?OpenView&Count=5000&ExpandView&"
    "RestrictToCategory=Ayuntamiento%20de%20Abla&Id=04001"
)
USER_AGENT = "homes-municipio-abla/1.0 (public municipal notice capture)"
MAX_MIRROR_PAGES = 30


def _iso_date(raw: str) -> str | None:
    raw = raw.strip()
    # Dipalme's notice detail page publishes dates as MM/DD/YYYY.
    for fmt in ("%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _stable_id(source_url: str) -> str:
    return "dipalme-abla-" + hashlib.sha256(source_url.encode("utf-8")).hexdigest()[:24]


def parse_dipalme_view(page: str, page_url: str) -> list[dict[str, Any]]:
    """Extract public notice links from one expanded Domino view page."""
    soup = BeautifulSoup(page, "html.parser")
    out: list[dict[str, Any]] = []
    category = ""
    for row in soup.select("tr.domino-viewentry"):
        links = row.select('a[href*="OpenDocument"]')
        if links:
            for link in links:
                title = " ".join(link.get_text(" ", strip=True).split())
                url = urljoin(page_url, link["href"])
                if title and urlparse(url).hostname in {"www.dipalme.org", "almeria.es"}:
                    out.append({
                        "id": _stable_id(url), "fuente_original": "dipalme_municipal_board",
                        "sede": "www.dipalme.org", "url": url, "titulo": title,
                        "categoria": category or None, "lista_url": page_url,
                    })
            continue
        # Top-level rows are the municipal board's original category labels.
        if row.select_one("td[colspan]"):
            label = " ".join(row.get_text(" ", strip=True).split())
            if label and label not in {"Previous Next Expand Collapse Search", "VporEntidadCategoria"}:
                category = label
    return out


def _detail_metadata(session: requests.Session, record: dict[str, Any]) -> dict[str, Any]:
    """Keep dates, procedure and attachment links that the notice itself exposes."""
    response = session.get(record["url"], timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())
    match = re.search(r"Publicado:\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if match:
        record["fecha_publicacion"] = _iso_date(match.group(1))
    # Detail pages publish the category path immediately after the posting date,
    # e.g. "Empleo Público - Oferta de Empleo - [title]". The bold "Secretaría"
    # above it is the responsible unit, not the original notice procedure.
    if match:
        title_pos = text.find(record["titulo"], match.end())
        if title_pos >= 0:
            path = text[match.end():title_pos].strip(" -")
            path = re.sub(r"^Modificado:\s*\d{1,2}/\d{1,2}/\d{4}\s*", "", path, flags=re.I)
            labels = [label.strip() for label in path.split(" - ") if label.strip()]
            if labels:
                record["categoria"] = labels[0]
            if len(labels) > 1:
                record["procedimiento"] = labels[1]
    # Capture an exposed body excerpt when present, stopping before the attachment table.
    title_pos = text.find(record["titulo"])
    if title_pos >= 0:
        body_start = title_pos + len(record["titulo"])
        body_end = text.find("Adjunto Tamaño Descargar", body_start)
        if body_end < 0:
            body_end = text.find("Mas información", body_start)
        description = text[body_start:body_end if body_end >= 0 else body_start].strip(" :-")
        if description:
            record["descripcion"] = description[:4000]
    attachments = []
    for link in soup.select("#attachments a[href]"):
        target = urljoin(record["url"], link["href"])
        title = link.get("title") or link.get_text(" ", strip=True)
        if target not in {item["url"] for item in attachments}:
            attachments.append({"titulo": title, "url": target})
    if attachments:
        record["adjuntos"] = attachments
    return record


def read_dipalme(
    active_url: str = DIPALME_ACTIVE,
    archive_url: str = DIPALME_ARCHIVE,
    *,
    session: requests.Session | None = None,
    max_pages: int = MAX_MIRROR_PAGES,
    include_details: bool = True,
) -> tuple[list[dict[str, Any]], int, bool, list[str], str | None]:
    """Read all pages from the dedicated Abla view and try its offered archive."""
    client = session or requests.Session()
    client.headers.update({"User-Agent": USER_AGENT})
    page_url = active_url
    seen_pages: set[str] = set()
    by_id: dict[str, dict[str, Any]] = {}
    visited: list[str] = []
    truncated = False
    while page_url:
        if page_url in seen_pages:
            # Domino sometimes links the terminal page to itself as Next.
            break
        if len(visited) >= max_pages:
            truncated = True
            break
        seen_pages.add(page_url)
        visited.append(page_url)
        response = client.get(page_url, timeout=30)
        response.raise_for_status()
        if "Request Rejected" in response.text or "support ID" in response.text:
            truncated = True
            break
        found = parse_dipalme_view(response.text, response.url)
        for row in found:
            by_id.setdefault(row["id"], row)
        soup = BeautifulSoup(response.text, "html.parser")
        next_url = next((
            urljoin(response.url, a["href"]) for a in soup.select("a[href]")
            if " ".join(a.get_text(" ", strip=True).split()).lower() == "next"
        ), None)
        page_url = next_url if next_url and next_url not in seen_pages else None
    archive_error = None
    archive_page_url: str | None = archive_url
    archive_seen: set[str] = set()
    try:
        while archive_page_url:
            if archive_page_url in archive_seen:
                break
            if len(archive_seen) >= max_pages:
                truncated = True
                break
            archive_seen.add(archive_page_url)
            response = client.get(archive_page_url, timeout=30)
            response.raise_for_status()
            if "Request Rejected" in response.text or "support ID" in response.text:
                raise RuntimeError("Dipalme rechazó la consulta del archivo histórico")
            for row in parse_dipalme_view(response.text, response.url):
                row["fuente_original"] = "dipalme_municipal_archive"
                by_id.setdefault(row["id"], row)
            soup = BeautifulSoup(response.text, "html.parser")
            next_url = next((
                urljoin(response.url, a["href"]) for a in soup.select("a[href]")
                if " ".join(a.get_text(" ", strip=True).split()).lower() == "next"
            ), None)
            archive_page_url = next_url if next_url and next_url not in archive_seen else None
    except Exception as exc:  # noqa: BLE001 - return accessible notices and preserve gap
        truncated = True
        archive_error = f"{type(exc).__name__}: {exc}"[:300]
    if include_details:
        for rec in list(by_id.values()):
            try:
                _detail_metadata(client, rec)
            except Exception as exc:  # noqa: BLE001 - a failed detail page is a capture gap
                truncated = True
                rec["detalle_error"] = f"{type(exc).__name__}: {exc}"[:200]
    return list(by_id.values()), len(visited), truncated, visited, archive_error


def _dedupe_union(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[tuple[str, str, str], dict[str, Any]] = {}
    for rec in rows:
        title = re.sub(r"\s+", " ", str(rec.get("titulo") or "")).casefold().strip()
        key = (title, str(rec.get("expediente") or "").casefold(), str(rec.get("fecha_publicacion") or ""))
        if key in merged:
            current = merged[key]
            current.setdefault("fuentes_urls", [current.get("url")])
            current["fuentes_urls"].append(rec.get("url"))
            current.setdefault("fuentes_originales", [current.get("fuente_original") or current.get("fuente")])
            current["fuentes_originales"].append(rec.get("fuente_original") or rec.get("fuente"))
            # Prefer the source with more metadata while retaining the first stable ID.
            if len(rec) > len(current):
                identity = current["id"]
                current.update(rec)
                current["id"] = identity
        else:
            merged[key] = dict(rec)
    return list(merged.values())


class AblaAyuntamientoAdapter(AyuntamientoAdapter):
    """Abla adapter; announcement capture uses shared Gestiona plus Dipalme mirror."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        gestiona_url = self.config.get("gestiona_board_url", GESTIONA_BOARD)
        gestiona = read_board(
            gestiona_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        mirror_url = self.config.get("dipalme_board_url", DIPALME_ACTIVE)
        archive_url = self.config.get("dipalme_archive_url", DIPALME_ARCHIVE)
        mirror, pages, mirror_truncated, visited, archive_error = read_dipalme(
            mirror_url, archive_url,
            max_pages=int(self.config.get("dipalme_max_pages", MAX_MIRROR_PAGES)),
        )
        combined = _dedupe_union([*gestiona.anuncios, *mirror])
        self.last_anuncios_evidence = {
            "gestiona_board_url": gestiona.board_url,
            "gestiona_pages": 1 + gestiona.clicks,
            "dipalme_pages_visited": visited,
            "dipalme_archive_error": archive_error,
            "mirror_records": len(mirror),
        }
        return BoardResult(
            board_url=board_url, anuncios=combined,
            clicks=gestiona.clicks + pages, truncated=gestiona.truncated or mirror_truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence feed"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning publication feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
