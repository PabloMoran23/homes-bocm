"""Official notice boards and planning documents for Chozas de Canales."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://chozasdecanales.sedelectronica.es/board/"
ARCHIVE_URL = "https://aytochozasdecanales.es/tablon-de-anuncios/"
HOME_URL = "https://aytochozasdecanales.es/"
PLANNING_URL = "https://aytochozasdecanales.es/servicios/urbanismo/planeamiento-urbanistico/"
MUNICIPAL_HOSTS = {"aytochozasdecanales.es", "www.aytochozasdecanales.es"}
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_archive_page(source_url: str, page: str) -> tuple[list[dict], str | None]:
    """Extract rows from the municipality's archive table and its next page."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict] = []
    for row in soup.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        title = cells[-1].get_text(" ", strip=True)
        link = cells[0].select_one("a[href]") or row.select_one("a[href]")
        if not title or not link:
            continue
        url = urljoin(source_url, link.get("href", ""))
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in MUNICIPAL_HOSTS:
            continue
        date_text = cells[1].get_text(" ", strip=True)
        key = hashlib.sha256(url.split("#", 1)[0].encode()).hexdigest()[:20]
        records.append({
            "id": f"chozas-archive-{key}", "fuente": "archivo_municipal",
            "sede": parsed.hostname, "documento_id": None, "url": url,
            "titulo": title, "fecha_publicacion": _iso(date_text),
            "categoria": None, "procedimiento": None,
            "descripcion": None, "expediente": None,
            "adjuntos": [{"titulo": title, "url": url}],
            "pagina_fuente": source_url,
        })
    next_url = None
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True).lower()
        rel = " ".join(anchor.get("rel", [])).lower()
        if label in {"siguiente", "siguiente »", "next", "›", "»"} or "next" in rel:
            target = urljoin(source_url, anchor["href"])
            parsed = urlparse(target)
            if parsed.hostname in MUNICIPAL_HOSTS and target != source_url:
                next_url = target
                break
    return records, next_url


