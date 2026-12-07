"""Puntagorda official notices and planning archive adapter."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


ARCHIVE_URL = "https://www.puntagorda.es/ayuntamiento/anuncios-oficiales/"
CATEGORY_URL = "https://www.puntagorda.es/category/anuncios-oficiales/"
PLANNING_ARCHIVE_URL = (
    "https://www3.gobiernodecanarias.org/aplicaciones/archivoplaneamientopt/"
    "pages/consulta/islaMunicipio.jsp?municipio=29&provincia=38"
)
PLANNING_DATASET_URL = "https://opendata.sitcan.es/dataset/planeamiento-urbanistico-de-puntagorda"
PLANNING_FILE_URL = "https://opendata.sitcan.es/upload/planeamiento/fip/380295_e5e2566e47eb3c1335779dc2e4ad0537.zip"
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(r"\b\d{1,2}\s+de\s+[A-Za-zÁÉÍÓÚáéíóú]+\s+de\s+\d{4}\b", re.I)


def _iso_spanish_date(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    parts = re.search(r"(\d{1,2})\s+de\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+de\s+(\d{4})", match.group(), re.I)
    if not parts:
        return None
    day, month_name, year = parts.groups()
    month = _MONTHS.get(month_name.lower())
    if not month:
        return None
    try:
        return date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def parse_official_archive(page: str, archive_url: str = ARCHIVE_URL) -> list[dict]:
    """Parse all document rows in the municipality's legacy official-notices archive."""
    soup = BeautifulSoup(page, "html.parser")
    tables = soup.select("table.tbAnuncios")
    if not tables:
        raise ValueError("La página no contiene el listado municipal tbAnuncios")
    records: dict[str, dict] = {}
    for table in tables:
        current_date: str | None = None
        for row in table.select("tr"):
            cells = row.find_all("td", recursive=False)
            anchors = row.select("a[href]")
            if not anchors:
                current_date = _iso_spanish_date(row.get_text(" ", strip=True)) or current_date
                continue
            candidates = []
            for cell in cells:
                text = cell.get_text(" ", strip=True)
                for linked_text in (a.get_text(" ", strip=True) for a in cell.select("a[href]")):
                    if linked_text:
                        text = text.replace(linked_text, " ")
                text = re.sub(r"\s+", " ", text).strip(" |\u00a0")
                if text and not _DATE.search(text):
                    candidates.append(text)
            title = max(candidates, key=len, default="")
            primary = next((a for a in anchors if "leer documento" in a.get_text(" ", strip=True).lower()), anchors[0])
            target = urljoin(archive_url, primary["href"])
            if urlparse(target).scheme not in {"http", "https"}:
                continue
            notice_title = title or unquote(urlparse(target).path.rsplit("/", 1)[-1]).rsplit(".", 1)[0]
            identity = hashlib.sha256(target.encode("utf-8")).hexdigest()[:24]
            attachments = []
            for anchor in anchors:
                attachment_url = urljoin(archive_url, anchor["href"])
                if anchor is primary or urlparse(attachment_url).scheme not in {"http", "https"}:
                    continue
                attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": attachment_url})
            records.setdefault(identity, {
                    "id": f"puntagorda-archivo-{identity}",
                    "fuente": "archivo_municipal_puntagorda",
                    "sede": "www.puntagorda.es",
                    "documento_id": identity,
                    "url": target,
                    "url_fuente": archive_url,
                    "titulo": notice_title,
                    "descripcion": notice_title,
                    "categoria": "Anuncios Oficiales",
                    "fecha_publicacion": current_date,
                    "adjuntos": attachments,
                })
    return list(records.values())


