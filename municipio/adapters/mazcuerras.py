"""Public notice board and planning archive for Mazcuerras, Cantabria."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

MUNICIPAL = "https://www.aytomazcuerras.es"
BOARD = (
    "https://sedemazcuerras.simplificacloud.com/ABSIS/EAD/WebsPublicacion/"
    "eMiservicio/castellano/Externos/ASP/enlacesPortada/EnlacesPortadaSede.asp?enlacePortada=tablon"
)
ARCHIVES = ("bandos-edictos", "edictos")
PLANNING = "normas-subsidiarias"
ORDENANZAS = "ordenanzas-municipales"
ANNOUNCEMENT_ARCHIVES = (*ARCHIVES, PLANNING, ORDENANZAS)
MAX_ARCHIVE_PAGES = 100
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_DETAIL = re.compile(r"window\.open\(['\"]([^'\"]*dlgVerDetalleAnuncio\.aspx[^'\"]*)")
_NUMINT = re.compile(r"[?&]numint=([A-Fa-f0-9]+)")


def _clean(value: str) -> str:
    return " ".join(value.split())


def _iso_dmy(text: str) -> str | None:
    match = _DMY.search(text)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _stable_id(key: str) -> str:
    return "mazcuerras-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]


def parse_municipal_archive(html: str, section: str, page_url: str) -> list[dict[str, Any]]:
    """Parse one official municipal archive page without subject filtering."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for card in soup.select("article"):
        title_link = card.select_one(f'h3.post-title a[href*="/{section}/"], h2 a[href*="/{section}/"]')
        if title_link is None:
            continue
        title = _clean(title_link.get_text(" ", strip=True))
        url = urljoin(page_url, title_link.get("href", ""))
        if not title or not url.startswith(MUNICIPAL + f"/{section}/"):
            continue
        footer = card.select_one(".post-info-b")
        footer_text = _clean(footer.get_text(" ", strip=True)) if footer else ""
        published = _iso_dmy(footer_text)
        category = None
        if footer:
            # The category follows the calendar date and folder icon in the original card.
            folder = footer.select_one(".fa-folder-open")
            if folder:
                category = _clean(folder.parent.get_text(" ", strip=True)) or None
                if category:
                    category = _clean(_DMY.sub("", category)) or None
        summary = card.select_one(".panel-body")
        description = _clean(summary.get_text(" ", strip=True)) if summary else None
        row: dict[str, Any] = {
            "id": _stable_id(url), "fuente_origen": "web_municipal", "url": url,
            "url_listado": page_url, "titulo": title, "fecha_publicacion": published,
            "categoria": category, "descripcion": description,
            "seccion_original": section,
        }
        rows.append(row)
    return rows


