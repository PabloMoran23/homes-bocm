"""Read-only capture of Nerpio's municipal notice boards and planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SEDE_BOARD = "https://nerpio.sedipualba.es/tablondeanuncios/default.aspx"
WEB_BOARD = "https://www.ayuntamientonerpio.es/tablon-de-anuncios"
BRIEF_BOARD = "https://www.ayuntamientonerpio.es/tablon-de-anuncios/anuncios-breves"
PLANNING_INDEX = "https://www.ayuntamientonerpio.es/urbanismo"
MAX_ARCHIVE_PAGES = 100
DATE_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
ARTICLE_ID = re.compile(r"attachmentsList_com_content_article_(\d+)")
MONTHS_ES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}


def _iso_dmy(value: str | None) -> str | None:
    match = DATE_DMY.search(value or "")
    if not match:
        return None
    day, month, year = (int(x) for x in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _iso_datetime(value: str | None) -> str | None:
    if not value:
        return None
    raw = value.strip()
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return _iso_dmy(raw)


def _spanish_date(match: re.Match[str] | None) -> str | None:
    if not match:
        return None
    day, month, year = match.groups()
    month_number = MONTHS_ES.get(month.lower())
    if not month_number:
        return None
    try:
        return date(int(year), month_number, int(day)).isoformat()
    except ValueError:
        return None


def _clean(node) -> str:
    return " ".join(node.get_text(" ", strip=True).split()) if node else ""


def parse_sede_list(html: str, board_url: str = SEDE_BOARD) -> list[dict[str, Any]]:
    """Parse all rows in the Sedipualba public list (all areas, no filters)."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.select("tr"):
        link = tr.select_one('a[href*="anuncio.aspx?id="]')
        cells = tr.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        target = urljoin(board_url, link.get("href", ""))
        query_id = parse_qs(urlparse(target).query).get("id", [""])[0]
        title = _clean(cells[-1])
        dates = DATE_DMY.findall(_clean(cells[-2]))
        if not title or not query_id:
            continue
        date_values = [_iso_dmy("/".join(parts)) for parts in dates]
        rows.append({
            "id": f"nerpio-sedipualba-{query_id}",
            "fuente": "sedipualba",
            "fuente_original": "Tablón de Anuncios Electrónico de Sedipualba",
            "sede": "nerpio.sedipualba.es",
            "documento_id": query_id,
            "titulo": title,
            "url": target,
            "url_tablero": board_url,
            "fecha_publicacion": date_values[0] if date_values else None,
            "fecha_fin": date_values[1] if len(date_values) > 1 else None,
        })
    return rows


