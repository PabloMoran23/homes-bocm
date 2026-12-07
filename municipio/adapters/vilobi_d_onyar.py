"""Public AOC e-Tauler reader for Vilobí d'Onyar."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "1723330008"
API = "https://tauler.seu-e.cat/api/edictes"
DEFAULT_BOARD = "https://tauler.seu-e.cat/inici?idEns=1723330008"


class VilobiDOnyarAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://vilobidonyar.cat")

    @staticmethod
    def parse_page(payload: dict[str, Any], board_url: str) -> tuple[list[dict[str, Any]], int]:
        total = int(payload.get("totalEdictes", 0))
        rows = []
        for item in payload.get("edictes", []):
            document_id = str(item.get("id_edicte", "")).strip()
            if not document_id:
                continue
            detail = f"https://tauler.seu-e.cat/api/edictes/{document_id}?ens={ENS}&locale=ca"
            classes = item.get("classificacions") or []
            categories = [" / ".join(str(c.get(k)) for k in ("concepte", "categoria", "subcategoria") if c.get(k)) for c in classes]
            description = item.get("descripcio") or ""
            case = re.search(r"\b(?:exp(?:edient(?:e)?)?\.?|ref\.?)\s*[:.]?\s*([A-Z0-9][A-Z0-9./_-]+)", description, re.I)
            row: dict[str, Any] = {
                "id": f"etauler-vilobi-d-onyar-{document_id}",
                "fuente": "aoc-e-tauler",
                "sede": "tauler.seu-e.cat",
                "documento_id": document_id,
                "url": detail,
                "url_tablero": board_url,
                "titulo": item.get("titol") or "",
                "descripcion": description,
                "categoria": "; ".join(categories),
                "fecha_publicacion": item.get("data_publicacio") or None,
                "fecha_fin": item.get("data_retirada") or None,
                # Avoid treating following prose (for example "expedient de
                # contractació") as a file number; identifiers carry digits.
                "expediente": case.group(1) if case and re.search(r"\d", case.group(1)) else None,
                "procedimiento": None,
                "adjuntos": [],
                "referencias": [],
                "tags": item.get("tags") or [],
            }
            rows.append(row)
        return rows, total

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Fetch every page from the public e-Tauler archive (10 records/page)."""
        fetch: Callable[[str], dict[str, Any]] = self.config.get("fetch_json") or self._fetch_json
        page = 1
        visited: set[int] = set()
        seen: dict[str, dict[str, Any]] = {}
        total: int | None = None
        truncated = False
        max_pages = int(self.config.get("max_pages", 500))
        while page <= max_pages:
            if page in visited:
                truncated = True
                break
            visited.add(page)
            query = urlencode({"page": page, "ens": ENS, "locale": "ca"})
            try:
                payload = fetch(f"{API}?{query}")
            except Exception:
                truncated = True
                break
            rows, page_total = self.parse_page(payload, board_url)
            if total is None:
                total = page_total
            elif page_total != total:
                # The archive changed during this read; preserve capture but report partiality.
                truncated = True
            if not rows and page <= (total or 0):
                truncated = True
                break
            for row in rows:
                seen.setdefault(row["id"], row)
            if len(seen) >= (total or 0):
                break
            if not rows:
                break
            page += 1
        else:
            truncated = True
        if total is not None and len(seen) < total:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(seen.values()), clicks=max(0, len(visited) - 1), truncated=truncated)

    def _fetch_json(self, url: str) -> dict[str, Any]:
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-vilobi-d-onyar/1.0"), "Accept": "application/json"})
        with urlopen(request, timeout=45) as response:
            data = response.read(5_000_001)
        if len(data) > 5_000_000:
            raise ValueError("e-Tauler response exceeds size limit")
        return json.loads(data.decode("utf-8"))

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning-project feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public reliable licences register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
