"""Official Villalobón notice mirrors and regional planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BASE = "https://villalobon.es"
PLAU = "https://servicios.jcyl.es/PlanPublica"
PLAU_LIST = PLAU + "/lplanes.plau?municipio=3421780001701"
USER_AGENT = "homes-municipio-villalobon/1.0"
NOTICE_FEEDS = {
    "urbanismo_documentacion": (BASE + "/ayuntamiento/urbanismo/?g=10&st=0", "Documentación informativa"),
    "urbanismo_tramitacion": (BASE + "/ayuntamiento/urbanismo/?g=10&st=1", "Planeamiento en tramitación: periodo de información pública"),
    "urbanismo_cerrado": (BASE + "/ayuntamiento/urbanismo/?g=10&st=2", "Cerrado"),
    "uso_suelo": (BASE + "/ayuntamiento/urbanismo/?g=20", "Licencias y otros actos de intervención en el uso del suelo"),
}
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}
DATE_PATTERNS = (
    re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b"),
    re.compile(r"\b(\d{1,2})\s+([a-záéíóú]+),?\s+(\d{4})\b", re.I),
)


def _iso_date(text: str) -> str | None:
    for pattern in DATE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        try:
            if pattern is DATE_PATTERNS[0]:
                day, month, year = (int(x) for x in match.groups())
            else:
                day, month_name, year = match.groups()
                month = MONTHS.get(month_name.casefold())
                if month is None:
                    continue
                day, year = int(day), int(year)
            return date(year, month, day).isoformat()
        except ValueError:
            continue
    return None


def parse_mirror_list(page: str, feed_url: str, category: str) -> list[dict]:
    """Parse all linked records exposed by one official municipal archive list."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("div.section a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(feed_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname != "villalobon.es" or not parsed.path.startswith("/urbanismo/"):
            continue
        if not title:
            continue
        card = anchor.find_parent(class_="post_excerpt") or anchor.find_parent(class_="post_title") or anchor
        if card.name == "div" and "post_title" in (card.get("class") or []):
            card = card.parent
        card_text = card.get_text(" ", strip=True)
        identity = hashlib.sha256(target.encode("utf-8")).hexdigest()[:20]
        records.setdefault(identity, {
            "id": f"villalobon-web-{identity}",
            "fuente": "web_municipal_urbanismo",
            "fuente_original": "archivo municipal de urbanismo",
            "sede": "villalobon.es",
            "url": target,
            "url_fuente": feed_url,
            "titulo": title,
            "categoria": category,
            "descripcion": card_text,
            "fecha_publicacion": _iso_date(card_text),
        })
        state_match = re.search(r"Estado\s*:\s*(.*?)\s+Fecha\s+de\s+publicaci[oó]n\s*:", card_text, re.I)
        if state_match:
            records[identity]["estado"] = state_match.group(1).strip()
        end_match = re.search(r"Fecha\s+l[ií]mite\s+exposici[oó]n\s*:\s*([^|]+?)(?:\s+Estado\s*:|$)", card_text, re.I)
        if end_match:
            end_date = _iso_date(end_match.group(1))
            if end_date:
                records[identity]["fecha_fin"] = end_date
    return list(records.values())


def parse_notice_detail(page: str, record: dict, detail_url: str) -> dict:
    """Add only explicit dates, body text and linked documents from a notice page."""
    soup = BeautifulSoup(page, "html.parser")
    result = dict(record)
    time_tag = soup.select_one("time[datetime]")
    explicit_date = time_tag.get("datetime", "") if time_tag else ""
    if explicit_date and re.fullmatch(r"\d{4}-\d{2}-\d{2}", explicit_date):
        result["fecha_publicacion"] = explicit_date
    elif not result.get("fecha_publicacion"):
        parsed_date = _iso_date(soup.get_text(" ", strip=True))
        if parsed_date:
            result["fecha_publicacion"] = parsed_date
    content = soup.select_one(".entry-content") or soup.select_one("article")
    if content:
        result["descripcion"] = content.get_text(" ", strip=True)
        files = []
        for anchor in content.select("a[href]"):
            href = urljoin(detail_url, anchor["href"])
            if urlparse(href).hostname == "villalobon.es" and re.search(r"\.(pdf|docx?|xlsx?|zip|jpg|jpeg|png)(?:$|[?#])", href, re.I):
                files.append({"titulo": anchor.get_text(" ", strip=True) or href.rsplit("/", 1)[-1], "url": href})
        if files:
            result["adjuntos"] = files
    return result


def parse_plau_page(page: str) -> tuple[list[dict], int, list[int]]:
    """Parse one PLAU page and return records, total and exposed offsets."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("#results table") or soup.select_one("table.cuadroAplicacion")
    if not table:
        raise ValueError("La respuesta PLAU no contiene tabla de documentos")
    records = []
    for row in table.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
        if len(cells) < 5:
            continue
        file_link = row.select_one('a[href*="ldoc_files.do"]')
        doc_id = ""
        if file_link:
            match = re.search(r"cDocId=(\d+)", file_link.get("href", ""))
            doc_id = match.group(1) if match else ""
        instrument = " ".join(cells[:2])
        publication, agreement, title = cells[2:5]
        if not title:
            continue
        stable = doc_id or hashlib.sha256(f"{instrument}|{publication}|{title}".encode()).hexdigest()[:20]
        record = {
            "id": f"villalobon-plau-{stable}",
            "municipio": "Villalobón",
            "codigo_ine": "34217",
            "titulo": title,
            "tipo": "planeamiento urbanístico",
            "instrumento": instrument,
            "url": re.sub(r";jsessionid=[^?/#]+", "", urljoin(PLAU_LIST, file_link["href"])) if file_link else PLAU_LIST,
            "inventory_url": PLAU_LIST,
            "source": "Junta de Castilla y León PLAU",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        if publication:
            parsed_date = _iso_date(publication)
            if parsed_date:
                record["fecha_publicacion"] = parsed_date
        if agreement:
            parsed_date = _iso_date(agreement)
            if parsed_date:
                record["fecha_acuerdo"] = parsed_date
        records.append(record)
    text = soup.get_text(" ", strip=True)
    total_match = re.search(r"Mostrando resultados\s+\d+\s*-\s*(\d+)\s+de\s+(\d+)", text, re.I)
    total = int(total_match.group(2)) if total_match else len(records)
    offsets = sorted({int(x) for x in re.findall(r"pager\.offset=(\d+)", str(soup))})
    return records, total, offsets


class VillalobonAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=40)
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict] = {}
        truncated = False
        clicks = 0
        # Gestiona's own confirmed empty state is valid; failures mark the union partial.
        try:
            board = read_board(board_url, delay_s=0)
            clicks += board.clicks
            truncated = truncated or board.truncated
            records.update((row["id"], row) for row in board.anuncios)
        except Exception:
            truncated = True

        for feed_url, category in NOTICE_FEEDS.values():
            try:
                page = self._get(feed_url)
                clicks += 1
                rows = parse_mirror_list(page, feed_url, category)
                for row in rows:
                    try:
                        detail = self._get(row["url"])
                        clicks += 1
                        row = parse_notice_detail(detail, row, row["url"])
                    except Exception:
                        truncated = True
                    records.setdefault(row["id"], row)
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    def _projects(self, out_jsonl: Path) -> dict:
        first = self._get(PLAU_LIST)
        rows, total, offsets = parse_plau_page(first)
        all_rows = {row["id"]: row for row in rows}
        for offset in offsets:
            if offset <= 0:
                continue
            url = (PLAU + "/searchVPubDocMuniPlau.do?pager.size=15&pager.reload=no&municipio=217&provincia=34"
                   f"&bInfoPublica=N&urlResults=searchVPubDocMuniPlau.do&pager.sortname=fPublicacion"
                   f"&pager.sortindex=-3&pager.offset={offset}")
            page_rows, _, _ = parse_plau_page(self._get(url))
            all_rows.update((row["id"], row) for row in page_rows)
        if len(all_rows) < total:
            raise ValueError(f"PLAU incompleto: capturados {len(all_rows)} de {total} documentos")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in all_rows.values()), encoding="utf-8")
        return {"count": len(all_rows), "written": len(all_rows), "publication_ready": False, "coverage": "municipal_plau_inventory"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._projects(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se ha verificado un registro público completo de licencias"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
