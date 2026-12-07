"""Gavarda notice board uses the shared Gestiona reader; planning file is separate."""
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

PLANNING_URL = "https://gavarda.sedelectronica.es/transparency/dd48775f-918f-46ff-97df-65545f54b1ac/"
BOARD_URL = "https://gavarda.sedelectronica.es/board/"


class _PageText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.capture = False
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "span" and dict(attrs).get("id") == "ida":
            self.capture = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "span" and self.capture:
            self.capture = False

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.parts.append(data)


def parse_planning_page(page: str, url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return the one named official planning dossier on this transparency page."""
    parser = _PageText()
    parser.feed(page)
    label = " ".join(" ".join(parser.parts).split())
    if "Informació pública Pla Especial del Nucli històric de Gavarda" not in label:
        raise ValueError("The official Gavarda transparency page no longer identifies the public Plan Especial file")
    match = re.search(r"PLE\s+(\d{2})-(\d{2})-(\d{4})", label)
    agreement_date = None
    if match:
        try:
            agreement_date = date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            agreement_date = None
    key = "gavarda-plan-" + hashlib.sha256(url.encode()).hexdigest()[:16]
    return [{
        "id": key,
        "municipio": "Gavarda",
        "codigo_ine": "46130",
        "titulo": "Pla Especial del Nucli històric de Gavarda",
        "tipo": "planeamiento urbanístico",
        "fase": "información pública",
        "fecha": agreement_date,
        "fecha_acuerdo": agreement_date,
        "url": url,
        "source": "ayuntamiento",
        "origen": "portal_transparencia_planeamiento",
        "descripcion": "Expediente municipal de información pública. La página oficial organiza la documentación en cinco carpetas/volúmenes; los archivos se consultan mediante controles de la sede.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se publica geometría en esta ficha documental.",
    }]


class GavardaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://gavarda.sedelectronica.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-gavarda/1.0")})
        with urlopen(request, timeout=30) as response:
            payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError("Gavarda planning page exceeds bounded response size")
            charset = response.headers.get_content_charset() or "utf-8"
            rows = parse_planning_page(payload.decode(charset), response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
