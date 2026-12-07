"""Public municipal notice-board and planning-register reader for Cangas del Narcea."""
from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as ET
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

CURRENT_BOARD = "https://cangasdelnarcea.sedipualba.es/tablondeanuncios/default.aspx"
CURRENT_BOARD_FINAL = "https://cangasdelnarcea.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx"
CURRENT_RSS = "https://cangasdelnarcea.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx"
ARCHIVE_ENTRY = "https://cangasdelnarcea.sede.e-ayuntamiento.es/action/custom?method=enter&page_index=1"
PLANNING_PAGE = "https://www.ayto-cnarcea.es/instrumentos-de-planeamiento"
PLANNING_RECORD = "https://www54.asturias.es/rpgur/action/gestionConsulta?idInstrumento=1186&method=retrieve"
USER_AGENT = "homes-municipio-cangas-del-narcea/1.0"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: str | None) -> str | None:
    match = _DMY.match((value or "").strip())
    if not match:
        return None
    try:
        return date(*(int(part) for part in reversed(match.groups()))).isoformat()
    except ValueError:
        return None


def _stable_id(source: str, document: str) -> str:
    return "cangas-narcea-" + hashlib.sha256(f"{source}|{document}".encode()).hexdigest()[:24]


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def _next_page(soup: BeautifulSoup, page_url: str) -> str | None:
    """Follow only explicit public next-page links, never synthesize page numbers."""
    for link in soup.select("a[rel~=next][href], a.next[href], a.siguiente[href]"):
        target = urljoin(page_url, link.get("href", ""))
        if target.startswith(("http://", "https://")):
            return target
    for link in soup.select("a[href]"):
        label = " ".join(link.get_text(" ", strip=True).lower().split())
        if label in {"siguiente", "next", "página siguiente", "pagina siguiente", "›", "»"}:
            href = link.get("href", "")
            target = urljoin(page_url, href)
            if href and not href.lower().startswith("javascript:") and target.startswith(("http://", "https://")):
                return target
    return None


def parse_current_board(html: str, page_url: str = CURRENT_BOARD_FINAL) -> list[dict[str, Any]]:
    soup = _soup(html)
    rows = []
    for tr in soup.select("table.gridview tr"):
        cells = tr.find_all(["td", "th"], recursive=False)
        if len(cells) < 3 or cells[1].name == "th":
            continue
        title = " ".join(cells[2].get_text(" ", strip=True).split())
        link = cells[2].find("a", href=True) or tr.find("a", href=re.compile(r"anuncio\.aspx\?id="))
        if not title or link is None:
            continue
        source_url = urljoin(page_url, link["href"])
        doc_id = (re.search(r"[?&]id=(\d+)", source_url) or [None, source_url])[1]
        date_cells = " ".join(cells[1].get_text(" ", strip=True).split()).split(" - ", 1)
        publication = _iso(date_cells[0]) if date_cells else None
        end_date = _iso(date_cells[1]) if len(date_cells) > 1 else None
        rows.append({
            "id": _stable_id("sedipualba", doc_id), "fuente_original": "Tablón de anuncios electrónico",
            "documento_id": doc_id, "url": source_url, "titulo": title,
            "fecha_publicacion": publication, "fecha_fin": end_date,
            "categoria": None, "procedimiento": None,
        })
    return rows


def parse_current_rss(xml: str) -> list[dict[str, Any]]:
    root = ET.fromstring(xml)
    rows = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        target = (item.findtext("link") or "").strip()
        if not title or not target or urlparse(target).scheme not in {"http", "https"}:
            continue
        match = re.search(r"[?&]id=(\d+)", target)
        document_id = match.group(1) if match else target
        pub = item.findtext("pubDate")
        publication = None
        if pub:
            from email.utils import parsedate_to_datetime
            try:
                publication = parsedate_to_datetime(pub).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                pass
        rows.append({
            "id": _stable_id("sedipualba", document_id), "fuente_original": "Tablón de anuncios electrónico",
            "documento_id": document_id, "url": target, "titulo": title,
            "fecha_publicacion": publication, "fecha_fin": None, "categoria": None, "procedimiento": None,
        })
    return rows


def _archive_group_map(soup: BeautifulSoup) -> dict[str, str]:
    result: dict[str, str] = {}
    for link in soup.select('a[href*="infopublica.action#l"]'):
        match = re.search(r"#l(\d+)$", link.get("href", ""))
        if match:
            result[match.group(1)] = " ".join(link.get_text(" ", strip=True).split())
    return result


