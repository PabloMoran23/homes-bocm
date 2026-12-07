"""Public notice capture for Alcolea del Río's current and legacy boards."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_BOARD = "https://sede.alcoleadelrio.es/tablon-1.0/do/entradaPublica?ine=41006"
PBOM_PAGE = "https://www.alcoleadelrio.es/es/municipio/pbom/"
UA = "homes-municipio-alcolea-del-rio/1.0"


def parse_legacy_board(page: str, page_url: str = LEGACY_BOARD) -> list[dict[str, Any]]:
    """Parse all rows in the official legacy municipal notice board."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.tablaGrid")
    if table is None:
        raise ValueError("La respuesta no contiene el listado público del tablón antiguo")
    records: dict[str, dict[str, Any]] = {}
    for tr in table.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in tr.select("th, td")]
        if not cells or cells[0].strip().lower() in {"codigoentidad", "códigoentidad"}:
            continue
        if len(cells) < 9 or cells[0].strip() != "41006":
            continue
        # The legacy table's ``Extracto`` is the published subject.  The
        # ``DescripcionAsunto`` column is usually only a generic heading such
        # as EDICTO or ANUNCIO.
        excerpt, subject = cells[5].strip(), cells[2].strip()
        generic_excerpt = excerpt.casefold() in {"exposición pública", "exposicion publica", "anuncio", "edicto"}
        title = subject if generic_excerpt else excerpt or subject
        data_cells = tr.select("td")
        document_link = data_cells[3].select_one("a[href]") if len(data_cells) > 3 else None
        source_url = urljoin(page_url, document_link.get("href", "")) if document_link else page_url
        # Columns: entity, reference, subject, document URL, state, excerpt,
        # origin, publication datetime, tracking code, permanent URL, expiry.
        ref = cells[1].strip()
        value = lambda index: cells[index].strip() if len(cells) > index else ""
        identity = f"41006|{ref}|{source_url}"
        published = None
        date_text = cells[7].strip()
        for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y"):
            try:
                published = datetime.strptime(date_text, fmt).date().isoformat()
                break
            except ValueError:
                pass
        record: dict[str, Any] = {
            "id": "alcolea-legacy-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "tablon_legacy_alcolea_del_rio",
            "sede": "sede.alcoleadelrio.es",
            "documento_id": ref,
            "titulo": title,
            "url": source_url,
            "fecha_publicacion": published,
            "categoria": None,
            "descripcion": value(2) or None,
            "procedimiento": None,
            "fecha_fin": None,
            "estado": value(4) or None,
            "url_permanente": urljoin(page_url, value(9)) if value(9).startswith(("http://", "https://", "/")) else None,
            "extracto": value(5) or None,
            "origen_publicacion": value(6) or None,
            "codigo_permanente": value(9) or None,
            "columnas": {"DescripcionAsunto": value(2), "EstadoDiligencia": value(4),
                         "Extracto": value(5), "Origen": value(6), "DameUrlOCodigo": value(8),
                         "C.Publ.": value(11)},
        }
        try:
            record["fecha_fin"] = datetime.strptime(value(10), "%d/%m/%Y").date().isoformat()
        except (ValueError, IndexError):
            pass
        records.setdefault(record["id"], record)
    return list(records.values())


def _read_legacy(url: str) -> BoardResult:
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=40) as response:
        body = response.read().decode("latin-1")
        final_url = response.geturl()
    rows = parse_legacy_board(body, final_url)
    return BoardResult(board_url=url, anuncios=rows, clicks=0, truncated=False)


def parse_pbom_page(page: str, page_url: str = PBOM_PAGE) -> list[dict[str, Any]]:
    """Extract the named official documents from the dedicated PBOM page."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        title, href = anchor.get_text(" ", strip=True), anchor.get("href", "")
        if not title or not href.lower().endswith(".pdf"):
            continue
        if not any(term in title.casefold() for term in ("consulta pública", "providencia alcaldía")):
            continue
        url = urljoin(page_url, href)
        key = "alcolea-pbom-" + hashlib.sha256(url.encode()).hexdigest()[:24]
        rows[key] = {"id": key, "municipio": "Alcolea del Río", "codigo_ine": "41006",
                     "titulo": title, "tipo": "documento del Plan Básico de Ordenación Municipal",
                     "url": url, "inventory_url": page_url, "source": "ayuntamiento",
                     "origen": "pbom_municipal", "publication_ready": False,
                     "geometry_status": "unavailable"}
    if not rows:
        raise ValueError("La página oficial del PBOM no contiene documentos reconocibles")
    return list(rows.values())


class AlcoleaDelRioAdapter(AyuntamientoAdapter):
    """Adapter; announcement reads union both official municipal boards."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(board_url, user_agent=UA)
        legacy = _read_legacy(LEGACY_BOARD)
        union: dict[str, dict[str, Any]] = {}
        for row in [*current.anuncios, *legacy.anuncios]:
            union.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=current.clicks + legacy.clicks,
            truncated=current.truncated or legacy.truncated,
        )

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self.update_proyectos(out_jsonl, Path(out_jsonl).with_name("proyectos_state.json"))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        import requests
        response = requests.get(PBOM_PAGE, timeout=40, headers={"User-Agent": UA})
        response.raise_for_status()
        rows = parse_pbom_page(response.content.decode("utf-8", errors="replace"), response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        Path(state_path).write_text(json.dumps({"source_url": PBOM_PAGE, "rows": len(rows)}, ensure_ascii=False), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "coverage": "municipal_pbom_documents"}
