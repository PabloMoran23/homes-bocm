"""Adapter shell for Santa Cristina d'Aro; notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

OLD_BOARD = "https://tauler.seu-e.cat/inici?idEns=1718120002"
OLD_API = "https://tauler.seu-e.cat/api/edictes"
NEW_BOARD = "https://santacristina.eadministracio.cat/board"


def parse_archive_page(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert one official e-TAULER API page without category filtering."""
    rows = []
    for item in payload.get("edictes", []):
        document_id = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not document_id or not title:
            continue
        classifications = item.get("classificacions") or []
        original_categories = [c.get("categoria") for c in classifications if c.get("categoria")]
        procedures = [c.get("concepte") for c in classifications if c.get("concepte")]
        rows.append({
            "id": f"seue-tauler-1718120002-{document_id}",
            "fuente": "seue_tauler",
            "sede": "tauler.seu-e.cat",
            "documento_id": document_id,
            "url": f"https://tauler.seu-e.cat/detall?idEns=1718120002&idEdicte={document_id}",
            "titulo": title,
            "descripcion": item.get("descripcio") or "",
            "fecha_publicacion": item.get("data_publicacio"),
            "fecha_fin": item.get("data_retirada"),
            "categoria": ", ".join(original_categories) or None,
            "procedimiento": ", ".join(procedures) or None,
            "clasificaciones": classifications,
            "tags": item.get("tags") or [],
        })
    return rows


class SantaCristinaDAroAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str = "santa-cristina-d-aro", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://santacristina.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(NEW_BOARD)
        archive: dict[str, dict[str, Any]] = {}
        truncated = current.truncated
        pages = 0
        total_pages = None
        expected_records = None
        page = 1
        while total_pages is None or page <= total_pages:
            query = urlencode({"ens": "1718120002", "locale": "ca", "page": page, "size": 100})
            request = Request(f"{OLD_API}?{query}", headers={"User-Agent": "homes-municipio-santa-cristina-d-aro/1.0"})
            try:
                with urlopen(request, timeout=30) as response:
                    payload = json.loads(response.read(5_000_001).decode("utf-8"))
                if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
                    truncated = True
                    break
                total_pages = int(payload.get("totalPages") or 0)
                expected_records = int(payload.get("totalEdictes") or 0)
                if total_pages < 1:
                    truncated = True
                    break
                for row in parse_archive_page(payload):
                    archive.setdefault(row["id"], row)
                pages += 1
                if page >= total_pages:
                    break
                page += 1
            except Exception:
                truncated = True
                break
        # Union active notices and the former official board archive by stable source ID.
        if expected_records is not None and len(archive) != expected_records:
            truncated = True
        union = {row["id"]: row for row in archive.values()}
        for row in current.anuncios:
            union.setdefault(row["id"], row)
        self._last_anuncios_research = {
            "new_board_clicks": current.clicks,
            "archive_pages": pages,
            "archive_total_pages": total_pages,
            "archive_total_records": len(archive),
        }
        return BoardResult(board_url=board_url, anuncios=list(union.values()), clicks=current.clicks + pages, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified comprehensive municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
