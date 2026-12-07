"""Public notice readers for La Pobla de Montornès."""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from urllib.parse import urljoin
import hashlib
import re

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

OFFICIAL_WEB_BOARD = "https://www.lapoblademontornes.cat/tauler-danuncis/"
USER_AGENT = "homes-municipio-la-pobla/1.0"
MAX_WEB_BYTES = 2_000_000


class _NoticePage(HTMLParser):
    """Read all offer paragraphs from the municipality's dedicated notice page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.heading_parts: list[str] = []
        self._in_heading = False
        self._div_classes: list[str] = []
        self._entry_depth = 0
        self.entries: list[list[str]] = []
        self._current_entry: list[str] | None = None
        self._paragraph_depth = 0
        self._paragraph_parts: list[str] = []
        self.paragraphs: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = set((attributes.get("class") or "").split())
        if tag == "h1":
            self._in_heading = True
        if tag == "div":
            class_value = attributes.get("class") or ""
            self._div_classes.append(class_value)
            # Divi text modules after the page intro are distinct offer blocks.
            if self._entry_depth == 0 and "et_pb_text" in classes and any(
                re.fullmatch(r"et_pb_text_[2-9][0-9]*", item) for item in classes
            ):
                self._entry_depth = 1
                self._current_entry = []
                self.entries.append(self._current_entry)
            elif self._entry_depth:
                self._entry_depth += 1
        if self._entry_depth and tag == "p":
            self._paragraph_depth += 1
            if self._paragraph_depth == 1:
                self._paragraph_parts = []
        if self._entry_depth and tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"] or "")

    def handle_data(self, data: str) -> None:
        if self._in_heading:
            self.heading_parts.append(data)
        if self._entry_depth and self._paragraph_depth:
            self._paragraph_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "h1":
            self._in_heading = False
        if tag == "p" and self._entry_depth and self._paragraph_depth:
            self._paragraph_depth -= 1
            if self._paragraph_depth == 0:
                value = " ".join("".join(self._paragraph_parts).split())
                if value and self._current_entry is not None:
                    self._current_entry.append(value)
        if tag == "div":
            class_value = self._div_classes.pop() if self._div_classes else ""
            if self._entry_depth:
                self._entry_depth -= 1
                if "et_pb_text" in class_value.split() and any(
                    re.fullmatch(r"et_pb_text_[2-9][0-9]*", item)
                    for item in class_value.split()
                ):
                    self._current_entry = None

    def valid_page(self) -> bool:
        heading = " ".join("".join(self.heading_parts).split()).casefold()
        return heading in {"tauler d’anuncis", "tauler d'anuncis"}


class _DocumentLinks(HTMLParser):
    """Find public PDF preview and copy links in an e-TAULER document page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: list[str] = []
        self._copy_href: str | None = None
        self._copy_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "iframe" and attributes.get("src"):
            self.urls.append(attributes["src"] or "")
        if tag == "a":
            self._copy_href = attributes.get("href")
            self._copy_text = []

    def handle_data(self, data: str) -> None:
        if self._copy_href:
            self._copy_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._copy_href:
            label = " ".join("".join(self._copy_text).split()).casefold()
            if label == "descarregar una còpia":
                self.urls.append(self._copy_href)
            self._copy_href = None
            self._copy_text = []


def _document_attachments(preview_url: str) -> list[str]:
    request = Request(preview_url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        if not response.geturl().startswith("https://lapoblademontornes.eadministracio.cat/"):
            raise ValueError("unexpected redirect from e-TAULER document preview")
        body = response.read(MAX_WEB_BYTES + 1)
    if len(body) > MAX_WEB_BYTES:
        raise ValueError("e-TAULER document preview exceeds response limit")
    parser = _DocumentLinks()
    parser.feed(body.decode("utf-8", "replace"))
    return list(dict.fromkeys(urljoin(preview_url, url) for url in parser.urls if url))


def _web_notice_rows(body: bytes, source_url: str) -> list[dict[str, Any]]:
    parser = _NoticePage()
    parser.feed(body.decode("utf-8", "replace"))
    heading = " ".join("".join(parser.heading_parts).split()).casefold()
    if not parser.valid_page():
        raise ValueError("municipal notice page heading/markup not recognized")
    entries = [entry for entry in parser.entries if entry]
    if not entries:
        # This source is not an authoritative empty-state API. A page with no
        # recognized offers could mean a markup change, so the caller marks it
        # partial rather than treating it as an empty complete list.
        raise ValueError("municipal notice page contains no recognized offer entries")
    rows = []
    for paragraphs in entries:
        title = paragraphs[0]
        identity = hashlib.sha256(f"{source_url}|{title}".encode("utf-8")).hexdigest()[:24]
        rows.append({
            "id": f"lapobla-web-{identity}",
            "fuente": "web_municipal",
            "fuente_url": source_url,
            "url": source_url,
            "titulo": title,
            "descripcion": "\n".join(paragraphs),
            "fecha_publicacion": None,
            "fecha_fin": None,
            "categoria": "Tauler d'anuncis",
            "procedimiento": None,
            "expediente": None,
            "adjuntos": [],
        })
    return rows


class LaPoblaDeMontornesAdapter(AyuntamientoAdapter):
    """Capture the official e-TAULER and dedicated municipal notice page."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # esPublico currently exposes the Wicket board table handled by the
        # shared session-aware reader. It follows all exposed "Mostrar más"
        # pages and marks caps, repeated pages, and failed AJAX calls partial.
        result = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        rows: list[dict[str, Any]] = []
        for original in result.anuncios:
            row = dict(original)
            doc_id = row.get("documento_id")
            if not doc_id:
                result.truncated = True
                continue
            # Namespace IDs for this esPublico source while retaining its UUID.
            row["id"] = "espublico-" + hashlib.sha1(
                f"lapoblademontornes.eadministracio.cat|{doc_id}".encode("utf-8")
            ).hexdigest()[:20]
            row["fuente"] = "espublico"
            row["fuente_url"] = board_url
            try:
                row["adjuntos"] = _document_attachments(str(row["url"]))
            except Exception:
                row["adjuntos"] = []
                result.truncated = True
            rows.append(row)

        try:
            req = Request(OFFICIAL_WEB_BOARD, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as response:
                source_url = response.geturl()
                if not source_url.startswith("https://www.lapoblademontornes.cat/"):
                    raise ValueError("unexpected redirect from municipal notice page")
                body = response.read(MAX_WEB_BYTES + 1)
            if len(body) > MAX_WEB_BYTES:
                raise ValueError("municipal notice page exceeds response limit")
            rows.extend(_web_notice_rows(body, source_url))
        except Exception:
            # The board remains useful, but a failed or changed secondary
            # official list must not be reported as complete.
            result.truncated = True

        unique: dict[str, dict[str, Any]] = {}
        for row in rows:
            unique.setdefault(row["id"], row)
        result.anuncios = list(unique.values())
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal project inventory; the Generalitat RPUC link is a planning-instrument reference, not a municipal projects feed."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
