"""Adapter for L'Ampolla's official eSPublico Gestiona and urbanism sources."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable
from urllib.request import Request
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://ampolla.eadministracio.cat/board/"
PLANNING_URL = "https://www.lampolla.cat/informacio-oficial/urbanisme/planejament-urbanistic"
RPUC_URL = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43906"
MUC_URL = "https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43906&set-locale=ca"
POUM_FILES_URL = "https://web.ampolla.cat/urbanisme/"
USER_AGENT = "homes-municipio-lampolla/1.0"


def _normalize_html(fragment: str) -> str:
    """Adapt the current eAdministracio table markup to the shared reader."""
    soup = BeautifulSoup(fragment, "html.parser")
    for cell in soup.select("td.class_name"):
        link = cell.select_one('a[href*="/preview-document/"]')
        if link:
            published_title = (link.get("title") or "").strip()
            if published_title:
                # The visible text is an internal file slug; the title attribute
                # is the public document title shown to residents.
                for child in list(link.contents):
                    child.extract()
                link.append(published_title)
        cell.attrs = {"class": "class_name"}
    return str(soup)


def normalize_board_response(body: str) -> str:
    """Normalize HTML rows in either the initial page or a Wicket response."""
    if "<ajax-response" not in body:
        return _normalize_html(body)
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError:
        return body
    for component in root.findall("component"):
        if component.text and "<tr" in component.text:
            component.text = _normalize_html(component.text)
    return ElementTree.tostring(root, encoding="unicode")


def _stable_plan_id(url: str) -> str:
    return "lampolla-proy-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]


class LAmpollaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.lampolla.cat")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[Request], str] | None = None,
        delay_s: float = 0.4,
    ) -> BoardResult:
        """Use Gestiona's shared session/pager with a layout normalization hook."""
        if fetch is None:
            session = requests.Session()

            def raw_fetch(request: Request) -> str:
                try:
                    response = session.get(
                        request.full_url,
                        headers={**dict(request.header_items()), "User-Agent": USER_AGENT},
                        timeout=45,
                    )
                    response.raise_for_status()
                except requests.RequestException as exc:
                    raise OSError(str(exc)) from exc
                return response.text
        else:
            raw_fetch = fetch

        def normalized_fetch(request: Request) -> str:
            return normalize_board_response(raw_fetch(request))

        return read_board(board_url, fetch=normalized_fetch, delay_s=delay_s)

    @staticmethod
    def parse_planning_page(html: str) -> list[dict[str, Any]]:
        """Return the municipality's verified current POUM reference."""
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text(" ", strip=True).lower()
        links = {a.get("href", "") for a in soup.select("a[href]")}
        has_rpuc = any("rpucportal" in url and "municipiSel=43906" in url for url in links)
        has_muc = any("muc-visor" in url and "municipi=43906" in url for url in links)
        if not ("planejament urbanístic de catalunya" in text and has_rpuc and has_muc):
            raise ValueError("L'Ampolla's official planning source no longer exposes its planning registry links")
        return [{
            "id": _stable_plan_id(PLANNING_URL),
            "municipio": "L'Ampolla",
            "codigo_ine": "43906",
            "titulo": "Pla d'ordenació urbanística municipal (POUM) de L'Ampolla",
            "tipo": "planeamiento_urbanistico",
            "fase": "vigente",
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING_URL,
            "url_documento": RPUC_URL,
            "url_mapa": MUC_URL,
            "documentos": [{"titulo": "Documents municipals del POUM", "url": POUM_FILES_URL}],
            "source": "ayuntamiento",
            "origen": "planejament_municipal",
            "descripcion": "La página municipal enlaza el POUM con el Registro de planeamiento urbanístico de Cataluña y el Mapa urbanístico de Cataluña.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro y mapa oficiales son consultables, pero esta ficha no vincula geometría verificada.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = self.parse_planning_page(response.text)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
