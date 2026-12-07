"""Public notice capture for Arróniz's municipal website and Sedipualba board."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

MUNICIPAL_BOARD = "https://www.arroniz.org/es/ayuntamiento/tablon-de-anuncios.html"
SEDE_BOARD = "https://arroniz.sedipualba.es/tablondeanuncios/"
SEDE_ARCHIVE = "https://arroniz.sedipualba.es/tablondeanuncios/default.aspx?pub=false"
USER_AGENT = "homes-municipio-arroniz/1.0 (public notice capture)"
_DATE = re.compile(r"^(\d{1,2})\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)\s+(\d{4})$")
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso_dmy(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    match = _DATE.match(value.lower())
    if match and match.group(2) in _MONTHS:
        try:
            return datetime(int(match.group(3)), _MONTHS[match.group(2)], int(match.group(1))).date().isoformat()
        except ValueError:
            return None
    return None


def _stable_id(source: str, identity: str) -> str:
    return "arroniz-" + hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]


def parse_municipal_page(html: str, page_url: str = MUNICIPAL_BOARD) -> list[dict[str, Any]]:
    """Parse one official municipal-website archive page."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for anchor in soup.select("a.box-doc[href]"):
        title_box = anchor.select_one(".title-doc")
        if not title_box:
            continue
        date_node = title_box.select_one("span")
        date_text = date_node.get_text(" ", strip=True) if date_node else ""
        if date_node:
            date_node.extract()
        title = title_box.get_text(" ", strip=True)
        document_url = urljoin(page_url, anchor["href"])
        if urlparse(document_url).hostname != "www.arroniz.org" or not title:
            continue
        rows.append({
            "id": _stable_id("municipal-web", document_url),
            "origen_fuente": "ayuntamiento_arroniz_web",
            "url": document_url,
            "url_documento": document_url,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": _iso_dmy(date_text),
            "fecha_fuente": date_text or None,
            "adjuntos": [{"titulo": title, "url": document_url}],
        })
    return rows


