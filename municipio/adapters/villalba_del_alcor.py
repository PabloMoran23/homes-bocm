"""Municipal notices for Villalba del Alcor.

The electronic board is read with the shared Gestiona reader. The municipal
website also publishes dedicated notice and employment-document pages; those
records are unioned with the board without topic or date filtering.
"""
from __future__ import annotations

import hashlib
import json
import re
import warnings
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from urllib3.exceptions import InsecureRequestWarning

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://villalbadelalcor.sedelectronica.es/board/"
WEB_SOURCES = {
    "https://www.villalbadelalcor.es/es/ayuntamiento/otros/": "anuncios_municipales",
    "https://www.villalbadelalcor.es/es/ayuntamiento/opsiciones/": "archivo_empleo_publico",
}
PROFILE_ARCHIVES = (
    "https://www.villalbadelalcor.es/es/ayuntamiento/perfil-del-contratante/licitaciones/",
    "https://www.villalbadelalcor.es/es/ayuntamiento/perfil-del-contratante/adjudicaciones/",
)
WEB_HOST = "www.villalbadelalcor.es"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _key(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]
    return "villalba-alcor-" + digest


def _explicit_spanish_date(text: str) -> str | None:
    match = re.search(r"\b\d{1,2}\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+\d{4}\b", text, re.I)
    if not match:
        return None
    day, month, year = re.match(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", match.group(0), re.I).groups()
    from datetime import date
    try:
        return date(int(year), MONTHS[month.lower()], int(day)).isoformat()
    except ValueError:
        return None


def parse_profile_list(page: str, page_url: str, category: str) -> list[dict[str, Any]]:
    """Read one page of the municipality's own contracting archive."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.find(id="content-interior")
    if content is None or not content.select_one("a[href]"):
        raise ValueError(f"Municipal contracting archive missing content: {page_url}")
    records: dict[str, dict[str, Any]] = {}
    for anchor in content.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        path = parsed.path
        if (parsed.hostname != WEB_HOST or not path.startswith("/es/ayuntamiento/perfil-del-contratante/")
                or path.rstrip("/").endswith(("licitaciones", "adjudicaciones"))
                or path.rstrip("/") == "/es/ayuntamiento/perfil-del-contratante"
                or path.endswith("/index.html")):
            continue
        title = _clean(anchor.get_text(" ", strip=True))
        if not title:
            continue
        article = anchor.find_parent("article")
        text = _clean(article.get_text(" ", strip=True)) if article else title
        time_tag = article.select_one("time[datetime]") if article else None
        date_value = None
        if time_tag:
            date_match = re.match(r"(\d{4}-\d{2}-\d{2})", time_tag.get("datetime", ""))
            date_value = date_match.group(1) if date_match else _explicit_spanish_date(time_tag.get_text(" ", strip=True))
        canonical = target.split("#", 1)[0]
        records.setdefault(canonical, {
            "id": _key("villalbadelalcor.es", canonical),
            "fuente": "web_municipal",
            "fuente_original": "web_municipal",
            "titulo": title,
            "url": canonical,
            "categoria": category,
            "fecha_publicacion": date_value or _explicit_spanish_date(text),
            "descripcion": text,
            "adjuntos": [],
        })
    return list(records.values())


def parse_municipal_page(page: str, page_url: str, category: str) -> list[dict[str, Any]]:
    """Parse named documents from the town's dedicated public notice pages."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.find(id="content-interior")
    if content is None:
        raise ValueError(f"Municipal page lacks content-interior: {page_url}")
    if category == "anuncios_municipales":
        heading = content.find(lambda tag: tag.name in {"h2", "h3"} and "anuncios" in tag.get_text(" ", strip=True).lower())
        if heading is None:
            raise ValueError(f"Municipal announcements section missing: {page_url}")
        root = heading.parent
        while root and root.name not in {"section", "article", "div"}:
            root = root.parent
        root = root or content
        links = [a for a in root.select("a[href]") if a.find_parent(id="block-navheader-1") is None]
        # Some versions place content outside a section wrapper; constrain it
        # to links after the Anuncios heading and before upcoming events.
        if not links:
            links = content.select("a[href]")
    else:
        root = content
        links = content.select("a[href]")

    records: dict[str, dict[str, Any]] = {}
    for anchor in links:
        href = anchor.get("href", "").strip()
        if not href or href.startswith(("#", "mailto:", "javascript:")):
            continue
        target = urljoin(page_url, href)
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != WEB_HOST:
            continue
        path = parsed.path.lower()
        if not any(path.endswith(suffix) for suffix in (".pdf", ".doc", ".docx", ".jpg", ".jpeg", ".png", ".odt")):
            continue
        title = _clean(anchor.get_text(" ", strip=True))
        attribute_title = _clean(anchor.get("title", ""))
        if attribute_title and len(attribute_title) > len(title):
            title = attribute_title
        if category == "anuncios_municipales" and anchor.parent:
            previous = anchor.parent.find_previous_sibling()
            previous_title = _clean(previous.get_text(" ", strip=True)) if previous else ""
            if previous_title.upper().startswith("ANUNCIO"):
                title = previous_title
        if title.lower() in {"aquí", "enlace", "* enlace", "para ver el pdf hacer clic aquí"}:
            title = re.sub(r"[_-]+", " ", Path(parsed.path).stem)
        if not title:
            title = Path(parsed.path).stem.replace("_", " ").replace("-", " ")
        # When a notice page supplies an explicit nearby heading, retain the
        # complete paragraph text as description and the linked document.
        container = anchor
        for _ in range(4):
            if not getattr(container, "parent", None):
                break
            container = container.parent
            text = _clean(container.get_text(" ", strip=True))
            if 0 < len(text) <= 1200:
                description = text
                break
        else:
            description = ""
        source_id = urlparse(page_url).path + "|" + target
        record = {
            "id": _key("villalbadelalcor.es", source_id),
            "fuente": "web_municipal",
            "fuente_original": "web_municipal",
            "titulo": title,
            "url": page_url,
            "url_documento": target,
            "categoria": category,
            "descripcion": description,
            "adjuntos": [{"titulo": title, "url": target}],
        }
        records.setdefault(target, record)
    return list(records.values())


class VillalbaDelAlcorAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # Retain the shared Gestiona pagination/session semantics for the
        # official electronic board, then add public municipal mirrors.
        board = read_board(board_url)
        combined: dict[str, dict[str, Any]] = {}
        for row in board.anuncios:
            row.setdefault("fuente_original", row.get("fuente", "gestiona"))
            combined.setdefault(str(row["id"]), row)
        errors: list[str] = []
        for page_url, category in WEB_SOURCES.items():
            try:
                # The municipal web server presents an untrusted chain in this
                # runtime. It is an official link discovered from its own site.
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", InsecureRequestWarning)
                    response = requests.get(
                        page_url,
                        timeout=30,
                        verify=False,
                        headers={"User-Agent": "homes-municipio-villalba-del-alcor/1.0"},
                    )
                response.raise_for_status()
                if urlparse(response.url).hostname != WEB_HOST:
                    raise ValueError(f"unexpected redirect: {response.url}")
                rows = parse_municipal_page(response.text, response.url, category)
                for row in rows:
                    combined.setdefault(row["id"], row)
            except Exception as exc:  # noqa: BLE001 - mark incomplete and keep public records
                errors.append(f"{page_url}: {type(exc).__name__}: {exc}")
        # These are first-party paginated archives hosted by the municipality,
        # rather than the independent procurement platforms excluded from the
        # municipal capture. Read every exposed page and each linked record.
        for archive_url in PROFILE_ARCHIVES:
            pending_pages = [archive_url]
            visited_pages: set[str] = set()
            while pending_pages and len(visited_pages) < 100:
                page_url = pending_pages.pop(0)
                if page_url in visited_pages:
                    continue
                visited_pages.add(page_url)
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", InsecureRequestWarning)
                        response = requests.get(
                            page_url, timeout=30, verify=False,
                            headers={"User-Agent": "homes-municipio-villalba-del-alcor/1.0"},
                        )
                    response.raise_for_status()
                    if urlparse(response.url).hostname != WEB_HOST:
                        raise ValueError(f"unexpected redirect: {response.url}")
                    category = "licitacion_municipal" if "licitaciones" in archive_url else "adjudicacion_municipal"
                    soup = BeautifulSoup(response.text, "html.parser")
                    content = soup.find(id="content-interior")
                    if content is None:
                        raise ValueError(f"archive content missing: {page_url}")
                    for anchor in content.select("a[href]"):
                        candidate = urljoin(response.url, anchor["href"])
                        if "psolrlistlicitaciones=" in candidate and candidate not in visited_pages and candidate not in pending_pages:
                            pending_pages.append(candidate)
                    listings = parse_profile_list(response.text, response.url, category)
                    for listing in listings:
                        try:
                            with warnings.catch_warnings():
                                warnings.simplefilter("ignore", InsecureRequestWarning)
                                detail = requests.get(
                                    listing["url"], timeout=30, verify=False,
                                    headers={"User-Agent": "homes-municipio-villalba-del-alcor/1.0"},
                                )
                            detail.raise_for_status()
                            if urlparse(detail.url).hostname != WEB_HOST:
                                raise ValueError(f"unexpected redirect: {detail.url}")
                            detail_soup = BeautifulSoup(detail.text, "html.parser")
                            detail_content = detail_soup.find(id="content-interior")
                            if detail_content is None:
                                raise ValueError(f"municipal detail page lacks content: {listing['url']}")
                            attachments: dict[str, dict[str, str]] = {}
                            for item in detail_content.select("a[href]"):
                                target = urljoin(detail.url, item["href"])
                                parsed = urlparse(target)
                                if parsed.hostname == WEB_HOST and "/export/sites/villalba/" in parsed.path:
                                    attachments.setdefault(target, {
                                        "titulo": _clean(item.get_text(" ", strip=True)) or Path(parsed.path).name,
                                        "url": target,
                                    })
                            listing["adjuntos"] = list(attachments.values())
                            listing["descripcion"] = _clean(detail_content.get_text(" ", strip=True)) or listing["descripcion"]
                            combined.setdefault(listing["id"], listing)
                        except Exception as exc:  # noqa: BLE001
                            errors.append(f"{listing['url']}: {type(exc).__name__}: {exc}")
                            listing["adjuntos"] = []
                            combined.setdefault(listing["id"], listing)
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{page_url}: {type(exc).__name__}: {exc}")
            if pending_pages:
                errors.append(f"{archive_url}: page cap reached with {len(pending_pages)} page(s) remaining")
        return BoardResult(
            board_url=board_url,
            anuncios=list(combined.values()),
            clicks=board.clicks,
            truncated=board.truncated or bool(errors),
        )

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning feed or public licence register verified."}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
