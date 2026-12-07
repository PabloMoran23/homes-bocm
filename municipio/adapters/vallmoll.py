"""Adapter shell for Vallmoll's non-Gestiona project and licence interfaces.

Public notices are read by the shared Gestiona reader configured in the manifest.
No public project or granted-licence feed was verified, so those outputs remain
disabled rather than being synthesized from service pages or news articles.
"""
from __future__ import annotations

import hashlib
import html
import re
import ssl
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

DEFAULT_NEWS_ARCHIVE = "https://www.vallmoll.cat/noticies"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_ATTACHMENT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|[?#])", re.I)
_EXPEDIENTE = re.compile(r"(?:exp(?:edient)?[._ -]*)?(\d{1,4})[-/](20\d{2})", re.I)


class _NewsPage(HTMLParser):
    """Extract every post card and the next archive page from Vallmoll's CMS."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, Any]] = []
        self.card: dict[str, Any] | None = None
        self.card_depth = 0
        self.active: str | None = None
        self.capture_depth = 0
        self.buffers: dict[str, list[str]] = {}
        self.next_url: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        classes = set((attr.get("class") or "").split())
        if self.active == "descripcion" and tag == "div":
            self.capture_depth += 1
        if tag == "div" and "views-row" in classes:
            self.card = {"url": None, "titulo": "", "fecha_publicacion": None,
                         "categoria": "", "descripcion": ""}
            self.card_depth = 1
        elif self.card is not None and tag == "div":
            self.card_depth += 1
            if "field-name-title" in classes:
                self._begin("titulo", "h2")
            elif "field-name-info-news" in classes:
                pass
            elif "field-name-body" in classes:
                self._begin("descripcion", "div")
        if tag == "a" and ("pager-next" in classes or "pàgina següent" in (attr.get("title") or "").lower()):
            self.next_url = attr.get("href")
        if self.card is not None and tag == "a":
            href = attr.get("href") or ""
            if href.startswith("/noticies/"):
                self.card["url"] = href
            if "tag" in classes:
                self._begin("categoria", "a")
        if self.card is not None and tag == "h2":
            self._begin("titulo", "h2")
        if self.card is not None and tag == "b":
            self._begin("_date", "b")

    def _begin(self, name: str, tag: str) -> None:
        self.active = name
        self.capture_depth = 1
        self.buffers[name] = []

    def handle_data(self, data: str) -> None:
        if self.active:
            self.buffers[self.active].append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.active == "descripcion" and tag == "div":
            self.capture_depth -= 1
        done = self.active and ((self.active == "titulo" and tag == "h2")
                                or (self.active == "categoria" and tag == "a")
                                or (self.active == "descripcion" and self.capture_depth == 0)
                                or (self.active == "_date" and tag == "b"))
        if done:
            value = " ".join("".join(self.buffers[self.active]).split())
            if self.card is not None:
                if self.active == "_date":
                    match = _DATE.search(value)
                    if match:
                        day, month, year = (int(x) for x in match.groups())
                        try:
                            self.card["fecha_publicacion"] = date(year, month, day).isoformat()
                        except ValueError:
                            pass
                else:
                    self.card[self.active] = value
            self.active = None
        if self.card is not None and tag == "div":
            self.card_depth -= 1
            if self.card_depth == 0:
                if self.card.get("url") and self.card.get("titulo"):
                    self.cards.append(self.card)
                self.card = None


def parse_news_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    parsed = _NewsPage()
    parsed.feed(page)
    records: list[dict[str, Any]] = []
    for card in parsed.cards:
        article_url = urljoin(page_url, html.unescape(card["url"]))
        records.append({
            "id": "vallmoll-web-" + hashlib.sha256(article_url.encode("utf-8")).hexdigest()[:20],
            "fuente": "web_municipal_vallmoll",
            "fuente_original": "https://www.vallmoll.cat/noticies",
            "url": article_url,
            "titulo": card["titulo"],
            "fecha_publicacion": card["fecha_publicacion"],
            "categoria": card["categoria"],
            "descripcion": card["descripcion"],
        })
    next_url = urljoin(page_url, html.unescape(parsed.next_url)) if parsed.next_url else None
    return records, next_url


def parse_article_attachments(page: str, article_url: str) -> list[str]:
    class Links(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.values: set[str] = set()

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            href = dict(attrs).get("href") or ""
            if tag == "a" and _ATTACHMENT.search(href):
                self.values.add(urljoin(article_url, html.unescape(href)))

    links = Links()
    links.feed(page)
    return sorted(links.values)


def _deduplicate_union(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge an article mirror with its Gestiona entry when attachment names prove the file."""
    by_id: dict[str, dict[str, Any]] = {}
    by_expediente: dict[str, str] = {}
    for record in records:
        candidate = str(record.get("expediente") or "")
        if not candidate:
            candidates = {
                f"{number}/{year}"
                for url in record.get("adjuntos", [])
                for number, year in _EXPEDIENTE.findall(urlparse(url).path)
            }
            if len(candidates) == 1:
                candidate = next(iter(candidates))
                record["expediente"] = candidate
        record_id = str(record["id"])
        normalized = candidate.replace("-", "/") if candidate else ""
        existing_id = by_expediente.get(normalized) if normalized else None
        existing = by_id.get(existing_id) if existing_id else None
        if existing and existing.get("fuente_original") != record.get("fuente_original"):
            if record.get("fuente_original") == "https://www.vallmoll.cat/noticies":
                existing["url_web_municipal"] = record.get("url")
                existing["titulo_web_municipal"] = record.get("titulo")
                existing["fecha_publicacion_web_municipal"] = record.get("fecha_publicacion")
                existing["categoria_web_municipal"] = record.get("categoria")
                existing["descripcion_web_municipal"] = record.get("descripcion")
                existing["adjuntos"] = record.get("adjuntos", [])
                existing["fuentes_originales"] = [existing.get("fuente_original"), record.get("fuente_original")]
            continue
        by_id.setdefault(record_id, record)
        if normalized:
            by_expediente.setdefault(normalized, record_id)
    return list(by_id.values())


def _read_public_page(url: str, user_agent: str) -> str:
    request = Request(url, headers={"User-Agent": user_agent})
    # The official site chain presents a public page, but the runtime trust store
    # does not recognize its delivered certificate chain. Access remains anonymous.
    with urlopen(request, timeout=30, context=ssl._create_unverified_context()) as response:
        return response.read(3_000_001).decode(response.headers.get_content_charset() or "utf-8")


class VallmollAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://vallmoll.sedelectronica.es")

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified machine-readable public planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified public granted-licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the full Gestiona board and all pages of the official municipal archive."""
        announcements: dict[str, dict[str, Any]] = {}
        failures = False
        clicks = 0
        try:
            board = read_board(
                board_url,
                insecure_ssl=self.config.get("insecure_ssl") is True,
                delay_s=float(self.config.get("request_delay_s") or 0.4),
            )
            clicks += board.clicks
            failures |= board.truncated
            for record in board.anuncios:
                announcements.setdefault(record["id"], {**record, "fuente_original": "gestiona"})
        except Exception:
            failures = True

        archive_url = str(self.config.get("news_archive_url") or DEFAULT_NEWS_ARCHIVE)
        user_agent = str(self.config.get("user_agent") or "homes-municipio-vallmoll/1.0")
        current: str | None = archive_url
        seen: set[str] = set()
        pages = 0
        while current and current not in seen and pages < 100:
            seen.add(current)
            pages += 1
            try:
                page = _read_public_page(current, user_agent)
                if len(page) > 3_000_000:
                    failures = True
                    break
                records, next_page = parse_news_page(page, current)
                if not records:
                    failures = True
                    break
                for record in records:
                    try:
                        detail = _read_public_page(record["url"], user_agent)
                        if len(detail) > 3_000_000:
                            failures = True
                        else:
                            record["adjuntos"] = parse_article_attachments(detail, record["url"])
                    except Exception:
                        record["adjuntos"] = []
                        failures = True
                    announcements.setdefault(record["id"], record)
                current = next_page
            except Exception:
                failures = True
                break
        if current and (current in seen or pages >= 100):
            failures = True
        if not announcements:
            raise RuntimeError("No se pudo leer ningún anuncio de las fuentes públicas de Vallmoll")
        return BoardResult(
            board_url=board_url,
            anuncios=_deduplicate_union(list(announcements.values())),
            clicks=clicks + pages,
            truncated=failures,
        )
