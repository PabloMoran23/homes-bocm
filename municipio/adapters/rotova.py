"""Reader for Ròtova's official Sedipualba announcement board."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://rotova.sede.dival.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
HOST = "rotova.sede.dival.es"
PAGE_FIELD = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
EVENT_TARGET = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(day: str, month: str, year: str) -> str:
    return datetime(int(year), int(month), int(day)).date().isoformat()


def _rows(page: str, source_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    panel = soup.select_one("#ctl00_ctl00_cphM_cph_pnlAnuncios")
    if panel is None:
        raise ValueError(f"No se encuentra el listado de anuncios en {source_url}")
    rows: list[dict[str, Any]] = []
    for row in panel.select("tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            image = link.select_one("img[alt]")
            title = image.get("alt", "").strip() if image else ""
        href = urljoin(source_url, link["href"])
        parsed = urlparse(href)
        if parsed.hostname != HOST or not parsed.path.endswith("/anuncio.aspx"):
            continue
        match = re.search(r"(?:^|&)id=(\d+)(?:&|$)", parsed.query)
        if not title or not match:
            continue
        rec: dict[str, Any] = {
            "id": f"sedipualba-rotova-{match.group(1)}",
            "fuente": "sedipualba",
            "documento_id": match.group(1),
            "url": href,
            "titulo": title,
            "fuente_url": source_url,
        }
        date_text = row.get_text(" ", strip=True)
        dates = DATE_RANGE.search(date_text)
        if dates:
            try:
                rec["fecha_publicacion"] = _iso(*dates.groups()[:3])
                rec["fecha_fin"] = _iso(*dates.groups()[3:])
            except ValueError:
                pass
        rows.append(rec)
    return rows


def _page_options(page: str) -> list[str]:
    soup = BeautifulSoup(page, "html.parser")
    selector = soup.select_one(f'select[name="{PAGE_FIELD}"]')
    return [option.get("value", "") for option in selector.select("option")] if selector else []


def _post_data(page: str, page_number: str) -> dict[str, str]:
    soup = BeautifulSoup(page, "html.parser")
    data = {
        node.get("name"): node.get("value", "")
        for node in soup.select('input[type="hidden"][name]')
    }
    data.update({PAGE_FIELD: page_number, "__EVENTTARGET": EVENT_TARGET, "__EVENTARGUMENT": ""})
    return data


def _details(session: requests.Session, rec: dict[str, Any], detail_text: Callable[[str], str] | None = None) -> dict[str, Any]:
    if detail_text:
        markup = detail_text(rec["url"])
    else:
        response = session.get(rec["url"], timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname != HOST:
            raise ValueError("Redirección fuera de la sede oficial")
        markup = response.text
    soup = BeautifulSoup(markup, "html.parser")
    content = soup.select_one("#leer")
    if content is None:
        raise ValueError(f"Detalle sin contenido: {rec['url']}")
    heading = content.select_one("h2")
    if heading:
        rec["titulo"] = heading.get_text(" ", strip=True)
    exposure = content.select_one(".fechas-exposicion")
    if exposure:
        match = DATE_RANGE.search(exposure.get_text(" ", strip=True))
        if match:
            try:
                rec["fecha_publicacion"] = _iso(*match.groups()[:3])
                rec["fecha_fin"] = _iso(*match.groups()[3:])
            except ValueError:
                pass
    desc = content.select_one("div[style*='background-color']")
    description = desc.get_text(" ", strip=True) if desc else ""
    if description:
        rec["descripcion"] = description
    attachments = []
    for item in content.select(".adjunto"):
        link = item.select_one('a[href]')
        label = item.select_one(".adjunto-titulo")
        if link:
            attachments.append({
                "titulo": label.get_text(" ", strip=True) if label else "",
                "url": urljoin(rec["url"], link["href"]),
            })
    if attachments:
        rec["adjuntos"] = attachments
    code = content.select_one("[id$='_lblCodigo']")
    if code:
        rec["codigo_anuncio"] = code.get_text(" ", strip=True).replace("Código de anuncio:", "").strip()
    return rec


def read_rotova_board(
    *, session: requests.Session | None = None,
    get_text: Callable[[str], str] | None = None,
    post_text: Callable[[str, dict[str, str]], str] | None = None,
    detail_text: Callable[[str], str] | None = None,
    max_pages: int = 100,
) -> BoardResult:
    """Read current and archived public notices, including each detail page."""
    http = session or requests.Session()
    headers = {"User-Agent": "homes-municipio-rotova/1.0"}

    def get(url: str) -> str:
        if get_text:
            return get_text(url)
        response = http.get(url, timeout=30, headers=headers)
        response.raise_for_status()
        if urlparse(response.url).hostname != HOST:
            raise ValueError("Redirección fuera de la sede oficial")
        return response.text

    def post(url: str, data: dict[str, str]) -> str:
        if post_text:
            return post_text(url, data)
        response = http.post(url, data=data, timeout=30, headers=headers)
        response.raise_for_status()
        if urlparse(response.url).hostname != HOST:
            raise ValueError("Redirección fuera de la sede oficial")
        return response.text

    found: dict[str, dict[str, Any]] = {}
    truncated = False
    pages_visited = 0
    for list_url in (BOARD, ARCHIVE):
        try:
            page = get(list_url)
            pages_visited += 1
            for rec in _rows(page, list_url):
                found.setdefault(rec["id"], rec)
            if list_url == ARCHIVE:
                options = _page_options(page)
                if not options:
                    truncated = True
                for page_number in options[1:max_pages]:
                    try:
                        page = post(list_url, _post_data(page, page_number))
                        pages_visited += 1
                        for rec in _rows(page, list_url):
                            found.setdefault(rec["id"], rec)
                    except Exception:
                        truncated = True
                        break
                if len(options) > max_pages:
                    truncated = True
        except Exception:
            truncated = True

    for rec in found.values():
        try:
            _details(http, rec, detail_text)
        except Exception:
            truncated = True
    return BoardResult(board_url=BOARD, anuncios=list(found.values()), clicks=max(0, pages_visited - 2), truncated=truncated)


class RotovaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST:
            raise ValueError("board_url no pertenece a la sede oficial de Ròtova")
        return read_rotova_board()

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
