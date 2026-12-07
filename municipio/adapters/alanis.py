"""Read Alanís's official electronic edict board and municipal bando archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE = "41002"
MUNICIPAL_BOARD = "https://sede.alanis.es/tablon-1.0/do/entradaPublica?ine=41002"
OFFICIAL_MIRROR = "https://portalag.dipusevilla.es/tablon-1.0/do/entradaPublica?ine=41002"
BANDO_LISTS = (
    "https://www.alanis.es/municipio/noticias_0001/",
    "https://www.alanis.es/ayuntamiento/gobierno/bandos/",
)
ROAD_INVENTORY_PAGE = "https://www.alanis.es/municipio/tablon-de-anuncios/"
MAX_PAGES = 100
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})")
_MONTHS_ES = {name: index for index, name in enumerate(
    ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"), 1
)}


def _iso(value: str | None) -> str | None:
    match = _DMY.search((value or "").strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_board_page(page: str, page_url: str, *, ine_code: str = INE) -> list[dict[str, Any]]:
    """Parse one electronic-board page, retaining every original category."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.tablaGrid")
    if table is None:
        if re.search(r"NO SE HAN ENCONTRADO ELEMENTOS", soup.get_text(" ", strip=True), re.I):
            return []
        raise ValueError(f"No recognized electronic-board table at {page_url}")
    rows: list[dict[str, Any]] = []
    for tr in table.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all("td", recursive=False)]
        if len(cells) < 11 or cells[0] != ine_code:
            continue
        _, reference, category, relative_document, _, title, origin, published, state, permanent_id, expires = cells[:11]
        if not title:
            continue
        document_url = urljoin(page_url, relative_document) if relative_document else page_url
        if urlparse(document_url).scheme != "https" or urlparse(document_url).hostname not in {
            "sede.alanis.es", "portalag.dipusevilla.es"
        }:
            raise ValueError(f"Unexpected announcement URL at {page_url}")
        identity = reference or hashlib.sha256(f"{title}|{published}|{document_url}".encode()).hexdigest()[:20]
        expediente_match = re.search(r"\bEXPEDIENTE\s*[:Nº#-]?\s*([A-Z0-9][A-Z0-9/_-]+)", title, re.I)
        stable_id = f"alanis-tablon-{ine_code}-{identity}"
        attachment = {"titulo": title, "url": document_url}
        rows.append({
            "id": stable_id,
            "fuente": "tablon_electronico_alanis",
            "codigo_ine": ine_code,
            "titulo": title,
            "url": document_url,
            "source_url": page_url,
            "referencia": reference or None,
            "expediente": expediente_match.group(1) if expediente_match else None,
            "fecha_publicacion": _iso(published),
            "fecha_fin": _iso(expires),
            "categoria_original": category or None,
            "procedimiento": None,
            "origen": origin or None,
            "estado_publicacion": state or None,
            "identificador_documento_permanente": permanent_id or None,
            "descripcion": None,
            "adjuntos": [attachment],
        })
    return rows


