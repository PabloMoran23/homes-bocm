"""Capture the Purchena municipal notice board hosted by Diputación de Almería."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import date
from typing import Any, Callable
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = (
    "https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/"
    "VporEntidadCategoria?OpenView&Count=5000&ExpandView&"
    "RestrictToCategory=Ayuntamiento+de+Purchena"
)
ARCHIVE = (
    "https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/"
    "VporEntidadCategoria?OpenView&Count=5000&ExpandView&"
    "RestrictToCategory=Ayuntamiento+de+Purchena"
)
MUNICIPAL_PAGE = (
    "https://www.purchena.es/Servicios/cmsdipro/index.nsf/"
    "tablon_view_entidad_rol.xsp?p=Purchena"
)
MAX_PAGES = 60
_DATE = re.compile(r"(?:Publicado|Publicación|Fecha de publicación)\s*:\s*(\d{1,2}/\d{1,2}/\d{4})", re.I)
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_UNID = re.compile(r"/([0-9a-f]{32})(?:\?|$)", re.I)


def _iso(value: str | None) -> str | None:
    m = _DMY.match((value or "").strip())
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


def parse_view(page: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one expanded Domino view page and return rows plus its next URL."""
    soup = BeautifulSoup(page, "html.parser")
    if not soup.select_one("table.domino-view"):
        raise ValueError(f"Not a Purchena/Red Provincial Domino view: {page_url}")
    path: list[str] = []
    rows: dict[str, dict[str, Any]] = {}
    for tr in soup.select("tr.domino-viewentry"):
        link = tr.select_one('a[href*="OpenDocument"]')
        if not link:
            heading = tr.select_one("td[colspan] b")
            if heading:
                label = heading.get_text(" ", strip=True)
                # The expanded view nests category headings by decreasing colspan.
                colspan = int(tr.select_one("td[colspan]").get("colspan", 6))
                level = max(0, min(5, 6 - colspan))
                path = path[:level]
                path.append(label)
            continue
        title = link.get_text(" ", strip=True)
        target = urljoin(page_url, link.get("href", ""))
        match = _UNID.search(urlsplit(target).path)
        doc_id = match.group(1).lower() if match else target
        key = "purchena-tablon-" + hashlib.sha256(f"dipalme|{doc_id}".encode()).hexdigest()[:24]
        rows.setdefault(key, {
            "id": key,
            "fuente": "dipalme_tablon_municipal",
            "sede": "Ayuntamiento de Purchena",
            "documento_id": doc_id,
            "url": target,
            "url_tablon": page_url,
            "titulo": title,
            "categoria": path[0] if path else None,
            "procedimiento": " / ".join(path[1:]) if len(path) > 1 else None,
        })
    next_link = None
    for anchor in soup.select("a[href]"):
        if anchor.get_text(" ", strip=True).lower() in {"next", "siguiente"}:
            candidate = urljoin(page_url, anchor["href"])
            if "Start=" in candidate:
                next_link = candidate
            break
    return list(rows.values()), next_link


def parse_detail(page: str, record: dict[str, Any], page_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    match = _DATE.search(text)
    if match:
        record["fecha_publicacion"] = _iso(match.group(1))
    # Keep the source's hierarchy as published; do not map it to editorial classes.
    published = _DATE.search(text)
    if published:
        after_date = text[published.end():].strip()
        classification = re.match(
            r"^([^-]{1,60})\s+-\s+([^-]{1,60})\s+-\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 ]{1,60}?)"
            r"(?=\s+(?:Aprobada|Aprobado|Se|Con|En|El|La|Los|Las|Acuerdo|Adjunto|Mas información|Más información)\b|$)",
            after_date,
        )
        if classification:
            parts = [part.strip() for part in classification.groups()]
            if parts[0]:
                record["categoria"] = record.get("categoria") or parts[0]
            record["procedimiento"] = " / ".join(part for part in parts[1:] if part)
    for label, key in (("Expediente", "expediente"), ("Descripción", "descripcion"), ("Descripcion", "descripcion"), ("Procedimiento", "procedimiento")):
        m = re.search(rf"{label}\s*:\s*(.*?)(?=\s+(?:Expediente|Descripción|Descripcion|Procedimiento|Adjunto|Más información|Mas información)\s*:|$)", text, re.I)
        if m and m.group(1).strip():
            record[key] = m.group(1).strip()
    attachments = []
    for a in soup.select('a[href]'):
        href = urljoin(page_url, a["href"])
        if "/Servicios/Tablon/anexos.nsf/" in urlsplit(href).path and "$file/" in urlsplit(href).path.lower():
            attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
    if attachments:
        # The link is commonly repeated in both the title and download button.
        record["adjuntos"] = list({attachment["url"]: attachment for attachment in attachments}.values())
    # The complete rendered detail text is useful when the source has no labeled summary.
    if text:
        record["descripcion"] = record.get("descripcion") or text
    return record


class PurchenaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.purchena.es")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[..., Any] | None = None,
        max_pages: int = MAX_PAGES,
        delay_s: float = 0.1,
    ) -> BoardResult:
        getter = fetch or requests.get
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-purchena/1.0")}
        rows: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        current = board_url
        truncated = False
        pages = 0
        while current and pages < max_pages:
            if current in visited:
                truncated = True
                break
            visited.add(current)
            response = getter(current, timeout=30, headers=headers)
            response.raise_for_status()
            page_rows, next_url = parse_view(response.text, current)
            pages += 1
            for record in page_rows:
                rows.setdefault(record["id"], record)
            if next_url and next_url not in visited:
                if not page_rows:
                    # A recognized empty final Domino page ends the view; an explicit
                    # Domino error/rejection is handled above as a failed source.
                    current = None
                else:
                    if delay_s:
                        time.sleep(delay_s)
                    current = next_url
            else:
                current = None
        if current:
            truncated = True

        # Detail pages carry explicit dates, classifications and attachments.
        for record in rows.values():
            try:
                response = getter(record["url"], timeout=30, headers=headers)
                response.raise_for_status()
                parse_detail(response.text, record, record["url"])
            except (requests.RequestException, ValueError):
                truncated = True

        # Diputación also advertises an archived board. It is included when public;
        # a denied/failed archive is a coverage gap, not an empty archive.
        try:
            response = getter(ARCHIVE, timeout=30, headers=headers)
            response.raise_for_status()
            archive_rows, archive_next = parse_view(response.text, ARCHIVE)
            for record in archive_rows:
                rows.setdefault(record["id"], record)
            # Keep archive detail metadata and paginate archive pages as well.
            archive_seen = {ARCHIVE}
            current_archive = archive_next
            while current_archive and len(archive_seen) < max_pages:
                if current_archive in archive_seen:
                    truncated = True
                    break
                archive_seen.add(current_archive)
                response = getter(current_archive, timeout=30, headers=headers)
                response.raise_for_status()
                page_rows, following = parse_view(response.text, current_archive)
                for record in page_rows:
                    rows.setdefault(record["id"], record)
                current_archive = following if page_rows else None
            if current_archive:
                truncated = True
        except (requests.RequestException, ValueError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"status": "disabled", "rows": 0, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
