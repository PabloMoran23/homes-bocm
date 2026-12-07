"""Caminomorisco official notice board and SITEX planning record."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITEX_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/36325"
SITEX_HOST = "sitex.juntaex.es"
USER_AGENT = "homes-municipio-caminomorisco/1.0"
BANDOMOVIL_ROOT = "https://bandomovil.com"
BANDOMOVIL_LIST = "https://bandomovil.com/web.php?municipio=caminomorisco&pag={page}"
MAX_BANDOMOVIL_PAGES = 100
SPANISH_MONTHS = {
    month: number
    for number, month in enumerate(
        ("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre").split(), 1
    )
}


def _iso_date(value: str) -> str | None:
    match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", value)
    if not match:
        return None
    try:
        day, month, year = (int(part) for part in match.groups())
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _bandomovil_date(value: str) -> str | None:
    match = re.search(r"\b(\d{1,2})-([A-Za-zÁÉÍÓÚáéíóú]+)-(\d{4})\b", value)
    if not match:
        return None
    day, month, year = match.groups()
    try:
        return date(int(year), SPANISH_MONTHS[month.casefold()], int(day)).isoformat()
    except (ValueError, KeyError):
        return None


def parse_bandomovil_page(page_html: str, page_number: int) -> list[dict[str, Any]]:
    """Parse all municipal posts exposed on one public Bando Móvil archive page."""
    soup = BeautifulSoup(page_html, "html.parser")
    listing = soup.select_one("ul.post-list")
    if listing is None:
        raise ValueError(f"Bando Móvil page {page_number} no longer contains its public post list")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in listing.select('a[href^="/caminomorisco/"]'):
        match = re.fullmatch(r"/caminomorisco/(\d+)/(\d+)", anchor.get("href", ""))
        card = anchor.select_one(".post")
        if not match or card is None:
            continue
        post_id, _listed_page = match.groups()
        title_node = card.select_one(".post-category h3")
        date_node = card.select_one(".post-publication")
        category_node = card.select_one(".badge")
        description_node = card.select_one(".comunicadobody")
        title = title_node.get_text(" ", strip=True) if title_node else ""
        date_text = date_node.get_text(" ", strip=True) if date_node else ""
        description = description_node.get_text(" ", strip=True) if description_node else ""
        # A few older archive cards have no heading. Retain the published body
        # as the title instead of dropping those notices or inventing one.
        if not title:
            title = description
        if not title:
            continue
        attachments: dict[str, dict[str, str]] = {}
        if description_node:
            for link in description_node.select("a[href]"):
                href = urljoin(BANDOMOVIL_ROOT, link.get("href", ""))
                if urlparse(href).hostname != "bandomovil.com" or urlparse(href).path in ("", "/"):
                    continue
                attachments.setdefault(href, {"titulo": link.get_text(" ", strip=True) or "Adjunto", "url": href})
            for image in description_node.select("img[src]"):
                href = urljoin(BANDOMOVIL_ROOT, image["src"])
                if urlparse(href).hostname == "bandomovil.com":
                    attachments.setdefault(href, {"titulo": image.get("alt") or "Adjunto", "url": href})
        detail_url = f"{BANDOMOVIL_ROOT}/caminomorisco/{post_id}/0"
        rows[post_id] = {
            "id": f"bandomovil-caminomorisco-{post_id}",
            "fuente_original": "bandomovil",
            "documento_id": post_id,
            "url": detail_url,
            "url_listado": BANDOMOVIL_LIST.format(page=page_number),
            "titulo": title,
            "fecha_publicacion": _bandomovil_date(date_text),
            "fecha_origen": date_text,
            "categoria": category_node.get_text(" ", strip=True) if category_node else None,
            "descripcion": description,
            "adjuntos": list(attachments.values()),
        }
    return list(rows.values())


def parse_planning_record(page: str, source_url: str = SITEX_URL) -> dict[str, Any]:
    """Parse SITEX's public record for the currently valid municipal instrument."""
    soup = BeautifulSoup(page, "html.parser")
    values: dict[str, str] = {}
    for row in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.select("th, td")]
        if len(cells) >= 2:
            values[cells[0].strip().rstrip(":")] = cells[1].strip()
    text = soup.get_text(" ", strip=True)
    title_match = re.search(
        r"(PROYECTO DE DELIMITACI[ÓO]N DE SUELO URBANO\s*:\s*PEDAN[IÍ]A DE CAMINOMORISCO)",
        text,
        re.I,
    )
    title = title_match.group(1).strip() if title_match else ""
    status = values.get("Estado", "")
    area = values.get("Ámbito territorial", "")
    if not title or "caminomorisco" not in area.casefold() or status.casefold() != "vigente":
        raise ValueError("SITEX no presenta la ficha vigente verificada de Caminomorisco")
    parsed_url = urljoin(source_url, source_url)
    docs = []
    for anchor in soup.select("a[href]"):
        href = urljoin(source_url, anchor["href"])
        label = anchor.get("download", "")
        if label:
            label = label.removeprefix("Descargar ")
        label = label or anchor.get_text(" ", strip=True)
        row = anchor.find_parent("tr")
        if not label and row is not None:
            label = row.get_text(" ", strip=True)
        if (
            urlparse_host(href) == SITEX_HOST
            and re.fullmatch(r"/SITEX/ptofiguras/downloaddocumento/\d+", urlparse(href).path)
        ):
            docs.append({"titulo": label or "Documento de planeamiento", "url": href})
    if len(docs) < 2:
        raise ValueError("SITEX ya no expone las memorias del expediente de Caminomorisco")
    approval = _iso_date(text[text.find("Fecha AD") : text.find("Fecha de depósito")])
    publication_start = text.find("Fecha de publicación AD")
    publication_end = text.find("Diario de publicación AD")
    publication = _iso_date(text[publication_start:publication_end]) if publication_start >= 0 else None
    return {
        "id": "caminomorisco-sitex-36325",
        "municipio": "Caminomorisco",
        "codigo_ine": "10041",
        "titulo": title,
        "tipo": "planeamiento_vigente",
        "estado": status,
        "referencia": values.get("Referencia", "PDSU"),
        "fecha_aprob": approval,
        "fecha_publicacion": publication,
        "url": parsed_url,
        "source": "sitex_juntaex",
        "origen": "registro_oficial_planeamiento_vigente",
        "documentos": docs,
        "publication_ready": False,
        "geometry_status": "SITEX record does not expose verified project geometry",
        "lat": None,
        "lon": None,
        "geometry": None,
    }


