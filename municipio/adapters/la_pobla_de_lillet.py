"""La Pobla de Lillet official notice boards and planning source."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://lapobladelillet.eadministracio.cat/board/"
RESIDENCE_BOARD = "https://residenciadavisdelapobladelillet.eadministracio.cat/board/"
ARCHIVE_2015_2017 = "https://www.poblalillet.cat/ajuntament/informacio-oficial/tauler-danuncis-i-edictes/anuncis-del-2015-al-2017"
ARCHIVE_PRE_2015 = "https://www.poblalillet.cat/ajuntament/informacio-oficial/tauler-danuncis-i-edictes/anuncis-anteriors-2015"
PLANNING = "https://www.poblalillet.cat/ajuntament/informacio-oficial/planejament-urbanistic/pla-dordenacio-urbanistica-municipal/poum"
USER_AGENT = "homes-municipio-la-pobla-de-lillet/1.0"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _clean(text: str) -> str:
    return " ".join(text.split())


def _iso(value: str) -> str | None:
    match = _DMY.fullmatch(value.strip())
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


class _ArchiveParser(HTMLParser):
    """Extract the CMS archive cards and their explicit date labels."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, str]] = []
        self.in_card = False
        self.in_title = False
        self.in_date = False
        self.href = ""
        self.title: list[str] = []
        self.card_date: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_d = dict(attrs)
        classes = (attrs_d.get("class") or "").split()
        if tag == "li" and "article-item" in classes:
            self.in_card = True
            self.href = ""
            self.title = []
            self.card_date = []
        elif self.in_card and tag == "a" and not self.href:
            self.href = attrs_d.get("href") or ""
            self.in_title = True
        elif self.in_card and "date" in classes:
            self.in_date = True

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title.append(data)
        if self.in_date:
            self.card_date.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self.in_title = False
        elif tag == "li" and self.in_card:
            title = _clean(" ".join(self.title))
            if self.href and title:
                self.cards.append({"url": self.href, "titulo": title, "fecha": _clean(" ".join(self.card_date))})
            self.in_card = self.in_date = self.in_title = False


class _AttachmentParser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        href = (dict(attrs).get("href") or "").strip()
        if href and (re.search(r"\.(pdf|docx?|xlsx?|odt|zip)(?:$|[?#])", href, re.I)
                     or "document" in href.lower() or "download" in href.lower()):
            self.links.append(urljoin(self.base_url, href))


class _ProjectParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._link = ""
        self._link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._link = dict(attrs).get("href") or ""
            self._link_text = []

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if self._link:
            self._link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._link:
            self.links.append((self._link, _clean(" ".join(self._link_text))))
            self._link = ""


def _fetch(url: str, *, timeout: float = 30) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError(f"Source exceeds 2 MB: {url}")
        return raw.decode(response.headers.get_content_charset() or "utf-8", "replace")


def parse_archive_page(source_url: str, html: str) -> tuple[list[dict[str, str]], list[str]]:
    parser = _ArchiveParser()
    parser.feed(html)
    cards = []
    for card in parser.cards:
        url = urljoin(source_url, card["url"])
        publication = _iso(card["fecha"])
        identity = hashlib.sha256(url.encode()).hexdigest()[:20]
        cards.append({
            "id": f"pobla-archive-{identity}", "fuente": "archivo_municipal",
            "url": url, "source_url": source_url, "titulo": card["titulo"],
            "fecha_publicacion": publication,
        })
    # The CMS paginates with ?pag=N; honor every advertised page, not a row/date filter.
    pages = sorted({int(n) for n in re.findall(r"aria-label=[\"']Pàgina (\d+)[\"']", html)})
    page_urls = [f"{source_url}?pag={n}" for n in pages if n > 1]
    return cards, page_urls


def _archive_rows(base: str, fetch: Callable[[str], str]) -> tuple[list[dict[str, Any]], int, bool]:
    rows: dict[str, dict[str, Any]] = {}
    pending = [base]
    visited: set[str] = set()
    truncated = False
    while pending:
        page_url = pending.pop(0)
        if page_url in visited:
            truncated = True
            continue
        visited.add(page_url)
        try:
            html = fetch(page_url)
        except Exception:
            truncated = True
            continue
        page_rows, page_urls = parse_archive_page(base, html)
        if not page_rows:
            # An archive list page must expose card markup or explicit empty-state text.
            if "articlelist" not in html and "article-item" not in html:
                truncated = True
        for row in page_rows:
            rows.setdefault(row["id"], row)
        pending.extend(url for url in page_urls if url not in visited and url not in pending)

    # Each municipal archive entry links to its full notice, where attachments may be exposed.
    for row in list(rows.values()):
        try:
            detail = fetch(row["url"])
        except Exception:
            truncated = True
            continue
        attachments = _AttachmentParser(row["url"])
        attachments.feed(detail)
        row["adjuntos"] = sorted(set(attachments.links))
    return list(rows.values()), len(visited), truncated


class LaPoblaDeLilletAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.poblalillet.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Current notices use the shared Gestiona reader; the official municipal
        # website exposes two older, separately paginated notice archive lists.
        # The municipal old-age home is an autonomous municipal body with its own
        # official electronic board, so its public notices are part of the union.
        current = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        union: dict[str, dict[str, Any]] = {row["id"]: row for row in current.anuncios}
        clicks = current.clicks
        truncated = current.truncated
        try:
            residence = read_board(RESIDENCE_BOARD, delay_s=float(self.config.get("request_delay_s", 0.4)))
            clicks += residence.clicks
            truncated = truncated or residence.truncated
            for row in residence.anuncios:
                union.setdefault(row["id"], row)
        except Exception:
            truncated = True
        archived: list[dict[str, Any]] = []
        page_count = 0
        for source in (ARCHIVE_2015_2017, ARCHIVE_PRE_2015):
            rows, pages, failed = _archive_rows(source, _fetch)
            archived.extend(rows)
            page_count += pages
            truncated = truncated or failed
        for row in archived:
            union.setdefault(row["id"], row)
        return BoardResult(board_url=board_url, anuncios=list(union.values()),
                           clicks=clicks + max(0, page_count - 2), truncated=truncated)

    @staticmethod
    def parse_projects(html: str) -> list[dict[str, Any]]:
        parser = _ProjectParser()
        parser.feed(html)
        text = _clean(" ".join(parser.text))
        rpuc = [url for url, _ in parser.links if "dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/" in url]
        if "Pla d'Ordenació Urbanística Municipal" not in text or len(set(rpuc)) != 1:
            raise ValueError("Municipal POUM page no longer exposes one unambiguous linked RPUC record")
        register_url = rpuc[0]
        return [{
            "id": "pobla-projecte-poum-263332", "municipio": "La Pobla de Lillet",
            "codigo_ine": "08166", "titulo": "Pla d'Ordenació Urbanística Municipal (POUM) de La Pobla de Lillet",
            "tipo": "POUM", "fase": None, "fecha": None, "fecha_publicacion": None,
            "fecha_aprob": None, "url": PLANNING, "url_documento": register_url,
            "source": "ayuntamiento", "origen": "planejament_municipal", "rpuc_id": "263332",
            "descripcion": "Instrument de planejament urbanístic municipal enllaçat a la consulta del Registre de Planejament Urbanístic de Catalunya.",
            "lat": None, "lon": None, "geometry": None, "publication_ready": False,
            "geometry_status": "No s'ha verificat geometria vinculada a l'expedient.",
        }]

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self.parse_projects(_fetch(PLANNING))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING, "publication_ready": False}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No s'ha verificat un registre públic de llicències atorgades."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