def parse_bandos_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str], int | None, int | None]:
    """Parse a municipal Bandos listing and expose pagination/total evidence."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for item in soup.select("li.elementoListado"):
        anchor = item.select_one("h3 a[href], a.enlace_elemento[href], a[href*='/municipio/noticias/']")
        if not anchor:
            continue
        target = urljoin(page_url, anchor.get("href", ""))
        if urlparse(target).hostname != "www.alanis.es" or "/municipio/noticias/" not in urlparse(target).path:
            continue
        title = anchor.get("title") or (item.select_one("h3").get_text(" ", strip=True) if item.select_one("h3") else "")
        if not title:
            continue
        slug = urlparse(target).path.rstrip("/").rsplit("/", 1)[-1]
        stable_id = "alanis-bando-" + hashlib.sha256(slug.encode()).hexdigest()[:20]
        date_node = item.select_one(".fecha_elemento")
        summary = item.select_one(".contenido_elemento")
        description = summary.get_text(" ", strip=True) if summary else None
        rows[stable_id] = {
            "id": stable_id,
            "fuente": "bandos_alanis",
            "codigo_ine": INE,
            "titulo": title,
            "url": target,
            "source_url": page_url,
            "fecha_publicacion": _iso(date_node.get_text(" ", strip=True) if date_node else None),
            "fecha_fin": None,
            "categoria_original": "Bandos",
            "procedimiento": None,
            "origen": None,
            "descripcion": description,
            "adjuntos": [],
        }
    next_pages: list[str] = []
    for anchor in soup.select("a[href]"):
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        if anchor.get("rel") == ["next"] or label in {"siguiente", "next", ">", "»", "›"}:
            target = urljoin(page_url, anchor["href"])
            if urlparse(target).hostname == "www.alanis.es":
                next_pages.append(target)
    text = soup.get_text(" ", strip=True)
    count_match = re.search(r"Resultados del\s+(\d+)\s+al\s+(\d+)\s+de\s+(\d+)", text, re.I)
    shown_end = int(count_match.group(2)) if count_match else None
    total = int(count_match.group(3)) if count_match else None
    return list(rows.values()), list(dict.fromkeys(next_pages)), shown_end, total


def parse_municipal_publication(page: str, page_url: str) -> list[dict[str, Any]]:
    """Capture the standalone public-roads inventory publication linked from the municipal site."""
    soup = BeautifulSoup(page, "html.parser")
    body = soup.select_one(".contenedor-cuerpo")
    if body is None or "inventario de los caminos públicos" not in body.get_text(" ", strip=True).lower():
        raise ValueError(f"Expected public-roads inventory publication not found at {page_url}")
    text = body.get_text(" ", strip=True)
    match = re.search(r"Con fecha\s+(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})\s+se aprobó", text, re.I)
    agreement_date = None
    if match:
        day, month, year = int(match.group(1)), _MONTHS_ES.get(match.group(2).lower()), int(match.group(3))
        if month:
            try:
                agreement_date = date(year, month, day).isoformat()
            except ValueError:
                pass
    attachments = []
    for anchor in body.select(".bloqueContenido a[href]"):
        href = urljoin(page_url, anchor["href"])
        heading = anchor.find_parent(class_="bloqueContenido")
        heading_node = heading.select_one("h3") if heading else None
        title = heading_node.get_text(" ", strip=True) if heading_node else anchor.get_text(" ", strip=True)
        if title or href:
            attachments.append({"titulo": title or Path(urlparse(href).path).name, "url": href})
    return [{
        "id": "alanis-municipal-inventario-caminos",
        "fuente": "publicacion_municipal_alanis",
        "codigo_ine": INE,
        "titulo": "Inventario de Caminos Públicos",
        "url": page_url,
        "source_url": page_url,
        "fecha_publicacion": None,
        "fecha_acuerdo": agreement_date,
        "fecha_fin": None,
        "categoria_original": None,
        "procedimiento": None,
        "origen": None,
        "descripcion": text,
        "adjuntos": attachments,
    }]


def _board_pages(page: str, page_url: str) -> list[str]:
    soup = BeautifulSoup(page, "html.parser")
    current = parse_qs(urlparse(page_url).query).get("d-16544-p", ["1"])[0]
    try:
        current_page = int(current)
    except ValueError:
        current_page = 1
    urls: list[str] = []
    for anchor in soup.select("form a[href]"):
        href = anchor.get("href", "")
        query = parse_qs(urlparse(href).query)
        if "d-16544-p" not in query:
            continue
        try:
            target_page = int(query["d-16544-p"][0])
        except ValueError:
            continue
        # Displaytag includes links to earlier pages as well as a forward arrow.
        # Following those creates session-id variants of a 1↔2 loop.
        if target_page <= current_page:
            continue
        target = urljoin(page_url, href)
        if urlparse(target).hostname == urlparse(page_url).hostname:
            urls.append(target)
    return list(dict.fromkeys(urls))


def _board_record_range(page: str) -> tuple[int | None, int | None]:
    text = BeautifulSoup(page, "html.parser").get_text(" ", strip=True)
    match = re.search(r"Registros:\s*(\d+)\s*,\s*mostrando del\s+(\d+)\s+al\s+(\d+)", text, re.I)
    if not match:
        return None, None
    total, _, shown_end = (int(value) for value in match.groups())
    return shown_end, total


class AlanisAyuntamientoAdapter(AyuntamientoAdapter):
    """Union reader for both official board mirrors and both bando indexes."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.alanis.es")
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": "homes-municipio-alanis/1.0 (public read-only capture)"})
        self._capture: list[dict[str, Any]] = []

    def _get(self, url: str) -> tuple[str, str]:
        response = self._session.get(url, timeout=30)
        response.raise_for_status()
        final_url = response.url
        if urlparse(final_url).scheme != "https":
            raise ValueError(f"Unexpected non-HTTPS redirect: {final_url}")
        text = response.text
        self._capture.append({"url": final_url, "status": response.status_code, "bytes": len(response.content)})
        evidence_dir = self.config.get("evidence_dir")
        if evidence_dir:
            folder = Path(evidence_dir)
            folder.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256(final_url.encode()).hexdigest()[:16]
            (folder / f"alanis-source-{digest}.html").write_bytes(response.content)
        return text, final_url

    def _write_capture_log(self, *, counts: dict[str, int], truncated: bool) -> None:
        evidence_dir = self.config.get("evidence_dir")
        if evidence_dir:
            path = Path(evidence_dir) / "alanis-capture.json"
            path.write_text(json.dumps({
                "feeds": [MUNICIPAL_BOARD, OFFICIAL_MIRROR, *BANDO_LISTS, ROAD_INVENTORY_PAGE],
                "pages_visited": self._capture,
                "counts": counts,
                "truncated": truncated,
            }, ensure_ascii=False, indent=2), encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        all_rows: dict[str, dict[str, Any]] = {}
        truncated = False
        board_sources = list(dict.fromkeys((board_url, MUNICIPAL_BOARD, OFFICIAL_MIRROR)))
        for root in board_sources:
            visited: set[str] = set()
            pending = [root]
            source_count = 0
            while pending:
                if source_count >= MAX_PAGES:
                    truncated = True
                    break
                url = pending.pop(0)
                if url in visited:
                    truncated = True
                    continue
                visited.add(url)
                try:
                    page, final_url = self._get(url)
                    records = parse_board_page(page, final_url)
                except Exception:
                    truncated = True
                    continue
                source_count += 1
                next_pages = _board_pages(page, final_url)
                shown_end, total = _board_record_range(page)
                if total is not None and shown_end is not None and shown_end < total and not next_pages:
                    truncated = True
                for record in records:
                    prior = all_rows.get(record["id"])
                    if prior:
                        prior["source_urls"] = list(dict.fromkeys([*prior.get("source_urls", [prior["source_url"]]), record["source_url"]]))
                    else:
                        record["source_urls"] = [record["source_url"]]
                        all_rows[record["id"]] = record
                for target in next_pages:
                    if target in visited:
                        truncated = True
                        continue
                    if len(visited) + len(pending) >= MAX_PAGES:
                        truncated = True
                        break
                    pending.append(target)
                # Empty board is complete only when the page presents the official empty-state text.
                if not records and "NO SE HAN ENCONTRADO ELEMENTOS" not in BeautifulSoup(page, "html.parser").get_text(" ", strip=True).upper():
                    truncated = True

        bandos_pages_total = 0
        for root in BANDO_LISTS:
            pending = [root]
            visited: set[str] = set()
            while pending:
                if bandos_pages_total >= MAX_PAGES:
                    truncated = True
                    break
                url = pending.pop(0)
                if url in visited:
                    truncated = True
                    continue
                visited.add(url)
                bandos_pages_total += 1
                try:
                    page, final_url = self._get(url)
                    records, next_pages, shown_end, total = parse_bandos_page(page, final_url)
                except Exception:
                    truncated = True
                    continue
                for record in records:
                    prior = all_rows.get(record["id"])
                    if prior:
                        prior["source_urls"] = list(dict.fromkeys([*prior.get("source_urls", [prior["source_url"]]), record["source_url"]]))
                    else:
                        record["source_urls"] = [record["source_url"]]
                        all_rows[record["id"]] = record
                if total is not None and shown_end is not None and shown_end < total and not next_pages:
                    truncated = True
                for target in next_pages:
                    if target in visited:
                        truncated = True
                    else:
                        pending.append(target)

        try:
            page, final_url = self._get(ROAD_INVENTORY_PAGE)
            for record in parse_municipal_publication(page, final_url):
                all_rows.setdefault(record["id"], record)
        except Exception:
            truncated = True

        # Fetch each bando detail once, retaining available official document links and full text.
        for record in list(all_rows.values()):
            if record["fuente"] != "bandos_alanis":
                continue
            try:
                detail, detail_url = self._get(record["url"])
                detail_soup = BeautifulSoup(detail, "html.parser")
                body = detail_soup.select_one(".contenedor-cuerpo, article, .contenido_noticia, .contenido_elemento, main")
                if body:
                    record["descripcion"] = body.get_text(" ", strip=True) or record["descripcion"]
                ignored = {"bando", "aviso", "documento", "descargar", "municipal", "oficial", "para", "del", "de", "la", "el", "en", "y", "las", "los"}
                title_words = set(re.findall(r"[a-z0-9]+", record["titulo"].lower())) - ignored
                for anchor in (body.select("a[href]") if body else []):
                    href = urljoin(detail_url, anchor["href"])
                    path = urlparse(href).path.lower()
                    if "obtenerdocumentourlpermanente" in path or path.endswith((".pdf", ".doc", ".docx", ".odt")):
                        attachment_title = anchor.get_text(" ", strip=True) or Path(path).name
                        attachment_words = set(re.findall(r"[a-z0-9]+", attachment_title.lower())) - ignored
                        if title_words and not title_words.intersection(attachment_words):
                            continue
                        item = {"titulo": attachment_title, "url": href}
                        if item not in record["adjuntos"]:
                            record["adjuntos"].append(item)
            except Exception:
                truncated = True

        self._write_capture_log(counts={
            "deduplicated_notices": len(all_rows),
            "electronic_board": sum(1 for row in all_rows.values() if row["fuente"] == "tablon_electronico_alanis"),
            "bandos": sum(1 for row in all_rows.values() if row["fuente"] == "bandos_alanis"),
            "standalone_municipal_publications": sum(1 for row in all_rows.values() if row["fuente"] == "publicacion_municipal_alanis"),
        }, truncated=truncated)
        clicks = sum(1 for item in self._capture if "/do/anuncio/listado" in urlparse(item["url"]).path)
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=clicks, truncated=truncated)

    # This municipality does not currently expose a reliable planning feed or public licence register.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified current planning publication feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
