"""La Parra: official notice boards and Extremadura's planning register."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


WEB_BASE = "https://laparra.es/"
LEGACY_BOARD = urljoin(WEB_BASE, "tablon.php")
BOP_LIST = urljoin(WEB_BASE, "bop.php")
PLANNING_REGISTER = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
USER_AGENT = "homes-municipio-la-parra/1.0"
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
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}


def _iso_dmy(value: str) -> str | None:
    match = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})\b", value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    if year < 100:
        year += 2000 if year < 70 else 1900
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _iso_spanish_long(value: str) -> str | None:
    match = re.search(r"\b(\d{1,2})\s+([A-Za-záéíóúñ]+)\s+(\d{4})\b", value, re.I)
    if not match:
        return None
    day, month_name, year = match.groups()
    month = MONTHS.get(month_name.lower())
    if not month:
        return None
    try:
        return date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def parse_legacy_board(page: str, board_url: str = LEGACY_BOARD) -> list[dict[str, Any]]:
    """Parse all notice links currently exposed by La Parra's municipal mirror."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for anchor in soup.select('a[href]'):
        href = anchor.get("href", "")
        if not re.search(r"(?:^|/)ver\.php\?pag=", href, re.I):
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        url = urljoin(board_url, href)
        page_id = re.search(r"[?&]pag=(\d+)", url)
        if not page_id:
            continue
        rows.append(
            {
                "id": f"laparra-web-tablon-{page_id.group(1)}",
                "fuente": "laparra_web_tablon",
                "url": url,
                "titulo": title,
                "fecha_publicacion": _iso_dmy(title),
            }
        )
    return rows


