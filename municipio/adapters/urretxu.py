"""Urretxu municipal notice board and published planning documents."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://www.urretxu.eus/es/component/content/category/ayuntamiento/normativa/tablon-de-anuncios/?Itemid=0"
PLANNING_URL = "https://www.urretxu.eus/es/ayuntamiento/normativa-a/"
EUSKERA_NOTICES_URL = "https://www.urretxu.eus/eu/udala/araudia/"
USER_AGENT = "homes-municipio-urretxu/1.0"
MAX_LISTING_PAGES = 100


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", unescape(value or "")).strip()


def _date(value: str) -> str | None:
    value = _clean(value)
    # Joomla list date format on the board is YY MM DD (for example 26 05 05).
    m = re.fullmatch(r"(\d{2})\s+(\d{1,2})\s+(\d{1,2})", value)
    if m:
        year, month, day = map(int, m.groups())
        try:
            return date(2000 + year, month, day).isoformat()
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})\s+([A-Za-zÁÉÍÓÚÜáéíóúü]+)\s+(\d{4})", value)
    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
              "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
              "urtarrila": 1, "otsaila": 2, "martxoa": 3, "apirila": 4, "maiatza": 5,
              "ekaina": 6, "uztaila": 7, "abuztua": 8, "iraila": 9, "urria": 10,
              "azaroa": 11, "abendua": 12}
    if m and m.group(2).lower() in months:
        try:
            return date(int(m.group(3)), months[m.group(2).lower()], int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    # Keep query parameters required by Joomla to resolve an article or file.
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", parsed.query, ""))


class UrretxuAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures the complete municipal notice category and a verified PGOU page."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.urretxu.eus")

    @staticmethod
    def parse_listing(html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
        soup = BeautifulSoup(html, "html.parser")
        table = soup.select_one("table.com-content-category__table")
        if table is None:
            raise ValueError(f"Not a Urretxu notice archive listing: {page_url}")
        notices = []
        for row in table.select('tr[class^="cat-list-row"]'):
            link = row.select_one("th.list-title a[href], td.list-title a[href]")
            if not link:
                link = row.select_one("a[href*='/component/content/article/']")
            if not link:
                continue
            title = _clean(link.get_text(" ", strip=True))
            article_url = _canonical(urljoin(page_url, unescape(link.get("href", ""))))
            if not title or urlparse(article_url).hostname not in {"urretxu.eus", "www.urretxu.eus"}:
                continue
            cells = row.find_all(["td", "th"], recursive=False)
            raw_date = _clean(cells[1].get_text(" ", strip=True)) if len(cells) > 1 else ""
            author = _clean(cells[2].get_text(" ", strip=True)) if len(cells) > 2 else ""
            identity = hashlib.sha256(article_url.encode("utf-8")).hexdigest()[:24]
            notices.append({
                "id": f"urretxu-notice-{identity}",
                "fuente": "tablon_urretxu",
                "sede": "www.urretxu.eus",
                "titulo": title,
                "url": article_url,
                "fuente_url": page_url,
                "categoria": "Tablón de Anuncios",
                "fecha_publicacion": _date(raw_date),
                "autor": author or None,
            })
        pages = []
        for link in soup.select("ul.pagination a[href], nav.pagination a[href], a.page-link[href]"):
            candidate = _canonical(urljoin(page_url, unescape(link["href"])))
            if urlparse(candidate).hostname in {"urretxu.eus", "www.urretxu.eus"} and candidate not in pages:
                if parse_qs(urlparse(candidate).query).get("start"):
                    pages.append(candidate)
        return notices, pages

    @staticmethod
    def parse_article(html: str, article_url: str) -> dict[str, Any]:
        soup = BeautifulSoup(html, "html.parser")
        heading = soup.select_one("h1")
        title = _clean(heading.get_text(" ", strip=True)) if heading else ""
        if not title:
            raise ValueError(f"Notice detail has no title: {article_url}")
        info = soup.select_one(".article-info")
        date_text = _clean(info.get_text(" ", strip=True)) if info else ""
        body = soup.select_one(".com-content-article__body")
        if body is None:
            body = soup.select_one(".item-page")
        description = _clean(body.get_text(" ", strip=True)) if body else ""
        attachments = []
        if body:
            seen = set()
            for link in body.select("a[href]"):
                href = urljoin(article_url, link["href"])
                if urlparse(href).scheme not in ("http", "https") or href in seen:
                    continue
                seen.add(href)
                label = _clean(link.get_text(" ", strip=True))
                attachments.append({"titulo": label or None, "url": _canonical(href)})
        tags = [_clean(x.get_text(" ", strip=True)) for x in soup.select(".tags a, .com-tags-tag a")]
        return {
            "titulo": title,
            "fecha_publicacion_detalle": _date(date_text),
            "descripcion": description or None,
            "adjuntos": attachments,
            "etiquetas": tags,
        }

    @staticmethod
    def parse_euskera_mirror(html: str, page_url: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        section = soup.select_one("#iragarki-taula")
        if section is None:
            raise ValueError(f"Urretxu Basque notice mirror section not found: {page_url}")
        result = []
        for link in section.select("a[href*='/component/content/article/']"):
            card = link.find_parent(class_="sppb-addon-article") or link.parent
            title = _clean(link.get_text(" ", strip=True))
            article_url = _canonical(urljoin(page_url, unescape(link.get("href", ""))))
            date_text = _clean(card.get_text(" ", strip=True))
            # The article card starts with its heading and publishes the date after it.
            date_match = re.search(r"\d{1,2}\s+[A-Za-zÁÉÍÓÚÜáéíóúü]+\s+\d{4}", date_text)
            if not title or not date_match:
                continue
            result.append({"titulo": title, "url": article_url,
                           "fecha_publicacion": _date(date_match.group(0)),
                           "fuente_url": page_url})
        return result

    def _fetch(self, url: str) -> str:
        fetch: Callable[[str], str] | None = self.config.get("_fetch")
        if fetch:
            return fetch(url)
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            raw = response.read(5_000_001)
            if len(raw) > 5_000_000:
                raise ValueError(f"Response exceeds 5 MB: {url}")
            return raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        first_html = self._fetch(board_url)
        first_rows, candidates = self.parse_listing(first_html, board_url)
        all_rows: dict[str, dict[str, Any]] = {row["id"]: row for row in first_rows}
        visited_listings = {_canonical(board_url)}
        visited_details: set[str] = set()
        truncated = False
        while candidates:
            next_url = candidates.pop(0)
            if next_url in visited_listings:
                truncated = True
                break
            if len(visited_listings) >= MAX_LISTING_PAGES:
                truncated = True
                break
            visited_listings.add(next_url)
            try:
                html = self._fetch(next_url)
                rows, more = self.parse_listing(html, next_url)
            except Exception:
                truncated = True
                break
            for row in rows:
                all_rows.setdefault(row["id"], row)
            candidates.extend(url for url in more if url not in visited_listings and url not in candidates)
        if candidates:
            truncated = True
        # The normative page exposes a Basque-language current-notice mirror.
        # Its current items also appear in the Spanish archive; preserve the
        # mirror links on matching records and add any unmatched public items.
        mirror_page_visited = False
        try:
            mirror_html = self._fetch(EUSKERA_NOTICES_URL)
            mirror_page_visited = True
            mirror_rows = self.parse_euskera_mirror(mirror_html, EUSKERA_NOTICES_URL)
            by_date: dict[str, list[dict[str, Any]]] = {}
            for row in all_rows.values():
                if row.get("fecha_publicacion"):
                    by_date.setdefault(row["fecha_publicacion"], []).append(row)
            for mirror in mirror_rows:
                matches = by_date.get(mirror.get("fecha_publicacion"), [])
                if len(matches) == 1:
                    matches[0].setdefault("fuentes_mirror", []).append(mirror["url"])
                    matches[0].setdefault("fuentes_mirror_listado", []).append(EUSKERA_NOTICES_URL)
                    continue
                identity = hashlib.sha256(mirror["url"].encode("utf-8")).hexdigest()[:24]
                mirror["id"] = f"urretxu-notice-{identity}"
                mirror["fuente"] = "tablon_urretxu"
                mirror["sede"] = "www.urretxu.eus"
                mirror["categoria"] = "Udaletxearen Ediktoak"
                mirror["idioma"] = "eu"
                all_rows.setdefault(mirror["id"], mirror)
        except Exception:
            truncated = True
        for row in all_rows.values():
            if row.get("descripcion") is not None:
                continue
            try:
                detail = self._fetch(row["url"])
                visited_details.add(row["url"])
                metadata = self.parse_article(detail, row["url"])
                row.update(metadata)
                if row.get("fecha_publicacion") is None:
                    row["fecha_publicacion"] = metadata.pop("fecha_publicacion_detalle", None)
                else:
                    row.pop("fecha_publicacion_detalle", None)
            except Exception as exc:
                row["detalle_error"] = f"{type(exc).__name__}: {exc}"[:240]
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()),
                           clicks=max(0, len(visited_listings) + len(visited_details) + int(mirror_page_visited) - 1),
                           truncated=truncated)

    @staticmethod
    def parse_projects(html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text(" ", strip=True).lower()
        if "plan general de ordenación urbana" not in text or "texto refundido aprobado definitivamente" not in text:
            raise ValueError("Urretxu normative page no longer confirms the definitive PGOU")
        docs = []
        for link in soup.select("a[href]"):
            title = _clean(link.get_text(" ", strip=True))
            if title and "pgou urretxu mayo 2021" in title.lower():
                docs.append({"titulo": title, "url": _canonical(urljoin(PLANNING_URL, link["href"]))})
        unique = {d["url"]: d for d in docs}
        if not unique:
            raise ValueError("Urretxu PGOU source no longer exposes linked planning documents")
        return [{
            "id": "urretxu-pgou-definitivo-2021",
            "municipio": "Urretxu", "codigo_ine": "20077",
            "titulo": "Plan General de Ordenación Urbana de Urretxu (PGOU)",
            "tipo": "planeamiento_urbanistico", "fase": "aprobación definitiva",
            "fecha": None, "fecha_publicacion": "2021-10-26", "fecha_aprob": "2021-09-14",
            "url": PLANNING_URL, "source": "ayuntamiento", "origen": "normativa_urbanistica_municipal",
            "documentos": list(unique.values()), "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
        }]

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        html = self._fetch(PLANNING_URL)
        rows = self.parse_projects(html)
        return {**self._write(out_jsonl, rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "status": "disabled", "reason": "No reliable public licence register was verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