def parse_electronic_board(html: str, page_url: str) -> list[dict[str, Any]]:
    """Parse the public Simplifica electronic notice board list."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table#GridView")
    if table is None:
        raise ValueError("La respuesta de la sede no contiene el tablón GridView")
    rows = []
    for tr in table.select("tr[onclick]"):
        cells = [ _clean(td.get_text(" ", strip=True)) for td in tr.select("td") ]
        if len(cells) < 4:
            continue
        detail_match = _DETAIL.search(tr.get("onclick", ""))
        if detail_match is None:
            raise ValueError("Fila del tablón sin enlace de detalle")
        detail_url = urljoin(page_url, detail_match.group(1).replace("&amp;", "&"))
        numint = _NUMINT.search(detail_url)
        if not numint:
            raise ValueError("Detalle del tablón sin identificador")
        rec: dict[str, Any] = {
            "id": _stable_id("sede:" + numint.group(1).lower()),
            "fuente_origen": "sede_electronica", "documento_id": numint.group(1).lower(),
            "url": detail_url, "titulo": cells[1], "procedencia": cells[2],
            "categoria": cells[3], "fecha_publicacion": _iso_dmy(cells[0]),
            "fecha_publicacion_original": cells[0],
        }
        rows.append(rec)
    return rows


def enrich_board_notice(session: requests.Session, rec: dict[str, Any]) -> dict[str, Any]:
    """Read the public detail page for explicitly displayed dates and file links."""
    response = session.get(rec["url"], timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    text = _clean(soup.get_text(" ", strip=True))
    if "Detalle Anuncio" not in text and "Detalle del anuncio" not in text:
        raise ValueError("La respuesta no parece el detalle público del anuncio")
    start = re.search(r"Anuncio válido desde:\s*(\d{1,2}/\d{1,2}/\d{4})(?:\s+\d{1,2}:\d{2}:\d{2})?", text, re.I)
    end = re.search(r"Fecha fin:\s*(\d{1,2}/\d{1,2}/\d{4})(?:\s+\d{1,2}:\d{2}:\d{2})?", text, re.I)
    if start:
        rec["fecha_publicacion"] = _iso_dmy(start.group(1))
    if end:
        rec["fecha_fin"] = _iso_dmy(end.group(1))
    origin = re.search(r"Origen:\s*(.*?)\s+Procedencia:", text, re.I)
    if origin:
        rec["origen"] = _clean(origin.group(1))
    files = []
    for a in soup.select("a[href]"):
        label = _clean(a.get_text(" ", strip=True))
        if label.lower().startswith("descargar documento"):
            files.append({"titulo": label, "url": urljoin(rec["url"], a["href"])})
    if files:
        rec["adjuntos"] = files
    return rec


def enrich_municipal_notice(session: requests.Session, rec: dict[str, Any]) -> dict[str, Any]:
    """Fetch the linked official notice page for its full text and attachments."""
    response = session.get(rec["url"], timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    section = soup.select_one("section")
    if section is None:
        raise ValueError("La publicación municipal no contiene su sección de contenido")
    rec["descripcion"] = _clean(section.get_text(" ", strip=True)) or rec.get("descripcion")
    attachments = []
    for link in section.select("a[href]"):
        target = urljoin(rec["url"], link["href"])
        label = _clean(link.get_text(" ", strip=True)) or target.rsplit("/", 1)[-1]
        if target.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx")):
            attachments.append({"titulo": label, "url": target})
    if attachments:
        rec["adjuntos"] = attachments
    return rec


def _archive_page_url(section: str, page: int) -> str:
    return f"{MUNICIPAL}/{section}/" if page == 1 else f"{MUNICIPAL}/{section}/?pagina={page}"


def _archive_expected_count(html: str) -> int | None:
    soup = BeautifulSoup(html, "html.parser")
    counts = []
    for link in soup.select('a[href*="anio="]'):
        match = re.search(r"\((\d+)\)", _clean(link.get_text(" ", strip=True)))
        if match:
            counts.append(int(match.group(1)))
    return sum(counts) if counts else None


def _capture_archive(
    session: requests.Session,
    section: str,
    *,
    fetch: Callable[[str], str] | None = None,
) -> tuple[list[dict[str, Any]], int, bool]:
    rows: dict[str, dict[str, Any]] = {}
    seen_page_sets: set[tuple[str, ...]] = set()
    observed_records = 0
    expected_records: int | None = None
    for page in range(1, MAX_ARCHIVE_PAGES + 1):
        url = _archive_page_url(section, page)
        try:
            html = fetch(url) if fetch else _get_text(session, url)
            parsed = parse_municipal_archive(html, section, url)
            if page == 1:
                expected_records = _archive_expected_count(html)
        except Exception:
            return list(rows.values()), page, True
        if not parsed:
            # An empty official page confirms the end of the accessible archive.
            return list(rows.values()), page, False
        page_ids = tuple(sorted(r["id"] for r in parsed))
        if page_ids in seen_page_sets:
            # Some old archive routes clamp page=N beyond the last page to the
            # final page. The official year facets provide a count to confirm
            # that this is a terminal clamp rather than a missed page.
            complete = expected_records is not None and observed_records >= expected_records
            return list(rows.values()), page, not complete
        seen_page_sets.add(page_ids)
        observed_records += len(parsed)
        for rec in parsed:
            rows.setdefault(rec["id"], rec)
        if expected_records is not None and observed_records >= expected_records:
            return list(rows.values()), page, False
    return list(rows.values()), MAX_ARCHIVE_PAGES, True


def _get_text(session: requests.Session, url: str) -> str:
    response = session.get(url, timeout=30)
    response.raise_for_status()
    return response.text


def _dedupe_union(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_content: dict[tuple[str, str], dict[str, Any]] = {}
    for rec in records:
        title = re.sub(r"\W+", " ", rec.get("titulo", "").casefold()).strip()
        key = (title, rec.get("fecha_publicacion") or "")
        if key in by_content:
            prior = by_content[key]
            prior["urls_fuente"] = list(dict.fromkeys(prior.get("urls_fuente", [prior["url"]]) + [rec["url"]]))
            prior["adjuntos"] = list({x["url"]: x for x in prior.get("adjuntos", []) + rec.get("adjuntos", [])}.values())
        else:
            rec = dict(rec)
            rec["urls_fuente"] = [rec["url"]]
            by_content[key] = rec
    return list(by_content.values())


class MazcuerrasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or MUNICIPAL)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-mazcuerras/1.0")})
        records: list[dict[str, Any]] = []
        pages_visited = 0
        truncated = False
        try:
            # Simplifica first returns an ASP.NET cookie-detection meta redirect.
            # Following the provider link before making a session is needed to
            # reach the real board instead of its generic empty template.
            root = "https://sedemazcuerras.simplificacloud.com/"
            root_response = session.get(root, timeout=30)
            root_response.raise_for_status()
            pages_visited += 1
            meta = BeautifulSoup(root_response.text, "html.parser").select_one('meta[http-equiv="refresh"]')
            if meta and "url=" in meta.get("content", "").lower():
                target = re.split(r"url=", meta["content"], flags=re.I)[-1].strip().strip("'\" ")
                home_url = urljoin(root_response.url, target)
            else:
                home_url = root_response.url
            home_response = session.get(home_url, timeout=30)
            home_response.raise_for_status()
            pages_visited += 1
            board_link = BeautifulSoup(home_response.text, "html.parser").select_one('a[href*="enlacePortada=tablon"]')
            if board_link is None:
                raise ValueError("La sede no expone el enlace público Tablón de anuncios")
            public_board_url = urljoin(home_response.url, board_link["href"])
            response = session.get(public_board_url, timeout=30)
            response.raise_for_status()
            board_html = response.text
            pages_visited += 1
            electronic = parse_electronic_board(board_html, response.url)
            if not electronic and not re.search(r"no hay anuncios|sin anuncios|no se han encontrado", board_html, re.I):
                truncated = True
            for notice in electronic:
                try:
                    records.append(enrich_board_notice(session, notice))
                    pages_visited += 1
                except Exception:
                    records.append(notice)
                    truncated = True
        except Exception:
            # The municipal archives below are an official public alternative.
            truncated = True

        for section in ANNOUNCEMENT_ARCHIVES:
            archive_rows, pages, failed = _capture_archive(session, section)
            pages_visited += pages
            for notice in archive_rows:
                try:
                    records.append(enrich_municipal_notice(session, notice))
                    pages_visited += 1
                except Exception:
                    records.append(notice)
                    truncated = True
            truncated = truncated or failed

        return BoardResult(board_url=board_url, anuncios=_dedupe_union(records), clicks=max(0, pages_visited - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        url = f"{MUNICIPAL}/{PLANNING}/"
        rows, pages, truncated = _capture_archive(session, PLANNING)
        projects = []
        for row in rows:
            projects.append({
                "id": row["id"].replace("mazcuerras-", "mazcuerras-plan-", 1),
                "municipio": "Mazcuerras", "codigo_ine": "39041", "titulo": row["titulo"],
                "tipo": "planeamiento", "fecha": row["fecha_publicacion"],
                "fecha_publicacion": row["fecha_publicacion"], "url": row["url"],
                "inventory_url": url, "descripcion": row.get("descripcion"),
                "source": "ayuntamiento", "origen": "archivo_normas_subsidiarias",
                "publication_ready": False, "geometry_status": "No se verificó geometría asociada.",
            })
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in projects), encoding="utf-8")
        return {"status": "partial" if truncated else "ok", "rows": len(projects), "source": url, "pages": pages, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public register of granted licences"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
