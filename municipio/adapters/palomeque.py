"""Lectura pública de publicaciones municipales de Palomeque (Toledo)."""
from __future__ import annotations

import hashlib
import html
import http.cookiejar
import json
import re
import unicodedata
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BASE = "https://ayuntamientodepalomeque.es"
BOARD = BASE + "/tablon-de-anuncios"
BANDOS = BASE + "/ayuntamiento/bandos"
EMPLOYMENT_INDEX = BASE + "/areas-mun/empleo-y-desarrollo-local"
EMPLOYMENT_LISTS = (
    (BASE + "/areas-mun/empleo-y-desarrollo-local/ofertas-de-empleo", "Ofertas de empleo"),
    (BASE + "/areas-mun/empleo-y-desarrollo-local/convocatorias-de-empleo", "Convocatorias de empleo"),
)
MAX_LIST_PAGES = 100
MAX_DETAIL_PAGES = 1000


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def _date(value: str) -> str | None:
    match = re.search(r"(?<!\d)(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2}|\d{4})(?!\d)", value)
    if not match:
        return None
    year = int(match[3])
    if year < 100:
        year += 2000
    try:
        return date(year, int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _dedupe(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge exact cross-source notice repeats while retaining source links."""
    merged: dict[tuple[str, str, str], dict[str, Any]] = {}
    for rec in records:
        title = unicodedata.normalize("NFKD", str(rec.get("titulo") or "")).encode("ascii", "ignore").decode().lower()
        title = re.sub(r"[^a-z0-9]+", " ", title).strip()
        published = str(rec.get("fecha_publicacion") or "")
        # Without a documented date, identical generic titles may be different
        # notices, so only collapse records that also share the same source URL.
        discriminator = published if published else str(rec.get("url") or "")
        key = (title, discriminator, "notice")
        prior = merged.get(key)
        if prior is None:
            rec["fuentes_lista"] = [rec.get("fuente_lista")]
            rec["fuentes_url"] = [rec.get("url")]
            merged[key] = rec
            continue
        prior["fuentes_lista"] = sorted(set((prior.get("fuentes_lista") or []) + [rec.get("fuente_lista")]))
        prior["fuentes_url"] = sorted(set((prior.get("fuentes_url") or []) + [rec.get("url")]))
        attachments = {item.get("url"): item for item in prior.get("adjuntos", []) if item.get("url")}
        attachments.update({item.get("url"): item for item in rec.get("adjuntos", []) if item.get("url")})
        if attachments:
            prior["adjuntos"] = list(attachments.values())
        for field in ("descripcion", "expediente", "procedimiento", "categoria"):
            if not prior.get(field) and rec.get(field):
                prior[field] = rec[field]
    return list(merged.values())


class _Page(HTMLParser):
    """Extract only page content/list records, not template navigation links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, dict[str, str]]] = []
        self.links: list[tuple[str, str, str, bool]] = []
        self.embedded: list[tuple[str, str]] = []
        self.texts: list[str] = []
        self.title_parts: list[str] = []
        self.in_link = False
        self.link_href = ""
        self.link_class = ""
        self.link_is_listing = False
        self.link_parts: list[str] = []
        self.in_article_body = False
        self.in_list_title = False
        self.in_headline = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {k: v or "" for k, v in attrs}
        self.stack.append((tag, attr))
        if attr.get("itemprop") == "articleBody":
            self.in_article_body = True
        if tag in {"img", "iframe"} and self.in_article_body and attr.get("src"):
            self.embedded.append((attr.get("alt", "") or attr.get("title", ""), attr["src"]))
        if tag == "td" and "list-title" in attr.get("class", "").split():
            self.in_list_title = True
        if tag in {"h1", "h2", "h3"} and attr.get("itemprop") == "headline":
            self.in_headline = True
        if tag == "a":
            self.in_link = True
            self.link_href = attr.get("href", "")
            self.link_class = attr.get("class", "")
            self.link_is_listing = self.in_list_title
            self.link_parts = []

    def handle_data(self, data: str) -> None:
        if self.in_link:
            self.link_parts.append(data)
        if self.in_article_body or self.in_list_title:
            self.texts.append(data)
        if self.in_headline:
            self.title_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.in_link:
            self.links.append((_clean("".join(self.link_parts)), self.link_href,
                               self.link_class, self.link_is_listing))
            self.in_link = False
        if tag in {"td", "th"}:
            self.in_list_title = False
        if tag in {"h1", "h2", "h3"}:
            self.in_headline = False
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if self.stack[i][1].get("itemprop") == "articleBody":
                    self.in_article_body = False
                del self.stack[i:]
                break

    @property
    def title(self) -> str:
        return _clean(" ".join(self.title_parts))


