"""Read Minaya's public Sedipualb@ notice board and retired-notice archive."""
from __future__ import annotations

import re
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://minaya.sedipualba.es/tablondeanuncios/default.aspx"
ARCHIVE_URL = BOARD_URL + "?pub=false"
HOST = "minaya.sedipualba.es"
USER_AGENT = "homes-municipio-minaya/1.0"
PAGE_SELECTOR = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
PAGE_ID = "ctl00_ctl00_cphM_cph_ddlPaginaAnuncios"
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_SEAL = re.compile(r"Sello de tiempo\s*(\d{1,2}/\d{1,2}/\d{4})\s*(\d{1,2}:\d{2})?", re.I)
PLANNING_LAYER = "https://geoservicios.castillalamancha.es/arcgis/rest/services/Vector/Planeamiento_Municipal/MapServer/0"
PLANNING_QUERY = PLANNING_LAYER + "/query"
MINAYA_INE = "02048"


def _iso(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _official(url: str, base: str) -> str | None:
    target = urljoin(base, url)
    parsed = urlparse(target)
    if parsed.scheme != "https" or parsed.hostname != HOST:
        return None
    return target


def parse_listing(page: str, page_url: str) -> tuple[list[dict[str, Any]], int | None]:
    """Return all notice rows on a board page and its advertised page count."""
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.select_one("h2")
    if not heading or not any(x in heading.get_text(" ", strip=True).lower() for x in ("anuncios publicados", "histórico de anuncios retirados")):
        raise ValueError(f"Not a Minaya public notice listing: {page_url}")
    rows: dict[str, dict[str, Any]] = {}
    for row in soup.select("table.tabla.gridview tbody tr"):
        anchor = row.select_one('a[href*="/tablondeanuncios/anuncio.aspx"]')
        if not anchor:
            continue
        detail_url = _official(anchor.get("href", ""), page_url)
        match = re.search(r"[?&]id=(\d+)", detail_url or "")
        if not detail_url or not match:
            continue
        code = match.group(1)
        cells = row.find_all("td", recursive=False)
        title = anchor.select_one("img").get("alt", "").strip() if anchor.select_one("img") else ""
        if not title and len(cells) >= 3:
            title = cells[2].get_text(" ", strip=True)
        date_text = cells[1].get_text(" ", strip=True) if len(cells) >= 2 else ""
        dates = []
        for day, month, year in _DMY.findall(date_text):
            dates.append(_iso(f"{day}/{month}/{year}"))
        rec: dict[str, Any] = {
            "id": f"minaya-sedipualba-{code}",
            "fuente": "sedipualba_minaya",
            "sede": HOST,
            "documento_id": code,
            "codigo_anuncio": code,
            "url": detail_url,
            "url_listado": page_url,
            "titulo": title,
        }
        if dates and dates[0]:
            rec["fecha_publicacion"] = dates[0]
        if len(dates) > 1 and dates[1]:
            rec["fecha_fin"] = dates[1]
        rows[rec["id"]] = rec
    selector = soup.select_one(f"select#{PAGE_ID}")
    total = None
    if selector:
        for option in selector.select("option"):
            page_match = re.search(r"de\s+(\d+)", option.get_text(" ", strip=True), re.I)
            if page_match:
                total = int(page_match.group(1))
                break
    return list(rows.values()), total


def parse_detail(page: str, rec: dict[str, Any], page_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one("#leer")
    if content is None:
        raise ValueError(f"Announcement detail has no #leer content: {page_url}")
    heading = content.select_one("h2")
    if heading and heading.get_text(" ", strip=True):
        rec["titulo"] = heading.get_text(" ", strip=True)
    text = content.get_text(" ", strip=True)
    seal = _SEAL.search(text)
    if seal:
        rec["fecha_sello_publicacion"] = _iso(seal.group(1))
        if seal.group(2):
            rec["hora_sello_publicacion"] = seal.group(2)
    description = content.select_one('div[style*="background-color"]')
    if description:
        value = description.get_text(" ", strip=True)
        if value:
            rec["descripcion"] = value
    attachments: list[dict[str, str]] = []
    for block in content.select(".adjunto"):
        link = block.select_one('a[href*="documento.aspx"]')
        if not link:
            continue
        target = _official(link.get("href", ""), page_url)
        if not target:
            continue
        label = block.select_one(".adjunto-titulo")
        attachment = {"url": target}
        if label and label.get_text(" ", strip=True):
            attachment["titulo"] = label.get_text(" ", strip=True)
        attachments.append(attachment)
    if attachments:
        rec["adjuntos"] = attachments
    return rec


def parse_planning_features(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert official regional municipal-plan layer rows to project records."""
    if payload.get("error"):
        raise ValueError(f"Planning layer error: {payload['error']}")
    features = payload.get("features")
    if not isinstance(features, list) or not features:
        raise ValueError("The official planning layer returned no Minaya plan record")
    rows = []
    for feature in features:
        attrs = feature.get("attributes") or {}
        if str(attrs.get("COD_INE") or "") != MINAYA_INE:
            continue
        code = str(attrs.get("PLAN_") or "")
        name = str(attrs.get("NOM_PLAN") or "").strip()
        if not code or not name:
            raise ValueError("The Minaya planning layer record lacks its plan name or type")
        row: dict[str, Any] = {
            "id": f"minaya-plan-{MINAYA_INE}-{code.lower()}",
            "municipio": "Minaya",
            "codigo_ine": MINAYA_INE,
            "titulo": f"{name} de Minaya",
            "tipo": code,
            "fase": "instrumento municipal identificado en el SIU regional",
            "url": PLANNING_LAYER,
            "url_documento": str(attrs.get("DESCARGA") or ""),
            "source": "Junta de Comunidades de Castilla-La Mancha",
            "origen": "planeamiento_municipal_siu",
            "publication_ready": False,
            "geometry_status": "El polígono del SIU delimita el municipio; no se usa como geometría de un proyecto individual",
        }
        for field, output in (("FECHA_APRO", "fecha_aprob"), ("FECHA_ACTU", "fecha_actualizacion")):
            value = attrs.get(field)
            if value is not None:
                row[output] = datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc).date().isoformat()
        observation = str(attrs.get("OBSERVAC") or "").strip()
        if observation:
            row["descripcion"] = observation
        if not row["url_documento"].startswith("https://ficheroscomunes.castillalamancha.es/"):
            raise ValueError("Minaya planning package link is missing or unexpected")
        row["documentos"] = [{"titulo": name, "url": row["url_documento"]}]
        rows.append(row)
    if not rows:
        raise ValueError("The official planning layer returned no record for INE 02048")
    return rows


class MinayaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.minaya.es")

    def _page_request(self, session: requests.Session, url: str, page_index: int) -> str:
        current = session.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        current.raise_for_status()
        if page_index == 0:
            return current.text
        soup = BeautifulSoup(current.text, "html.parser")
        form = soup.select_one("form#aspnetForm")
        selector = soup.select_one(f"select#{PAGE_ID}")
        if not form or not selector or not selector.select_one(f'option[value="{page_index}"]'):
            raise ValueError(f"Archive page {page_index + 1} is not exposed by {url}")
        payload: dict[str, str] = {}
        for field in form.select('input[type="hidden"][name]'):
            payload[field["name"]] = field.get("value", "")
        for field in form.select("select[name]"):
            selected = field.select_one("option[selected]") or field.select_one("option")
            payload[field["name"]] = selected.get("value", "") if selected else ""
        payload["__EVENTTARGET"] = PAGE_SELECTOR
        payload["__EVENTARGUMENT"] = ""
        payload[PAGE_SELECTOR] = str(page_index)
        response = session.post(
            url,
            data=payload,
            timeout=30,
            headers={"User-Agent": USER_AGENT, "Referer": url},
        )
        response.raise_for_status()
        selected_page = BeautifulSoup(response.text, "html.parser").select_one(f"#{PAGE_ID} option[selected]")
        if not selected_page or selected_page.get("value") != str(page_index):
            raise ValueError(f"Sedipualb@ did not return archive page {page_index + 1}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        pages_seen = 0
        truncated = False
        listed: dict[str, dict[str, Any]] = {}
        listing_urls = [board_url, urljoin(board_url, "default.aspx?pub=false")]
        for source_url in listing_urls:
            page_index = 0
            advertised_pages = 1
            seen_pages: set[tuple[int, tuple[str, ...]]] = set()
            while page_index < advertised_pages:
                if page_index >= 100:
                    truncated = True
                    break
                try:
                    body = self._page_request(session, source_url, page_index)
                    pages_seen += 1
                    records, total = parse_listing(body, source_url)
                    if total is not None:
                        advertised_pages = total
                    page_key = (page_index, tuple(sorted(row["id"] for row in records)))
                    if page_key in seen_pages:
                        truncated = True
                        break
                    seen_pages.add(page_key)
                    if not records and page_index < advertised_pages:
                        truncated = True
                        break
                    for rec in records:
                        listed.setdefault(rec["id"], rec)
                except (requests.RequestException, ValueError) as exc:
                    if page_index == 0:
                        raise
                    truncated = True
                    break
                page_index += 1

        captured: dict[str, dict[str, Any]] = {}
        for rec in listed.values():
            try:
                response = session.get(rec["url"], timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                pages_seen += 1
                captured[rec["id"]] = parse_detail(response.text, rec, rec["url"])
            except (requests.RequestException, ValueError):
                truncated = True
                # Keep the complete list record even when its detail page fails.
                captured[rec["id"]] = rec
        return BoardResult(board_url=board_url, anuncios=list(captured.values()), clicks=pages_seen, truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning or licence feed"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            PLANNING_QUERY,
            params={
                "where": f"COD_INE='{MINAYA_INE}'",
                "outFields": "*",
                "returnGeometry": "false",
                "f": "json",
            },
            timeout=30,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        rows = parse_planning_features(response.json())
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_QUERY, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
