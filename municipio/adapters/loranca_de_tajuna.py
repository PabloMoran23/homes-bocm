"""Adapter shell for Loranca de Tajuña.

Public notice capture uses the shared Gestiona reader configured in the
municipal manifest. No reliable municipal planning inventory was verified.
"""
from __future__ import annotations

import hashlib
import html
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from html.parser import HTMLParser

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://loranca.org/ayuntamiento/anuncios-bandos-y-edictos/"


class _ArchiveParser(HTMLParser):
    """Read every card on the official WordPress notice archive page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, str]] = []
        self.card: dict[str, str] | None = None
        self.capture: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())
        if "gw-gopf-col-wrap" in classes:
            self.card = {"text": "", "url": "", "category": attrs.get("data-filter") or ""}
        if self.card is not None:
            if tag == "a" and self.capture == "title" and attrs.get("href", "").startswith("https://") and not self.card["url"]:
                self.card["url"] = attrs["href"].split("#", 1)[0]
            for name, key in (("gw-gopf-post-title", "title"), ("gw-gopf-post-meta", "date"), ("gw-gopf-post-excerpt", "description")):
                if name in classes:
                    self.capture = key

    def handle_data(self, data: str) -> None:
        if self.card is not None and self.capture:
            self.card[self.capture] = self.card.get(self.capture, "") + data

    def handle_endtag(self, tag: str) -> None:
        if self.card is not None and tag in {"h2", "div"}:
            # The next matching class start resets capture; retain accumulated text.
            pass
        # Cards are closed by the outer column wrapper; identify this through the
        # stack-less parser when the completed card has all three visible fields.
        if self.card and all(self.card.get(k) for k in ("title", "date", "description", "url")):
            clean = {k: re.sub(r"\s+", " ", v).strip() for k, v in self.card.items()}
            if clean not in self.cards:
                self.cards.append(clean)
            self.card = None
            self.capture = None


def parse_archive(source: str) -> list[dict[str, Any]]:
    parser = _ArchiveParser()
    parser.feed(source)
    rows = []
    for rec in parser.cards:
        match = re.search(r"(\d{1,2})\s+([A-Za-záéíóú]+),\s*(\d{4})", rec["date"], re.I)
        published = None
        if match:
            months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
                      "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
            month = months.get(match.group(2).lower())
            if month:
                published = f"{int(match.group(3)):04d}-{month:02d}-{int(match.group(1)):02d}"
        url = html.unescape(rec["url"])
        key = "loranca-archive-" + hashlib.sha256(url.encode()).hexdigest()[:20]
        rows.append({"id": key, "fuente": "web_municipal", "url": url, "titulo": rec["title"],
                     "fecha_publicacion": published, "descripcion": rec["description"],
                     "categoria": rec.get("category"), "archivo_url": ARCHIVE_URL})
    return rows


class LorancaDeTajunaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the shared paginated Gestiona board and the municipal archive."""
        board_result = None
        archive_rows: list[dict[str, Any]] = []
        failures = []
        try:
            board_result = read_board(board_url)
        except Exception as exc:  # retain accessible source if the other fails
            failures.append(f"Gestiona: {type(exc).__name__}: {exc}")
        try:
            request = Request(ARCHIVE_URL, headers={"User-Agent": "homes-municipio-loranca-de-tajuna/1.0"})
            with urlopen(request, timeout=40) as response:
                if urlparse(response.geturl()).hostname != "loranca.org":
                    raise ValueError("unexpected archive redirect")
                archive_rows = parse_archive(response.read().decode("utf-8", "replace"))
        except Exception as exc:  # noqa: BLE001 - mark incomplete but keep board rows
            failures.append(f"archivo municipal: {type(exc).__name__}: {exc}")
        union: dict[str, dict[str, Any]] = {}
        source_rows = [dict(rec, origen_fuente="gestiona") for rec in (board_result.anuncios if board_result else [])]
        source_rows.extend(dict(rec, origen_fuente="web_municipal") for rec in archive_rows)
        for rec in source_rows:
            # Collapse exact mirror duplicates, retaining the richer Gestiona record.
            key = (str(rec.get("titulo", "")).casefold(), str(rec.get("url", "")).casefold())
            union.setdefault("|".join(key), rec)
        if not union and failures:
            raise RuntimeError("; ".join(failures))
        return BoardResult(board_url, list(union.values()), board_result.clicks if board_result else 0,
                           bool(failures) or bool(board_result and board_result.truncated))

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
