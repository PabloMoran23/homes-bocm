"""Read the public ABSIS electronic notice board of Limpias."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

LANDING = "https://sedelimpias.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/eMiservicio/41E6BF9D755E4825AF8E6B49E85B5079.asp"
TABLON_LINK = "../Externos/ASP/enlacesPortada/EnlacesPortadaSede.asp?enlacePortada=tablon"


def _iso(value: str) -> str | None:
    value = re.sub(r"\s+", " ", value.strip())
    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_listing(page: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    records = {}
    for row in soup.select("#GridView tr.selec"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 4:
            continue
        title, origin, category = (c.get_text(" ", strip=True) for c in cells[1:4])
        onclick = row.get("onclick", "")
        match = re.search(r"dlgVerDetalleAnuncio\.aspx\?([^']+)", onclick)
        detail = urljoin(page_url, "dlgVerDetalleAnuncio.aspx?" + match.group(1).replace("&amp;", "&")) if match else page_url
        doc_id = re.search(r"numint=([A-Fa-f0-9]+)", detail)
        stable = doc_id.group(1).lower() if doc_id else detail + "|" + title
        rec = {
            "id": "limpias-absis-" + hashlib.sha256(stable.encode()).hexdigest()[:20],
            "fuente": "tablon_municipal", "sede": "sedelimpias.simplificacloud.com",
            "documento_id": doc_id.group(1) if doc_id else None,
            "url": detail, "titulo": title, "fecha_publicacion": _iso(cells[0].get_text(" ", strip=True)),
            "procedencia": origin, "categoria": category,
        }
        records.setdefault(rec["id"], rec)
    nxt = soup.select_one('a[rel="next"][href], a.siguiente[href], .pagination a[href]')
    next_url = urljoin(page_url, nxt["href"]) if nxt and nxt.get("href") not in ("#", "") else None
    return list(records.values()), next_url


class LimpiasAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-anuncios/1.0"}
        landing = session.get(LANDING, timeout=30, headers=headers)
        landing.raise_for_status()
        link = urljoin(landing.url, TABLON_LINK)
        response = session.get(link, timeout=30, headers=headers)
        response.raise_for_status()
        if "dlglistadoanuncios.aspx" not in response.url.lower():
            raise RuntimeError(f"El enlace oficial al tablón no abrió el listado: {response.url}")
        seen_urls, seen_ids, rows = set(), set(), []
        current_url = response.url
        # La página ofrece “Búsqueda avanzada” para el archivo, que es una
        # vista distinta y requiere WebForms postback. No ocultar esa cobertura
        # incompleta al lector compartido.
        truncated = True
        while current_url:
            if current_url in seen_urls:
                truncated = True
                break
            seen_urls.add(current_url)
            page = response if current_url == response.url else session.get(current_url, timeout=30, headers=headers)
            page.raise_for_status()
            page_rows, next_url = parse_listing(page.text, page.url)
            if not page_rows:
                raise RuntimeError(f"Página del tablón sin filas reconocibles: {page.url}")
            for record in page_rows:
                if record["id"] not in seen_ids:
                    seen_ids.add(record["id"])
                    rows.append(record)
            current_url = next_url
            if current_url and current_url in seen_urls:
                truncated = True
                break
        return BoardResult(board_url=response.url, anuncios=rows, clicks=max(0, len(seen_urls) - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl):
        raise RuntimeError("No hay feed AUCAN accesible para capturar planeamiento")

    update_proyectos = backfill_proyectos

    def backfill_licencias(self, out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    update_licencias = backfill_licencias