def parse_archive_page(html: str, page_url: str) -> list[dict[str, Any]]:
    soup = _soup(html)
    group_map = _archive_group_map(soup)
    rows = []
    for tr in soup.select("tr"):
        title_cell = tr.select_one("td.listaPublicacionesDescripcion")
        if title_cell is None:
            continue
        title = " ".join(title_cell.get_text(" ", strip=True).split())
        anchor = tr.select_one('a[href*="infopublica_ver.action"]')
        if not title or anchor is None:
            continue
        target = urljoin(page_url, anchor["href"])
        document_id = (re.search(r"[?&]id=(\d+)", target) or [None, target])[1]
        table = tr.find_parent("table")
        group_match = re.search(r"tabla(\d+)$", table.get("id", "")) if table else None
        group = group_map.get(group_match.group(1), "") if group_match else ""
        publication = _iso((tr.select_one("td.listaPublicacionesFechaPublicacion") or tr).get_text(" ", strip=True))
        end_cell = tr.select_one("td.listaPublicacionesFechaFin")
        end_date = _iso(end_cell.get_text(" ", strip=True)) if end_cell else None
        rows.append({
            "id": _stable_id("opensiac", document_id), "fuente_original": "Tablón municipal histórico",
            "documento_id": document_id, "url": target, "titulo": title,
            "fecha_publicacion": publication, "fecha_fin": end_date,
            "categoria": group or None, "procedimiento": group or None,
        })
    return rows


def enrich_notice(record: dict[str, Any], html: str, page_url: str) -> dict[str, Any]:
    soup = _soup(html)
    body_text = " ".join(soup.get_text(" ", strip=True).split())
    result = dict(record)
    pairs: dict[str, str] = {}
    for tr in soup.select("tr"):
        cells = [" ".join(c.get_text(" ", strip=True).split()) for c in tr.find_all(["th", "td"], recursive=False)]
        if len(cells) >= 2 and cells[0]:
            pairs[cells[0].rstrip(":").lower()] = cells[1]
    title = pairs.get("título") or pairs.get("titulo")
    if title:
        result["titulo"] = title
    for label, key in (("fecha publicación", "fecha_publicacion"), ("fecha prevista fin de la publicación", "fecha_fin")):
        if pairs.get(label):
            result[key] = _iso(pairs[label]) or result.get(key)
    description = pairs.get("descripción") or pairs.get("descripcion")
    if description:
        result["descripcion"] = description
    expediente = pairs.get("expediente") or pairs.get("número de expediente")
    if expediente:
        result["expediente"] = expediente
    attachments = []
    for link in soup.select('a[href*="descargar.action"], a[href*="documento"], a[href$=".pdf"]'):
        href = urljoin(page_url, link.get("href", ""))
        if urlparse(href).scheme in {"http", "https"}:
            attachments.append({"titulo": " ".join(link.get_text(" ", strip=True).split()) or None, "url": href})
    if attachments:
        result["adjuntos"] = attachments
    # Keep any source procedure/category fields explicitly surfaced in the detail page.
    for key in ("categoria", "procedimiento"):
        if not result.get(key) and pairs.get(key):
            result[key] = pairs[key]
    if not description and not attachments:
        result["detalle_sin_campos_extraidos"] = bool(body_text)
    return result


def parse_planning_record(html: str) -> list[dict[str, Any]]:
    soup = _soup(html)
    text = " ".join(soup.get_text(" ", strip=True).split())
    if "CANGAS DEL NARCEA" not in text.upper() or "Ámbito : Municipal" not in text:
        raise ValueError("El registro urbanístico no confirma el instrumento municipal esperado")
    title_match = re.search(r"Denominación\s*:\s*(.*?)\s+Expediente\s*:", text, re.I)
    expediente_match = re.search(r"Expediente\s*:\s*([A-Z0-9/-]+)", text, re.I)
    if not title_match or not expediente_match or "Estado : Vigente" not in text:
        raise ValueError("Faltan denominación, expediente o estado vigente en el registro urbanístico")
    return [{
        "id": "cangas-narcea-plan-rpgur-1186", "municipio": "Cangas del Narcea", "codigo_ine": "33011",
        "titulo": title_match.group(1).strip(), "tipo": "Normas Subsidiarias de Planeamiento Municipal",
        "fase": "vigente", "expediente": expediente_match.group(1), "url": PLANNING_RECORD,
        "url_documento": "https://sede.asturias.es/bopa/2003/06/14/20030614Su1.pdf",
        "inventory_url": PLANNING_PAGE, "fecha_aprob": "2002-06-26", "fecha_publicacion": "2002-08-10",
        "fecha_texto_refundido": "2003-06-14", "source": "registro_urbanistico_principado",
        "publication_ready": False, "geometry_status": "El registro y la ficha municipal no ofrecen geometría descargable en el feed consultado",
        "lat": None, "lon": None, "geometry": None,
    }]


class CangasDelNarceaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ayto-cnarcea.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def _get(self, url: str) -> tuple[str, str]:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        if len(response.content) > 8_000_000:
            raise ValueError(f"Respuesta oficial superior a 8 MB: {url}")
        return response.text, response.url

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url not in {CURRENT_BOARD, CURRENT_BOARD_FINAL}:
            raise ValueError(f"Tablón no reconocido: {board_url}")
        all_records: dict[str, dict[str, Any]] = {}
        errors = []
        visited_pages: set[str] = set()
        pagination_steps = 0
        page_url: str | None = board_url
        while page_url:
            if page_url in visited_pages:
                errors.append(f"Bucle de paginación: {page_url}")
                break
            visited_pages.add(page_url)
            try:
                html, final_url = self._get(page_url)
                page_rows = parse_current_board(html, final_url)
                if not page_rows:
                    raise ValueError(f"La respuesta no contiene el listado municipal de anuncios: {final_url}")
                for row in page_rows:
                    all_records.setdefault(row["id"], row)
                next_url = _next_page(_soup(html), final_url)
                if next_url:
                    pagination_steps += 1
                page_url = next_url
            except Exception as exc:  # noqa: BLE001 - preserve partial data and report it
                errors.append(f"{type(exc).__name__}: {exc}")
                break

        try:
            rss_xml, rss_final = self._get(CURRENT_RSS)
            rss_rows = parse_current_rss(rss_xml)
            if not rss_rows:
                raise ValueError(f"El RSS oficial no contiene anuncios: {rss_final}")
            for row in rss_rows:
                all_records.setdefault(row["id"], row)
            visited_pages.add(rss_final)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"RSS: {type(exc).__name__}: {exc}")

        try:
            archive_html, archive_final = self._get(ARCHIVE_ENTRY)
            archive_soup = _soup(archive_html)
            archive_link = next((a for a in archive_soup.select('a[href*="informacionpublica/infopublica.action"]')
                                 if "edictos=1" not in a.get("href", "")), None)
            if archive_link is None:
                raise ValueError("La sede anterior no expone el tablón de anuncios municipal")
            archive_url = urljoin(archive_final, archive_link["href"])
            archive_seen: set[str] = set()
            while archive_url:
                if archive_url in archive_seen:
                    errors.append(f"Bucle de paginación del archivo: {archive_url}")
                    break
                archive_seen.add(archive_url)
                archive_page, archive_final = self._get(archive_url)
                archive_rows = parse_archive_page(archive_page, archive_final)
                if not archive_rows:
                    raise ValueError(f"La respuesta no contiene registros del tablón histórico: {archive_final}")
                for row in archive_rows:
                    all_records.setdefault(row["id"], row)
                next_archive_url = _next_page(_soup(archive_page), archive_final)
                if next_archive_url:
                    pagination_steps += 1
                archive_url = next_archive_url
                visited_pages.add(archive_final)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{type(exc).__name__}: {exc}")

        # Notice detail pages expose publication files and descriptions. Preserve all list rows if any detail fails.
        records = list(all_records.values())
        def detail(record: dict[str, Any]):
            html, final = self._get(record["url"])
            return record["id"], enrich_notice(record, html, final)
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(detail, record): record for record in records}
            for future in as_completed(futures):
                try:
                    key, enriched = future.result()
                    all_records[key] = enriched
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"detalle {futures[future]['url']}: {type(exc).__name__}: {exc}")
        result_rows = list(all_records.values())
        result_rows.sort(key=lambda row: (row.get("fecha_publicacion") or "", row.get("id") or ""), reverse=True)
        self.last_capture = {"pages_visited": sorted(visited_pages), "rows": len(result_rows), "detail_failures": sum(x.startswith("detalle ") for x in errors), "errors": errors}
        return BoardResult(board_url=board_url, anuncios=result_rows, clicks=pagination_steps, truncated=bool(errors))

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        page, final = self._get(PLANNING_PAGE)
        if urlparse(final).hostname != urlparse(PLANNING_PAGE).hostname or "Normas Subsidiarias de Planeamiento" not in page:
            raise ValueError("La página municipal de instrumentos de planeamiento cambió o no es accesible")
        html, _ = self._get(PLANNING_RECORD)
        rows = parse_planning_record(html)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_RECORD, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
