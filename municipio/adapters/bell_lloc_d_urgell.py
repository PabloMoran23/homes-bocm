"""Official Bell-lloc d'Urgell POUM inventory and Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANEJAMENT_URL = "https://www.bell-lloc.cat/ajuntament/planejament-urbanistic"
RPUC_URL = (
    "https://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do"
    "?reqCode=cerca&municipiSel=25048&"
)


class _PlanPage(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_h1 = False
        self.heading: list[str] = []
        self.rpuc_links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "h1":
            self.in_h1 = True
        if tag == "a":
            href = dict(attrs).get("href") or ""
            parsed = urlparse(href)
            if parsed.hostname == "ptop.gencat.cat" and "/rpucportal/" in parsed.path:
                self.rpuc_links.append(href.replace("&amp;", "&"))

    def handle_data(self, data: str) -> None:
        if self.in_h1:
            self.heading.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "h1":
            self.in_h1 = False


def parse_plan_page(page: str) -> list[dict[str, Any]]:
    """Return the named municipal POUM record; omit undocumented dates/geography."""
    parsed = _PlanPage()
    parsed.feed(page)
    if not parsed.rpuc_links or not any("25048" in link for link in parsed.rpuc_links):
        raise ValueError("The official Bell-lloc page no longer links its RPUC municipal record")
    heading = " ".join("".join(parsed.heading).split())
    if not heading or any(word.casefold() != "poum" for word in heading.split()):
        raise ValueError("Unexpected heading on the official Bell-lloc planning page")
    source_url = parsed.rpuc_links[0]
    return [{
        "id": "bell-lloc-d-urgell-plan-" + hashlib.sha256(source_url.encode()).hexdigest()[:16],
        "municipio": "Bell-lloc d'Urgell",
        "codigo_ine": "25048",
        "titulo": "Pla d'Ordenació Urbanística Municipal (POUM) de Bell-lloc d'Urgell",
        "tipo": "POUM",
        "fase": None,
        "fecha": None,
        "fecha_publicacion": None,
        "url": PLANEJAMENT_URL,
        "url_documento": source_url,
        "source": "ayuntamiento",
        "origen": "inventari_planejament_municipal",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "RPUC enllaçat; aquesta pàgina no publica geometria del registre",
    }]


class BellLlocDUrgellAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.bell-lloc.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # esPublico Gestiona, with its Wicket session/cursor pagination, is read
        # by the shared reader. Keep every public board row without topic filters.
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipal POUM page is a curated inventory of the current planning
        # instrument and links directly to the official RPUC municipality query.
        from municipio.http import fetch_text

        page = fetch_text(Request(PLANEJAMENT_URL, headers={"User-Agent": "homes-municipio-bell-lloc-d-urgell/1.0"}))
        rows = parse_plan_page(page)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANEJAMENT_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
