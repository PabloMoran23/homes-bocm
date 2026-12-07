"""Official planning-document inventory for La Puebla de Alfindén."""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SOURCE = "https://lapuebladealfinden.es/areas-municipales/urbanismo/"
HOST = "lapuebladealfinden.sedelectronica.es"
USER_AGENT = "homes-municipio-la-puebla-de-alfinden/1.0"
BANDOS_URL = "https://lapuebladealfinden.es/bandos/"
# Historical Drupal edict archive still appears in the municipality's old web
# search results. The legacy hostname currently fails TLS hostname validation;
# the current Bandos archive is captured above, but this unresolved archive gap
# means the combined snapshot must remain partial.
LEGACY_EDICTOS_URL = "https://mail.lapuebladealfinden.es/etiquetas/edictos"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.active: tuple[str, list[str]] | None = None
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.active = (dict(attrs).get("href") or "", [])

    def handle_data(self, data: str) -> None:
        if self.active is not None:
            self.active[1].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.active is not None:
            href, parts = self.active
            self.links.append((href, " ".join("".join(parts).split())))
            self.active = None


class _Bandos(HTMLParser):
    """Extract every post card from one official Bandos archive page."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.card: dict | None = None
        self.cards: list[dict] = []
        self.anchor: list | None = None
        self.paragraph = False
        self.paragraph_text: list[str] = []
        self.time_text: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        classes = attrs.get("class") or ""
        if tag == "div":
            if self.card is None and "e-loop-item" in classes.split():
                self.card = {"class": classes, "links": [], "paragraphs": [], "date": ""}
                self.depth = 1
            elif self.card is not None:
                self.depth += 1
        if self.card is None:
            return
        if tag == "a":
            self.anchor = [attrs.get("href") or "", []]
        elif tag == "p":
            self.paragraph = True
            self.paragraph_text = []
        elif tag == "time":
            self.time_text = []

    def handle_data(self, data: str) -> None:
        if self.card is None:
            return
        if self.anchor is not None:
            self.anchor[1].append(data)
        if self.paragraph:
            self.paragraph_text.append(data)
        if self.time_text is not None:
            self.time_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.card is None:
            return
        if tag == "a" and self.anchor is not None:
            href, parts = self.anchor
            self.card["links"].append((href, " ".join("".join(parts).split())))
            self.anchor = None
        elif tag == "p" and self.paragraph:
            text = " ".join("".join(self.paragraph_text).split())
            if text:
                self.card["paragraphs"].append(text)
            self.paragraph = False
        elif tag == "time" and self.time_text is not None:
            self.card["date"] = " ".join("".join(self.time_text).split())
            self.time_text = None
        elif tag == "div":
            self.depth -= 1
            if self.depth == 0:
                self.cards.append(self.card)
                self.card = None


class _ArticleAttachments(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.content_depth = 0
        self.anchor: list | None = None
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        classes = attrs.get("class") or ""
        if tag == "div":
            if self.content_depth or "entry-content" in classes.split() or "elementor-widget-theme-post-content" in classes.split():
                self.content_depth += 1
        if self.content_depth and tag == "a":
            self.anchor = [attrs.get("href") or "", []]

    def handle_data(self, data: str) -> None:
        if self.anchor is not None:
            self.anchor[1].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.anchor is not None:
            href, parts = self.anchor
            self.links.append((href, " ".join("".join(parts).split())))
            self.anchor = None
        elif tag == "div" and self.content_depth:
            self.content_depth -= 1


def _bando_iso(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})\s+(?:de\s+)?(\w+)\s*,?\s*(?:de\s+)?(\d{4})\s*", value.lower())
    if not match or match.group(2) not in MONTHS:
        return None
    from datetime import date
    try:
        return date(int(match.group(3)), MONTHS[match.group(2)], int(match.group(1))).isoformat()
    except ValueError:
        return None


def _identity_text(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", value)


def parse_bandos(page: str) -> tuple[list[dict], int | None, str | None]:
    """Return page records plus archive max-page and its next-page URL."""
    parser = _Bandos()
    parser.feed(page)
    rows = []
    for card in parser.cards:
        links = card["links"]
        canonical = None
        title = ""
        terms = []
        for href, label in links:
            if "/tag/" in href or href.rstrip("/") == BANDOS_URL.rstrip("/"):
                if label and label not in terms:
                    terms.append(label)
                continue
            parsed = urlparse(href)
            if parsed.scheme == "https" and parsed.hostname == "lapuebladealfinden.es" and parsed.path != "/":
                if label.lower() != "leer más":
                    canonical, title = href, label
                    break
        if not canonical or not title:
            continue
        match = re.search(r"\bpost-(\d+)\b", card["class"])
        stable = match.group(1) if match else hashlib.sha256(canonical.encode()).hexdigest()[:20]
        rows.append({
            "id": "la-puebla-alfinden-bando-" + stable,
            "fuente_original": "bandos_municipales",
            "fuente_url": BANDOS_URL,
            "url": canonical,
            "titulo": title,
            "fecha_publicacion": _bando_iso(card["date"]),
            "categoria_original": "Bandos",
            "etiquetas_originales": terms,
            "descripcion": " ".join(card["paragraphs"]),
        })
    maximum = re.search(r'data-max-page=["\'](\d+)', page)
    next_page = re.search(r'data-next-page=["\']([^"\']+)', page)
    return rows, int(maximum.group(1)) if maximum else None, html.unescape(next_page.group(1)) if next_page else None


def parse_planning_inventory(page: str) -> list[dict]:
    """Group the current PGOU documents and each linked point modification."""
    parser = _Links()
    parser.feed(page)
    documents: dict[str, dict[str, str]] = {}
    modifications: dict[str, list[dict[str, str]]] = {}
    for href, title in parser.links:
        if not title or not re.search(r"\b(?:PGOU|modificaci[oó]n puntual)\b", title, re.I):
            continue
        parsed = urlparse(href)
        if parsed.scheme != "https" or parsed.hostname != HOST:
            continue
        if not (parsed.path.startswith("/preview-document/") or parsed.path.startswith("/transparency/")):
            continue
        doc = {"titulo": title, "url": href}
        match = re.search(r"modificaci[oó]n puntual\s*(?:(?:n[uú]m(?:ero)?\.?|n[º°])\s*)?(\d+)", title, re.I)
        if match:
            modifications.setdefault(match.group(1), []).append(doc)
        elif title.lower().startswith("pgou"):
            documents.setdefault(href, doc)

    rows: list[dict] = []
    if documents:
        rows.append(_project("Plan General de Ordenación Urbana (PGOU)", "PGOU vigente", list(documents.values())))
    for number in sorted(modifications, key=int):
        rows.append(_project(
            f"Modificación puntual nº {number} del PGOU",
            "modificación del PGOU",
            modifications[number],
        ))
    if not rows:
        raise ValueError("La página oficial de Urbanismo ya no expone documentos vigentes del PGOU")
    return rows


def _project(title: str, kind: str, documents: list[dict[str, str]]) -> dict:
    canonical_docs = sorted(documents, key=lambda item: (item["titulo"], item["url"]))
    identity = "|".join(item["url"] for item in canonical_docs)
    return {
        "id": "la-puebla-alfinden-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:18],
        "municipio": "La Puebla de Alfindén",
        "codigo_ine": "50219",
        "titulo": title,
        "tipo": kind,
        "fase": "documentación vigente",
        "fecha": None,
        "fecha_publicacion": None,
        "url": SOURCE,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_municipal",
        "documentos": canonical_docs,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "La página de Urbanismo no publica geometría de estos documentos",
    }


class LaPueblaDeAlfindenAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or SOURCE)

    def _fetch(self) -> str:
        request = Request(SOURCE, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            body = response.read(3_000_001)
            if len(body) > 3_000_000:
                raise ValueError("La página de Urbanismo supera el límite de lectura")
            if urlparse(response.geturl()).hostname != "lapuebladealfinden.es":
                raise ValueError("Redirección inesperada desde la página municipal de Urbanismo")
            return body.decode(response.headers.get_content_charset() or "utf-8")

    @staticmethod
    def _fetch_page(url: str) -> str:
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            body = response.read(3_000_001)
            if len(body) > 3_000_000:
                raise ValueError(f"Página pública excede 3 MB: {url}")
            if urlparse(response.geturl()).hostname != "lapuebladealfinden.es":
                raise ValueError(f"Redirección inesperada desde archivo de bandos: {url}")
            return body.decode(response.headers.get_content_charset() or "utf-8")

    @staticmethod
    def parse_article_attachments(page: str, article_url: str) -> list[dict[str, str]]:
        parser = _ArticleAttachments()
        parser.feed(page)
        attachments = {}
        for href, title in parser.links:
            target = urljoin(article_url, href)
            parsed = urlparse(target)
            if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"lapuebladealfinden.es", HOST}:
                continue
            path = parsed.path.lower()
            if "/wp-content/uploads/" not in path and "/preview-document/" not in path and "/transparency/" not in path:
                continue
            if parsed.scheme == "http":
                target = parsed._replace(scheme="https").geturl()
            attachments.setdefault(target, {"titulo": title or target.rsplit("/", 1)[-1], "url": target})
        return list(attachments.values())

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union del tablón Gestiona y el archivo oficial, paginado, de bandos."""
        truncated = True  # known legacy edict archive is inaccessible/unparsed; see LEGACY_EDICTOS_URL
        try:
            board = read_board(board_url)
            rows = list(board.anuncios)
            truncated = truncated or board.truncated
            clicks = board.clicks
        except Exception:
            rows = []
            clicks = 0
            truncated = True

        seen_ids = {row.get("id") for row in rows}
        for row in rows:
            row.setdefault("fuente_original", "gestiona")
            row.setdefault("fuente_url", board_url)
            if row.get("categoria"):
                row.setdefault("categoria_original", row["categoria"])

        visited: set[str] = set()
        current = BANDOS_URL
        page_number = 1
        maximum: int | None = None
        while current and current not in visited:
            if page_number > 100:
                truncated = True
                break
            visited.add(current)
            try:
                page = self._fetch_page(current)
            except Exception:
                truncated = True
                break
            page_rows, page_maximum, next_page = parse_bandos(page)
            if maximum is None:
                maximum = page_maximum
                if maximum is None:
                    truncated = True
                    break
                if maximum > 100:
                    maximum = 100
                    truncated = True
            if not page_rows:
                # This archive declares pages; a page without recognizable cards
                # is a parser/source gap, even if the request itself succeeded.
                truncated = True
                break
            for record in page_rows:
                if record["id"] not in seen_ids:
                    seen_ids.add(record["id"])
                    try:
                        detail = self._fetch_page(record["url"])
                        record["adjuntos"] = self.parse_article_attachments(detail, record["url"])
                    except Exception:
                        record["adjuntos"] = []
                        truncated = True
                    rows.append(record)
            clicks += 1
            if page_number >= maximum:
                current = ""
            elif next_page:
                current = next_page
            else:
                current = BANDOS_URL.rstrip("/") + f"/page/{page_number + 1}/"
                truncated = True
            page_number += 1
            if current:
                time.sleep(0.1)
        if current and current in visited:
            truncated = True
        # A municipal Bandos article can mirror the exact document already on
        # Gestiona. Merge only when its explicit date matches and the attached
        # official filename contains the board title; keep both source links.
        board_rows = [row for row in rows if row.get("fuente_original") == "gestiona"]
        merged: set[str] = set()
        for bando in [row for row in rows if row.get("fuente_original") == "bandos_municipales"]:
            for board_row in board_rows:
                title_key = _identity_text(board_row.get("titulo", ""))
                if not title_key or board_row.get("fecha_publicacion") != bando.get("fecha_publicacion"):
                    continue
                matching = [
                    attachment for attachment in bando.get("adjuntos", [])
                    if title_key in _identity_text(urlparse(attachment.get("url", "")).path.rsplit("/", 1)[-1])
                ]
                if not matching:
                    continue
                board_row.setdefault("adjuntos", []).extend(matching)
                board_row.setdefault("fuentes_adicionales", []).append({
                    "fuente_original": "bandos_municipales",
                    "url": bando["url"],
                    "fuente_url": bando["fuente_url"],
                    "categoria_original": bando["categoria_original"],
                    "etiquetas_originales": bando["etiquetas_originales"],
                    "descripcion": bando["descripcion"],
                })
                merged.add(bando["id"])
                break
        rows = [row for row in rows if row.get("id") not in merged]
        return BoardResult(board_url=board_url, anuncios=rows, clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, parse_planning_inventory(self._fetch()))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

