"""Public municipal notice views hosted by Diputación de Almería's Red Provincial."""
from __future__ import annotations

import hashlib
import re
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://www.dipalme.org"
ENTITY = "Ayuntamiento de Alhama de Almeria"
BOARD_URL = (BASE + "/Servicios/Tablon/Tablon.nsf/VporEntidadCategoria?OpenView"
             "&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Alhama+de+Almeria")
ARCHIVE_URL = (BASE + "/Servicios/Tablon/tablonarchivado.nsf/VporEntidadCategoria?OpenView"
               "&Count=5000&RestrictToCategory=Ayuntamiento+de+Alhama+de+Almeria")
PLAN_URL = ("https://www.alhamadealmeria.es/Servicios/cmsdipro/index.nsf/"
            "tablon_view_entidad_rol_categoria2.xsp?cat2=Planeamiento+Urban%C3%ADstico&p=AlhamadeAlmeria")
USER_AGENT = "homes-municipio-alhama-de-almeria/1.0 (public notice capture)"


def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True))


def parse_view(html: str, page_url: str, source: str = "actual") -> tuple[list[dict], str | None]:
    """Parse all notice links on a Domino view page and its next-page link."""
    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict] = []
    category = ""
    subcategory = ""
    for tr in soup.select("tr.domino-viewentry"):
        bold = tr.find("b")
        if bold:
            label = _text(bold)
            if label:
                # Top-level entries span the five view columns; subordinate
                # grouping rows have a nested first column and stay with it.
                first = tr.find("td", recursive=False)
                if first and first.get("colspan") == "5":
                    category, subcategory = label, ""
                else:
                    subcategory = label
        for a in tr.select('a[href*="OpenDocument"]'):
            title = _text(a)
            if not title:
                continue
            url = urljoin(page_url, a["href"])
            document_id = urlparse(url).path.rsplit("/", 1)[-1].split("?", 1)[0].lower()
            digest = hashlib.sha256(f"dipalme|{document_id}".encode()).hexdigest()[:24]
            rows.append({
                "id": f"alhama-dipalme-{digest}", "fuente": "dipalme_tablon_municipal",
                "documento_id": document_id, "url": url, "titulo": title,
                "categoria": category or None, "subcategoria": subcategory or None,
                "fecha_publicacion": None, "fecha_fin": None,
                "expediente": None, "descripcion": None, "procedimiento": None,
                "adjuntos": [], "archivo": source,
            })
    next_url = None
    for a in soup.select('a[href]'):
        if _text(a).lower() == "next":
            target = urljoin(page_url, a["href"])
            if "Start=" in target:
                next_url = target
            break
    return rows, next_url


def parse_document(html: str, page_url: str) -> dict:
    """Extract source metadata and attachment links from a public Domino notice."""
    soup = BeautifulSoup(html, "html.parser")
    text = _text(soup)
    title = _text(soup.title) if soup.title else ""
    dates = re.findall(r"Publicado:\s*(\d{1,2})/(\d{1,2})/(\d{4})", text, re.I)
    iso_dates = []
    for m, d, y in dates:
        try:
            iso_dates.append(f"{int(y):04d}-{int(m):02d}-{int(d):02d}")
        except ValueError:
            pass
    attachments = []
    filenames = []
    for a in soup.select('a[href]'):
        href = urljoin(page_url, a["href"])
        if urlparse(href).netloc == urlparse(BASE).netloc and "/anexos.nsf/" in href.lower():
            attachments.append(href)
            label = _text(a)
            if label and label.lower() != "[descargar]":
                filenames.append(label)
    body = _text(soup.body) if soup.body else text
    match = re.search(r"(?i)\b(?:expediente|expte\.?|n[uú]m(?:ero)?\.?\s+de\s+expediente)\s*[:nº°-]*\s*([A-Z0-9][A-Z0-9./_-]{2,})", body)
    expediente = match.group(1).rstrip(".,;:") if match else None
    return {"document_title": title or None, "document_text": body,
            "document_dates": sorted(set(iso_dates)), "adjuntos": sorted(set(attachments)),
            "files": sorted(set(filenames)), "expediente": expediente}


def parse_planning_page(html: str, page_url: str) -> list[dict]:
    rows, _ = parse_view(html, page_url, "planeamiento")
    return [{"id": row["id"], "municipio": "Alhama de Almería", "codigo_ine": "04011",
             "titulo": row["titulo"], "tipo": "documento de planeamiento", "url": row["url"],
             "inventory_url": page_url, "source": "ayuntamiento", "origen": "planeamiento_municipal",
             "publication_ready": False, "geometry_status": "unavailable"} for row in rows]


class AlhamaDeAlmeriaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.alhamadealmeria.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def read_anuncios(self, board_url: str) -> BoardResult:
        by_id: dict[str, dict] = {}
        pages = 0
        truncated = False
        visited: set[str] = set()
        # Live, entity-dedicated board, following Domino pagination links.
        url: str | None = board_url
        while url and pages < 100:
            if url in visited:
                truncated = True
                break
            visited.add(url)
            response = self.session.get(url, timeout=40)
            response.raise_for_status()
            if "Request Rejected" in response.text or "TSPD" in response.text[:1000]:
                truncated = True
                break
            records, next_url = parse_view(response.text, response.url, "actual")
            if not records and pages == 0:
                raise RuntimeError(f"El tablón no devolvió documentos: {response.url}")
            for row in records:
                by_id.setdefault(row["id"], row)
            pages += 1
            url = next_url
        if url:
            truncated = True
        # Individual public document pages expose publication dates, attachments,
        # and the notice body; add those fields without synthesizing metadata.
        def fetch_details(row):
            try:
                document = requests.get(row["url"], headers={"User-Agent": USER_AGENT}, timeout=40)
                document.raise_for_status()
                if "Request Rejected" in document.text or "TSPD" in document.text[:1000]:
                    return row["id"], None
                return row["id"], parse_document(document.text, document.url)
            except requests.RequestException:
                return row["id"], None

        with ThreadPoolExecutor(max_workers=12) as pool:
            for record_id, details in pool.map(fetch_details, by_id.values()):
                if details is None:
                    truncated = True
                    continue
                row = by_id[record_id]
                row["fecha_publicacion"] = details["document_dates"][0] if details["document_dates"] else None
                row["adjuntos"] = details["adjuntos"]
                row["archivos"] = details["files"]
                row["descripcion"] = details["document_text"] or None
                row["expediente"] = details["expediente"]
        # The provincial platform documents a municipal archive. Include it when
        # publicly reachable, and signal incomplete union if an archive page fails.
        archive = ARCHIVE_URL
        archive_pages = 0
        seen_archive: set[str] = set()
        while archive and archive_pages < 100:
            if archive in seen_archive:
                truncated = True
                break
            seen_archive.add(archive)
            try:
                response = self.session.get(archive, timeout=40)
                response.raise_for_status()
                if "Request Rejected" in response.text or "TSPD" in response.text[:1000]:
                    truncated = True
                    break
                records, next_archive = parse_view(response.text, response.url, "archivo")
                for row in records:
                    by_id.setdefault(row["id"], row)
                archive_pages += 1
                archive = next_archive
            except requests.RequestException:
                truncated = True
                break
        if archive:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=pages + archive_pages, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        # The public municipality board exposes planning decisions among its
        # categorized notices, including an explicit NNSS/PGOU record. Keep a
        # separate planning inventory from those named planning instruments.
        rows: list[dict] = []
        url: str | None = BOARD_URL
        seen: set[str] = set()
        pages = 0
        while url and pages < 100:
            if url in seen:
                url = None
                break
            seen.add(url)
            response = self.session.get(url, timeout=40)
            response.raise_for_status()
            page_rows, next_url = parse_view(response.text, response.url, "planeamiento")
            previous_count = len(rows)
            rows.extend(row for row in page_rows if re.search(
                r"(?i)\b(PGOU|NN\.?\s*SS|normas subsidiarias|planeamiento|urban[ií]stic|plan parcial|plan especial|estudio de detalle|proyecto de urbanizaci[oó]n)\b",
                row["titulo"]))
            pages += 1
            if len(rows) == previous_count and next_url == url:
                url = None
                break
            url = next_url
        if url:
            raise RuntimeError("Tope de páginas del inventario de planeamiento alcanzado")
        records = [{"id": row["id"], "municipio": "Alhama de Almería", "codigo_ine": "04011",
                    "titulo": row["titulo"], "tipo": "documento de planeamiento", "url": row["url"],
                    "inventory_url": BOARD_URL, "source": "ayuntamiento", "origen": "planeamiento_municipal",
                    "publication_ready": False, "geometry_status": "unavailable"} for row in rows]
        if not records:
            raise RuntimeError(f"No se encontraron elementos en el inventario oficial de planeamiento: {BOARD_URL}")
        out = Path(out_jsonl); out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"count": len(records), "written": len(records), "pages": pages,
                "publication_ready": False, "coverage": "named_instruments_in_official_municipal_board"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        out = Path(out_jsonl); out.parent.mkdir(parents=True, exist_ok=True); out.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
