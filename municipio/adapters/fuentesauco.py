"""Fuentesaúco municipal planning inventory and shared Gestiona board config."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


PLANEAMIENTO_URL = (
    "https://www.fuentesauco.es/web/p_20_contenedor1a7d6.html?codMenu=134"
    "&codMenuPN=95&codResi=4&codbusqueda=139&language=es"
    "&layout=p_20_contenedor1.jsp&level=1&seccion=s_ldoc_d11_v1.jsp"
)
MUNICIPAL_HOST = "www.fuentesauco.es"
ARCHIVE_URLS = (
    "https://www.fuentesauco.es/web/p_43_contenedor2486b.html?seccion=s_ldoc_d11_v1.jsp&codbusqueda=1617&language=es&codResi=4&codMenuPN=95&codMenu=1097&layout=p_20_contenedor1.jsp&level=1",
    "https://www.fuentesauco.es/web/p_43_contenedor29d3c.html?seccion=s_ldoc_d11_v1.jsp&codbusqueda=111&language=es&codResi=4&codMenuPN=95&codMenu=115&layout=p_20_contenedor1.jsp&level=1",
)
MONTHS = {name: n for n, name in enumerate(("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre").split(), 1)}


def parse_municipal_archive(document: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(document, "html.parser")
    category = "Convocatorias" if "codbusqueda=1617" in page_url else "Ordenanzas y Reglamentos"
    rows = {}
    for tr in soup.select("tr"):
        anchor = tr.select_one("a[href]")
        cells = [cell.get_text(" ", strip=True) for cell in tr.select("td")]
        if not anchor or len(cells) < 2 or not cells[0]:
            continue
        title, date_text = cells[0], cells[1]
        match = re.search(r"(\d{1,2}) de ([a-záéíóú]+) de (\d{4})", date_text.lower())
        published = None
        if match and match[2] in MONTHS:
            published = date(int(match[3]), MONTHS[match[2]], int(match[1])).isoformat()
        target = urljoin(page_url, anchor["href"])
        content = re.search(r"[?&]contenido=(\d+)", target)
        if not content or urlparse(target).hostname != MUNICIPAL_HOST:
            continue
        item_id = "fuentesauco-webarchive-" + content.group(1)
        rows.setdefault(item_id, {
            "id": item_id, "fuente": "web_municipal_archive", "url": target,
            "titulo": title, "fecha_publicacion": published,
            "categoria": category, "descripcion": "", "procedimiento": "",
            "expediente": None, "archivo_url": target,
        })
    return list(rows.values())


def parse_planning_inventory(document: str, page_url: str = PLANEAMIENTO_URL) -> list[dict]:
    """Keep every row on the official planning list; don't infer dates or types."""
    soup = BeautifulSoup(document, "html.parser")
    rows = {}
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname != MUNICIPAL_HOST or not title:
            continue
        # File links on this archive carry the actual publicly listed item.
        if not ("contenido=" in parsed.query and "seccion=s_fdoc" in parsed.query):
            continue
        canonical = href.split("#", 1)[0]
        key = "fuentesauco-plan-" + hashlib.sha256(canonical.encode()).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key, "municipio": "Fuentesaúco", "codigo_ine": "49081",
            "titulo": title, "tipo": "planeamiento_urbanistico",
            "fecha": None, "fecha_publicacion": None, "url": canonical,
            "inventory_url": page_url, "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False, "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("El inventario municipal ya no expone documentos de planeamiento reconocibles")
    return list(rows.values())


class FuentesaucoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://fuentesauco.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The current live board uses the shared Gestiona reader. Union it with
        # the two official municipal archive lists without filtering categories.
        live = read_board(board_url)
        union = {row["id"]: row for row in live.anuncios}
        truncated = live.truncated
        for archive_url in ARCHIVE_URLS:
            try:
                response = requests.get(archive_url, timeout=30, headers={"User-Agent": "homes-municipio-fuentesauco/1.0"})
                response.raise_for_status()
                if urlparse(response.url).hostname != MUNICIPAL_HOST:
                    raise ValueError("Redirección fuera del sitio municipal")
                for row in parse_municipal_archive(response.text, response.url):
                    union.setdefault(row["id"], row)
            except Exception:
                truncated = True
        return BoardResult(board_url, list(union.values()), live.clicks, truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        headers = {"User-Agent": "homes-municipio-fuentesauco/1.0"}
        url, visited, rows_by_id = PLANEAMIENTO_URL, set(), {}
        # Follow the public site's explicit numbered pages, stopping on loops.
        for _ in range(20):
            if url in visited:
                break
            visited.add(url)
            response = requests.get(url, timeout=30, headers=headers)
            response.raise_for_status()
            if urlparse(response.url).hostname != MUNICIPAL_HOST:
                raise ValueError("Redirección fuera del sitio municipal")
            for record in parse_planning_inventory(response.text, response.url):
                rows_by_id.setdefault(record["id"], record)
            soup = BeautifulSoup(response.text, "html.parser")
            next_url = next((urljoin(response.url, a["href"]) for a in soup.select("a[href]")
                             if a.get_text(" ", strip=True).lower().startswith("siguiente")
                             and "numeroPagina=" in a["href"]), None)
            if not next_url:
                break
            url = next_url
        rows = list(rows_by_id.values())
        if not rows:
            raise ValueError("El inventario municipal no devolvió registros")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "pages": len(visited), "source": PLANEAMIENTO_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público completo de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
