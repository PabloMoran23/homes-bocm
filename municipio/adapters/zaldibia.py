"""Official Zaldibia notice lists on the Gipuzkoa municipal e-office."""
from __future__ import annotations

import hashlib
import re
import time
import unicodedata
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_HOME = "https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/home.do?De=CA078"
EXPOSURE_URL = "https://erakunde.egoitza.gipuzkoa.eus/?De=07815"
OPE_URL = "https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/078?idioma=es"
OPE_PATH = re.compile(r"/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/(\d+)/0/78/ver(?:\?.*)?$")
EMPTY_EXPOSURE = re.compile(
    r"no se han encontrado expedientes|ez da espedienterik aurkitu", re.I
)
EMPTY_OPE = re.compile(r"no hay ofertas|no existen convocatorias|ez dago deialdirik", re.I)
DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
MAX_LIST_PAGES = 30


def _clean(value: str) -> str:
    return " ".join(value.split())


def _iso(value: str | None) -> str | None:
    match = DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _stable_id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:20]
    return f"zaldibia-{source}-{digest}"


def parse_exposure(html: str, page_url: str = EXPOSURE_URL) -> list[dict[str, Any]]:
    """Parse all rows in the municipal public-exposure board page."""
    soup = BeautifulSoup(html, "html.parser")
    region = soup.select_one(".contenidoExpediente") or soup
    rows: dict[str, dict[str, Any]] = {}
    for row in region.select("tr"):
        links = row.select("a[href]")
        title = _clean(row.get_text(" ", strip=True))
        if not title:
            continue
        hrefs = [urljoin(page_url, a["href"]) for a in links]
        target = hrefs[0] if hrefs else page_url
        if urlparse(target).scheme not in {"http", "https"}:
            continue
        cells = row.select("td")
        table = row.find_parent("table")
        header_row = table.select_one("thead tr") if table else None
        if header_row is None and table:
            header_row = table.select_one("tr")
        headers = [_clean(cell.get_text(" ", strip=True)).lower() for cell in header_row.select("th,td")] if header_row else []
        values: dict[str, str] = {}
        for header, cell in zip(headers, cells):
            normalized = unicodedata.normalize("NFKD", header).encode("ascii", "ignore").decode().lower()
            value = _clean(cell.get_text(" ", strip=True))
            if not value:
                continue
            if any(word in normalized for word in ("expediente", "codigo", "referencia")):
                values["expediente"] = value
            elif any(word in normalized for word in ("categoria", "tipo de anuncio", "tipo de expediente")):
                values["categoria"] = value
            elif "procedimiento" in normalized:
                values["procedimiento"] = value
            elif "descripcion" in normalized or "asunto" in normalized:
                values["descripcion"] = value
            elif "publicacion" in normalized or "publicado" in normalized:
                values["fecha_publicacion"] = _iso(value) or value
            elif any(word in normalized for word in ("fin", "final", "hasta", "plazo")):
                values["fecha_fin"] = _iso(value) or value
        expediente = values.pop("expediente", "")
        identity = expediente or target + "|" + title
        records = {
            "id": _stable_id("exposicion", identity),
            "fuente": "gipuzkoa_exposicion_municipal",
            "sede": "erakunde.egoitza.gipuzkoa.eus",
            "documento_id": expediente or None,
            "url": target,
            "url_tablero": page_url,
            "titulo": title,
            "expediente": expediente or None,
            "categoria": values.pop("categoria", "Exposición pública"),
            "adjuntos": [{"titulo": _clean(a.get_text(" ", strip=True)), "url": href}
                          for a, href in zip(links[1:], hrefs[1:])],
            **values,
        }
        rows[records["id"]] = records
    if rows:
        return list(rows.values())
    # This official message explicitly confirms that the public-exposure list is empty.
    if EMPTY_EXPOSURE.search(region.get_text(" ", strip=True)):
        return []
    raise ValueError(f"No se reconoce el listado oficial de exposición pública: {page_url}")


