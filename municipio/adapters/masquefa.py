"""Official Masquefa e-Tauler and current municipal planning feed."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu.cat/inici.do?idens=811920002"
API_BASE = "https://tauler.seu-e.cat/api"
PLANNING_URL = "https://masquefa.cat/poum/"
PAGE_SIZE = 25
USER_AGENT = "homes-municipio-masquefa/1.0"


def _http_json(url: str, timeout: float = 30) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status}: {url}")
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Unexpected JSON object at {url}")
    return data


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_notice_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """Normalize one unfiltered public e-Tauler API page."""
    notices = payload.get("edictes")
    total = payload.get("totalEdictes")
    if not isinstance(notices, list) or not isinstance(total, int):
        raise ValueError("Masquefa e-Tauler response lacks edictes/totalEdictes")
    rows = []
    for item in notices:
        if not isinstance(item, dict) or not item.get("id_edicte"):
            raise ValueError("Masquefa e-Tauler returned a notice without id_edicte")
        source_id = str(item["id_edicte"])
        detail_url = "https://tauler.seu-e.cat/detall?" + urllib.parse.urlencode(
            {"idEns": "811920002", "idEdicte": source_id}
        )
        categories = item.get("classificacions") or []
        category = next((c for c in categories if c.get("concepte") == "Matèries"), None)
        document_category = next((c for c in categories if c.get("concepte") == "Tipus de Document"), None)
        rows.append({
            "id": "masquefa-etauler-" + hashlib.sha256(source_id.encode("utf-8")).hexdigest()[:20],
            "fuente": "etauler_aoc",
            "sede": "811920002",
            "documento_id": source_id,
            "url": detail_url,
            "url_tablero": BOARD_URL,
            "titulo": str(item.get("titol") or "").strip(),
            "descripcion": item.get("descripcio"),
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": category.get("categoria") if category else None,
            "subcategoria": category.get("subcategoria") if category else None,
            "tipo_documento": document_category.get("categoria") if document_category else None,
            "subtipo_documento": document_category.get("subcategoria") if document_category else None,
            "clasificaciones_originales": categories,
            "estado_original": item.get("tags") or [],
            "expediente": None,
            "procedimiento": None,
            "adjuntos": [],
        })
    return rows, total


class MasquefaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://masquefa.cat")
        self._get_json: Callable[[str], dict[str, Any]] = (config or {}).get("get_json", _http_json)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read every current and historical e-Tauler row, with no filters."""
        if board_url.rstrip("/") not in {BOARD_URL.rstrip("/"), "https://tauler.seu-e.cat/inici?idEns=811920002"}:
            raise ValueError(f"Unexpected Masquefa board URL: {board_url}")
        found: dict[str, dict[str, Any]] = {}
        page = 0
        total: int | None = None
        truncated = False
        visited: set[int] = set()
        while page not in visited and page < 2000:
            visited.add(page)
            query = urllib.parse.urlencode({
                "page": page, "size": PAGE_SIZE,
                "sort": "dataPublicacioEfectiva,desc", "ens": "811920002", "locale": "ca",
            })
            try:
                payload = self._get_json(f"{API_BASE}/edictes?{query}")
                rows, new_total = parse_notice_page(payload)
            except Exception:
                truncated = True
                break
            if total is None:
                total = new_total
            elif total != new_total:
                total = max(total, new_total)
            if not rows:
                if len(found) < (total or 0):
                    truncated = True
                break
            for row in rows:
                found.setdefault(row["id"], row)
            if len(found) >= (total or 0):
                break
            page += 1
        if page >= 2000 or (total is not None and len(found) < total):
            truncated = True

        # The stable detail URL opens the source's document and attachment list.
        # Its separate document-info API issues expiring signed object URLs, so
        # those are intentionally not saved as durable attachment links.
        return BoardResult(board_url=board_url, anuncios=list(found.values()), clicks=max(0, len(visited) - 1), truncated=truncated)

    @staticmethod
    def parse_planning(html: str) -> list[dict[str, Any]]:
        if "Aprovació inicial POUM Masquefa" not in html or "19 de febrer de 2026" not in html:
            raise ValueError("Masquefa POUM page lacks the documented initial approval")
        return [{
            "id": "masquefa-poum-2026",
            "municipio": "Masquefa", "codigo_ine": "08119",
            "titulo": "Pla d'Ordenació Urbanística Municipal de Masquefa (POUM)",
            "tipo": "planeamiento urbanístico municipal",
            "fase": "aprobación inicial",
            "fecha": None, "fecha_aprob": "2026-02-19", "fecha_publicacion": None,
            "url": PLANNING_URL,
            "source": "ayuntamiento", "origen": "planeamiento_municipal",
            "descripcion": "Aprobación inicial del POUM y su Estudio Ambiental Estratégico; información pública hasta el 20 de mayo de 2026.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se ha verificado geometría vinculada al expediente.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = urllib.request.Request(PLANNING_URL, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Masquefa POUM page exceeds bounded response size")
            rows = self.parse_planning(body.decode(response.headers.get_content_charset() or "utf-8"))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _no_licencias(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._no_licencias(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._no_licencias(out_jsonl)
