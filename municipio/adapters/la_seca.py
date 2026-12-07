"""La Seca municipal board and Castilla y León official planning archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLAU_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&bIncluirHist=S&pager.sortname=fPublicacion"
    "&pager.sortindex=-3&provincia=47&municipio=158"
)
BOARD_URL = "https://laseca.sedelectronica.es/board/"


def _iso(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _stable_document_url(href: str) -> str:
    parts = urlsplit(urljoin("https://servicios.jcyl.es", href))
    path = re.sub(r";jsessionid=[^/?;]+", "", parts.path, flags=re.I)
    return urlunsplit((parts.scheme, parts.netloc, path, parts.query, ""))


class _PLAU(HTMLParser):
    """Collect table rows and their official public-document links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self._row: dict[str, Any] | None = None
        self._cell: list[str] | None = None
        self._cells: list[str] = []
        self._anchor: dict[str, str] | None = None
        self._anchor_text: list[str] = []
        self._links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key: value or "" for key, value in attrs}
        if tag == "tr":
            self._row, self._cells, self._links = {}, [], []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
        elif tag == "a" and self._row is not None:
            self._anchor = attrs_dict
            self._anchor_text = []

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)
        if self._anchor is not None:
            self._anchor_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None:
            href = self._anchor.get("href", "")
            if href and "ldoc_files.do" in href:
                self._links.append(_stable_document_url(href))
            self._anchor = None
        elif tag in ("td", "th") and self._cell is not None:
            self._cells.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if len(self._cells) >= 5 and self._cells[0] != "Libro":
                self.rows.append({"cells": self._cells[:5], "documents": self._links[:]})
            self._row = None
            self._cell = None
            self._anchor = None


def parse_plau(html: str) -> list[dict[str, Any]]:
    parsed = _PLAU()
    parsed.feed(html)
    records: dict[str, dict[str, Any]] = {}
    for row in parsed.rows:
        libro, instrumento, publication, agreement, title = row["cells"]
        if not title:
            continue
        official_docs = row["documents"]
        stable_key = official_docs[0] if official_docs else "|".join(row["cells"])
        record_id = "plau-laseca-" + hashlib.sha256(stable_key.encode()).hexdigest()[:20]
        record = {
            "id": record_id,
            "municipio": "La Seca",
            "codigo_ine": "47158",
            "titulo": title,
            "tipo": instrumento or None,
            "fase": None,
            "fecha": None,
            "fecha_publicacion": _iso(publication),
            "fecha_acuerdo": _iso(agreement),
            "url": PLAU_URL,
            "url_documento": official_docs[0] if official_docs else None,
            "documentos": official_docs,
            "source": "ayuntamiento",
            "origen": "plau_castilla_y_leon",
            "libro": libro,
            "instrumento": instrumento,
            "publication_ready": False,
            "geometry_status": "El inventario documental no expone geometría de proyectos.",
            "lat": None,
            "lon": None,
            "geometry": None,
        }
        records.setdefault(record_id, record)
    if not records:
        raise ValueError("El archivo PLAU de La Seca no contiene registros reconocibles")
    return list(records.values())


class LaSecaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's Gestiona board and Junta planning feed."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://laseca.ayuntamientosdevalladolid.es/")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLAU_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-la-seca/1.0")})
        with urlopen(request, timeout=35) as response:
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError("La respuesta PLAU supera el límite de tamaño")
            rows = parse_plau(body.decode(response.headers.get_content_charset() or "utf-8"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLAU_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