def enrich_sede_detail(record: dict[str, Any], html: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    text = _clean(soup)
    stamp = re.search(r"Sello\s+de\s+tiempo\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if stamp:
        record["fecha_publicacion"] = _iso_dmy(stamp.group(1))
    attachments = []
    for a in soup.select('a[href*="documento.aspx"]'):
        href = urljoin(detail_url, a.get("href", ""))
        attachments.append({"titulo": _clean(a), "url": href})
    record["adjuntos"] = attachments
    record["descripcion"] = text[:6000]
    record["url"] = detail_url
    return record


def parse_joomla_page(html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Return every exposed article plus pagination links on one Joomla page."""
    soup = BeautifulSoup(html, "html.parser")
    result: dict[str, dict[str, Any]] = {}
    for item in soup.select('.item[itemprop="blogPost"]'):
        heading = item.select_one('[itemprop="headline"]')
        title = _clean(heading)
        if not title:
            continue
        article_match = ARTICLE_ID.search(str(item))
        article_id = article_match.group(1) if article_match else None
        article_link = heading.select_one('a[itemprop="url"][href]') if heading else None
        canonical = item.select_one('link[rel="canonical"]')
        href = article_link.get("href") if article_link else (canonical.get("href") if canonical else None)
        article_url = urljoin(page_url, href) if href else page_url
        if not article_id and href:
            path_match = re.search(r"/(\d+)-[^/]+/?$", urlparse(article_url).path)
            article_id = path_match.group(1) if path_match else None
        stable_key = article_id or hashlib.sha256(f"{article_url}|{title}".encode()).hexdigest()[:20]
        description_node = item.select_one(".item-intro") or item
        date_node = item.select_one('[itemprop="datePublished"], time[datetime]')
        published = _iso_datetime(
            (date_node.get("datetime") or date_node.get("content")) if date_node else None
        )
        attachments = []
        for a in item.select('a[href]'):
            target = urljoin(page_url, a.get("href", ""))
            path = urlparse(target).path.lower()
            if re.search(r"\.(pdf|docx?|xlsx?|odt|ods|png|jpe?g)$", path):
                attachments.append({"titulo": _clean(a), "url": target})
        result[stable_key] = {
            "id": f"nerpio-web-article-{stable_key}",
            "fuente": "web_municipal",
            "fuente_original": "Tablón anuncios municipal",
            "documento_id": article_id,
            "titulo": title,
            "url": article_url,
            "url_tablero": page_url,
            "descripcion": _clean(description_node)[:6000],
            "fecha_publicacion": published,
            "adjuntos": attachments,
        }
    pages = []
    for a in soup.select('a[href*="start="]'):
        target = urljoin(page_url, a.get("href", ""))
        start = parse_qs(urlparse(target).query).get("start", [""])[0]
        if (urlparse(target).hostname == urlparse(WEB_BOARD).hostname
                and re.fullmatch(r"\d+", start)):
            pages.append(target)
    return list(result.values()), list(dict.fromkeys(pages))


def _get(session: requests.Session, url: str, *, timeout: float = 30) -> str:
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    if not response.encoding or response.encoding.lower() == "iso-8859-1":
        response.encoding = response.apparent_encoding or "utf-8"
    return response.text


def _save_evidence(directory: str | None, url: str, html: str) -> None:
    if not directory:
        return
    target_dir = Path(directory)
    target_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()[:20]
    target = target_dir / f"{key}.html"
    target.write_text(html, encoding="utf-8")
    # Keep a reversible source URL mapping beside the captured page.
    target.with_suffix(".url.txt").write_text(url + "\n", encoding="utf-8")


class NerpioAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ayuntamientonerpio.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union of Sedipualba, the complete municipal archive and Anuncios Breves."""
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-nerpio/1.0")})
        evidence_dir = self.config.get("evidence_dir")
        by_id: dict[str, dict[str, Any]] = {}
        pages_visited: list[str] = []
        truncated = False

        sede_url = board_url or SEDE_BOARD
        try:
            sede_html = _get(session, sede_url)
            _save_evidence(evidence_dir, sede_url, sede_html)
            pages_visited.append(sede_url)
            sede_records = parse_sede_list(sede_html, sede_url)
            if not sede_records and not re.search(r"Anuncios publicados", sede_html, re.I):
                raise ValueError("La respuesta de Sedipualba no confirma un listado público")
            for record in sede_records:
                try:
                    detail_html = _get(session, record["url"])
                    _save_evidence(evidence_dir, record["url"], detail_html)
                    pages_visited.append(record["url"])
                    enrich_sede_detail(record, detail_html, record["url"])
                except (requests.RequestException, ValueError):
                    truncated = True
                by_id.setdefault(record["id"], record)
        except (requests.RequestException, ValueError):
            truncated = True

        # Crawl every public Joomla pagination link; no topic/date/category filters.
        queue = [WEB_BOARD]
        seen: set[str] = set()
        while queue and len(seen) < MAX_ARCHIVE_PAGES:
            page = queue.pop(0)
            if page in seen:
                continue
            seen.add(page)
            try:
                body = _get(session, page)
                _save_evidence(evidence_dir, page, body)
                pages_visited.append(page)
                records, next_pages = parse_joomla_page(body, page)
                if not records and not re.search(r"Tabl.n anuncios", body, re.I):
                    raise ValueError("La respuesta Joomla no confirma el archivo del tablón")
                for record in records:
                    by_id.setdefault(record["id"], record)
                queue.extend(url for url in next_pages if url not in seen and url not in queue)
            except (requests.RequestException, ValueError):
                truncated = True
                # Continue following already discovered pages where possible.
        if queue:
            truncated = True

        # A separate official page linked from the municipal board's navigation.
        try:
            body = _get(session, BRIEF_BOARD)
            _save_evidence(evidence_dir, BRIEF_BOARD, body)
            pages_visited.append(BRIEF_BOARD)
            records, _ = parse_joomla_page(body, BRIEF_BOARD)
            if not records and not re.search(r"Anuncios Breves", body, re.I):
                raise ValueError("La respuesta no confirma Anuncios Breves")
            for record in records:
                by_id.setdefault(record["id"], record)
        except (requests.RequestException, ValueError):
            truncated = True

        self.last_anuncios_pages = pages_visited
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=max(0, len(pages_visited) - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-nerpio/1.0")})
        index_html = _get(session, PLANNING_INDEX)
        soup = BeautifulSoup(index_html, "html.parser")
        rows = []
        for a in soup.select("a[href]"):
            title = _clean(a)
            if not re.search(r"Normas Subsidiarias|Catálogo de Caminos Públicos|PERI calles|Plan de Ordenación Municipal", title, re.I):
                continue
            url = urljoin(PLANNING_INDEX, a["href"])
            if urlparse(url).hostname != urlparse(PLANNING_INDEX).hostname:
                continue
            detail = BeautifulSoup(_get(session, url), "html.parser")
            text = _clean(detail.select_one("main") or detail.select_one("article") or detail)
            row_id = "nerpio-plan-" + hashlib.sha256(url.encode()).hexdigest()[:18]
            phase = None
            agreement_date = None
            if "/pom" in url:
                phase = "información pública"
                match = re.search(r"acuerdo del Ayuntamiento Pleno.{0,220}?fecha\s+(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", text, re.I)
                agreement_date = _spanish_date(match) if match else None
            elif "catalogo-de-caminos" in url:
                phase = "información previa"
                match = re.search(r"resoluci[oó]n\s+n[.]?[º°]?\s*\d+\s+de\s+fecha\s+(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", text, re.I)
                agreement_date = _spanish_date(match) if match else None
            rows.append({
                "id": row_id, "municipio": "Nerpio", "codigo_ine": "02055",
                "titulo": title, "tipo": "instrumento de planeamiento municipal",
                "fase": phase, "fecha": agreement_date, "fecha_publicacion": None, "fecha_aprob": None,
                "url": url, "inventory_url": PLANNING_INDEX, "source": "ayuntamiento",
                "origen": "inventario_planeamiento_oficial", "descripcion": text[:6000],
                "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
                "geometry_status": "Las páginas oficiales consultadas no aportan geometría ni coordenadas verificables",
            })
        if not rows:
            raise ValueError("El índice oficial de Urbanismo ya no expone instrumentos de planeamiento reconocidos")
        return {**self._write(Path(out_jsonl), rows), "source": PLANNING_INDEX, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(Path(out_jsonl), []), "status": "disabled", "reason": "No reliable public granted-licence register found"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