def _ope_links(html: str, page_url: str) -> tuple[list[tuple[str, str]], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    links: dict[str, tuple[str, str]] = {}
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        match = OPE_PATH.search(urlparse(target).path)
        title = _clean(anchor.get_text(" ", strip=True))
        if match and title:
            links[target.split("?", 1)[0]] = (title, match.group(1))
    next_url = None
    for anchor in soup.select("a[href]"):
        label = _clean(anchor.get_text(" ", strip=True)).lower()
        rel = " ".join(anchor.get("rel", [])).lower()
        aria = str(anchor.get("aria-label", "")).lower()
        if label in {"siguiente", "next", "hurrengoa", "»", "›"} or "next" in rel or "siguiente" in aria or "hurrengoa" in aria:
            candidate = urljoin(page_url, anchor["href"])
            if urlparse(candidate).netloc == urlparse(OPE_URL).netloc:
                next_url = candidate
                break
    return list(links.values()), next_url


def parse_ope_detail(html: str, url: str, title_hint: str, offer_id: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    text = _clean(soup.get_text(" ", strip=True))
    expediente_match = re.search(r"Expediente\s+([A-Z0-9/.-]+)", text, re.I)
    title_match = re.search(r"Convocatoria\s+(.+?)\s+Información\b", text, re.I)
    title = _clean(title_match.group(1)) if title_match else title_hint
    inscription_match = re.search(
        r"Periodo de inscripción\s*(\d{1,2}/\d{1,2}/\d{4})\s*[-–]\s*(\d{1,2}/\d{1,2}/\d{4})",
        text, re.I,
    )
    inscription_start = _iso(inscription_match.group(1)) if inscription_match else None
    inscription_end = _iso(inscription_match.group(2)) if inscription_match else None
    gazette_match = re.search(r"Boletín Oficial de Gipuzkoa\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    attachments = []
    for anchor in soup.select("a[href]"):
        target = urljoin(url, anchor["href"])
        path = urlparse(target).path.lower()
        label = _clean(anchor.get_text(" ", strip=True))
        if (urlparse(target).scheme in {"http", "https"}
                and (re.search(r"\.(?:pdf|docx?|odt|zip)$", path)
                     or "boletín oficial de gipuzkoa" in label.lower())):
            attachments.append({"titulo": label, "url": target})
    source_id = offer_id
    dates = ""
    if inscription_start or inscription_end:
        dates = f"Periodo de inscripción: {inscription_start or ''}–{inscription_end or ''}."
    return {
        "id": _stable_id("ope", source_id),
        "fuente": "gipuzkoa_ope_municipal",
        "sede": "erakunde.egoitza.gipuzkoa.eus",
        "documento_id": source_id,
        "url": url,
        "url_tablero": OPE_URL,
        "titulo": title,
        "expediente": expediente_match.group(1) if expediente_match else None,
        "categoria": "Ofertas de empleo público",
        "fecha_publicacion": _iso(gazette_match.group(1)) if gazette_match else None,
        "periodo_inscripcion_inicio": inscription_start,
        "periodo_inscripcion_fin": inscription_end,
        "descripcion": dates or None,
        "adjuntos": attachments,
    }


class ZaldibiaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BOARD_HOME)

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[str], str] | None = None,
        max_pages: int = MAX_LIST_PAGES,
        delay_s: float = 0.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> BoardResult:
        """Return the deduplicated union of exposure notices and municipal OPEs."""
        if fetch is None:
            session = requests.Session()
            session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-zaldibia/1.0")})
            # The municipal mirror establishes the public session needed by its board.
            response = session.get(BOARD_HOME, timeout=30)
            response.raise_for_status()

            def fetch(url: str) -> str:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname not in {"erakunde.egoitza.gipuzkoa.eus", "udal.egoitza.gipuzkoa.eus"}:
                    raise ValueError(f"Unexpected official portal redirect: {response.url}")
                return response.text

        truncated = False
        pages = 0
        records: dict[str, dict[str, Any]] = {}

        try:
            exposure_html = fetch(board_url)
            pages += 1
            for record in parse_exposure(exposure_html, board_url):
                records[record["id"]] = record
        except Exception:
            truncated = True

        page_url: str | None = OPE_URL
        seen_pages: set[str] = set()
        detail_pages: list[tuple[str, str, str]] = []
        ope_pages = 0
        while page_url and ope_pages < max_pages:
            canonical_page = page_url
            if canonical_page in seen_pages:
                truncated = True
                break
            seen_pages.add(canonical_page)
            try:
                if delay_s:
                    sleep(delay_s)
                page_html = fetch(canonical_page)
                pages += 1
                ope_pages += 1
                links, next_url = _ope_links(page_html, canonical_page)
                if not links and not next_url:
                    if EMPTY_OPE.search(BeautifulSoup(page_html, "html.parser").get_text(" ", strip=True)):
                        page_url = None
                        break
                    raise ValueError(f"No se reconoce la lista de OPE municipal: {canonical_page}")
                for title, offer_id in links:
                    detail_url = urljoin(canonical_page, f"/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/{offer_id}/0/78/ver")
                    detail_pages.append((detail_url, title, offer_id))
                page_url = next_url
            except Exception:
                truncated = True
                break
        if page_url:
            truncated = True

        for detail_url, title, offer_id in detail_pages:
            try:
                if delay_s:
                    sleep(delay_s)
                detail_html = fetch(detail_url)
                pages += 1
                record = parse_ope_detail(detail_html, detail_url, title, offer_id)
                records[record["id"]] = record
            except Exception:
                # The offer title and official detail URL still give a usable notice.
                record = parse_ope_detail("", detail_url, title, offer_id)
                records[record["id"]] = record
                truncated = True

        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified reliable municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
