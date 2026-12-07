"""Lectura pública del tauler electrònic municipal de Sort (e-TAULER AOC)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse, parse_qs
from urllib.request import Request, urlopen

from municipio.gestiona_board import BoardResult


class SortAyuntamientoAdapter:
    slug = "sort"

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        self.slug = slug
        self.config = config or {}
        self.base_url = base_url or "https://sort.cat"

    # These methods are required by the common portal adapter interface. This
    # municipality has no verified public licences feed; planning is available
    # through the Generalitat's RPUC service.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "source_available", "rows": 0, "source": "https://dtes.gencat.cat/RPUC-portal/"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "source_available", "rows": 0, "source": "https://dtes.gencat.cat/RPUC-portal/"}

    @staticmethod
    def _json(url: str, *, data: bytes | None = None) -> dict[str, Any]:
        req = Request(url, data=data, headers={"User-Agent": "homes-municipio-anuncios/1.0", "Accept": "application/json", "Content-Type": "application/json"})
        with urlopen(req, timeout=45) as response:
            value = json.loads(response.read().decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError(f"Resposta JSON invàlida: {url}")
        return value

    def read_anuncios(self, board_url: str) -> BoardResult:
        parsed = urlparse(board_url)
        ens = parse_qs(parsed.query).get("idEns", [self.config.get("tauler_id", "2520940003")])[0]
        root = f"{parsed.scheme}://{parsed.netloc}"
        api = root + "/api/edictes"
        page_size = int(self.config.get("page_size", 25))
        records: dict[str, dict[str, Any]] = {}
        page = 0
        total_pages: int | None = None
        truncated = False
        while total_pages is None or page < total_pages:
            query = urlencode({"page": page, "size": page_size, "sort": "dataPublicacioEfectiva,desc", "ens": ens, "locale": "ca"})
            payload = self._json(f"{api}?{query}")
            entries = payload.get("edictes")
            if not isinstance(entries, list):
                raise ValueError(f"El tauler no ha retornat la llista d'edictes: {api}")
            reported_pages = payload.get("totalPages")
            reported_total = payload.get("totalEdictes")
            if total_pages is None:
                total_pages = int(reported_pages or 0)
                if total_pages == 0 and int(reported_total or 0) > 0:
                    raise ValueError("El tauler informa anuncis però no pàgines")
            for item in entries:
                if not isinstance(item, dict) or item.get("id_edicte") is None:
                    continue
                eid = str(item["id_edicte"])
                detail_page = f"{root}/detall?" + urlencode({"idEns": ens, "idEdicte": eid})
                classifications = item.get("classificacions", []) or []
                category = "; ".join(dict.fromkeys(str(c.get("categoria")) for c in classifications if c.get("categoria"))) or None
                procedure = "; ".join(dict.fromkeys(str(c.get("subcategoria")) for c in classifications if c.get("subcategoria"))) or None
                rec = {
                    "id": "aoc-sort-" + hashlib.sha256(f"{ens}|{eid}".encode()).hexdigest()[:24],
                    "fuente": "aoc-e-tauler-sort", "sede": "tauler.seu-e.cat", "documento_id": eid,
                    "url": detail_page, "titulo": item.get("titol") or detail.get("titol"),
                    "descripcion": item.get("descripcio") or detail.get("descripcio"),
                    "fecha_publicacion": item.get("data_publicacio") or None,
                    "fecha_fin": item.get("data_retirada") or None,
                    "categoria": category, "procedimiento": procedure,
                    "clasificaciones_originales": classifications,
                    "adjuntos": [],
                    "referencias": [],
                    "estado_fuente": ", ".join(item.get("tags", [])),
                }
                records.setdefault(rec["id"], rec)
            if not entries:
                # The API advertised pages, so an unexpected empty page means
                # the capture could not prove complete coverage.
                if total_pages and page < total_pages:
                    truncated = True
                break
            page += 1
        if total_pages is not None and page < total_pages:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, page - 1), truncated=truncated)

