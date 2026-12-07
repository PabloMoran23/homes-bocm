"""Read-only capture of La Albuera's public notices and municipal archives."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

PUBLICATIONS_URL = "https://prodirectseguridad.com/transparencia_albuera/publicaciones.php"
WP_ANNOUNCEMENTS_URL = "https://laalbuera.com/category/anuncios/"
SEAT_BOARD_URL = "https://accede.dip-badajoz.es/portal/noEstatica.do?ent_id=14&idioma=1&opc_id=268&pes_cod=2"
SEAT_API_URL = "https://accede.dip-badajoz.es/sede/tablonElectronico.do?pes_cod=2&ent_id=14&idioma=1"
USER_AGENT = "homes-municipio-la-albuera/1.0"
MAX_ARCHIVE_PAGES = 100
MAX_WP_DETAILS = 200


def _text(node) -> str:
    return " ".join(node.get_text(" ", strip=True).split()) if node else ""


def _date(value: str) -> str | None:
    value = (value or "").strip()
    for fmt in ("%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _stable_id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]
    return f"la-albuera-{source}-{digest}"


def parse_publications(html: str, page_url: str = PUBLICATIONS_URL) -> list[dict[str, Any]]:
    """Parse all rows in the municipal transparency publication archive."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find(id="tabla-publicaciones")
    if table is None:
        raise ValueError("La página de Publicaciones ya no contiene tabla-publicaciones")
    rows = []
    for tr in table.select("tbody tr"):
        title = _text(tr.find(id=re.compile(r"^nombre_")))
        date_text = _text(tr.find(id=re.compile(r"^fecha_")))
        link = tr.select_one("a[href]")
        if not title or link is None:
            raise ValueError("Fila de Publicaciones sin título o documento")
        document_url = urljoin(page_url, link["href"])
        if urlparse(document_url).hostname != "prodirectseguridad.com" or "/transparencia_albuera/archivos/publicaciones/" not in urlparse(document_url).path:
            raise ValueError("Enlace documental fuera del archivo municipal de Publicaciones")
        row_id = tr.get("id") or tr.get("data-id") or document_url
        rows.append({
            "id": _stable_id("publicaciones", str(row_id) + "|" + document_url),
            "fuente": "transparencia_municipal_publicaciones",
            "url": document_url,
            "source_url": page_url,
            "titulo": title,
            "fecha_publicacion": _date(date_text),
            "fecha_fuente": date_text,
            "categoria": None,
            "procedimiento": None,
            "adjuntos": [{"titulo": title, "url": document_url}],
            "archivo": urlparse(document_url).path.rsplit("/", 1)[-1],
        })
    return rows


def _post_id(article) -> str:
    for token in article.get("class", []):
        match = re.fullmatch(r"post-(\d+)", token)
        if match:
            return match.group(1)
    link = article.select_one("h1 a[href], h2 a[href], h3 a[href]")
    return link["href"] if link else _text(article)


def parse_wp_page(html: str, page_url: str = WP_ANNOUNCEMENTS_URL) -> tuple[list[dict[str, Any]], str | None]:
    """Parse announcement cards and expose the next archive page, if present."""
    soup = BeautifulSoup(html, "html.parser")
    articles = soup.select("article.category-anuncios")
    if not articles:
        raise ValueError("La página no contiene artículos de la categoría municipal Anuncios")
    rows = []
    for article in articles:
        heading = article.select_one("h1 a[href], h2 a[href], h3 a[href], .entry-title a[href]")
        if heading is None:
            continue
        title = _text(heading)
        post_url = urljoin(page_url, heading["href"])
        if urlparse(post_url).hostname != "laalbuera.com":
            continue
        time_tag = article.select_one("time[datetime], .updated")
        date_value = ((time_tag.get("datetime") or _text(time_tag))[:10] if time_tag else "")
        rows.append({
            "id": _stable_id("web-anuncios", _post_id(article)),
            "fuente": "web_municipal_anuncios",
            "url": post_url,
            "source_url": page_url,
            "titulo": title,
            "fecha_publicacion": _date(date_value),
            "categoria": "Anuncios",
            "procedimiento": None,
            "adjuntos": [],
        })
    if not rows:
        raise ValueError("La página Anuncios no produjo registros")
    next_link = soup.select_one("a.next, a.next-page, .pagination-next a, a[rel=next]")
    next_url = urljoin(page_url, next_link["href"]) if next_link and next_link.get("href") else None
    return rows, next_url


