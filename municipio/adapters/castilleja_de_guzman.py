"""Official notice boards and PGOM documents for Castilleja de Guzmán."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

MUNICIPAL = "https://www.castillejadeguzman.es"
BOARD = "https://sedecastillejadeguzman.dipusevilla.es/tablon-1.0/do/entradaPublica?ine=41028"
ARCHIVES = {
    "anuncio": MUNICIPAL + "/es/ayuntamiento/transparencia/anuncios/",
    "bando": MUNICIPAL + "/es/ayuntamiento/transparencia/bandos/",
}
PGOM_DOCUMENTATION = MUNICIPAL + "/es/temas/pgom/documentacion/"
USER_AGENT = "homes-municipio-castilleja-de-guzman/1.0"


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _id(source: str, identity: str) -> str:
    return f"castilleja-{source}-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def parse_municipal_archive(page: str, page_url: str, kind: str) -> tuple[list[dict], str | None]:
    """Parse one municipal archive page and its advertised next page."""
    soup = BeautifulSoup(page, "html.parser")
    listing = soup.select_one(".listado-anuncios" if kind == "anuncio" else ".listado-bandos")
    if listing is None:
        raise ValueError(f"Expected municipal {kind} archive not found at {page_url}")
    rows = []
    for item in listing.select(".item"):
        link = item.select_one("h3 a[href]")
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        target = urljoin(page_url, link["href"])
        date_text = item.select_one("span.link")
        date = _iso(date_text.get_text(" ", strip=True) if date_text else None)
        rows.append({
            "id": _id(kind, target), "fuente": "web_municipal", "tablon": kind,
            "titulo": title, "url": target, "url_lista": page_url,
            "fecha_publicacion": date, "categoria": "Anuncios" if kind == "anuncio" else "Bandos",
            "adjuntos": [{"titulo": title, "url": target}],
        })
    next_url = None
    for link in soup.select(".pm-pager a[aria-label='Next'][href]"):
        candidate = urljoin(page_url, link["href"])
        if candidate != page_url:
            next_url = candidate
        break
    return rows, next_url


def _parse_board(page: str, board_url: str) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table#row")
    if table is None:
        raise ValueError("Dipusevilla response did not contain the municipal edict table")
    output = []
    for row in table.select("tbody tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
        if len(cells) < 12 or cells[0] != "41028":
            continue
        _, reference, category, relative, _state, summary, origin, pub_date, _code, permanent_id, expiry, publication_kind = cells[:12]
        source_url = urljoin(board_url, relative)
        permanent = urljoin(board_url, "../servlet/obtenerDocumentoUrlPermanente?pid=" + permanent_id)
        title = summary.strip()
        output.append({
            "id": _id("edict", reference), "fuente": "tablon_electronico_dipusevilla",
            "titulo": title, "descripcion": title, "expediente": reference,
            "categoria": origin or category, "procedimiento": category,
            "tipo_publicacion": publication_kind or None,
            "url": source_url, "url_permanente": permanent,
            "fecha_publicacion": _iso(pub_date), "fecha_fin": _iso(expiry),
            "url_lista": board_url,
        })
    # The source states "Registros: N, mostrando todos" when all current records fit.
    summary = soup.get_text(" ", strip=True)
    if not output and "Registros: 0" not in summary:
        raise ValueError("Dipusevilla board had no parseable rows and did not confirm an empty list")
    return output


def _read_archive(fetch, first_url: str, kind: str, max_pages: int = 100) -> tuple[list[dict], int, bool]:
    rows: dict[str, dict] = {}
    visited: set[str] = set()
    current: str | None = first_url
    truncated = False
    while current:
        if current in visited:
            truncated = True
            break
        if len(visited) >= max_pages:
            truncated = True
            break
        visited.add(current)
        try:
            page_rows, next_url = parse_municipal_archive(fetch(current), current, kind)
        except Exception:
            truncated = True
            break
        for item in page_rows:
            rows.setdefault(item["id"], item)
        current = next_url
    return list(rows.values()), max(0, len(visited) - 1), truncated


def parse_pgom_documents(page: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    links = []
    for a in soup.select("a[href]"):
        title = a.get_text(" ", strip=True)
        href = urljoin(page_url, a["href"])
        if ".pdf" in urlparse(href).path.lower() and "/documentos-consultapublica/" in urlparse(href).path or ".pdf" in urlparse(href).path.lower() and "/Galeria-de-Documentos-PGOM/" in urlparse(href).path:
            links.append((title, href))
    if not links:
        raise ValueError("Official PGOM documentation page exposed no PDF documents")
    rows = []
    for title, target in links:
        rows.append({
            "id": _id("pgom", target), "municipio": "Castilleja de Guzmán",
            "codigo_ine": "41028", "titulo": title, "tipo": "documento de planeamiento",
            "url": target, "source": "ayuntamiento", "origen": "documentacion_pgom",
            "inventory_url": page_url, "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return rows


def read_pgom_documents(fetch, first_url: str, max_pages: int = 20) -> tuple[list[dict], int]:
    """Follow the PGOM documentation gallery's exposed pager and deduplicate files."""
    rows: dict[str, dict] = {}
    seen_urls: set[str] = set()
    seen_page_contents: set[frozenset[str]] = set()
    current: str | None = first_url
    pages = 0
    while current:
        if current in seen_urls or pages >= max_pages:
            raise ValueError("PGOM documentation pagination loop or page cap")
        seen_urls.add(current)
        page = fetch(current)
        page_rows = parse_pgom_documents(page, current)
        signature = frozenset(row["url"] for row in page_rows)
        if signature and signature in seen_page_contents:
            break
        seen_page_contents.add(signature)
        for row in page_rows:
            rows.setdefault(row["id"], row)
        pages += 1
        soup = BeautifulSoup(page, "html.parser")
        next_url = None
        for link in soup.select("a[href]"):
            if link.get_text(" ", strip=True).casefold() == "siguiente":
                candidate = urljoin(current, link["href"])
                if candidate != current:
                    next_url = candidate
                break
        current = next_url
    return list(rows.values()), pages