def _fetch(url: str, user_agent: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(req, timeout=40) as response:
        data = response.read(3_000_001)
        if len(data) > 3_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        return data.decode(response.headers.get_content_charset() or "utf-8", "replace")


def _article_links(page: _Page, page_url: str) -> list[tuple[str, str]]:
    found: dict[str, str] = {}
    for title, href, _, is_listing in page.links:
        if not is_listing:
            continue
        absolute = urljoin(page_url, html.unescape(href))
        path = urlparse(absolute).path
        if ("/ayuntamiento/bandos/" in path or "/areas-mun/empleo-y-desarrollo-local/" in path) and title:
            found.setdefault(absolute, title)
    return list(found.items())


def _attachments(page: _Page, page_url: str) -> list[dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for title, href, _, _ in page.links:
        absolute = quote(urljoin(page_url, html.unescape(href)), safe=":/?#[]@!$&'()*+,;=%")
        path = urlparse(absolute).path.lower()
        if path.endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".jpg", ".png")):
            out.setdefault(absolute, {"titulo": title or Path(path).name, "url": absolute})
    for title, src in page.embedded:
        absolute = quote(urljoin(page_url, html.unescape(src)), safe=":/?#[]@!$&'()*+,;=%")
        out.setdefault(absolute, {"titulo": title or Path(urlparse(absolute).path).name, "url": absolute})
    return list(out.values())


class PalomequeAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)
        self.fetch: Callable[[str, str], str] = (config or {}).get("fetch", _fetch)
        self.gest_read = (config or {}).get("gestiona_read")
        self.pages_visited: list[str] = []
        self.page_errors: list[str] = []

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union del tablón explícito y el archivo paginado de bandos/notas."""
        user_agent = str(self.config.get("user_agent") or "homes-municipio-palomeque/1.0")
        evidence = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)
        visited: set[str] = set()
        page_cache: dict[str, str] = {}
        pages_count = 0
        truncated = False
        records: dict[str, dict[str, Any]] = {}

        def load(url: str) -> str:
            nonlocal pages_count
            if url in page_cache:
                return page_cache[url]
            if url in visited:
                raise ValueError("URL repetida")
            visited.add(url)
            self.pages_visited.append(url)
            pages_count += 1
            body = self.fetch(url, user_agent)
            page_cache[url] = body
            if evidence:
                digest = hashlib.sha256(url.encode()).hexdigest()[:16]
                (evidence / f"{digest}.html").write_text(body, encoding="utf-8")
            return body

        def put(source: str, title: str, url: str, category: str,
                detail_page: _Page | None = None, identity_url: str | None = None) -> None:
            parsed = detail_page or _Page()
            attachments = _attachments(parsed, url)
            content = _clean(" ".join(parsed.texts)) if detail_page else ""
            explicit_date = _date(title) or _date(content)
            identity = hashlib.sha256(f"palomeque|{source}|{identity_url or url}".encode()).hexdigest()[:24]
            rec: dict[str, Any] = {
                "id": f"palomeque-{identity}",
                "fuente": "palomeque_municipal",
                "fuente_lista": source,
                "url": url,
                "titulo": title,
                "categoria": category,
                "fecha_publicacion": explicit_date,
                "descripcion": content or None,
                "adjuntos": attachments,
            }
            if source != "tablon-de-anuncios" and detail_page and detail_page.title:
                rec["titulo"] = detail_page.title
            records.setdefault(rec["id"], rec)

        # Explicit notice board page. It currently exposes linked documents in
        # its article body; the official page is retained as the record source.
        try:
            body = load(BOARD)
            p = _Page()
            p.feed(body)
            for title, href, _, _ in p.links:
                absolute = urljoin(BOARD, html.unescape(href))
                if urlparse(absolute).path.lower().endswith((".pdf", ".doc", ".docx", ".odt")) and title:
                    put("tablon-de-anuncios", title, BOARD, "Tablón de anuncios", p,
                        identity_url=absolute)
        except Exception as exc:  # noqa: BLE001 - registrar el hueco, conservar el resto
            truncated = True
            self.page_errors.append(f"{BOARD}: {type(exc).__name__}: {exc}")

        # Joomla's category list supplies explicit start=N pagination links.
        pending = [BANDOS]
        list_seen: set[str] = set()
        details: dict[str, str] = {}
        while pending and len(list_seen) < MAX_LIST_PAGES:
            list_url = pending.pop(0)
            if list_url in list_seen:
                continue
            list_seen.add(list_url)
            try:
                body = load(list_url)
            except Exception as exc:  # noqa: BLE001
                truncated = True
                self.page_errors.append(f"{list_url}: {type(exc).__name__}: {exc}")
                continue
            p = _Page()
            p.feed(body)
            for url, title in _article_links(p, list_url):
                details.setdefault(url, title)
            for _, href, css, _ in p.links:
                absolute = urljoin(list_url, html.unescape(href))
                if "pagenav" in css.split() and "start=" in absolute and absolute not in list_seen and absolute not in pending:
                    pending.append(absolute)
        if pending:
            truncated = True
            self.page_errors.append(f"Bandos archive exceeded {MAX_LIST_PAGES} list pages")

        for url, listed_title in list(details.items())[:MAX_DETAIL_PAGES]:
            try:
                body = load(url)
                p = _Page()
                p.feed(body)
                title = p.title or listed_title
                put("bandos-y-notas", title, url, "Bandos y notas informativas", detail_page=p)
            except Exception as exc:  # noqa: BLE001
                truncated = True
                self.page_errors.append(f"{url}: {type(exc).__name__}: {exc}")
                put("bandos-y-notas", listed_title, url, "Bandos y notas informativas")
        if len(details) > MAX_DETAIL_PAGES:
            truncated = True
            self.page_errors.append(f"Bandos archive exceeded {MAX_DETAIL_PAGES} detail pages")

        # The municipal employment section also exposes individual offer and
        # programme pages from its index. Capture each page in that official
        # section, including older archive entries, without selecting by title.
        try:
            body = load(EMPLOYMENT_INDEX)
            index_page = _Page()
            index_page.feed(body)
            employment_pages: dict[str, str] = {}
            prefix = "/areas-mun/empleo-y-desarrollo-local/"
            for title, href, _, _ in index_page.links:
                path = urlparse(urljoin(EMPLOYMENT_INDEX, html.unescape(href))).path
                if path.startswith(prefix) and "/2-general/" not in path:
                    employment_pages.setdefault(urljoin(EMPLOYMENT_INDEX, html.unescape(href)), title)
        except Exception as exc:  # noqa: BLE001
            employment_pages = {}
            truncated = True
            self.page_errors.append(f"{EMPLOYMENT_INDEX}: {type(exc).__name__}: {exc}")
        if len(employment_pages) > MAX_DETAIL_PAGES:
            truncated = True
            self.page_errors.append(f"Employment archive exceeded {MAX_DETAIL_PAGES} detail pages")
        for url, listed_title in list(employment_pages.items())[:MAX_DETAIL_PAGES]:
            try:
                body = load(url)
                detail_page = _Page()
                detail_page.feed(body)
                put("empleo-y-desarrollo-local", detail_page.title or listed_title, url,
                    "Empleo y desarrollo local", detail_page=detail_page)
            except Exception as exc:  # noqa: BLE001
                truncated = True
                self.page_errors.append(f"{url}: {type(exc).__name__}: {exc}")

        # These two municipal employment archive pages publish offer and call
        # documents outside the formal tablón/archive. They are included because
        # they are official municipal notice lists, with no subject/date filter.
        for list_url, category in EMPLOYMENT_LISTS:
            try:
                body = load(list_url)
                p = _Page()
                p.feed(body)
            except Exception as exc:  # noqa: BLE001
                truncated = True
                self.page_errors.append(f"{list_url}: {type(exc).__name__}: {exc}")
                continue
            for title, href, _, _ in p.links:
                absolute = urljoin(list_url, html.unescape(href))
                path = urlparse(absolute).path.lower()
                if path.endswith((".pdf", ".doc", ".docx", ".odt")) and title:
                    doc_page = _Page()
                    doc_page.links = [(title, absolute, "", False)]
                    put(category.lower().replace(" ", "-"), title, list_url, category,
                        detail_page=doc_page, identity_url=absolute)
                elif path.startswith("/ayuntamiento/noticias/"):
                    # Preserve the municipal list's publication reference. The
                    # linked Diputación employment page is a separate source;
                    # its logos and generic provincial links are not notice files.
                    put(category.lower().replace(" ", "-"), title, absolute, category)

        # The municipal site's own sede link points to a dedicated Gestiona
        # board. Use the shared reader so its Wicket session and paging behavior
        # stay aligned with the common implementation. Preserve each response
        # body alongside the Joomla evidence when running a live capture.
        gest_result = None
        try:
            if self.gest_read:
                gest_result = self.gest_read(board_url)
            else:
                cookie_opener = urllib.request.build_opener(
                    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

                def gest_fetch(request: urllib.request.Request) -> str:
                    with cookie_opener.open(request, timeout=45) as response:
                        payload = response.read(3_000_001)
                        if len(payload) > 3_000_000:
                            raise ValueError(f"Respuesta demasiado grande: {request.full_url}")
                        body = payload.decode(response.headers.get_content_charset() or "utf-8", "replace")
                    if evidence:
                        digest = hashlib.sha256(request.full_url.encode()).hexdigest()[:16]
                        name = f"gestiona-{len(self.pages_visited) + 1:03d}-{digest}.html"
                        (evidence / name).write_text(body, encoding="utf-8")
                    self.pages_visited.append(request.full_url)
                    return body

                gest_result = read_board(board_url, fetch=gest_fetch,
                                         delay_s=float(self.config.get("request_delay_s") or 0.4))
            truncated = truncated or gest_result.truncated
            for rec in gest_result.anuncios:
                rec.setdefault("fuente_lista", "gestiona")
                records.setdefault(rec["id"], rec)
        except Exception as exc:  # noqa: BLE001 - official mirror gap must be visible
            truncated = True
            self.page_errors.append(f"{board_url}: {type(exc).__name__}: {exc}")

        self.pages_visited = list(dict.fromkeys(self.pages_visited))
        if evidence:
            (evidence / "capture_index.json").write_text(
                json.dumps({"pages_visited": self.pages_visited, "errors": self.page_errors,
                            "records": len(records)}, ensure_ascii=False, indent=2), encoding="utf-8")
        # `clicks` reports all successful requests after the first page, which
        # gives the shared runner a useful page count for this multi-source read.
        gest_clicks = gest_result.clicks if gest_result else 0
        return BoardResult(board_url=board_url, anuncios=_dedupe(list(records.values())),
                           clicks=pages_count + gest_clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No feed fiable de expedientes de planeamiento"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
