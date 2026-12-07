"""Read Trazo's public electronic notice board and its notice documents."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://sede.concellodetrazo.es/sxc/es/informacion/tablon/index.html"
PLANNING_URL = "https://siotuga.xunta.gal/siotuga/inventario?inv=1&idconcello=15086"
SIOTUGA_BASE = "https://siotuga.xunta.gal/siotuga/"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_EXPEDIENTE = re.compile(r"\bEXP(?:EDIENTE)?\s*:\s*([^\s]+)", re.I)
_DOCUMENT = re.compile(r"/ANUNCIO_PROG_([0-9]+)(?:\.html|_)", re.I)
_MAX_PAGES = 100
_PLANNING_CLASSES = (14, 13, 16, 18)


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _text(node) -> str:
    return " ".join(node.get_text(" ", strip=True).split()) if node else ""


def parse_listing(page: str, page_url: str) -> tuple[list[dict], list[int]]:
    """Return all notice cards and linked page numbers from one board page."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for card in soup.select(".noticia"):
        link = card.select_one('h3 a[href*="/informacion/tablon/"]')
        if not link:
            continue
        source_url = urljoin(page_url, link["href"])
        parsed = urlparse(source_url)
        match = _DOCUMENT.search(parsed.path)
        if parsed.hostname != "sede.concellodetrazo.es" or not match:
            continue
        paragraphs = card.find_all("p", recursive=False)
        rows.append({
            "documento_id": match.group(1),
            "url": source_url,
            "categoria": _text(link),
            "fecha_publicacion": _iso(_text(card.select_one("p.fecha"))),
            "titulo": _text(paragraphs[-1]) if paragraphs else _text(link),
        })
    pages = []
    for link in soup.select('#pagination a[href]'):
        query = parse_qs(urlparse(urljoin(page_url, link["href"])).query)
        try:
            number = int(query.get("page", [""])[0])
        except ValueError:
            continue
        if number > 0:
            pages.append(number)
    return rows, pages


def parse_detail(page: str, source_url: str) -> dict:
    """Extract metadata and attachment URLs present on an individual notice."""
    soup = BeautifulSoup(page, "html.parser")
    category_node = next((h for h in soup.select("h2") if _text(h) and "tablon" not in _text(h).lower()), None)
    category = _text(category_node)
    content = soup.select_one("contenido")
    body = _text(content)
    expediente_match = _EXPEDIENTE.search(body)
    expediente = expediente_match.group(1).rstrip(".,;") if expediente_match else None
    description = _EXPEDIENTE.sub("", body).strip(" \n:-") if expediente else body
    attachments = []
    for link in soup.select('a[href]'):
        href = urljoin(source_url, link["href"])
        parsed = urlparse(href)
        if parsed.hostname != "sede.concellodetrazo.es" or "/recursos/downloads/Tablon/" not in parsed.path:
            continue
        attachments.append({"titulo": _text(link), "url": href})
    date_text = ""
    if category_node:
        parent = category_node.parent
        date_text = _text(parent)
    return {
        "categoria": category or None,
        "fecha_publicacion": _iso(date_text),
        "expediente": expediente,
        "descripcion": description or None,
        "adjuntos": attachments,
    }


