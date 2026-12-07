"""Official Peñamellera Baja notice board and planning inventory readers."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://aytopbpanes.sede.e-ayuntamiento.es/informacionpublica/infopublica.action"
HISTORY_URL = "https://aytopbpanes.sede.e-ayuntamiento.es/action/infopublica?method=search&descripcionPublicacion=PLENO&buscarHistorial=on"
MUNICIPAL_SITE = "https://www.aytopbpanes.es"
PLANNING_PAGE = "https://www.aytopbpanes.es/normas-subsidiarias-de-planeamiento-de-penamellera-baja1"
PLANNING_REGISTRY = "https://www.asturias.es/temas/vivienda-territorio/gestion-urbanistica-y-registro-planeamiento/gestor-documental-registro-planeamiento-y-gestion-urbanistica"
MAX_DETAIL_PAGES = 1000
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_LISTING_ID = re.compile(r"^tabla(\d+)$")


def _clean(value: str) -> str:
    return " ".join(value.split())


def _iso(value: str | None) -> str | None:
    match = _DMY.match(_clean(value or ""))
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _public_url(value: str) -> str:
    """Remove a session-only URL parameter while retaining the public resource."""
    return re.sub(r";jsessionid=[^/?#;]+", "", value, flags=re.I)


def parse_listing_page(page: str, page_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Read every municipal list in one public board response, without filters."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for table in soup.select("table.listaPublicaciones"):
        if not _LISTING_ID.match(table.get("id", "")):
            continue
        heading = table.find_previous("h2")
        category = _clean(heading.get_text(" ", strip=True)) if heading else None
        for row in table.select("tbody tr"):
            cells = row.find_all("td", recursive=False)
            if not cells:
                continue
            title = _clean(cells[0].get_text(" ", strip=True))
            if not title:
                continue
            details = row.select_one('a[href*="infopublica_ver.action"]')
            if not details:
                raise ValueError(f"Notice row has no detail link: {title}")
            target = _public_url(urljoin(page_url, details.get("href", "")))
            if urlparse(target).hostname != urlparse(BOARD_URL).hostname:
                raise ValueError("Notice detail link left the official municipal seat")
            query_id = re.search(r"[?&]id=(\d+)", target)
            if not query_id:
                raise ValueError(f"Notice detail link has no stable document id: {target}")
            records.append({
                "documento_id": query_id.group(1),
                "id": f"penamellera-baja-eayuntamiento-{query_id.group(1)}",
                "fuente": "e-ayuntamiento",
                "titulo": title,
                "categoria": category,
                "fecha_publicacion": _iso(cells[1].get_text(" ", strip=True)) if len(cells) > 1 else None,
                "fecha_fin": _iso(cells[2].get_text(" ", strip=True)) if len(cells) > 2 else None,
                "url": target,
            })
    return records


def parse_detail_page(page: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    text = _clean(soup.get_text(" ", strip=True))
    if "Publicación de Tablón" not in text or "Título" not in text:
        raise ValueError(f"Response is not a public notice detail: {detail_url}")
    out: dict[str, Any] = {"url": detail_url}
    labels = {
        "Título": "titulo", "Fecha Publicación": "fecha_publicacion",
        "Fecha Prevista Fin de la Publicación": "fecha_fin",
        "Descripción": "descripcion", "Expediente": "expediente",
        "Procedimiento": "procedimiento", "Categoría": "categoria",
    }
    for row in soup.select("table tr"):
        cells = row.find_all(["th", "td"], recursive=False)
        if len(cells) < 2:
            continue
        label = _clean(cells[0].get_text(" ", strip=True)).rstrip(":")
        key = labels.get(label)
        value = _clean(cells[1].get_text(" ", strip=True))
        if key and value:
            out[key] = _iso(value) if key in {"fecha_publicacion", "fecha_fin"} else value
    attachments: list[dict[str, str]] = []
    files = soup.select_one("table#listaFicheros")
    if files:
        for row in files.select("tbody tr"):
            cells = row.find_all("td", recursive=False)
            links = row.select('a[href*="infopublica_descargar.action"]')
            if not links:
                continue
            name = _clean(cells[1].get_text(" ", strip=True)) if len(cells) > 1 else ""
            if not name:
                name = _clean(row.get_text(" ", strip=True))
            for link_index, link in enumerate(links):
                target = _public_url(urljoin(detail_url, link.get("href", "")))
                if urlparse(target).hostname != urlparse(BOARD_URL).hostname:
                    raise ValueError("Attachment link left the official municipal seat")
                attachments.append({
                    "titulo": name,
                    "tipo": "sello_publicacion" if link_index == 0 else "fichero",
                    "url": target,
                })
    if attachments:
        out["adjuntos"] = attachments
    return out


def parse_listing_pages(pages: Iterable[tuple[str, str]]) -> list[dict[str, Any]]:
    """Union multiple public listing pages by the source's stable numeric ID."""
    by_id: dict[str, dict[str, Any]] = {}
    for page_url, content in pages:
        for record in parse_listing_page(content, page_url):
            by_id.setdefault(record["id"], record)
    return list(by_id.values())


class PenamelleraBajaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://aytopbpanes.sede.e-ayuntamiento.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": (config or {}).get("user_agent", "homes-municipio-penamellera-baja/1.0")})

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"Unexpected Peñamellera Baja board URL: {board_url}")
        response = self.session.get(board_url, timeout=30)
        response.raise_for_status()
        records = parse_listing_page(response.content.decode(response.encoding or "iso-8859-15", errors="replace"), response.url)
        if not records:
            raise ValueError("Official board returned no recognizable municipal notices")

        by_id = {record["id"]: record for record in records}
        visited = 1
        truncated = False
        for index, record in enumerate(list(by_id.values())):
            if index >= MAX_DETAIL_PAGES:
                truncated = True
                break
            try:
                detail = self.session.get(record["url"], timeout=30)
                detail.raise_for_status()
                parsed = parse_detail_page(
                    detail.content.decode(detail.encoding or "iso-8859-15", errors="replace"),
                    detail.url,
                )
                visited += 1
                # The category and dates shown in the list are authoritative when
                # a detail page omits those fields.
                by_id[record["id"]].update({k: v for k, v in parsed.items() if v not in (None, "")})
                by_id[record["id"]]["url"] = record["url"]
                for key in ("categoria", "procedimiento", "fecha_publicacion", "fecha_fin"):
                    if not by_id[record["id"]].get(key):
                        by_id[record["id"]][key] = record.get(key)
            except (requests.RequestException, ValueError):
                truncated = True

        # The municipality's transparency page advertises this historic Pleno
        # archive URL, but the live application currently returns its generic
        # error page. Check it each run and retain that coverage gap explicitly.
        try:
            archive = self.session.get(HISTORY_URL, timeout=30)
            archive.raise_for_status()
            archive_text = _clean(BeautifulSoup(archive.content, "html.parser").get_text(" ", strip=True))
            archive_records = parse_listing_page(archive.text, archive.url)
            if "Error: Ha ocurrido un error desconocido" in archive_text:
                truncated = True
            else:
                known = {item["id"] for item in by_id.values()}
                for item in archive_records:
                    if item["id"] not in known:
                        detail = self.session.get(item["url"], timeout=30)
                        detail.raise_for_status()
                        item.update(parse_detail_page(detail.text, detail.url))
                        by_id[item["id"]] = item
                        visited += 1
        except (requests.RequestException, ValueError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, visited - 1), truncated=truncated)

    @staticmethod
    def _planning_records() -> list[dict[str, Any]]:
        plan_url = f"{MUNICIPAL_SITE}/normas-subsidiarias-de-planeamiento-de-penamellera-baja1"
        plan_id = "penamellera-baja-plan-" + hashlib.sha256(plan_url.encode()).hexdigest()[:16]
        return [{
            "id": plan_id,
            "municipio": "Peñamellera Baja",
            "codigo_ine": "33047",
            "titulo": "Normas Subsidiarias de Planeamiento de Peñamellera Baja",
            "tipo": "Normas Subsidiarias",
            "fase": "vigente",
            "fecha": None,
            "fecha_publicacion": "2003-08-09",
            "url": plan_url,
            "url_documento": "https://www.asturias.es/bopa/2003/08/09/20030809Su1.pdf",
            "source": "ayuntamiento",
            "origen": "registro_planeamiento_asturias",
            "registro_url": PLANNING_REGISTRY,
            "descripcion": "Instrumento de planeamiento general municipal vigente identificado como Normas Subsidiarias de 2003.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría del instrumento en el registro consultado.",
        }]

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_jsonl(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_jsonl(out_jsonl, []) | {"disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
