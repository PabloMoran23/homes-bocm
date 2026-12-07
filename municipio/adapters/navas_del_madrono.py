"""Official notice sources for Navas del Madroño.

The municipal sede uses Gestiona.  Its linked Bando Móvil channel exposes a
public paginated archive, so this adapter unions that archive with the shared
Gestiona reader without applying subject or date filters.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


GESTIONA_BOARD = "https://navasdelmadrono.sedelectronica.es/board/"
BANDOMOVIL_HOME = "https://www.bandomovil.com/navasdelmadrono"
BANDOMOVIL_PAGE = "https://www.bandomovil.com/web.php?municipio=navasdelmadrono&pag={page}"
SITEX_REGISTER = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
SITEX_DETAIL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/{figure_id}"
USER_AGENT = "homes-municipio-nav-as-del-madrono/1.0"
MAX_ARCHIVE_PAGE = 200
SITEX_NON_REGISTERED_FIGURES = (37426, 39826)  # municipal PGM and Plan Territorial Tajo-Salor
MONTHS = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}
_PAGE = re.compile(r"pag\s*=\s*(\d+)", re.I)
_ITEM = re.compile(r"^/navasdelmadrono/(\d+)/(\d+)/?$")
_PUBLICATION = re.compile(
    r"(\d{1,2})[- ]([A-Za-zÁÉÍÓÚáéíóú]+)[- ](\d{4})(?:\s+(\d{1,2}):(\d{2}))?"
)


def _iso_date(value: str) -> str | None:
    match = _PUBLICATION.search(value or "")
    if not match:
        return None
    day, month_name, year, *_ = match.groups()
    month = MONTHS.get(unicodedata.normalize("NFD", month_name.lower()).encode("ascii", "ignore").decode())
    if month is None:
        return None
    try:
        return date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def _iso_dmy(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_sitex_register(page_html: str) -> list[dict[str, str]]:
    """Return every registry entry whose listed territory is this municipality."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: dict[str, dict[str, str]] = {}
    for row in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all(["td", "th"], recursive=False)]
        if len(cells) < 5 or cells[3].casefold() != "navas del madroño":
            continue
        detail = row.select_one('a[href*="ptofigura="]')
        match = re.search(r"ptofigura=(\d+)", detail.get("href", "")) if detail else None
        if not match:
            continue
        records.setdefault(
            match.group(1),
            {
                "figure_id": match.group(1),
                "registro": cells[0],
                "fecha_deposito": _iso_dmy(cells[1]) or "",
                "referencia": cells[2],
                "estado": cells[4],
            },
        )
    return list(records.values())


def parse_sitex_figure(page_html: str, figure_id: str) -> dict[str, Any]:
    """Extract a SITEX instrument, its dated procedure steps, and public documents."""
    soup = BeautifulSoup(page_html, "html.parser")
    fields: dict[str, str] = {}
    steps: list[dict[str, str]] = []
    for table in soup.select("table"):
        table_title = table.find("tr")
        title = table_title.get_text(" ", strip=True).upper() if table_title else ""
        if "INFORMACIÓN GENERAL" in title or "MÁS INFORMACIÓN" in title:
            for row in table.select("tr"):
                cells = [cell.get_text(" ", strip=True) for cell in row.find_all(["td", "th"], recursive=False)]
                if len(cells) >= 2 and cells[0] and cells[1]:
                    fields[cells[0].rstrip(":")] = cells[1]
        elif "TRÁMITES" in title:
            for row in table.select("tr"):
                cells = [cell.get_text(" ", strip=True) for cell in row.find_all(["td", "th"], recursive=False)]
                if len(cells) >= 2:
                    step_date = _iso_dmy(cells[0])
                    if step_date and cells[1]:
                        steps.append({"fecha": step_date, "tramite": cells[1]})
    figure = fields.get("Figura urbanística")
    if not figure:
        raise ValueError(f"SITEX figure {figure_id} has no figure title")
    documents: dict[str, dict[str, str]] = {}
    for link in soup.select('a[href]'):
        href = urljoin("https://sitex.juntaex.es", link["href"])
        text = link.get_text(" ", strip=True)
        if href.lower().endswith((".pdf", ".doc", ".docx", ".zip")):
            documents.setdefault(href, {"titulo": text or href.rsplit("/", 1)[-1], "url": href})
    published_steps = [step["fecha"] for step in steps if "publicación" in step["tramite"].lower()]
    approval_steps = [
        step["fecha"] for step in steps
        if "aprobación definitiva" in step["tramite"].lower() and "publicación" not in step["tramite"].lower()
    ]
    territory = fields.get("Ámbito territorial", "")
    return {
        "id": f"sitex-nav-as-del-madrono-{figure_id}",
        "municipio": "Navas del Madroño",
        "codigo_ine": "10133",
        "titulo": figure,
        "tipo": "planeamiento_urbanistico",
        "estado": fields.get("Estado"),
        "territorio": territory,
        "referencia": fields.get("Referencia"),
        "fecha_acuerdo": _iso_dmy(fields.get("Fecha AD")) or (approval_steps[-1] if approval_steps else None),
        "fecha_publicacion": _iso_dmy(fields.get("Fecha de publicación AD")) or (published_steps[-1] if published_steps else None),
        "tramites": steps,
        "documentos": list(documents.values()),
        "url": SITEX_DETAIL.format(figure_id=figure_id),
        "source": "SITEX Junta de Extremadura",
        "origen": "registro_planeamiento_territorial",
        "publication_ready": False,
        "geometry_status": "unavailable",
    }