def parse_planning_records(records: list[dict], inventory_url: str = PLANNING_URL) -> list[dict]:
    """Map SIOTUGA's municipal planning inventory without adding inferred dates."""
    rows = {}
    for item in records:
        document_id = str(item.get("id") or "").strip()
        title = str(item.get("docnome") or item.get("figura") or "").strip()
        if not document_id or not title:
            continue
        record = {
            "id": f"trazo-siotuga-{document_id}",
            "documento_id": document_id,
            "municipio": "Trazo",
            "codigo_ine": "15086",
            "titulo": title,
            "tipo": str(item.get("figura") or "planeamiento urbanístico"),
            "fecha_acuerdo": item.get("fechaaddef") or None,
            "fecha_publicacion": item.get("fechadog") or None,
            "fecha_publicacion_bop": item.get("fechabop") or None,
            "fecha_normativa_bop": item.get("fechanormativabop") or None,
            "incidencias_juridicas": item.get("incidencias_iuris"),
            "url": inventory_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_siotuga",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        rows.setdefault(record["id"], record)
    return list(rows.values())


class TrazoAyuntamientoAdapter(AyuntamientoAdapter):
    """Custom reader for the municipal notice board hosted by Diputación."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        origin = urlparse(BOARD_URL)
        candidate = urlparse(board_url)
        if candidate.scheme != "https" or candidate.netloc != origin.netloc or candidate.path != origin.path:
            raise ValueError(f"Unexpected Trazo board URL: {board_url}")
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-trazo/1.0"}

        def get(url: str) -> str:
            response = session.get(url, timeout=30, headers=headers)
            response.raise_for_status()
            if urlparse(response.url).hostname != origin.netloc:
                raise ValueError(f"Unexpected redirect from Trazo board: {response.url}")
            return response.text

        rows_by_id: dict[str, dict] = {}
        pages_to_visit = [board_url]
        seen_urls: set[str] = set()
        truncated = False
        page_count = 0
        while pages_to_visit:
            page_url = pages_to_visit.pop(0)
            if page_url in seen_urls:
                truncated = True
                break
            if page_count >= _MAX_PAGES:
                truncated = True
                break
            seen_urls.add(page_url)
            page_count += 1
            try:
                page = get(page_url)
            except (requests.RequestException, ValueError):
                truncated = True
                break
            page_rows, page_numbers = parse_listing(page, page_url)
            if not page_rows and not re.search(r"Tabl[oó]n de anuncios", BeautifulSoup(page, "html.parser").get_text(" ", strip=True), re.I):
                truncated = True
                break
            for number in sorted(set(page_numbers)):
                if number == 1:
                    continue  # page=1 is an alias for the initial page
                next_url = urljoin(BOARD_URL, f"?page={number}")
                if next_url not in seen_urls and next_url not in pages_to_visit:
                    pages_to_visit.append(next_url)
            for item in page_rows:
                identity = item["documento_id"]
                record = {
                    "id": f"trazo-sede-anuncio-{identity}",
                    "fuente": "sede_electronica_trazo",
                    "documento_id": identity,
                    **item,
                }
                try:
                    detail = parse_detail(get(item["url"]), item["url"])
                    if detail.get("categoria"):
                        record["categoria"] = detail["categoria"]
                    if detail.get("fecha_publicacion"):
                        record["fecha_publicacion"] = detail["fecha_publicacion"]
                    record.update({k: v for k, v in detail.items() if k not in {"categoria", "fecha_publicacion"}})
                except (requests.RequestException, ValueError):
                    truncated = True
                    record["adjuntos"] = []
                rows_by_id.setdefault(record["id"], record)
        return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()), clicks=max(0, page_count - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "status": "ok"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-trazo/1.0"}
        response = session.get(PLANNING_URL, timeout=30, headers=headers)
        response.raise_for_status()
        if urlparse(response.url).hostname != "siotuga.xunta.gal":
            raise ValueError(f"Unexpected SIOTUGA redirect: {response.url}")
        token_match = re.search(r"id=['\"]token['\"]\s+name=['\"]token['\"]\s+value=['\"]([^'\"]+)", response.text)
        if not token_match:
            raise ValueError("SIOTUGA inventory response lacks its public request token")
        token = token_match.group(1)
        records = []
        for document_class in _PLANNING_CLASSES:
            query = session.post(
                urljoin(SIOTUGA_BASE, "assets/inventario/query_document.php"),
                data={"id": "15086", "token": token, "idclase": str(document_class)},
                timeout=30,
                headers=headers,
            )
            query.raise_for_status()
            if urlparse(query.url).hostname != "siotuga.xunta.gal":
                raise ValueError(f"Unexpected SIOTUGA query redirect: {query.url}")
            payload = query.json()
            if payload is None:
                continue
            if not isinstance(payload, list):
                raise ValueError(f"Unexpected SIOTUGA inventory response for class {document_class}")
            records.extend(payload)
        return self._write(out_jsonl, parse_planning_records(records))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
