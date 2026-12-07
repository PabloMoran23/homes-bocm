"""Fuentes de León: Gestiona board union, Diputación mirror and SITEX plans."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

CMS_BOARD = "https://fuentesdeleon.es/tablon.php"
CMS_ATOM = "https://fuentesdeleon.es/atomtablon.php"
SITEX_REGISTER = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
SITEX_BASE = "https://sitex.juntaex.es"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_DATE_DASH = re.compile(r"^(\d{1,2})-(\d{1,2})-(\d{4})$")


def _iso_date(value: str) -> str | None:
    value = " ".join((value or "").split())
    match = _DMY.fullmatch(value) or _DATE_DASH.fullmatch(value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _text(node: Any) -> str:
    return " ".join(node.get_text(" ", strip=True).split())


def parse_cms_atom(xml: str) -> list[dict[str, Any]]:
    """Parse the municipality's official Atom mirror without treating feed age as notice dates."""
    root = ElementTree.fromstring(xml)
    if root.tag.rsplit("}", 1)[-1] != "feed":
        raise ValueError("El espejo municipal no devolvió un feed Atom")
    rows: dict[str, dict[str, Any]] = {}
    for entry in (node for node in root if node.tag.rsplit("}", 1)[-1] == "entry"):
        def child(name: str) -> str | None:
            node = next((x for x in entry if x.tag.rsplit("}", 1)[-1] == name), None)
            return _text(BeautifulSoup(ElementTree.tostring(node, encoding="unicode"), "xml")) if node is not None else None

        title = child("title") or ""
        source_id = child("id") or ""
        link_node = next((x for x in entry if x.tag.rsplit("}", 1)[-1] == "link"), None)
        link = urljoin(CMS_ATOM, link_node.get("href", "")) if link_node is not None else CMS_BOARD
        if not title:
            continue
        parsed = urlparse(link)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "fuentesdeleon.es":
            continue
        identity = source_id or link
        row_id = "fuentesdeleon-cms-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        category = next((x.get("term") for x in entry if x.tag.rsplit("}", 1)[-1] == "category" and x.get("term")), None)
        description = child("content") or child("summary")
        published = child("published") or child("updated")
        published_date = published[:10] if published and re.match(r"^\d{4}-\d{2}-\d{2}", published) else None
        rows[row_id] = {
            "id": row_id, "fuente": "fuentesdeleon_cms", "sede": "fuentesdeleon.es",
            "url": link, "titulo": title, "fecha_publicacion": published_date,
            "categoria": category, "descripcion": description,
        }
    return list(rows.values())


def parse_sitex_register(html: str) -> list[dict[str, Any]]:
    """Extract every Fuentes de León row embedded in SITEX's public register."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table#registros")
    if table is None:
        raise ValueError("SITEX no contiene la tabla oficial #registros")
    rows: dict[str, dict[str, Any]] = {}
    for tr in table.select("tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 6:
            continue
        expediente, deposited, reference, municipality, status = [_text(cell) for cell in cells[:5]]
        if municipality.casefold() != "fuentes de león".casefold():
            continue
        detail = cells[5].select_one("a[href]")
        if detail is None:
            raise ValueError(f"Registro SITEX {reference} sin enlace de ficha")
        detail_url = urljoin(SITEX_BASE, detail.get("href", ""))
        parsed = urlparse(detail_url)
        match = re.search(r"[?&]ptofigura=(\d+)", detail_url)
        if parsed.hostname != "sitex.juntaex.es" or not match:
            raise ValueError(f"Enlace SITEX no reconocido para {reference}")
        figure_id = match.group(1)
        row_id = f"sitex-fuentesdeleon-{figure_id}"
        rows.setdefault(row_id, {
            "id": row_id,
            "municipio": "Fuentes de León",
            "codigo_ine": "06055",
            "titulo": reference,
            "tipo": "planeamiento_urbanistico",
            "fase": status,
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_deposito": _iso_date(deposited),
            "url": detail_url,
            "url_listado": SITEX_REGISTER,
            "source": "ayuntamiento",
            "origen": "registro_administrativo_instrumentos_planeamiento_sitex",
            "expediente": expediente,
            "referencia": reference,
            "descripcion": None,
            "lat": None,
            "lon": None,
            "geometry": None,
        })
    if not rows:
        raise ValueError("El registro SITEX no devolvió instrumentos de Fuentes de León")
    return list(rows.values())


def _fetch(url: str, *, max_bytes: int = 5_000_000) -> str:
    request = Request(url, headers={"User-Agent": "homes-municipio-fuentes-de-leon/1.0"})
    with urlopen(request, timeout=40) as response:
        body = response.read(max_bytes + 1)
        if len(body) > max_bytes:
            raise ValueError(f"La respuesta excede {max_bytes} bytes: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


class FuentesDeLeonAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://fuentesdeleon.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union deduplicated of the live Gestiona board and Diputación-hosted municipal mirror."""
        gestion = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        rows = {str(row["id"]): row for row in gestion.anuncios}
        pages = 0
        truncated = gestion.truncated
        try:
            board_html = _fetch(CMS_BOARD)
            pages += 1
            soup = BeautifulSoup(board_html, "html.parser")
            body_text = _text(soup)
            if "no hay información" not in body_text.casefold() and "tablon de anuncios" in body_text.casefold():
                # The Diputación CMS exposes Atom as its structured list. An unrecognized
                # non-empty HTML result is a coverage gap, not evidence that the mirror is empty.
                if soup.select_one(".anuncio, .anuncios, .bloque-anuncio, table tbody tr"):
                    truncated = True
                elif not any(token in body_text.casefold() for token in ("buscar", "fecha inicio", "fecha fin")):
                    truncated = True
            atom = _fetch(CMS_ATOM)
            pages += 1
            for row in parse_cms_atom(atom):
                rows.setdefault(str(row["id"]), row)
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=gestion.clicks + pages, truncated=truncated)

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_sitex_register(_fetch(SITEX_REGISTER))
        return {**self._write(out_jsonl, rows), "source": SITEX_REGISTER}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público municipal de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
