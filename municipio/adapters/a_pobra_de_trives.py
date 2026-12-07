"""Municipal notices and planning record for A Pobra de Trives."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

GESTIONA_BOARD = "https://apobradetrives.sedelectronica.es/board/"
EIDOLOCAL_BOARD = "https://www.eidolocal.gal/es/guialocal/fichaguia?codigoEELL=32063&tab=5"
EIDOLOCAL_PLANNING = "https://www.eidolocal.gal/es/guialocal/fichaguia?codigoEELL=32063&tab=5#enlaces"
SIOTUGA_INVENTORY = "https://siotuga.xunta.gal/siotuga/inventario.php"


class _EidoLocalParser(HTMLParser):
    """Extract every announcement card from EidoLocal's municipal archive."""

    FIELDS = {"tituloTablaNoticia": "titulo", "cursivaNoticia": "categoria", "descripcion-anuncio": "descripcion"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.records: list[dict[str, Any]] = []
        self.current: dict[str, Any] | None = None
        self.field: str | None = None
        self.div_depth = 0
        self.root_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())
        if tag == "div" and self.current is None and re.fullmatch(r"Anuncio\d+", attrs_dict.get("id") or ""):
            self.current = {"documento_id": (attrs_dict["id"] or "").removeprefix("Anuncio"), "_text": {}}
            self.div_depth = 1
            self.root_depth = 1
            return
        if self.current is None:
            return
        if tag == "div":
            self.div_depth += 1
        for css, name in self.FIELDS.items():
            if css in classes:
                self.field = name
                self.current["_text"].setdefault(name, [])
        if tag == "a" and attrs_dict.get("href"):
            self.current.setdefault("_links", []).append(attrs_dict["href"])

    def handle_data(self, data: str) -> None:
        if self.current is not None and self.field:
            self.current["_text"].setdefault(self.field, []).append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.current is None or tag != "div":
            return
        self.div_depth -= 1
        if self.div_depth <= 0:
            fields = self.current.pop("_text")
            for key, parts in fields.items():
                self.current[key] = " ".join(" ".join(parts).split())
            self.records.append(self.current)
            self.current = None
            self.field = None
            return
        # Field wrappers are divs; stop appending after their own closing tag.
        # Resetting here is safe because the nested elements do not overlap.
        self.field = None


def _date_from_title(title: str) -> str | None:
    match = re.search(r"\((\d{2})/(\d{2})/(\d{4})\)\s*$", title)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_eidolocal_notices(document: str, source_url: str = EIDOLOCAL_BOARD) -> list[dict[str, Any]]:
    parser = _EidoLocalParser()
    parser.feed(document)
    notices = []
    for raw in parser.records:
        title = raw.get("titulo", "")
        doc_id = raw.get("documento_id", "")
        if not title or not doc_id:
            continue
        links = [urljoin(source_url, target) for target in raw.get("_links", [])]
        notices.append({
            "id": f"eidolocal-32063-{doc_id}",
            "fuente": "eidolocal",
            "sede": "www.eidolocal.gal",
            "documento_id": doc_id,
            "url": f"{source_url}#Anuncio{doc_id}",
            "titulo": title,
            "fecha_publicacion": _date_from_title(title),
            "categoria": raw.get("categoria") or None,
            "descripcion": raw.get("descripcion") or None,
            "adjuntos": links,
        })
    return notices


def _fetch_text(url: str) -> str:
    request = Request(url, headers={"User-Agent": "homes-municipio-a-pobra-de-trives/1.0"})
    with urlopen(request, timeout=40) as response:
        return response.read(5_000_001).decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def read_eidolocal_notices(
    source_url: str = EIDOLOCAL_BOARD,
    *,
    fetch: Callable[[str], str] = _fetch_text,
) -> list[dict[str, Any]]:
    """Read the municipality's complete, single-page EidoLocal notice archive."""
    document = fetch(source_url)
    rows = parse_eidolocal_notices(document, source_url)
    if not rows:
        raise ValueError(f"EidoLocal page exposes no announcement records: {source_url}")
    return rows


def parse_planning_record(document: str) -> list[dict[str, Any]]:
    """Read the named planning instrument and explicit approval date in EidoLocal."""
    from html import unescape
    text = " ".join(unescape(re.sub(r"<[^>]+>", " ", document)).split())
    match = re.search(r"Normas Subsidiarias de Planeamento.{0,300}?Fecha aprobación\s+(\d{2})/(\d{2})/(\d{4})", text, re.I)
    if not match or "Planes urban" not in unescape(document):
        raise ValueError("EidoLocal planning inventory no longer exposes the verified plan")
    approved = date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    return [{
        "id": "pobra-trives-plan-" + hashlib.sha256(SIOTUGA_INVENTORY.encode()).hexdigest()[:14],
        "municipio": "A Pobra de Trives",
        "codigo_ine": "32063",
        "titulo": "Normas Subsidiarias de Planeamento de A Pobra de Trives",
        "tipo": "Normas Subsidiarias de Planeamento",
        "fecha": None,
        "fecha_aprob": approved,
        "url": EIDOLOCAL_PLANNING,
        "url_documento": SIOTUGA_INVENTORY,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_eidolocal",
        "publication_ready": False,
        "geometry_status": "No se verificó geometría del instrumento",
        "lat": None,
        "lon": None,
        "geometry": None,
    }]


class APobraDeTrivesAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union Gestiona's active board and EidoLocal's municipal archive."""
        gestiona = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        try:
            mirror_rows = read_eidolocal_notices()
        except Exception:
            return BoardResult(board_url, gestiona.anuncios, gestiona.clicks, True)
        by_id = {row["id"]: row for row in gestiona.anuncios}
        for row in mirror_rows:
            by_id.setdefault(row["id"], row)
        return BoardResult(board_url, list(by_id.values()), gestiona.clicks, gestiona.truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_planning_record(_fetch_text(EIDOLOCAL_PLANNING.split("#", 1)[0]))
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
