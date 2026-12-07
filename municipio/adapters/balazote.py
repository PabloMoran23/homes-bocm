"""Lectores públicos del tablón y del planeamiento oficial de Balazote."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://balazote.sedipualba.es/tablondeanuncios/default.aspx"
RSS = "https://balazote.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
PLAN_URL = "https://balazote.es/plan-de-ordenacion-municipal/"
WEB_ANUNCIOS_URL = "https://balazote.es/anuncios/"
_DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return datetime(int(year), int(month), int(day)).date().isoformat()
    except ValueError:
        return None


def _dates(value: str) -> tuple[str | None, str | None]:
    match = _DATE_RANGE.search(value)
    if not match:
        return None, None
    return _iso(*match.group(1, 2, 3)), _iso(*match.group(4, 5, 6))


def parse_board_page(page: str, page_url: str = BOARD) -> tuple[list[dict], list[str], list[str]]:
    """Return notice stubs, page values, and any visible no-results evidence."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for row in soup.select("table.gridview tr"):
        link = row.select_one('a[href*="/tablondeanuncios/anuncio.aspx?id="]')
        if not link:
            continue
        title = (link.select_one("img[alt]").get("alt", "") if link.select_one("img[alt]") else "")
        if not title:
            cells = row.find_all("td")
            title = cells[-1].get_text(" ", strip=True) if cells else ""
        target = urljoin(page_url, link.get("href", ""))
        notice_id = (urlparse(target).query.split("id=", 1)[-1].split("&", 1)[0])
        dates = row.select_one('[id*="lblFecha"]')
        start, end = _dates(dates.get_text(" ", strip=True) if dates else "")
        if not title or not notice_id.isdigit():
            continue
        rows.append({
            "id": f"balazote-sedipualba-{notice_id}",
            "fuente_original": "sedipualba",
            "documento_id": notice_id,
            "url": target,
            "titulo": title.strip(),
            "fecha_publicacion": start,
            "fecha_fin": end,
            "adjuntos": [],
        })
    pages = [option.get("value", "") for option in soup.select('select[id*="ddlPaginaAnuncios"] option')]
    text = soup.get_text(" ", strip=True).lower()
    empty = [page_url] if ("no hay anuncios" in text or "no se han encontrado" in text) else []
    return rows, pages, empty


def parse_notice_detail(page: str, detail_url: str) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    title = soup.select_one("#contenido h2") or soup.find("h2")
    text = soup.select_one("#contenido") or soup
    body = text.get_text(" ", strip=True)
    exposed = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", body, re.I)
    publication = _iso(*exposed.group(1).split("/")) if exposed else None
    attachments = []
    for item in soup.select(".adjunto"):
        name = item.select_one(".adjunto-titulo")
        link = item.select_one('a[href*="documento.aspx"]')
        target = item.get("data-clickable-url") or (link.get("href") if link else "")
        if target:
            attachments.append({"titulo": name.get_text(" ", strip=True) if name else "", "url": urljoin(detail_url, target)})
    code = re.search(r"Código de anuncio:\s*(\d+)", body, re.I)
    return {
        "titulo": title.get_text(" ", strip=True) if title else None,
        "fecha_publicacion": publication,
        "codigo_anuncio": code.group(1) if code else None,
        "adjuntos": attachments,
    }


def parse_web_anuncios(page: str, page_url: str = WEB_ANUNCIOS_URL) -> list[dict]:
    """Parse the municipality's legacy public Anuncios archive (accordion)."""
    soup = BeautifulSoup(page, "html.parser")
    result = []
    for item in soup.select(".elementor-accordion-item"):
        heading = item.select_one(".elementor-tab-title .elementor-accordion-title")
        panel = item.select_one(".elementor-tab-content")
        title = heading.get_text(" ", strip=True) if heading else ""
        if not title or panel is None:
            continue
        description = panel.get_text(" ", strip=True)
        attachments = [{"titulo": a.get_text(" ", strip=True), "url": urljoin(page_url, a["href"])}
                       for a in panel.select("a[href]") if a.get("href")]
        stable = hashlib.sha256((page_url + "\n" + title + "\n" + description).encode()).hexdigest()[:20]
        result.append({"id": f"balazote-web-anuncios-{stable}", "fuente_original": "web_municipal_anuncios",
                       "url": page_url, "titulo": title, "descripcion": description,
                       "fecha_publicacion": None, "fecha_fin": None, "adjuntos": attachments})
    return result


