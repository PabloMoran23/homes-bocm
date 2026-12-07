"""Official Artesa de Segre notice boards and planning documents."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://artesadesegre.eadministracio.cat/board/"
ANNOUNCEMENTS = "https://www.artesadesegre.cat/ajuntament/anuncis"
ANNOUNCEMENT_ARCHIVE = ANNOUNCEMENTS + "/anteriors"
PLANNING = "https://www.artesadesegre.cat/ajuntament/informacio-urbanistica/poum"
PLANNING_MODIFICATIONS = PLANNING + "/modificacions-poum"
USER_AGENT = "homes-municipio-artesa-de-segre/1.0"
MAX_PAGE_BYTES = 2_000_000


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


class _Panels(HTMLParser):
    """Extract Plone accordion notice cards and their attachment links."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, Any]] = []
        self.card: dict[str, Any] | None = None
        self.depth = 0
        self.capture = 0
        self.capture_text: list[str] = []
        self.in_link = False
        self.link_href = ""
        self.link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if self.card is None and tag == "div" and "panel" in classes and "panel-default" in classes:
            self.card = {"titulo": "", "descripcion": "", "adjuntos": []}
            self.depth = 1
        elif self.card is not None and tag == "div":
            self.depth += 1
        if self.card is not None:
            if tag in ("h3", "h4"):
                self.capture = 1
                self.capture_text = []
            elif tag == "a":
                self.in_link = True
                self.link_href = a.get("href") or ""
                self.link_text = []

    def handle_data(self, data: str) -> None:
        if self.card is not None and self.capture:
            self.capture_text.append(data)
        if self.card is not None and self.in_link:
            self.link_text.append(data)
        if self.card is not None and not self.capture:
            self.card["descripcion"] += " " + data

    def handle_endtag(self, tag: str) -> None:
        if self.card is None:
            return
        if tag in ("h3", "h4") and self.capture:
            title = _clean(" ".join(self.capture_text))
            if title:
                self.card["titulo"] = title
            self.capture = 0
            self.capture_text = []
        if tag == "a" and self.in_link:
            label = _clean(" ".join(self.link_text))
            if self.link_href and not self.link_href.startswith("#"):
                self.card["adjuntos"].append({"titulo": label, "url": self.link_href})
            self.in_link = False
        if tag == "div":
            self.depth -= 1
            if self.depth == 0:
                self.card["descripcion"] = _clean(self.card["descripcion"])
                if self.card["titulo"]:
                    self.cards.append(self.card)
                self.card = None


def parse_notice_archive(body: str, page_url: str) -> list[dict[str, Any]]:
    parser = _Panels()
    parser.feed(body)
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    for card in parser.cards:
        attachments = [{**item, "url": urljoin(page_url, item["url"])} for item in card["adjuntos"]]
        identity = next((a["url"] for a in attachments if a["url"].lower().endswith((".pdf", "/@@download/file"))), "")
        identity = identity or card["titulo"]
        key = re.sub(r"\W+", " ", card["titulo"].casefold()).strip()
        if key in seen:
            continue
        seen.add(key)
        published = None
        # A visible, explicit numeric publication date may appear in the card text.
        match = re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", card["descripcion"])
        if match:
            try:
                published = date(int(match[3]), int(match[2]), int(match[1])).isoformat()
            except ValueError:
                pass
        records.append({
            "id": "artesa-web-" + hashlib.sha256((page_url + "|" + identity).encode()).hexdigest()[:20],
            "fuente": "web_municipal", "url": page_url, "titulo": card["titulo"],
            "fecha_publicacion": published, "fecha_fin": None, "expediente": None,
            "categoria": None, "procedimiento": None,
            "descripcion": card["descripcion"] or None, "adjuntos": attachments,
            "archivo": identity if identity != card["titulo"] else None,
        })
    return records


def _fetch(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=40) as response:
        body = response.read(MAX_PAGE_BYTES + 1)
        if len(body) > MAX_PAGE_BYTES:
            raise ValueError(f"respuesta supera {MAX_PAGE_BYTES} bytes: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")


class ArtesaDeSegreAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.artesadesegre.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona handles the live exposed board and its session-bound pagination.
        managed = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        rows = list(managed.anuncios)
        truncated = managed.truncated
        visited = 0
        # The town's official Plone listing and public archive are dedicated mirrors.
        for source in (ANNOUNCEMENTS, ANNOUNCEMENT_ARCHIVE):
            try:
                page = _fetch(source)
                visited += 1
                parsed = parse_notice_archive(page, source)
                if not parsed:
                    truncated = True
                rows.extend(parsed)
            except Exception:
                truncated = True
        # Merge duplicate mirror and seat entries without discarding either source's metadata.
        by_title: dict[str, dict[str, Any]] = {}
        for row in rows:
            title = re.sub(r"\W+", " ", str(row.get("titulo") or "").casefold()).strip()
            if title in {"anunci", "edicte", "anunci bopl", "anunci bop"}:
                title += "|" + str(row.get("documento_id") or row.get("id"))
            if title not in by_title:
                by_title[title] = {
                    **row,
                    "fuentes": [row["fuente"]] if row.get("fuente") else [],
                    "fuentes_urls": [row.get("url")] if row.get("url") else [],
                }
                continue
            old = by_title[title]
            score = lambda item: len(str(item.get("descripcion") or "")) + len(item.get("adjuntos", []))
            merged = {**(row if score(row) > score(old) else old)}
            for key, value in old.items():
                if merged.get(key) in (None, "", [], {}) and value not in (None, "", [], {}):
                    merged[key] = value
            for key, value in row.items():
                if merged.get(key) in (None, "", [], {}) and value not in (None, "", [], {}):
                    merged[key] = value
            attachments = {item.get("url"): item for item in [*old.get("adjuntos", []), *row.get("adjuntos", [])] if item.get("url")}
            if attachments:
                merged["adjuntos"] = list(attachments.values())
            urls = list(dict.fromkeys([*old.get("fuentes_urls", []), *([row.get("url")] if row.get("url") else [])]))
            merged["fuentes_urls"] = urls
            merged["fuentes"] = list(dict.fromkeys([*old.get("fuentes", [old.get("fuente")]), row.get("fuente")]))
            # Keep the seat's UUID identity when both copies expose the same notice.
            if row.get("documento_id"):
                merged["id"] = row["id"]
                merged["documento_id"] = row["documento_id"]
            by_title[title] = merged
        self._last_anuncios_pages = visited + managed.clicks + 1
        return BoardResult(board_url=board_url, anuncios=list(by_title.values()), clicks=managed.clicks, truncated=truncated)

    @staticmethod
    def parse_projects(body: str) -> list[dict[str, Any]]:
        # These are the official POUM index and its indexed, named modifications.
        parser = _Panels()
        parser.feed(body)
        links = re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', body, re.I | re.S)
        candidates: dict[str, str] = {}
        for href, label in links:
            label = _clean(re.sub(r"<[^>]+>", " ", label))
            absolute = urljoin(PLANNING_MODIFICATIONS, html.unescape(href))
            if "modificacions-poum/" in absolute and (".pdf" in absolute.lower() or "num-" in absolute.lower() or "sud-" in absolute.lower()):
                candidates.setdefault(absolute, label or absolute.rsplit("/", 1)[-1])
        # POUM is an identified municipal planning instrument, not an announcement-derived project.
        base_id = "artesa-proy-" + hashlib.sha256(PLANNING.encode()).hexdigest()[:16]
        records = [{
            "id": base_id, "municipio": "Artesa de Segre", "codigo_ine": "25034",
            "titulo": "Pla d'ordenació urbanística municipal (POUM) d'Artesa de Segre",
            "tipo": "POUM", "fase": "vigent", "fecha": None, "fecha_publicacion": None,
            "fecha_aprob": None, "url": PLANNING, "url_documento": None,
            "source": "ayuntamiento", "origen": "planejament_municipal",
            "descripcion": "POUM municipal y modificaciones publicados en el índice oficial de información urbanística.",
            "documentos": [{"titulo": label, "url": url} for url, label in sorted(candidates.items())],
            "lat": None, "lon": None, "geometry": None, "publication_ready": False,
            "geometry_status": "El índice documental no publica geometría vinculada al proyecto.",
        }]
        return records

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        body = _fetch(PLANNING_MODIFICATIONS)
        rows = self.parse_projects(body)
        _write_jsonl(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": PLANNING_MODIFICATIONS, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        _write_jsonl(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
