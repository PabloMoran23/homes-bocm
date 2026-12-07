"""Official Montillana notices and published municipal planning instrument."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://montillana.sedelectronica.es/board/"
MUNICIPAL_NOTICES_URL = "https://www.montillana.es/participacion/anuncios/"
PLAN_INDEX_URL = "https://www.montillana.es/ayuntamiento/plan-de-ordenacion-urbana/"
PLAN_URL = (
    "https://www.montillana.es/export/sites/Montillana/.galleries/"
    "Plan-de-Ordenacion-Urbana-Documentos/"
    "20211109_Normas-Subsidiarias-de-Planeamiento-PUBLICADA-28_01_2015.pdf"
)
_MONTHS = dict(zip("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), range(1, 13)))


class _MunicipalListParser(HTMLParser):
    """Extract the public municipality site's separately listed announcements."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self.page_urls: set[str] = set()
        self._row: dict[str, str] | None = None
        self._capture: str | None = None
        self._buffer: list[str] = []
        self.total_pages = 1

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = (attrs_dict.get("class") or "").split()
        if tag == "li" and "elementoListado" in classes and attrs_dict.get("data-tipo") == "AnuncioAlhambra":
            self._row = {"url": "", "titulo": "", "fecha": "", "descripcion": ""}
        if tag == "input" and attrs_dict.get("class") == "totalPages":
            try:
                self.total_pages = max(1, int(attrs_dict.get("value") or "1"))
            except ValueError:
                self.total_pages = 1
        href = attrs_dict.get("href") or ""
        if "elementoListado pagina_" in (attrs_dict.get("class") or "") and href:
            self.page_urls.add(href)
        if self._row is not None:
            if tag == "a" and "enlace_elemento" in classes:
                self._row["url"] = href
                self._row["titulo"] = attrs_dict.get("title") or ""
                self._capture = "titulo"
                self._buffer = []
            elif tag == "div" and "fecha_elemento" in classes:
                self._capture = "fecha"
                self._buffer = []
            elif tag in {"p", "div"} and "contenido_elemento" in classes:
                self._capture = "descripcion"
                self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "li" and self._row is not None:
            if self._row["url"] and self._row["titulo"]:
                self.rows.append(self._row)
            self._row = None
            self._capture = None
        elif tag in {"a", "div", "p"} and self._capture:
            value = " ".join(" ".join(self._buffer).split())
            if self._capture and value:
                if self._capture == "fecha" and not self._row["fecha"]:
                    self._row["fecha"] = value
                elif self._capture == "descripcion" and not self._row["descripcion"]:
                    self._row["descripcion"] = value
            self._capture = None


def _municipal_rows(page: str, source_url: str) -> tuple[list[dict[str, Any]], int]:
    parser = _MunicipalListParser()
    parser.feed(page)
    rows = []
    for item in parser.rows:
        date_value = None
        match = re.search(r"(\d{1,2})\s+(de\s+)?([a-záéíóú]+)\s+(de\s+)?(\d{4})", item["fecha"].lower())
        if match and match.group(3) in _MONTHS:
            try:
                date_value = date(int(match.group(5)), _MONTHS[match.group(3)], int(match.group(1))).isoformat()
            except ValueError:
                pass
        url = urljoin(source_url, html.unescape(item["url"]))
        stable_id = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        rows.append({
            "id": f"montillana-web-{stable_id}",
            "fuente": "web_municipal_anuncios",
            "sede": "www.montillana.es",
            "url": url,
            "titulo": item["titulo"],
            "fecha_publicacion": date_value,
            "categoria": "Anuncios",
            "descripcion": item["descripcion"] or None,
        })
    return rows, parser.total_pages


class MontillanaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://montillana.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the Gestiona board with the town site's public Anuncios list."""
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"Unexpected Montillana official board URL: {board_url}")
        board = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            user_agent=str(self.config.get("user_agent", "homes-municipio-montillana/1.0")),
        )
        for row in board.anuncios:
            row.setdefault("fuente_original", row.get("fuente"))
        request = Request(MUNICIPAL_NOTICES_URL, headers={
            "User-Agent": str(self.config.get("user_agent", "homes-municipio-montillana/1.0"))
        })
        try:
            with urlopen(request, timeout=30) as response:
                index = response.read(2_000_001)
                if response.status != 200 or len(index) > 2_000_000:
                    raise ValueError("Municipal Anuncios list returned an invalid response")
                extra, pages = _municipal_rows(index.decode(response.headers.get_content_charset() or "utf-8", "replace"), response.url)
            # Current public index exposes page 1 and totalPages. If the site
            # adds further pages without discoverable links, mark the union partial.
            truncated = board.truncated or pages > 1
            by_id = {row["id"]: row for row in board.anuncios}
            for row in extra:
                row.setdefault("fuente_original", row.get("fuente"))
                by_id.setdefault(row["id"], row)
            return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                               clicks=board.clicks + pages, truncated=truncated)
        except Exception:
            # Keep the verified Gestiona records while retaining a visible gap.
            return BoardResult(board_url=board_url, anuncios=board.anuncios,
                               clicks=board.clicks + 1, truncated=True)

    @staticmethod
    def planning_rows() -> list[dict[str, Any]]:
        """The municipal planning page exposes one named current plan document."""
        identity = hashlib.sha256(PLAN_URL.encode("utf-8")).hexdigest()[:16]
        return [{
            "id": f"montillana-plan-{identity}",
            "municipio": "Montillana",
            "codigo_ine": "18137",
            "titulo": "Normas Subsidiarias de Planeamiento",
            "tipo": "Normas Subsidiarias de Planeamiento",
            "fecha_publicacion": "2015-01-28",
            "url": PLAN_URL,
            "inventory_url": PLAN_INDEX_URL,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "El documento publicado no proporciona geometría en esta captura",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipal index links the published PDF. The index route has
        # returned 404 to direct clients, so verify the official file itself.
        request = Request(PLAN_URL, headers={
            "User-Agent": str(self.config.get("user_agent", "homes-municipio-montillana/1.0"))
        })
        with urlopen(request, timeout=30) as response:
            signature = response.read(5)
            if response.status != 200 or signature != b"%PDF-":
                raise ValueError("Official Montillana planning PDF could not be verified")
        rows = self.planning_rows()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLAN_INDEX_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
