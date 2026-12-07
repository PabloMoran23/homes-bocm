"""Public municipal notice pages for Orgaz (Toledo)."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

MUNICIPAL_BASE = "https://ayto-orgaz.es/"
# Pages explicitly exposed by the municipality as public information or
# category-specific municipal publication archives. No text/category filtering.
LISTS = (
    ("informacion-publica.php", "información pública"),
    ("licitaciones-en-curso.php", "licitaciones"),
    ("adjudicaciones-provisionales.php", "adjudicaciones provisionales"),
    ("adjudicaciones-definitivas.php", "adjudicaciones definitivas"),
    ("empleo.php", "empleo"),
    ("becas.php", "becas"),
    ("ayudas.php", "ayudas y subvenciones"),
)
PAGINATION = re.compile(r"(?:page|pagina|pag|p)\s*=\s*\d+", re.I)
DATE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b")
SPANISH_DATE = re.compile(r"\b(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})\b", re.I)
NOTICE_DETAIL = re.compile(r"(?:empleo|becas|ayudas)_ver\.php", re.I)
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
          "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
          "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def _iso_date(text: str) -> str | None:
    m = DATE.search(text)
    if m:
        try:
            d, mth, y = map(int, m.groups())
            return datetime(y, mth, d).date().isoformat()
        except ValueError:
            pass
    m = SPANISH_DATE.search(text)
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return datetime(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).date().isoformat()
    except ValueError:
        return None


def _stable_id(source_url: str, document_url: str = "") -> str:
    digest = hashlib.sha256(f"orgaz|{source_url}|{document_url}".encode()).hexdigest()[:24]
    return f"orgaz-aviso-{digest}"


def _record(title: str, source_url: str, category: str, *, description: str = "",
            date: str | None = None, attachments: list[dict] | None = None) -> dict:
    attachments = attachments or []
    canonical = source_url.split("#", 1)[0]
    row = {
        "id": _stable_id(canonical, "|".join(a["url"] for a in attachments)),
        "fuente": "ayuntamiento_orgaz",
        "sede": "ayto-orgaz.es",
        "url": canonical,
        "titulo": title,
        "categoria": category,
        "descripcion": description or None,
        "fecha_publicacion": date,
        "adjuntos": attachments,
    }
    return {k: v for k, v in row.items() if v is not None}


def _panel_records(panel, page_url: str, category: str) -> list[dict]:
    heading = panel.select_one(".panel-heading a, h2 a, h3 a, h4 a")
    title = " ".join(heading.get_text(" ", strip=True).split()) if heading else ""
    if not title:
        return []
    attachments = []
    for link in panel.select("a[href]"):
        href = link.get("href", "")
        target = urljoin(page_url, href)
        if target == page_url or href.startswith("#"):
            continue
        if urlparse(target).hostname not in {"ayto-orgaz.es", "www.ayto-orgaz.es"}:
            continue
        if "/documentos/" not in urlparse(target).path and not NOTICE_DETAIL.search(target):
            continue
        label = " ".join(link.get_text(" ", strip=True).split())
        attachments.append({"titulo": label or title, "url": target})
    if not attachments:
        return []
    detail = next((a["url"] for a in attachments if NOTICE_DETAIL.search(a["url"])), None)
    source_url = detail or page_url
    date = _iso_date(" ".join(panel.get_text(" ", strip=True).split()))
    description = " ".join(panel.get_text(" ", strip=True).split())
    if description.startswith(title):
        description = description[len(title):].strip(" —-:")
    return [_record(title, source_url, category, description=description,
                    date=date, attachments=attachments)]


def parse_notice_page(page: str, page_url: str, category: str) -> tuple[list[dict], list[str]]:
    """Parse one official listing page and expose its explicit pagination links."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    panels = soup.select(".panel-group .panel")
    for panel in panels:
        for row in _panel_records(panel, page_url, category):
            records.setdefault(row["id"], row)

    # Older municipal pages (jobs, grants) use article links instead of accordions.
    if not panels:
        for link in soup.select("a[href]"):
            href = link.get("href", "")
            target = urljoin(page_url, href)
            is_detail = NOTICE_DETAIL.search(href)
            is_public_document = ("/documentos/" in urlparse(target).path
                                  and urlparse(target).hostname in {"ayto-orgaz.es", "www.ayto-orgaz.es"})
            if not (is_detail or is_public_document):
                continue
            title = " ".join(link.get_text(" ", strip=True).split())
            if not title:
                continue
            record = _record(title, target, category,
                             attachments=[{"titulo": title, "url": target}] if is_public_document else [])
            records.setdefault(record["id"], record)

    next_pages = []
    for link in soup.select("a[href]"):
        href = link.get("href", "")
        label = " ".join(link.get_text(" ", strip=True).split()).lower()
        if PAGINATION.search(href) or label in {"siguiente", "next", "›", ">"}:
            target = urljoin(page_url, href)
            if urlparse(target).hostname == urlparse(page_url).hostname and target != page_url:
                next_pages.append(target)
    return list(records.values()), list(dict.fromkeys(next_pages))


class OrgazAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})
        visited: set[str] = set()
        notices: dict[str, dict] = {}
        failures = []

        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.text

        # Verify the canonical notice board on every run. When it redirects to
        # the generic expired-session error, keep the gap visible while returning
        # recoverable notices from official municipal publication pages.
        try:
            visited.add(board_url)
            board = fetch(board_url)
            if "NO DISPONIBLE" in board and "sesión ha caducado" in board:
                failures.append(f"tablón inaccesible: {board_url} redirige a la página de sesión caducada")
            elif len(BeautifulSoup(board, "html.parser").get_text(" ", strip=True)) < 100:
                failures.append(f"tablón sin contenido verificable: {board_url}")
        except requests.RequestException as exc:
            failures.append(f"tablón inaccesible: {board_url} ({type(exc).__name__})")

        for path, category in LISTS:
            pending = [urljoin(MUNICIPAL_BASE, path)]
            source_pages = set()
            while pending:
                url = pending.pop(0)
                if url in source_pages:
                    failures.append(f"bucle de paginación en {url}")
                    break
                if len(source_pages) >= 100:
                    failures.append(f"límite de páginas en {url}")
                    break
                source_pages.add(url)
                visited.add(url)
                try:
                    html = fetch(url)
                except requests.RequestException as exc:
                    failures.append(f"página fallida {url}: {type(exc).__name__}")
                    continue
                rows, next_pages = parse_notice_page(html, url, category)
                for row in rows:
                    notices.setdefault(row["id"], row)
                pending.extend(p for p in next_pages if p not in source_pages and p not in pending)
            # Category listing pages may link to detail pages; read their public
            # text to retain source description/date, while attachments remain URLs.
            detail_urls = {row["url"] for row in notices.values()
                           if row["categoria"] == category and NOTICE_DETAIL.search(row["url"])}
            detail_urls.update(a["url"] for row in notices.values() if row["categoria"] == category
                               for a in row.get("adjuntos", []) if NOTICE_DETAIL.search(a["url"]))
            for detail_url in sorted(detail_urls):
                if detail_url in visited:
                    continue
                visited.add(detail_url)
                try:
                    detail_html = fetch(detail_url)
                except requests.RequestException as exc:
                    failures.append(f"detalle fallido {detail_url}: {type(exc).__name__}")
                    continue
                detail_soup = BeautifulSoup(detail_html, "html.parser")
                heading = detail_soup.select_one("h1, h2, .page-title")
                title = " ".join(heading.get_text(" ", strip=True).split()) if heading else ""
                text = " ".join(detail_soup.get_text(" ", strip=True).split())
                excerpt = text.rsplit(title, 1)[-1].strip() if title and title in text else ""
                excerpt = re.split(r"\s+(?:/\s*volver|©\s*\d{4})", excerpt, maxsplit=1, flags=re.I)[0].strip()
                attachments = []
                for link in detail_soup.select("a[href]"):
                    href = link.get("href", "")
                    target = urljoin(detail_url, href)
                    path = urlparse(target).path.lower()
                    if target == detail_url or href.startswith("#"):
                        continue
                    if "/documentos/" not in path and not re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)", target, re.I):
                        continue
                    label = " ".join(link.get_text(" ", strip=True).split())
                    attachment = {"titulo": label or target.rsplit("/", 1)[-1], "url": target}
                    if attachment not in attachments:
                        attachments.append(attachment)
                for row in notices.values():
                    if row["url"] == detail_url:
                        if title:
                            row["titulo"] = title
                        date = _iso_date(text)
                        if date:
                            row["fecha_publicacion"] = date
                        if excerpt:
                            row["descripcion"] = excerpt
                        if attachments:
                            row["adjuntos"] = attachments

        return BoardResult(board_url=board_url, anuncios=list(notices.values()),
                           clicks=max(0, len(visited) - 1), truncated=bool(failures))

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "Sin inventario público verificado"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "Sin feed de planeamiento municipal verificado"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