def fetch_sitex_projects(fetch: Callable[[str], str] | None = None) -> list[dict[str, Any]]:
    """Capture the official regional register plus both discovered in-progress figures."""
    if fetch is None:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.text

    register = parse_sitex_register(fetch(SITEX_REGISTER))
    figures = {record["figure_id"]: record for record in register}
    for figure_id in SITEX_NON_REGISTERED_FIGURES:
        figures.setdefault(str(figure_id), {"figure_id": str(figure_id)})
    projects = []
    for figure_id, registry_record in figures.items():
        item = parse_sitex_figure(fetch(SITEX_DETAIL.format(figure_id=figure_id)), figure_id)
        item.update({key: value for key, value in registry_record.items() if value})
        projects.append(item)
    return projects


def parse_bandomovil_page(page_html: str) -> tuple[list[dict[str, Any]], int | None]:
    """Parse one public Bando Móvil archive page and its offered page ceiling."""
    soup = BeautifulSoup(page_html, "html.parser")
    max_page: int | None = None
    for link in soup.select("a[onclick]"):
        match = _PAGE.search(link.get("onclick", ""))
        if match:
            value = int(match.group(1))
            max_page = value if max_page is None else max(max_page, value)

    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select("a[href]"):
        match = _ITEM.match(link.get("href", ""))
        if not match:
            continue
        item_id = match.group(1)
        title_node = link.select_one(".post-category h3")
        date_node = link.select_one(".post-publication")
        category_node = link.select_one(".badge")
        body_node = link.select_one(".comunicadobody")
        title = title_node.get_text(" ", strip=True) if title_node else ""
        if not title:
            continue
        body = body_node.get_text(" ", strip=True) if body_node else ""
        body = re.sub(r"\s*\.\.\.\s*Haga click para ver completo\.?", "", body, flags=re.I)
        body = re.sub(r"\s*Archivo adjunto\s*:?\s*", " ", body, flags=re.I).strip()
        attachments = []
        if body_node:
            for attachment in body_node.select("a[href]"):
                target = urljoin(BANDOMOVIL_HOME, attachment["href"])
                if target.startswith("https://"):
                    attachments.append({"titulo": attachment.get_text(" ", strip=True), "url": target})
        published_text = date_node.get_text(" ", strip=True) if date_node else ""
        published = _iso_date(published_text)
        item_url = f"https://www.bandomovil.com/navasdelmadrono/{item_id}/0"
        row_id = "bandomovil-nav-as-del-madrono-" + item_id
        rows.setdefault(
            row_id,
            {
                "id": row_id,
                "origen_fuente": "bandomovil",
                "url": item_url,
                "titulo": title,
                "fecha_publicacion": published,
                "categoria": category_node.get_text(" ", strip=True) if category_node else None,
                "descripcion": body,
                "adjuntos": attachments,
            },
        )
    return list(rows.values()), max_page


def read_bandomovil_archive(
    *,
    fetch: Callable[[str], str] | None = None,
    max_page_cap: int = MAX_ARCHIVE_PAGE,
    delay_s: float = 0.1,
    sleep: Callable[[float], None] = time.sleep,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every page advertised by the channel, retaining partial results."""
    if fetch is None:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.text

    result: dict[str, dict[str, Any]] = {}
    visited = 0
    truncated = False
    try:
        first_html = fetch(BANDOMOVIL_HOME)
    except Exception:
        return [], 0, True
    rows, last_page = parse_bandomovil_page(first_html)
    if not rows and last_page is None:
        return [], 1, True
    visited = 1
    for row in rows:
        result.setdefault(row["id"], row)
    if last_page is None:
        return list(result.values()), visited, False
    if last_page > max_page_cap:
        last_page = max_page_cap
        truncated = True
    for page in range(1, last_page + 1):
        sleep(delay_s)
        try:
            page_html = fetch(BANDOMOVIL_PAGE.format(page=page))
            page_rows, _ = parse_bandomovil_page(page_html)
            if not page_rows:
                truncated = True
                break
        except Exception:
            truncated = True
            break
        visited += 1
        for row in page_rows:
            result.setdefault(row["id"], row)
    return list(result.values()), visited, truncated


def _dedupe_key(row: dict[str, Any]) -> str:
    title = unicodedata.normalize("NFKD", str(row.get("titulo") or "")).encode("ascii", "ignore").decode().lower()
    title = re.sub(r"[^a-z0-9]+", " ", title).strip()
    description = unicodedata.normalize("NFKD", str(row.get("descripcion") or "")).encode("ascii", "ignore").decode().lower()
    description = re.sub(r"[^a-z0-9]+", " ", description).strip()
    return f"{title}|{row.get('fecha_publicacion') or ''}|{description}"


class NavasDelMadronoAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the official Gestiona board plus all Bando Móvil archive pages."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        gestion = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        bando_rows, pages_visited, bando_truncated = read_bandomovil_archive(
            delay_s=float(self.config.get("bandomovil_delay_s") or 0.1)
        )
        combined: dict[str, dict[str, Any]] = {}
        seen_content: set[str] = set()
        for row in [*gestion.anuncios, *bando_rows]:
            key = _dedupe_key(row)
            if key in seen_content:
                continue
            seen_content.add(key)
            combined.setdefault(str(row["id"]), row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(combined.values()),
            clicks=gestion.clicks + max(0, pages_visited - 1),
            truncated=gestion.truncated or bando_truncated,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = fetch_sitex_projects()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "sitex_municipal_and_multimunicipal_figures"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
