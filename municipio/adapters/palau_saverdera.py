"""Capture the complete official AOC e-Tauler archive for Palau-saverdera."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "1712080001"
API = "https://tauler.seu-e.cat/api/edictes"
BASE = "https://tauler.seu-e.cat/inici?idEns=1712080001"


class PalauSaverderaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.palau-saverdera.cat")

    @staticmethod
    def parse_page(data: dict[str, Any]) -> list[dict[str, Any]]:
        if not isinstance(data.get("edictes"), list):
            raise ValueError("e-Tauler response has no edictes list")
        out = []
        for item in data["edictes"]:
            ident = str(item.get("id_edicte") or "").strip()
            title = str(item.get("titol") or "").strip()
            if not ident or not title:
                continue
            eid = hashlib.sha256(f"aoc-etau|{ENS}|{ident}".encode()).hexdigest()[:24]
            cats = item.get("classificacions") or []
            out.append({
                "id": f"aoc-etau-{eid}", "fuente": "aoc-e-tauler", "sede": ENS,
                "documento_id": ident,
                "url": f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={ident}",
                "titulo": title,
                "descripcion": item.get("descripcio"),
                "fecha_publicacion": PalauSaverderaAdapter._iso(item.get("data_publicacio")),
                "fecha_fin": PalauSaverderaAdapter._iso(item.get("data_retirada")),
                "categoria": "; ".join(str(c.get("categoria")) for c in cats if c.get("categoria")),
                "procedimiento": "; ".join(str(c.get("subcategoria")) for c in cats if c.get("subcategoria")),
                "adjuntos": [],
            })
        return out

    @staticmethod
    def _iso(value):
        if not value:
            return None
        try:
            return date.fromisoformat(str(value)[:10]).isoformat()
        except ValueError:
            return None

    def read_anuncios(self, board_url: str) -> BoardResult:
        size = 100
        page = 0
        results: dict[str, dict[str, Any]] = {}
        expected = None
        total_pages = None
        truncated = False
        seen_pages = set()
        while total_pages is None or page < total_pages:
            if page in seen_pages:
                truncated = True
                break
            seen_pages.add(page)
            query = urlencode({"page": page, "size": size, "sort": "dataPublicacioEfectiva,desc", "ens": ENS, "locale": "ca"})
            request = Request(f"{API}?{query}", headers={"User-Agent": "homes-municipio-palau-saverdera/1.0", "Accept": "application/json"})
            try:
                with urlopen(request, timeout=30) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            except Exception:
                if page == 0:
                    raise
                truncated = True
                break
            if expected is None:
                expected = int(payload["totalEdictes"])
                total_pages = int(payload["totalPages"])
            if payload.get("currentPage") != page:
                truncated = True
                break
            rows = self.parse_page(payload)
            if not rows and page < total_pages:
                truncated = True
                break
            for row in rows:
                results.setdefault(row["id"], row)
            page += 1
        if expected is not None and len(results) < expected:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(results.values()), clicks=max(0, page - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