class CastillejaDeGuzmanAdapter(AyuntamientoAdapter):
    """Read the Dipusevilla municipal edict board and both municipal archives."""

    def _fetch(self, url: str) -> str:
        last_error = None
        for attempt in range(4):
            try:
                response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                return response.content.decode(response.encoding or "utf-8", errors="replace")
            except requests.RequestException as exc:
                last_error = exc
                if attempt < 3:
                    time.sleep(1 + attempt)
        raise last_error

    def read_anuncios(self, board_url: str) -> BoardResult:
        sources = []
        gaps = False
        try:
            board_page = self._fetch(board_url)
            board_rows = _parse_board(board_page, board_url)
            sources.append((board_rows, False))
        except Exception:
            sources.append(([], True))
            gaps = True
        page_clicks = 0
        for kind, url in ARCHIVES.items():
            rows, clicks, truncated = _read_archive(self._fetch, url, kind)
            sources.append((rows, truncated))
            page_clicks += clicks
            gaps = gaps or truncated
        # Merge records referring to the same official document, retaining the
        # richer edict-board fields when both sources expose it.
        union: dict[str, dict] = {}
        board_titles: dict[str, str] = {}
        for rows, _ in sources:
            for row in rows:
                canonical = row.get("url")
                identity = canonical or row["id"]
                normalized_title = re.sub(r"\s+", " ", row.get("titulo", "")).strip().casefold()
                if row.get("fuente") == "tablon_electronico_dipusevilla":
                    board_titles[normalized_title] = identity
                elif normalized_title in board_titles:
                    identity = board_titles[normalized_title]
                if identity in union:
                    existing = union[identity]
                    # Preserve both source records and the municipal PDF when a
                    # current edict also appears in the municipal archive.
                    if row.get("fuente") == "tablon_electronico_dipusevilla":
                        union[identity] = {**row, **existing}
                    else:
                        existing.setdefault("fuentes_adicionales", []).append({
                            "url": row.get("url"), "url_lista": row.get("url_lista"),
                            "fecha_publicacion": row.get("fecha_publicacion"),
                        })
                        existing.setdefault("adjuntos", []).extend(row.get("adjuntos", []))
                else:
                    union[identity] = row
        return BoardResult(board_url=board_url, anuncios=list(union.values()),
                           clicks=page_clicks, truncated=gaps)

    def backfill_proyectos(self, out_jsonl: Path):
        rows, pages = read_pgom_documents(self._fetch, PGOM_DOCUMENTATION)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "pages": pages,
                "publication_ready": False, "coverage": "municipal_pgom_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