def parse_category_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one page of the official WordPress notice category and its next link."""
    soup = BeautifulSoup(page, "html.parser")
    articles = soup.select("article")
    if not articles:
        raise ValueError("La página de categoría no contiene artículos")
    rows = []
    for article in articles:
        title_link = article.select_one(".entry-title a[href]") or article.select_one("h2 a[href]")
        if not title_link:
            # A post with a missing title still remains part of the unfiltered category.
            title_link = next((a for a in article.select("a[href]")
                               if urlparse(urljoin(page_url, a["href"])).hostname == "www.puntagorda.es"
                               and "/category/" not in urlparse(urljoin(page_url, a["href"])).path
                               and "/author/" not in urlparse(urljoin(page_url, a["href"])).path), None)
        if not title_link:
            raise ValueError("Artículo sin enlace de publicación reconocible")
        post_url = urljoin(page_url, title_link["href"])
        if urlparse(post_url).hostname != "www.puntagorda.es":
            continue
        title = title_link.get_text(" ", strip=True)
        direct_document = urlparse(post_url).path.lower().endswith((".pdf", ".doc", ".docx"))
        if direct_document and (not title or title.lower() == "leer documento"):
            title = unquote(urlparse(post_url).path.rsplit("/", 1)[-1]).rsplit(".", 1)[0]
            title = re.sub(r"[-_]+", " ", title).strip().capitalize()
        stamp = article.select_one("time[datetime]")
        raw_date = stamp.get("datetime", "") if stamp else ""
        published = raw_date[:10] if re.match(r"\d{4}-\d{2}-\d{2}", raw_date) else None
        excerpt = article.select_one(".entry-content")
        categories = [a.get_text(" ", strip=True) for a in article.select('a[href*="/category/"]')]
        rows.append({
            "id": "puntagorda-web-" + hashlib.sha256(post_url.encode("utf-8")).hexdigest()[:24],
            "fuente": "archivo_web_municipal_puntagorda",
            "sede": "www.puntagorda.es",
            "documento_id": hashlib.sha256(post_url.encode("utf-8")).hexdigest()[:24],
            "url": post_url,
            "url_fuente": page_url,
            "titulo": title,
            "descripcion": excerpt.get_text(" ", strip=True) if excerpt else title,
            "categoria": "Anuncios Oficiales",
            "categorias_originales": categories,
            "fecha_publicacion": published,
            "documento_directo": direct_document,
        })
    next_link = soup.select_one("a.next[href]")
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    return rows, next_url


def enrich_post(record: dict, page: str) -> dict:
    """Add the publication body and document links exposed on its detail page."""
    soup = BeautifulSoup(page, "html.parser")
    article = soup.select_one("article")
    if article is None:
        raise ValueError("La página de anuncio no contiene artículo")
    body = article.select_one(".entry-content")
    if body:
        record["descripcion"] = body.get_text(" ", strip=True) or record["descripcion"]
        attachments = []
        for anchor in body.select("a[href]"):
            target = urljoin(record["url"], anchor["href"])
            if urlparse(target).scheme in {"http", "https"} and target != record["url"]:
                attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": target})
        if attachments:
            record["adjuntos"] = attachments
    return record


def _norm_key(value: str | None) -> str:
    value = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _legacy_matches(legacy: dict, web_record: dict) -> bool:
    old_title = _norm_key(legacy.get("titulo"))
    new_text = _norm_key(web_record.get("descripcion"))
    if not old_title or not new_text or old_title not in new_text:
        return False
    old_date, new_date = legacy.get("fecha_publicacion"), web_record.get("fecha_publicacion")
    return old_date == new_date or not old_date or not new_date


def _iso_day_month_year(value: str) -> str | None:
    if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", value.strip()):
        return None
    day, month, year = (int(part) for part in value.split("/"))
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_planning_inventory(page: str, page_url: str = PLANNING_ARCHIVE_URL) -> list[dict]:
    """Parse all municipal general-planning records in the official Canary archive."""
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for row in soup.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 9 or not re.fullmatch(r"\d{4}/\d+", cells[0].get_text(" ", strip=True)):
            continue
        expediente = cells[0].get_text(" ", strip=True)
        instrument = cells[1].get_text(" ", strip=True)
        figure = cells[2].get_text(" ", strip=True)
        title = cells[3].get_text(" ", strip=True)
        detail = next((a for a in row.select("a[href]") if a.get_text(" ", strip=True) == expediente), None)
        detail_url = urljoin(page_url, detail["href"]) if detail else page_url
        approval_date = _iso_day_month_year(cells[4].get_text(" ", strip=True))
        gazette_date = _iso_day_month_year(cells[5].get_text(" ", strip=True))
        regulation_date = _iso_day_month_year(cells[6].get_text(" ", strip=True))
        comment = cells[7].get_text(" ", strip=True)
        status = cells[8].get_text(" ", strip=True)
        records.append({
            "id": "puntagorda-planeamiento-" + hashlib.sha256(expediente.encode("utf-8")).hexdigest()[:20],
            "municipio": "Puntagorda",
            "codigo_ine": "38029",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "tipo_instrumento": instrument,
            "figura": figure,
            "expediente": expediente,
            "fecha_aprobacion": approval_date,
            "fecha_publicacion": gazette_date,
            "fecha_normativa": regulation_date,
            "situacion": "Disponible" if status == "L" else status,
            "comentario": comment or None,
            "url": detail_url,
            "inventory_url": page_url,
            "source": "Gobierno de Canarias - Archivo de Planeamiento",
            "origen": "inventario_oficial_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not records:
        raise ValueError("El archivo oficial no devolvió expedientes de planeamiento")
    return records


class PuntagordaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the Gestiona board, the paginated notice category, and its legacy document index."""
        result = read_board(board_url)
        by_id = {row["id"]: row for row in result.anuncios}
        truncated = result.truncated
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-puntagorda/1.0"}

        def get(url: str):
            last_error = None
            for _ in range(2):
                try:
                    response = session.get(url, timeout=30, headers=headers)
                    response.raise_for_status()
                    return response
                except requests.RequestException as exc:
                    last_error = exc
            raise last_error  # type: ignore[misc]

        page_url: str | None = CATEGORY_URL
        seen_pages: set[str] = set()
        category_rows: list[dict] = []
        try:
            while page_url:
                if page_url in seen_pages:
                    truncated = True
                    break
                seen_pages.add(page_url)
                response = get(page_url)
                rows, next_url = parse_category_page(response.text, response.url)
                category_rows.extend(rows)
                page_url = next_url
        except (requests.RequestException, ValueError):
            truncated = True
        for record in category_rows:
            if record.get("documento_directo"):
                record.pop("documento_directo", None)
                continue
            try:
                response = get(record["url"])
                enrich_post(record, response.text)
            except (requests.RequestException, ValueError):
                truncated = True

        # Older publications are also exposed as direct PDFs on a static municipal
        # archive page. Merge those file URLs into matching category posts.
        try:
            response = get(ARCHIVE_URL)
            archived = parse_official_archive(response.text, response.url)
            for legacy in archived:
                match = next((row for row in category_rows if _legacy_matches(legacy, row)), None)
                if match:
                    match.setdefault("fuentes_secundarias", []).append(legacy["url"])
                    match.setdefault("adjuntos", []).append({"titulo": "Documento del archivo histórico", "url": legacy["url"]})
                else:
                    by_id.setdefault(legacy["id"], legacy)
        except (requests.RequestException, ValueError):
            truncated = True

        # Prefer the notice category record over the same notice in a mirror.
        for record in category_rows:
            record.pop("documento_directo", None)
            by_id.setdefault(record["id"], record)
        for key, record in list(by_id.items()):
            if key.startswith("puntagorda-archivo-") and any(_legacy_matches(record, row) for row in category_rows):
                by_id.pop(key, None)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=result.clicks,
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-puntagorda/1.0"}
        start = session.get(PLANNING_ARCHIVE_URL, timeout=30, headers=headers)
        start.raise_for_status()
        link = next((a for a in BeautifulSoup(start.text, "html.parser").select("a[href]")
                     if a.get_text(" ", strip=True).lower().startswith("planeamiento general")), None)
        if link is None:
            raise ValueError("No aparece el listado de planeamiento general en el archivo oficial")
        inventory_url = urljoin(start.url, link["href"])
        inventory = session.get(inventory_url, timeout=30, headers=headers)
        inventory.raise_for_status()
        rows = parse_planning_inventory(inventory.text, inventory.url)
        self._write(out_jsonl, rows)
        return {"count": len(rows), "written": len(rows), "source": inventory.url,
                "coverage": "official_general_planning_archive", "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        self._write(out_jsonl, [])
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