class BalazoteAyuntamientoAdapter(AyuntamientoAdapter):
    """Captura completa del tablón Sedipualb@ y catálogo oficial del POM."""

    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != "balazote.sedipualba.es":
            raise ValueError(f"Host de tablón no oficial: {board_url}")
        truncated = False
        first = self.session.get(board_url, timeout=40)
        first.raise_for_status()
        if urlparse(first.url).hostname != "balazote.sedipualba.es":
            raise ValueError(f"Redirección fuera de la sede oficial: {first.url}")
        rows, page_values, empty_evidence = parse_board_page(first.text, first.url)
        if not page_values:
            raise ValueError("La respuesta no expone el selector público de páginas del tablón")
        if not rows and not empty_evidence:
            raise ValueError("El tablón no devolvió filas ni confirmación de listado vacío")
        by_id = {row["id"]: row for row in rows}
        visited_pages = 1
        # ASP.NET Web Forms: el selector realiza postback con el estado de la sesión.
        soup = BeautifulSoup(first.text, "html.parser")
        hidden = {field.get("name"): field.get("value", "") for field in soup.select('input[type="hidden"][name]')}
        dropdown = soup.select_one('select[id*="ddlPaginaAnuncios"]')
        if not dropdown:
            raise ValueError("Falta el selector de páginas del tablón")
        event_target = dropdown.get("name", "").replace("$", "$")
        for value in page_values:
            if value == page_values[0]:
                continue
            data = dict(hidden)
            data.update({"__EVENTTARGET": event_target, "__EVENTARGUMENT": "", dropdown.get("name"): value})
            try:
                response = self.session.post(first.url, data=data, timeout=40)
                response.raise_for_status()
                if urlparse(response.url).hostname != "balazote.sedipualba.es":
                    raise ValueError("redirección fuera de la sede")
                page_rows, _, page_empty = parse_board_page(response.text, response.url)
                visited_pages += 1
                if not page_rows and not page_empty:
                    truncated = True
                for row in page_rows:
                    by_id.setdefault(row["id"], row)
            except (requests.RequestException, ValueError):
                truncated = True
                break

        # RSS es el canal oficial de novedades (20 elementos); unionamos por el
        # mismo ID con el archivo paginado, que ofrece el histórico público.
        try:
            feed = self.session.get(RSS, timeout=40)
            feed.raise_for_status()
            if urlparse(feed.url).hostname != "balazote.sedipualba.es":
                raise ValueError("RSS redirigido fuera de la sede")
            rss = ET.fromstring(feed.content)
            for item in rss.findall(".//item"):
                link = item.findtext("link")
                title = item.findtext("title")
                if not link or not title:
                    continue
                target = link.strip()
                ident = re.search(r"[?&]id=(\d+)", target)
                if not ident:
                    continue
                rec = {"id": f"balazote-sedipualba-{ident.group(1)}", "fuente_original": "sedipualba",
                       "documento_id": ident.group(1), "url": target,
                       "titulo": title.strip(), "fecha_publicacion": None,
                       "fecha_fin": None, "adjuntos": []}
                by_id.setdefault(rec["id"], rec)
        except (requests.RequestException, ValueError, ET.ParseError):
            truncated = True

        # Detail pages expose the official notice code and all attached documents.
        for rec in by_id.values():
            try:
                detail = self.session.get(rec["url"], timeout=40)
                detail.raise_for_status()
                if urlparse(detail.url).hostname != "balazote.sedipualba.es":
                    raise ValueError("detalle redirigido fuera de la sede")
                metadata = parse_notice_detail(detail.text, detail.url)
                for key in ("titulo", "fecha_publicacion", "codigo_anuncio"):
                    if metadata.get(key):
                        rec[key] = metadata[key]
                rec["adjuntos"] = metadata["adjuntos"]
            except (requests.RequestException, ValueError):
                truncated = True
        # The municipal website retains a separate legacy Anuncios archive.
        # It is an accordion page, distinct from news and procurement services.
        try:
            archive = self.session.get(WEB_ANUNCIOS_URL, timeout=40)
            archive.raise_for_status()
            if urlparse(archive.url).hostname != "balazote.es":
                raise ValueError("archivo municipal redirigido fuera de balazote.es")
            legacy = parse_web_anuncios(archive.text, archive.url)
            if not legacy:
                truncated = True
            for record in legacy:
                by_id.setdefault(record["id"], record)
        except (requests.RequestException, ValueError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=visited_pages, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        response = self.session.get(PLAN_URL, timeout=40)
        response.raise_for_status()
        if urlparse(response.url).hostname != "balazote.es":
            raise ValueError("La página de planeamiento redirigió fuera del sitio municipal")
        soup = BeautifulSoup(response.text, "html.parser")
        records = {}
        for anchor in soup.select("main a[href], article a[href], .entry-content a[href]"):
            title = anchor.get_text(" ", strip=True)
            target = urljoin(response.url, anchor.get("href", ""))
            if not title or urlparse(target).hostname not in {"estaticos.dipualba.es", "balazote.es"}:
                continue
            if "plan" not in title.lower() and "ordenación" not in title.lower() and "urbanístic" not in title.lower():
                continue
            identity = hashlib.sha256(target.encode()).hexdigest()[:20]
            records[identity] = {"id": f"balazote-plan-{identity}", "municipio": "Balazote",
                "codigo_ine": "02012", "titulo": title, "tipo": "documento oficial del Plan de Ordenación Municipal",
                "url": target, "inventory_url": response.url, "source": "ayuntamiento",
                "origen": "inventario_planeamiento", "publication_ready": False,
                "geometry_status": "unavailable"}
        if not records:
            raise ValueError("La página oficial no expuso documentos del Plan de Ordenación Municipal")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records.values()), encoding="utf-8")
        return {"count": len(records), "written": len(records), "publication_ready": False,
                "coverage": "official_pom_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público municipal de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