def enrich_legacy_notice(record: dict[str, Any], page: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    title = soup.select_one(".containerpopup h3, #agrandar h3")
    if title and title.get_text(" ", strip=True):
        record["titulo"] = title.get_text(" ", strip=True)
    published = _iso_spanish_long(text)
    if published:
        record["fecha_publicacion"] = published
    # Keep the municipal notice body available, excluding page navigation.
    content = soup.select_one(".containerpopup, #agrandar .containerpopup")
    if content:
        heading = content.find("h3")
        if heading:
            heading.decompose()
        description = re.sub(r"\s+", " ", content.get_text(" ", strip=True))
        description = re.sub(r"^Lunes\s+\d+\s+\w+\s+\d{4}\s*", "", description, flags=re.I)
        if description:
            record["descripcion"] = description
    return record


def parse_bop_list(page: str, list_url: str = BOP_LIST) -> list[dict[str, Any]]:
    """Parse the municipality's own BOP panel, not the general BOP search feed."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for anchor in soup.select('a[href*="dip-badajoz.es/bop/ventana_anuncio.php"]'):
        url = anchor.get("href", "").strip()
        if not url.startswith("https://www.dip-badajoz.es/bop/ventana_anuncio.php?"):
            continue
        label = anchor.get_text(" ", strip=True)
        parent = anchor.parent
        item_text = re.sub(r"\s+", " ", parent.get_text(" ", strip=True)) if parent else label
        notice = re.search(r"(\d{3,}/\d{4})", label)
        if not notice:
            notice = re.search(r"(\d{3,}/\d{4})", item_text)
        ident = notice.group(1).replace("/", "-") if notice else hashlib.sha1(url.encode()).hexdigest()[:16]
        title = re.sub(r"^\[\d+/\d+\]\s*", "", label).strip()
        if not title:
            title = re.sub(r"^\d{1,2}-\d{2}-\d{2}\s*", "", item_text).strip()
        rows.append(
            {
                "id": f"la-parra-bop-{ident}",
                "fuente": "bop_badajoz_municipal_mirror",
                "url": url,
                "titulo": title,
                "fecha_publicacion": _iso_dmy(item_text),
                "documento_id": notice.group(1) if notice else None,
                "categoria": "Administración Local · Ayuntamiento de La Parra",
            }
        )
    return rows


def enrich_bop_notice(record: dict[str, Any], page: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    # The official detail identifies the actual BOP heading/title and date.
    date_match = re.search(r"Anuncio\s+\d+/\d+\s+(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo),\s+\d{1,2}\s+de\s+[a-záéíóú]+\s+de\s+\d{4}", text, re.I)
    if date_match:
        iso = _iso_spanish_long(date_match.group(0))
        if iso:
            record["fecha_publicacion"] = iso
    article = soup.select_one("article.bloque_anuncio")
    if article:
        header = article.select_one(".cabecera_anuncio")
        body = article.select_one(".contenido_anuncio")
        if header:
            header_text = re.sub(r"\s+", " ", header.get_text(" ", strip=True))
            identifier = record.get("documento_id")
            if identifier:
                after_id = header_text.split(f"Anuncio {identifier}", 1)
                if len(after_id) > 1:
                    title = re.sub(r"^(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo),\s+\d+\s+de\s+\w+\s+de\s+\d{4}\s*", "", after_id[1], flags=re.I).strip(" -–")
                    if title:
                        record["titulo"] = title
            if "Administración Local" in header_text:
                record["categoria"] = "Administración Local"
        if body:
            description = re.sub(r"\s+", " ", body.get_text(" ", strip=True))
            if description:
                record["descripcion"] = description
    return record


def parse_planning_register(page: str, register_url: str = PLANNING_REGISTER) -> list[dict[str, Any]]:
    """Return La Parra entries from SITEX's official full registry table."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for tr in soup.select("tr"):
        cells = [re.sub(r"\s+", " ", cell.get_text(" ", strip=True)) for cell in tr.find_all("td", recursive=False)]
        if len(cells) < 5 or cells[3].strip().lower() not in {"parra, la", "la parra"}:
            continue
        link = tr.select_one('a[href*="ptofigura="]')
        if not link:
            continue
        url = urljoin(register_url, link["href"])
        record_number, registered, figure, _municipality, status = cells[:5]
        record_id = re.search(r"ptofigura=(\d+)", url)
        rows.append(
            {
                "id": f"sitex-la-parra-{record_id.group(1) if record_id else record_number}",
                "municipio": "La Parra",
                "titulo": figure,
                "tipo": "planeamiento_urbanistico",
                "fase": status,
                "fecha_registro": _iso_dmy(registered),
                "expediente": record_number,
                "url": url,
                "source": "sitex_juntaex",
                "origen": "registro_oficial_instrumentos_planeamiento",
            }
        )
    return rows


class LaParraAyuntamientoAdapter(AyuntamientoAdapter):
    """Official sources for La Parra, including all records exposed by each list."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": (config or {}).get("user_agent", USER_AGENT)})
        self.timeout = float((config or {}).get("timeout_s", 45))

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        return response.text

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union Gestiona, the municipal Diputación mirror, and La Parra's BOP panel."""
        gestiona = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
            user_agent=self.config.get("user_agent", USER_AGENT),
        )
        by_id: dict[str, dict[str, Any]] = {row["id"]: dict(row) for row in gestiona.anuncios}
        clicks = gestiona.clicks
        truncated = gestiona.truncated
        for record in list(by_id.values()):
            try:
                detail = self._get(record["url"])
                soup = BeautifulSoup(detail, "html.parser")
                attachments = []
                for embed in soup.select("iframe[src], embed[src], object[data]"):
                    href = embed.get("src") or embed.get("data")
                    if href:
                        attachments.append(
                            {
                                "titulo": embed.get("title") or "Documento adjunto",
                                "url": urljoin(record["url"], href),
                            }
                        )
                if attachments:
                    record["adjuntos"] = attachments
                clicks += 1
            except (requests.RequestException, OSError, KeyError):
                truncated = True
        for list_url, parser, enrich in (
            (LEGACY_BOARD, parse_legacy_board, enrich_legacy_notice),
            (BOP_LIST, parse_bop_list, enrich_bop_notice),
        ):
            try:
                page = self._get(list_url)
                if list_url == LEGACY_BOARD and "Tablón de Anuncios" not in page:
                    raise ValueError("La respuesta no corresponde al tablón municipal")
                if list_url == BOP_LIST and "Anuncios en el BOP" not in page:
                    raise ValueError("La respuesta no corresponde al índice BOP municipal")
                records = parser(page, list_url)
                # The municipal BOP page exposes a four-item recent panel with no
                # archive or pagination control; report that bounded coverage.
                if list_url == BOP_LIST and len(records) >= 4:
                    truncated = True
                for record in records:
                    clicks += 1
                    try:
                        detail = self._get(record["url"])
                    except (requests.RequestException, OSError):
                        truncated = True
                        continue
                    record = enrich(record, detail)
                    by_id.setdefault(record["id"], record)
            except (requests.RequestException, OSError, ValueError):
                truncated = True
        for record in by_id.values():
            record.setdefault("fuente_original", record.get("fuente"))
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    def _planning_rows(self) -> list[dict[str, Any]]:
        page = self._get(str(self.config.get("planning_register_url") or PLANNING_REGISTER))
        return parse_planning_register(page, str(self.config.get("planning_register_url") or PLANNING_REGISTER))

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_rows())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
