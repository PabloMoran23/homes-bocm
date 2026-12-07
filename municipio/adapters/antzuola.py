"""Public Antzuola notice lists hosted by Gipuzkoa and the municipal site."""
from __future__ import annotations

import hashlib
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.gestiona_board import BoardResult
from municipio.adapters.portal import AyuntamientoAdapter

EXPOSURE = "https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/tablonPublico.do"
EMPLOYMENT = "https://udal.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/011?idioma=es"
HEADERS = {"User-Agent": "homes-municipio-anuncios/1.0"}


def parse_notices(page: str, url: str, *, source: str) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for row in soup.select("tr.clickable-row"):
        link = row.select_one("a[href]")
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        target = urljoin(url, link["href"])
        if not title or "udal.egoitza.gipuzkoa.eus" not in target:
            continue
        token = target.split("?")[0]
        rows.append({
            "id": "antzuola-" + hashlib.sha256((source + "|" + token).encode()).hexdigest()[:24],
            "fuente": "gipuzkoa_sede_" + source,
            "url": target,
            "titulo": title,
            "categoria": "Ofertas de empleo" if source == "empleo" else "Exposición pública",
            "procedimiento": "Convocatoria pública de empleo" if source == "empleo" else None,
        })
    return rows


class AntzuolaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl):
        raise NotImplementedError("proyectos desactivados: inventario oficial no verificado")

    update_proyectos = backfill_proyectos

    def backfill_licencias(self, out_jsonl):
        raise NotImplementedError("licencias desactivadas")

    update_licencias = backfill_licencias

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update(HEADERS)
        all_rows = {}
        visited = 0
        # The platform exposes separate municipal sections (e.g. urbanism,
        # subsidies and contract profile) without a shared archive/API. These
        # two dedicated sede lists are therefore a verified partial capture.
        truncated = True
        # This municipal e-sede landing page links to the active exposure list;
        # the configured URL is the exposure list. Employment is a second
        # dedicated official municipal list on the same Diputación platform.
        for source, url in (("exposicion", board_url), ("empleo", EMPLOYMENT)):
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                visited += 1
                for row in parse_notices(response.text, response.url, source=source):
                    all_rows.setdefault(row["id"], row)
                soup = BeautifulSoup(response.text, "html.parser")
                # Follow explicit same-host next links if a list is paginated.
                seen = {response.url}
                while True:
                    nxt = soup.select_one('a[rel="next"][href], a.next[href], li.next a[href]')
                    if not nxt:
                        break
                    next_url = urljoin(response.url, nxt["href"])
                    if next_url in seen:
                        truncated = True
                        break
                    seen.add(next_url)
                    try:
                        response = session.get(next_url, timeout=30)
                        response.raise_for_status()
                    except requests.RequestException:
                        truncated = True
                        break
                    visited += 1
                    for row in parse_notices(response.text, response.url, source=source):
                        all_rows.setdefault(row["id"], row)
                    soup = BeautifulSoup(response.text, "html.parser")
            except requests.RequestException:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=visited, truncated=truncated)