def municipal_page_urls(html: str, current_url: str = MUNICIPAL_BOARD) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    urls = {current_url}
    for anchor in soup.select("a[href]"):
        url = urljoin(current_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname == "www.arroniz.org" and parsed.path == urlparse(MUNICIPAL_BOARD).path and re.search(r"(?:^|&)page=\d+", parsed.query):
            urls.add(url)
    # The website renders the unparameterized page and ?page=1 identically.
    urls = {u for u in urls if not re.search(r"[?&]page=1(?:&|$)", u)}
    return sorted(urls, key=lambda u: int((re.search(r"[?&]page=(\d+)", u) or [None, "0"])[1]))


def _date_range(text: str) -> tuple[str | None, str | None]:
    parts = [part.strip() for part in text.split("-")]
    if len(parts) != 2:
        return None, None
    return _iso_dmy(parts[0]), _iso_dmy(parts[1])


def parse_sede_page(html: str, page_url: str = SEDE_BOARD) -> tuple[list[dict[str, Any]], int | None]:
    """Parse a Sedipualba notice listing page; return rows and page count."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.select("table tr"):
        anchor = tr.select_one('a[href*="/tablondeanuncios/anuncio.aspx?id="]')
        if not anchor:
            continue
        match = re.search(r"[?&]id=(\d+)", anchor.get("href", ""))
        cells = tr.find_all("td", recursive=False)
        if not match or len(cells) < 3:
            continue
        date_text = cells[1].get_text(" ", strip=True)
        title = cells[2].get_text(" ", strip=True)
        start, end = _date_range(date_text)
        detail_url = urljoin(page_url, anchor["href"])
        rows.append({
            "id": _stable_id("sedipualba", match.group(1)),
            "origen_fuente": "sede_electronica_sedipualba",
            "url": detail_url,
            "url_listado": page_url,
            "documento_id": match.group(1),
            "titulo": title,
            "fecha_publicacion": start,
            "fecha_fin": end,
            "fecha_fuente": date_text or None,
            "categoria": None,
            "descripcion": None,
            "adjuntos": [],
        })
    select = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
    page_count = None
    if select:
        counts = [int(m.group(1)) for option in select.select("option") if (m := re.search(r"de\s+(\d+)", option.get_text(" ", strip=True), re.I))]
        page_count = max(counts) if counts else None
    return rows, page_count


def parse_sede_detail(html: str, row: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one("#leer") or soup
    title = content.select_one("h2")
    if title:
        row["titulo"] = title.get_text(" ", strip=True)
    code = content.select_one('[id$="lblCodigo"]')
    if code:
        row["expediente"] = code.get_text(" ", strip=True).replace("Código de anuncio:", "").strip()
    dates = content.select_one(".fechas-exposicion")
    if dates:
        row["exposicion"] = dates.get_text(" ", strip=True)
    paragraphs = [p.get_text(" ", strip=True) for p in content.select("#leer > div p, p") if p.get_text(" ", strip=True)]
    if paragraphs:
        row["descripcion"] = "\n".join(dict.fromkeys(paragraphs))
    attachments = []
    for box in content.select(".adjunto"):
        link = box.select_one('a[href*="documento.aspx"]')
        if not link:
            continue
        label = box.select_one(".adjunto-titulo")
        attachments.append({"titulo": label.get_text(" ", strip=True) if label else None,
                            "url": urljoin(SEDE_BOARD, link["href"])})
    row["adjuntos"] = attachments
    return row


class ArronizAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config or {}, base_url or "https://www.arroniz.org")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        pages = 0
        truncated = False
        by_id: dict[str, dict[str, Any]] = {}
        evidence = Path(self.config.get("evidence_dir", "")) if self.config.get("evidence_dir") else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)

        def get(url: str) -> str:
            last_error = None
            for attempt in range(3):
                try:
                    response = session.get(url, timeout=45)
                    response.raise_for_status()
                    return response.text
                except requests.RequestException as exc:
                    last_error = exc
                    if attempt < 2:
                        time.sleep(0.4 * (attempt + 1))
            raise last_error  # type: ignore[misc]

        def save_evidence(source: str, index: str, body: str) -> None:
            if evidence:
                (evidence / f"arroniz-{source}-{index}.html").write_text(body, encoding="utf-8")

        # Official municipal website archive, paginated with ?page=N.
        try:
            first = get(MUNICIPAL_BOARD)
            save_evidence("municipal", "page-1", first)
            page_urls = municipal_page_urls(first)
            if not page_urls:
                raise ValueError("El tablón municipal no expone páginas")
            for idx, url in enumerate(page_urls, 1):
                body = first if url == MUNICIPAL_BOARD else get(url)
                pages += 1
                save_evidence("municipal", f"page-{idx}", body)
                rows = parse_municipal_page(body, url)
                # The portal can repeat an item between offset pages while new
                # posts arrive. Keep traversing the finite advertised page set;
                # deduplication happens by stable notice ID below.
                if not rows:
                    truncated = True
                    break
                for row in rows:
                    by_id.setdefault(row["id"], row)
        except Exception:
            truncated = True

        # Sedipualba current board and its published-archive view. The archive is
        # paginated by ASP.NET ViewState; page changes use its public POST form.
        try:
            current_html = get(SEDE_BOARD)
            save_evidence("sede", "current", current_html)
            current_rows, _ = parse_sede_page(current_html, SEDE_BOARD)
            for row in current_rows:
                by_id.setdefault(row["id"], row)
            archive_html = get(SEDE_ARCHIVE)
            save_evidence("sede", "archive-page-1", archive_html)
            archive_rows, page_count = parse_sede_page(archive_html, SEDE_ARCHIVE)
            if page_count is None:
                raise ValueError("El archivo Sedipualba no informa su paginación")
            for row in archive_rows:
                by_id.setdefault(row["id"], row)
            pages += 2
            for page_index in range(1, page_count):
                soup = BeautifulSoup(archive_html, "html.parser")
                form = soup.find("form")
                if not form:
                    raise ValueError("No se encontró el formulario de paginación Sedipualba")
                data = {field.get("name"): field.get("value", "") for field in form.select('input[type="hidden"][name]')}
                data["__EVENTTARGET"] = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
                data["__EVENTARGUMENT"] = ""
                data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] = str(page_index)
                response = session.post(SEDE_ARCHIVE, data=data, timeout=35)
                response.raise_for_status()
                archive_html = response.text
                save_evidence("sede", f"archive-page-{page_index + 1}", archive_html)
                rows, new_count = parse_sede_page(archive_html, SEDE_ARCHIVE)
                pages += 1
                if new_count != page_count or not rows:
                    truncated = True
                    break
                for row in rows:
                    by_id.setdefault(row["id"], row)
        except Exception:
            truncated = True

        # Detail pages expose the official attachment links, announcement code,
        # and exposure period; failure to fetch any known notice is a gap.
        detail_rows = [r for r in by_id.values() if r["origen_fuente"] == "sede_electronica_sedipualba"]
        for idx, row in enumerate(detail_rows, 1):
            try:
                body = get(row["url"])
                save_evidence("sede-detail", row["documento_id"], body)
                parse_sede_detail(body, row)
                pages += 1
            except Exception:
                truncated = True

        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=pages, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