def urlparse_host(url: str) -> str:
    from urllib.parse import urlparse

    return (urlparse(url).hostname or "").lower()


class CaminomoriscoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://caminomorisco.sedelectronica.es")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SITEX_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(SITEX_URL, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse_host(response.url) != SITEX_HOST:
            raise ValueError("Unexpected SITEX redirect")
        return self._write(Path(out_jsonl), [parse_planning_record(response.text, response.url)])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write(Path(out_jsonl), [])
        result.update({"status": "disabled", "reason": "No verified public licence register"})
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the shared Gestiona board with the seat-linked Bando Móvil archive."""
        board_result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        combined: dict[str, dict[str, Any]] = {}
        for row in board_result.anuncios:
            combined[row["id"]] = {**row, "fuente_original": "gestiona"}
        gestiona_by_title_date: dict[tuple[str, str | None], str] = {}
        for record_id, row in combined.items():
            gestiona_by_title_date[(" ".join(str(row.get("titulo") or "").casefold().split()), row.get("fecha_publicacion"))] = record_id

        pages = 0
        truncated = board_result.truncated
        session = requests.Session()
        headers = {"User-Agent": USER_AGENT}
        for page_number in range(1, MAX_BANDOMOVIL_PAGES + 1):
            try:
                response = session.get(BANDOMOVIL_LIST.format(page=page_number), timeout=30, headers=headers)
                response.raise_for_status()
                if urlparse(response.url).hostname != "bandomovil.com":
                    raise ValueError("Unexpected Bando Móvil redirect")
                rows = parse_bandomovil_page(response.text, page_number)
            except (requests.RequestException, ValueError):
                truncated = True
                break
            pages += 1
            if not rows:
                break
            for row in rows:
                key = (" ".join(str(row.get("titulo") or "").casefold().split()), row.get("fecha_publicacion"))
                duplicate_id = gestiona_by_title_date.get(key) if key[0] and key[1] else None
                if duplicate_id:
                    current = combined[duplicate_id]
                    current.setdefault("fuentes_adicionales", []).append("bandomovil")
                    current.setdefault("urls_mirror", []).append(row["url"])
                    if row.get("adjuntos"):
                        current.setdefault("adjuntos", []).extend(row["adjuntos"])
                    continue
                combined[row["id"]] = row
        else:
            # The last allowed page was nonempty, so the archive may continue.
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(combined.values()),
            # BoardResult.clicks counts pagination advances after the first page.
            clicks=board_result.clicks + max(0, pages - 1),
            truncated=truncated,
        )