def parse_home_index(source_url: str, page: str) -> tuple[list[dict], str | None]:
    """Read every post exposed by the home page's dedicated Bandos y Anuncios widget."""
    soup = BeautifulSoup(page, "html.parser")
    widget = soup.select_one(".widget-blog")
    if widget is None:
        raise ValueError("No aparece el listado municipal de Bandos y Anuncios")
    posts = []
    for block in widget.select(".widget-blog_post"):
        link = next((a for a in block.select("a[href]")
                     if "/inicio/" in urlparse(urljoin(source_url, a["href"])).path), None)
        if link is None:
            continue
        article_url = urljoin(source_url, link["href"])
        if urlparse(article_url).hostname not in MUNICIPAL_HOSTS:
            continue
        text = re.sub(r"\s+", " ", block.get_text(" ", strip=True))
        date_match = re.search(r"Publicado\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
        posts.append({"url": article_url, "titulo": link.get_text(" ", strip=True),
                      "fecha_publicacion": _iso(date_match.group(1)) if date_match else None,
                      "resumen": text})
    next_url = None
    for anchor in widget.select("a[href]"):
        target = urljoin(source_url, anchor["href"])
        label = anchor.get_text(" ", strip=True).lower()
        if "anterior" in label and re.search(r"/page/\d+/?$", urlparse(target).path) and urlparse(target).hostname in MUNICIPAL_HOSTS:
            next_url = target
            break
    return posts, next_url


def parse_home_post(article_url: str, page: str, summary: dict) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    block = soup.select_one(".widget-blog_post")
    if block is None:
        raise ValueError(f"La publicación no contiene cuerpo reconocible: {article_url}")
    attachments = []
    for anchor in block.select("a[href]"):
        url = urljoin(article_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.scheme in {"http", "https"} and parsed.hostname in MUNICIPAL_HOSTS and "/data/documents/" in parsed.path:
            attachments.append({"titulo": anchor.get_text(" ", strip=True) or Path(parsed.path).name, "url": url})
    content = block.get_text(" ", strip=True)
    content = re.sub(r"\s+", " ", content)
    key = hashlib.sha256(article_url.split("#", 1)[0].encode()).hexdigest()[:20]
    return {
        "id": f"chozas-home-{key}", "fuente": "web_municipal_bandos", "sede": urlparse(article_url).hostname,
        "documento_id": None, "url": article_url, "titulo": summary["titulo"],
        "fecha_publicacion": summary.get("fecha_publicacion"), "categoria": None,
        "procedimiento": None, "descripcion": content, "expediente": None,
        "adjuntos": attachments, "pagina_fuente": HOME_URL,
    }


def parse_planning_page(source_url: str, page: str) -> list[dict]:
    """Build records for the official planning page's linked documents."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        url = urljoin(source_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or "/data/documents/" not in parsed.path:
            continue
        if parsed.hostname not in MUNICIPAL_HOSTS:
            continue
        row = anchor.find_parent("tr")
        title = row.get_text(" ", strip=True) if row else anchor.get_text(" ", strip=True)
        title = re.sub(r"\s+", " ", title).strip()
        if not title:
            title = Path(parsed.path).name
        url = parsed._replace(scheme="https").geturl()
        key = "chozas-plan-" + hashlib.sha256(url.split("#", 1)[0].encode()).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key, "municipio": "Chozas de Canales", "codigo_ine": "45056",
            "titulo": title, "tipo": "planeamiento_urbanistico", "url": url,
            "inventory_url": source_url, "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False, "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("No se encontraron enlaces de planeamiento municipal")
    return list(rows.values())


class ChozasDeCanalesAyuntamientoAdapter(AyuntamientoAdapter):
    """Union of active Gestiona notices and the municipality's published archive."""

    @staticmethod
    def _fetch(url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname not in MUNICIPAL_HOSTS | {"chozasdecanales.sedelectronica.es"}:
            raise ValueError(f"Redirección fuera de los dominios oficiales: {response.url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        active = read_board(board_url)
        records = {row["id"]: row for row in active.anuncios}
        truncated = active.truncated
        archive_pages = set()
        current = ARCHIVE_URL
        while current:
            if current in archive_pages:
                truncated = True
                break
            archive_pages.add(current)
            try:
                parsed = urlparse(current)
                if parsed.hostname not in MUNICIPAL_HOSTS:
                    raise ValueError("La paginación salió del dominio municipal")
                found, following = parse_archive_page(current, self._fetch(current))
                if not found:
                    truncated = True
                    break
            except Exception:
                truncated = True
                break
            for row in found:
                records.setdefault(row["id"], row)
            current = following
        home_pages = set()
        current = HOME_URL
        posts: dict[str, dict] = {}
        while current:
            if current in home_pages:
                truncated = True
                break
            home_pages.add(current)
            try:
                page_posts, following = parse_home_index(current, self._fetch(current))
            except Exception:
                truncated = True
                break
            for post in page_posts:
                posts.setdefault(post["url"], post)
            current = following
            if len(home_pages) >= 500 and current:
                truncated = True
                break
        for article_url, summary in posts.items():
            try:
                row = parse_home_post(article_url, self._fetch(article_url), summary)
            except Exception:
                truncated = True
                continue
            records.setdefault(row["id"], row)

        # A document can be listed both in the static archive and the home feed.
        # Merge those copies using the official attachment URL as the shared key.
        deduped: dict[str, dict] = {}
        for row in records.values():
            links = {row.get("url")} | {a.get("url") for a in row.get("adjuntos", [])}
            duplicate = next((existing for existing in deduped.values()
                              if links & ({existing.get("url")} | {a.get("url") for a in existing.get("adjuntos", [])})), None)
            if duplicate is None:
                deduped[row["id"]] = row
            else:
                if not duplicate.get("descripcion") and row.get("descripcion"):
                    duplicate["descripcion"] = row["descripcion"]
                known = {a.get("url") for a in duplicate.get("adjuntos", [])}
                duplicate.setdefault("adjuntos", []).extend(a for a in row.get("adjuntos", []) if a.get("url") not in known)
        clicks = active.clicks + max(0, len(archive_pages) - 1) + max(0, len(home_pages) - 1)
        return BoardResult(board_url=board_url, anuncios=list(deduped.values()), clicks=clicks, truncated=truncated)

    def _planning(self) -> list[dict]:
        return parse_planning_page(PLANNING_URL, self._fetch(PLANNING_URL))

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
