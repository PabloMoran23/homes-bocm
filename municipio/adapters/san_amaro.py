"""San Amaro municipal board and official Xunta urban-planning feed."""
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

BOARD_URL = "https://sanamaro.sedelectronica.gal/board/"
PLANNING_URL = (
    "https://vivendaeinfraestruturas.xunta.gal/transparencia/"
    "procedementos-informacion-publica/urbanismo-territorio"
)
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_SAN_AMARO = "plan básico municipal do concello de san amaro (ourense)"


class _PlanningPage(HTMLParser):
    """Keep the heading and following DOG/document links as one feed record."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.records: list[dict[str, Any]] = []
        self.current: dict[str, Any] | None = None
        self.active_link: dict[str, str] | None = None
        self.in_paragraph = False
        self.paragraph: list[str] = []

    def _finish(self) -> None:
        if self.current is not None:
            self.records.append(self.current)
        self.current = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "p":
            self._finish()
            self.in_paragraph = True
            self.paragraph = []
        elif tag == "a" and self.current is not None:
            href = attrs_dict.get("href")
            if href:
                self.active_link = {"href": href, "label": ""}
                self.current["links"].append(self.active_link)

    def handle_data(self, data: str) -> None:
        if self.in_paragraph:
            self.paragraph.append(data)
        elif self.active_link is not None:
            self.active_link["label"] = (self.active_link["label"] + " " + data).strip()

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self.active_link = None
        if tag == "p" and self.in_paragraph:
            title = " ".join(" ".join(self.paragraph).split())
            self.current = {"title": title, "links": []} if title else None
            self.in_paragraph = False

    def close(self) -> None:
        super().close()
        self._finish()


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_planning(html: str) -> list[dict[str, Any]]:
    """Parse San Amaro entries from the Xunta's public-information index."""
    parser = _PlanningPage()
    parser.feed(html)
    parser.close()
    records = [r for r in parser.records if r["title"].strip().lower() == _SAN_AMARO]
    if not records:
        raise ValueError("The official Xunta page no longer lists San Amaro's planning record")
    result: list[dict[str, Any]] = []
    for record in records:
        dog = next((x for x in record["links"] if "/dog/" in x["href"].lower()), None)
        docs = next((x for x in record["links"] if "documentación" in x["label"].lower()
                     or "documentacion" in x["label"].lower()), None)
        if not dog or not dog["href"].startswith("https://"):
            raise ValueError("San Amaro planning record has no absolute official DOG link")
        if not docs or not docs["href"].startswith("https://"):
            raise ValueError("San Amaro planning record has no public documentation link")
        published = _iso_date(dog["label"])
        if published is None:
            # DOG URLs carry the publication day in YYYYMMDD form.
            date_match = re.search(r"/Publicados/(\d{4})/(\d{8})/", dog["href"])
            if date_match:
                raw = date_match.group(2)
                published = f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
        if published is None:
            raise ValueError("No publication date is documented for San Amaro's plan")
        key = dog["href"]
        result.append({
            "id": "san-amaro-plan-" + hashlib.sha256(key.encode()).hexdigest()[:16],
            "municipio": "San Amaro",
            "codigo_ine": "32074",
            "titulo": record["title"],
            "tipo": "Plan básico municipal",
            "fase": "información pública / aprobación inicial",
            "fecha": None,
            "fecha_publicacion": published,
            "url": PLANNING_URL,
            "url_anuncio": dog["href"],
            "url_documento": docs["href"],
            "adjuntos": [dog["href"], docs["href"]],
            "source": "xunta_galicia",
            "origen": "planeamiento_municipal",
            "descripcion": "Plan básico municipal publicado para información pública; documentación enlazada por la Xunta.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría asociada a esta ficha de planeamiento.",
        })
    return result


class SanAmaroAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sanamaro.sedelectronica.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the common Gestiona reader; it follows the board's Wicket pager."""
        return read_board(board_url)

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-san-amaro/1.0")
        })
        with urlopen(request, timeout=40) as response:
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError("Official planning feed exceeds the bounded response size")
            encoding = response.headers.get_content_charset() or "utf-8"
        rows = parse_planning(body.decode(encoding, errors="replace"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