def parse_wp_detail(html: str, post_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    body = soup.select_one(".post-content, .entry-content, .fusion-post-content")
    title = _text(soup.select_one("h1.entry-title, .entry-title, h1, .fusion-title-heading"))
    if body is None or not title:
        raise ValueError(f"El artículo municipal no tiene título/cuerpo: {post_url}")
    attachments = []
    for anchor in body.select("a[href]"):
        target = urljoin(post_url, anchor["href"])
        if urlparse(target).scheme in {"http", "https"} and re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)", urlparse(target).path, re.I):
            attachments.append({"titulo": _text(anchor) or urlparse(target).path.rsplit("/", 1)[-1], "url": target})
    description = _text(body)
    published = soup.select_one("time[datetime], .updated")
    published_text = (published.get("datetime") or _text(published))[:10] if published else ""
    return {"titulo": title, "descripcion": description, "fecha_publicacion": _date(published_text), "adjuntos": attachments}


def _dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Union source records by exact normalized title/date, retaining links."""
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        title_key = re.sub(r"\W+", " ", row.get("titulo", "").casefold(), flags=re.UNICODE).strip()
        key = (title_key, row.get("fecha_publicacion") or "")
        current = by_key.get(key)
        if current is None:
            by_key[key] = dict(row)
            continue
        current["fuentes"] = sorted(set(current.get("fuentes", [current["fuente"]])) | {row["fuente"]})
        current["source_urls"] = sorted(set(current.get("source_urls", [current["source_url"]])) | {row["source_url"]})
        current["adjuntos"] = list({item["url"]: item for item in current.get("adjuntos", []) + row.get("adjuntos", [])}.values())
        current["url_alternativas"] = sorted(set(current.get("url_alternativas", [])) | {row["url"]})
        if not current.get("descripcion") and row.get("descripcion"):
            current["descripcion"] = row["descripcion"]
        if not current.get("categoria") and row.get("categoria"):
            current["categoria"] = row["categoria"]
    # IDs based on canonical title/date keep deduplicated IDs stable across feeds.
    for (title, date), row in by_key.items():
        row["id"] = _stable_id("notice", title + "|" + date)
        row.setdefault("fuentes", [row["fuente"]])
        row.setdefault("source_urls", [row["source_url"]])
    return list(by_key.values())


class LaAlbueraAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the seat, its municipal notices archive, and public documents."""

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://laalbuera.com")
        self.fetch = (config or {}).get("fetch") or self._fetch

    @staticmethod
    def _fetch(url: str, *, data=None, headers=None) -> requests.Response:
        return requests.post(url, data=data, headers=headers, timeout=30) if data is not None else requests.get(url, headers=headers, timeout=30)

    def _read_archive(self) -> tuple[list[dict[str, Any]], int, bool]:
        url = PUBLICATIONS_URL
        visited: set[str] = set()
        records: list[dict[str, Any]] = []
        pages = 0
        truncated = False
        while url:
            if url in visited or pages >= MAX_ARCHIVE_PAGES:
                truncated = True
                break
            visited.add(url)
            response = self.fetch(url, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            records.extend(parse_publications(response.text, response.url))
            pages += 1
            soup = BeautifulSoup(response.text, "html.parser")
            next_link = soup.select_one("a[rel=next], .pagination-next a, a.next-page")
            url = urljoin(response.url, next_link["href"]) if next_link and next_link.get("href") else None
        return records, pages, truncated

    def _read_wp(self) -> tuple[list[dict[str, Any]], int, int, bool]:
        url = WP_ANNOUNCEMENTS_URL
        visited: set[str] = set()
        records: list[dict[str, Any]] = []
        details = 0
        truncated = False
        while url:
            if url in visited or len(visited) >= MAX_ARCHIVE_PAGES:
                truncated = True
                break
            visited.add(url)
            response = self.fetch(url, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            page_rows, next_url = parse_wp_page(response.text, response.url)
            records.extend(page_rows)
            for record in page_rows:
                if details >= MAX_WP_DETAILS:
                    truncated = True
                    break
                detail_response = self.fetch(record["url"], headers={"User-Agent": USER_AGENT})
                detail_response.raise_for_status()
                details += 1
                record.update(parse_wp_detail(detail_response.text, detail_response.url))
                record["source_url"] = response.url
            if truncated:
                break
            url = next_url
        return records, len(visited), details, truncated

    def _read_seat_board(self) -> tuple[list[dict[str, Any]], bool, int]:
        """Read the public Diputación hosted Tablón Virtual JSON endpoint."""
        page = self.fetch(SEAT_BOARD_URL, headers={"User-Agent": USER_AGENT})
        page.raise_for_status()
        soup = BeautifulSoup(page.content, "html.parser", from_encoding="latin1")
        token = soup.select_one("input[name=CSRFToken]")
        if token is None or not token.get("value"):
            raise ValueError("El Tablón Virtual no expone token de lectura pública")
        response = self.fetch(SEAT_API_URL, data={
            "opcion": "consultar", "opc_id": "268", "ent_id": "14",
            "subseccion": "TABLON VIRTUAL", "CSRFToken": token["value"],
        }, headers={"User-Agent": USER_AGENT, "X-Requested-With": "XMLHttpRequest", "Referer": SEAT_BOARD_URL})
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or payload.get("error"):
            message = payload.get("msgError") if isinstance(payload, dict) else "respuesta JSON inválida"
            raise ValueError(f"El Tablón Virtual no permite consultar la sección anunciada: {message}")
        records = []
        for item in payload.get("listaDocumentos", []) or []:
            title = str(item.get("docNom") or "").strip()
            if not title:
                continue
            document = urljoin(SEAT_API_URL, f"/sede/tablonElectronico.do?opc_id=268&aDoc=F&documento={item.get('docId', '')}&codVerif={item.get('codVerif', '')}")
            records.append({"id": _stable_id("sede", str(item.get("docId") or title)), "fuente": "tablon_virtual_sede", "url": document, "source_url": SEAT_BOARD_URL, "titulo": title,
                "fecha_publicacion": _date(item.get("docFpu", "")), "fecha_fin": _date(item.get("docFca", "")), "categoria": None, "procedimiento": None,
                "adjuntos": [{"titulo": title, "url": document}]})
        # Current implementation returns complete result arrays; subsections need traversal if ever offered.
        if payload.get("listaSubsecciones"):
            raise ValueError("El tablón ha incorporado subsecciones no cubiertas")
        return records, False, 1

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: list[dict[str, Any]] = []
        truncated = False
        clicks = 0
        for reader in (self._read_seat_board,):
            try:
                found, partial, visited = reader()
                rows.extend(found)
                truncated = truncated or partial
                clicks += visited
            except Exception:
                # The two archives remain usable, but preserve this gap explicitly.
                truncated = True
        try:
            found, pages, partial = self._read_archive()
            rows.extend(found)
            clicks += pages
            truncated = truncated or partial
        except Exception:
            truncated = True
        try:
            found, pages, details, partial = self._read_wp()
            rows.extend(found)
            clicks += pages + details
            truncated = truncated or partial
        except Exception:
            truncated = True
        if not rows:
            raise ValueError("No se pudo capturar ningún aviso de las fuentes municipales")
        return BoardResult(board_url=board_url, anuncios=_dedupe(rows), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un feed municipal actual de planeamiento; SITEX y la ficha EIEL provincial son inventarios o consultas estáticas, no un feed de expedientes municipales."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público y fiable de licencias municipales."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
