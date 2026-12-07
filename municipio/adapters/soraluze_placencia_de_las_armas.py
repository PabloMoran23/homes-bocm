"""Soraluze municipal publications from the issuer-filtered Gipuzkoa Gazette."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BASE_URL = "https://egoitza.gipuzkoa.eus/es/bog"
BOARD_URL = (
    BASE_URL
    + "?p_p_id=BoletinOficial_WAR_LEEboletinOficialportlet"
    + "&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view"
    + "&_BoletinOficial_WAR_LEEboletinOficialportlet_myaction=boletinBusqueda"
)
PORTLET = "_BoletinOficial_WAR_LEEboletinOficialportlet"
PAGER = f"{PORTLET}_d-4021526-p"
ORGANO_ID = "106"  # AYUNTAMIENTO DE SORALUZE-PLACENCIA DE LAS ARMAS
MAX_PAGES = 250
USER_AGENT = "homes-municipio-soraluze/1.0"


@dataclass
class GazettePage:
    notices: list[dict[str, Any]]
    next_url: str | None
    total_pages: int | None


def _absolute(url: str, base: str) -> str:
    return urljoin(base, url)


def _parse_notice_row(row, base_url: str) -> dict[str, Any] | None:
    link = row.select_one("h2 a[href]")
    if not link:
        return None
    title = link.get_text(" ", strip=True)
    href = _absolute(link["href"], base_url)
    query = parse_qs(urlparse(href).query)
    content_url = query.get(f"{PORTLET}_url", [None])[0]
    pdf_url = query.get(f"{PORTLET}_pdf", [None])[0]
    if not content_url:
        return None
    content_url = _absolute(content_url, base_url)
    pdf_url = _absolute(pdf_url, base_url) if pdf_url else None
    if urlparse(content_url).scheme not in {"http", "https"}:
        return None

    facts = row.get_text(" ", strip=True)
    date_match = re.search(r"\bFecha:\s*(\d{4}-\d{2}-\d{2})\b", facts)
    bulletin_match = re.search(r"nº de boletín:\s*(\d+)", facts, re.I)
    page_match = re.search(r"Página:\s*(\d+)", facts, re.I)
    identity = hashlib.sha256(content_url.encode("utf-8")).hexdigest()[:24]
    rec: dict[str, Any] = {
        "id": f"bog-soraluze-{identity}",
        "fuente": "boletin_oficial_gipuzkoa",
        "sede": "egoitza.gipuzkoa.eus",
        "titulo": title,
        "url": content_url,
        "fecha_publicacion": date_match.group(1) if date_match else None,
        "boletin_numero": bulletin_match.group(1) if bulletin_match else None,
        "pagina": page_match.group(1) if page_match else None,
        "categoria": None,
        "procedimiento": None,
        "descripcion": None,
        "expediente": None,
        "adjuntos": ([{"titulo": "PDF oficial del anuncio", "url": pdf_url}] if pdf_url else []),
    }
    return rec


def parse_gazette_page(page_html: str, page_url: str = BASE_URL) -> GazettePage:
    soup = BeautifulSoup(page_html, "html.parser")
    notices = [
        notice
        for row in soup.select("table tr")
        if (notice := _parse_notice_row(row, page_url)) is not None
    ]
    next_link = next(
        (
            a
            for a in soup.select("a[href]")
            if a.get_text(" ", strip=True).lower() in {"siguiente", "next"}
            and a.get("href") not in {None, "", "#"}
            and urlparse(_absolute(a["href"], page_url)).scheme in {"http", "https"}
        ),
        None,
    )
    next_url = _absolute(next_link["href"], page_url) if next_link else None
    text = soup.get_text(" ", strip=True)
    total_match = re.search(r"P[aá]gina\s+\d+\s+de\s+(\d+)", text, re.I)
    return GazettePage(
        notices=notices,
        next_url=next_url,
        total_pages=int(total_match.group(1)) if total_match else None,
    )


def _page_url(url: str, number: int) -> str:
    parsed = urlparse(url)
    from urllib.parse import parse_qsl, urlunparse

    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query[PAGER] = str(number)
    return urlunparse(parsed._replace(query=urlencode(query)))


class SoraluzePlacenciaDeLasArmasAdapter(AyuntamientoAdapter):
    """All notices issued by Soraluze in the official Gipuzkoa Gazette archive."""

    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.soraluze.eus")

    @staticmethod
    def parse_page(page_html: str, page_url: str = BASE_URL) -> GazettePage:
        return parse_gazette_page(page_html, page_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", USER_AGENT)}
        visited: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        try:
            initial = session.get(board_url, headers=headers, timeout=30)
            initial.raise_for_status()
            soup = BeautifulSoup(initial.text, "html.parser")
            form = soup.find(
                "form", action=lambda value: value and "submitBusquedaAvanzada" in value
            )
            if form is None:
                raise ValueError("El BOG no expone el formulario de búsqueda avanzada")
            payload: dict[str, str] = {}
            for field in form.select("input[name], select[name]"):
                if field.name == "select":
                    selected = field.select_one("option[selected]")
                    payload[field["name"]] = selected.get("value", "") if selected else ""
                else:
                    payload[field["name"]] = field.get("value", "")
            issuer_field = f"{PORTLET}_inputOrgano"
            payload[issuer_field] = ORGANO_ID
            response = session.post(
                _absolute(form["action"], initial.url), data=payload, headers=headers, timeout=30
            )
            response.raise_for_status()
            page_url = response.url
            page_html = response.text

            for page_number in range(1, MAX_PAGES + 1):
                if page_url in visited:
                    truncated = True
                    break
                visited.add(page_url)
                parsed = parse_gazette_page(page_html, page_url)
                if not parsed.notices and not re.search(
                    r"no\s+(?:se\s+han\s+encontrado|hay)\s+resultados|sin\s+resultados",
                    BeautifulSoup(page_html, "html.parser").get_text(" ", strip=True),
                    re.I,
                ):
                    # A login shell, changed markup, or failed search must not
                    # turn into a falsely complete empty gazette capture.
                    truncated = True
                    break
                for record in parsed.notices:
                    records.setdefault(record["id"], record)
                next_url = parsed.next_url
                if not next_url:
                    if parsed.total_pages and page_number < parsed.total_pages:
                        truncated = True
                    break
                if page_number >= MAX_PAGES:
                    truncated = True
                    break
                try:
                    next_response = session.get(next_url, headers=headers, timeout=30)
                    next_response.raise_for_status()
                except requests.RequestException:
                    truncated = True
                    break
                clicks += 1
                page_url, page_html = next_response.url, next_response.text
            else:
                truncated = True
        except requests.RequestException:
            truncated = True
        finally:
            session.close()
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=clicks,
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl):
        raise RuntimeError("No hay un feed municipal de proyectos urbanísticos verificado")

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        from pathlib import Path

        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
