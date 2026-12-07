"""Public notice board and current planning record for El Pont de Suert."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, GestionaBoardError, read_board

INE = "25173"
MUNICIPALITY = "El Pont de Suert"
ETAULER_BASE = "https://tauler.seu-e.cat"
LEGACY_BOARD = "https://elpontdesuert.eadministracio.cat/board"
PLANNING_PAGE = "https://www.elpontdesuert.cat/arees-i-serveis/urbanisme-condicionament-urba-obres-i-serveis"
PLANNING_RPUC = "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/221435"
PAGE_SIZE = 100


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _classification_fields(classifications: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    category = next((str(x["categoria"]) for x in classifications
                     if x.get("concepte") == "Matèries" and x.get("categoria")), None)
    procedure = next((str(x["subcategoria"] or x["categoria"]) for x in classifications
                      if x.get("concepte") == "Tipus de documents" and x.get("categoria")), None)
    return category, procedure


def parse_etauler_page(payload: dict[str, Any], board_url: str) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-TAULER API page without category selection."""
    query = parse_qs(urlparse(board_url).query)
    ens = (query.get("idEns") or query.get("idens") or [None])[0]
    if not ens:
        raise ValueError(f"Missing idEns in e-TAULER URL: {board_url}")
    rows = payload.get("edictes")
    if not isinstance(rows, list):
        raise ValueError("e-TAULER response omitted edictes list")
    output = []
    for item in rows:
        if not isinstance(item, dict) or not item.get("id_edicte") or not item.get("titol"):
            raise ValueError("Malformed e-TAULER notice row")
        notice_id = str(item["id_edicte"])
        classifications = item.get("classificacions") or []
        if not isinstance(classifications, list):
            classifications = []
        category, procedure = _classification_fields(classifications)
        detail_url = f"{ETAULER_BASE}/detall?idEns={ens}&idEdicte={notice_id}"
        output.append({
            "id": f"etauler-{ens}-{notice_id}",
            "fuente": "etauler",
            "sede": "tauler.seu-e.cat",
            "documento_id": notice_id,
            "url": detail_url,
            "board_url": board_url,
            "titulo": str(item["titol"]),
            "descripcion": item.get("descripcio"),
            "fecha_publicacion": _iso_date(item.get("data_publicacio")),
            "fecha_fin": _iso_date(item.get("data_retirada")),
            "categoria": category,
            "procedimiento": procedure,
            "classificacions": classifications,
            "tags": item.get("tags") or [],
            "url_detalle_api": f"{ETAULER_BASE}/api/edictes/{notice_id}?ens={ens}&locale=ca",
            "url_evidencia": f"{ETAULER_BASE}/api/edictes/{notice_id}/evidencia?ens={ens}",
        })
    return output


def read_etauler(
    board_url: str,
    *,
    get_json: Callable[..., dict[str, Any]] | None = None,
    page_size: int = PAGE_SIZE,
    max_pages: int = 100,
) -> BoardResult:
    """Read the complete paginated e-TAULER active list and probe its archive.

    The public frontend offers a historical state, but at the time checked its
    API only allowed GET while the frontend's filter endpoint requires POST.
    The GET archive probe therefore detects and marks that known gap.
    """
    query = parse_qs(urlparse(board_url).query)
    ens = (query.get("idEns") or query.get("idens") or [None])[0]
    if not ens:
        raise ValueError(f"Missing idEns in e-TAULER URL: {board_url}")
    if get_json is None:
        session = requests.Session()

        def get_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
            response = session.get(url, params=params, timeout=30,
                                   headers={"User-Agent": "homes-municipio-anuncios/1.0",
                                            "Referer": board_url})
            response.raise_for_status()
            body = response.json()
            if not isinstance(body, dict):
                raise ValueError("e-TAULER returned a non-object response")
            return body

    endpoint = f"{ETAULER_BASE}/api/edictes"
    first = get_json(endpoint, {"ens": ens, "locale": "ca", "page": 0,
                                "size": page_size, "sort": "dataPublicacioEfectiva,desc"})
    total = first.get("totalEdictes")
    pages = first.get("totalPages")
    if not isinstance(total, int) or not isinstance(pages, int) or pages < 1:
        raise ValueError("e-TAULER response has invalid pagination metadata")
    by_id: dict[str, dict[str, Any]] = {}
    visited = 0
    truncated = pages > max_pages
    for page in range(min(pages, max_pages)):
        try:
            payload = first if page == 0 else get_json(
                endpoint, {"ens": ens, "locale": "ca", "page": page,
                           "size": page_size, "sort": "dataPublicacioEfectiva,desc"})
        except Exception:
            truncated = True
            break
        if payload.get("currentPage", page) != page:
            truncated = True
            break
        rows = parse_etauler_page(payload, board_url)
        if page > 0 and not rows:
            truncated = True
            break
        for row in rows:
            by_id.setdefault(row["id"], row)
        visited += 1
    if len(by_id) < total:
        truncated = True

    # Public API's GET handler currently ignores state filters. Probe the
    # historical state and only treat it as available if it differs.
    try:
        history = get_json(endpoint, {"ens": ens, "locale": "ca", "page": 0,
                                      "size": page_size, "sort": "dataPublicacioEfectiva,desc",
                                      "state": "2"})
    except Exception:
        history = {}
        truncated = True
    history_rows = history.get("edictes")
    if not isinstance(history_rows, list):
        truncated = True
    else:
        historic_count = history.get("totalEdictes")
        historic_pages = history.get("totalPages")
        returned_historic = any("HISTORIC" in (item.get("tags") or [])
                                 for item in history_rows if isinstance(item, dict))
        if returned_historic and isinstance(historic_count, int) and isinstance(historic_pages, int):
            if historic_pages > max_pages:
                truncated = True
            for page in range(min(historic_pages, max_pages)):
                try:
                    payload = history if page == 0 else get_json(
                        endpoint, {"ens": ens, "locale": "ca", "page": page,
                                   "size": page_size, "sort": "dataPublicacioEfectiva,desc",
                                   "state": "2"})
                except Exception:
                    truncated = True
                    break
                if payload.get("currentPage", page) != page:
                    truncated = True
                    break
                for row in parse_etauler_page(payload, board_url):
                    by_id.setdefault(row["id"], row)
            if len(by_id) < total + historic_count:
                # IDs may overlap across states; compare only when all records
                # are distinct, otherwise the response totals are not additive.
                current_count = len([x for x in by_id.values() if "HISTORIC" not in x["tags"]])
                archive_count = len([x for x in by_id.values() if "HISTORIC" in x["tags"]])
                if current_count < total or archive_count < historic_count:
                    truncated = True
        elif history_rows:
            # The GET endpoint returned the same ACTIU list instead of the
            # advertised finalitzat/HISTORIC filter.
            truncated = True
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                       clicks=max(0, visited - 1), truncated=truncated)


class ElPontDeSuertAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.elpontdesuert.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        primary = read_etauler(board_url)
        combined = {row["id"]: row for row in primary.anuncios}
        truncated = primary.truncated
        clicks = primary.clicks

        # A second official electronic-seat board exists at the municipality's
        # Gestiona seat. The shared reader handles all rows and Wicket pages;
        # its explicit emptyTable marker needs the small verification below.
        try:
            legacy = read_board(LEGACY_BOARD, delay_s=0)
            clicks += legacy.clicks
            truncated = truncated or legacy.truncated
            for row in legacy.anuncios:
                combined.setdefault(row["id"], row)
        except GestionaBoardError:
            try:
                response = requests.get(LEGACY_BOARD, timeout=30,
                                        headers={"User-Agent": "homes-municipio-anuncios/1.0"})
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "html.parser")
                table = soup.select_one("table.AdvertisementBoardListPanel.emptyTable")
                empty_row = table.select_one("tbody tr.emptyRow") if table else None
                if not table or not empty_row or table.select_one("td.class_name"):
                    truncated = True
            except Exception:
                truncated = True

        return BoardResult(board_url=board_url, anuncios=list(combined.values()),
                           clicks=clicks, truncated=truncated)

    @staticmethod
    def parse_planning_page(page_html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page_html, "html.parser")
        candidates = [a for a in soup.select("a[href]")
                      if "normes subsidiàries del planejament" in a.get_text(" ", strip=True).lower()
                      and a.get("href", "").startswith("https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/")]
        urls = {a["href"] for a in candidates}
        if len(urls) != 1:
            raise ValueError("Expected one official RPUC current-planning dossier link")
        dossier = next(iter(urls))
        match = re.search(r"detallExpedient/(\d+)$", dossier)
        if not match:
            raise ValueError("RPUC dossier link has no stable expediente identifier")
        return [{
            "id": "pontdesuert-rpuc-" + match.group(1),
            "municipio": MUNICIPALITY,
            "codigo_ine": INE,
            "titulo": "Normes subsidiàries del planejament (Text refós. 2005)",
            "tipo": "Normes subsidiàries de planejament",
            "fase": None,
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING_PAGE,
            "url_documento": dossier,
            "source": "ayuntamiento_rpuc",
            "origen": "planejament_municipal_vigent_referenciat",
            "rpuc_id": match.group(1),
            "descripcion": "Instrument de planejament vigent referenciat a la pàgina municipal d'urbanisme.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No verified project geometry available from this source",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_PAGE, timeout=30,
                               headers={"User-Agent": "homes-municipio-anuncios/1.0"})
        response.raise_for_status()
        rows = self.parse_planning_page(response.text)
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                        encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_PAGE,
                "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0,
                "reason": "No verified public licence-grant register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
