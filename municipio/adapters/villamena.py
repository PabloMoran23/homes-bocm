"""Villamena's active Gestiona board and preserved municipal notice archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://villamena.sedelectronica.es/board/"
ARCHIVE_URL = "https://sites.google.com/site/ayuntamientovillamena/tablon-de-anuncios-y-noticias"
_USER_AGENT = "homes-municipio-villamena/1.0"
_MONTHS = {
    "ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
    "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12,
}
_ARCHIVE_DATE = re.compile(r"\s+—\s+(\d{1,2})-([a-záéíóú]{3})-(\d{4})(?:\s+(\d{1,2}:\d{2}:\d{2}))?\s*$", re.I)


class _Paragraphs(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_paragraph = False
        self.parts: list[str] = []
        self.paragraphs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "p":
            self.in_paragraph = True
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.in_paragraph:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "p" and self.in_paragraph:
            value = " ".join(" ".join(self.parts).split())
            if value:
                self.paragraphs.append(value)
            self.in_paragraph = False
            self.parts = []


def parse_archive(html: str, source_url: str = ARCHIVE_URL) -> list[dict[str, Any]]:
    """Parse all dated entries in the archived municipal notice/news listing."""
    parser = _Paragraphs()
    parser.feed(html)
    records: dict[str, dict[str, Any]] = {}
    for paragraph in parser.paragraphs:
        match = _ARCHIVE_DATE.search(paragraph)
        if not match:
            continue
        day, month, year, time_text = match.groups()
        month_number = _MONTHS.get(month.lower().replace("é", "e"))
        if month_number is None:
            continue
        try:
            published = date(int(year), month_number, int(day)).isoformat()
        except ValueError:
            continue
        title = paragraph[:match.start()].strip()
        if not title:
            continue
        identity = f"{source_url}|{published}|{title.casefold()}"
        record_id = "villamena-archive-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        records[record_id] = {
            "id": record_id,
            "origen_fuente": "archivo_municipal_google_sites",
            "url": source_url,
            "titulo": title,
            "fecha_publicacion": published,
            "fecha_hora_fuente": time_text,
            "descripcion": "Entrada del archivo municipal de tablón de anuncios y noticias.",
        }
    return list(records.values())


def _get_html(url: str, *, timeout: float = 30) -> str:
    request = Request(url, headers={"User-Agent": _USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status} for {url}")
        if response.geturl().split("?", 1)[0].rstrip("/") != url.split("?", 1)[0].rstrip("/"):
            raise OSError(f"Unexpected redirect for {url}: {response.geturl()}")
        raw = response.read(4_000_001)
        if len(raw) > 4_000_000:
            raise OSError(f"Response exceeded 4 MB: {url}")
        return raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def _dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str | None]] = set()
    result: list[dict[str, Any]] = []
    for row in rows:
        key = (re.sub(r"\W+", " ", str(row.get("titulo", "")).casefold()).strip(), row.get("fecha_publicacion"))
        if key in seen:
            continue
        seen.add(key)
        result.append(row)
    return result


class VillamenaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://villamena.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return the active Gestiona board plus all dated entries in the official archive."""
        active = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        active_rows = [{**row, "origen_fuente": "gestiona_sede"} for row in active.anuncios]
        archive_truncated = False
        archive_rows: list[dict[str, Any]] = []
        try:
            archive_rows = parse_archive(_get_html(ARCHIVE_URL))
            if not archive_rows:
                archive_truncated = True
        except Exception:
            archive_truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=_dedupe([*active_rows, *archive_rows]),
            clicks=active.clicks,
            truncated=active.truncated or archive_truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
