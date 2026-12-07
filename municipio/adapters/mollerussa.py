"""Mollerussa public e-TAULER and municipal urban-planning document index."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=2513700000"
API_URL = "https://tauler.seu-e.cat/api/edictes"
ENS_ID = "2513700000"
PLANNING_URL = "https://www.mollerussa.cat/ajuntament/directori-de-documents/?f=docs%2FUrbanisme%2FPlanejament%20Urban%C3%ADstic"
USER_AGENT = "homes-municipio-mollerussa/1.0"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    return None


def parse_page(payload: dict[str, Any], board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    rows = []
    for item in payload.get("edictes", []):
        doc_id = str(item.get("id_edicte") or "").strip()
        if not doc_id:
            continue
        detail = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={doc_id}"
        classes = item.get("classificacions") or []
        categories = []
        for c in classes:
            part = " / ".join(str(c[k]).strip() for k in ("concepte", "categoria", "subcategoria") if c.get(k))
            if part:
                categories.append(part)
        rows.append({
            "id": f"mollerussa-etauler-{doc_id}", "fuente": "etauler_seu_e_cat",
            "documento_id": doc_id, "url": detail, "url_tablero": board_url,
            "titulo": str(item.get("titol") or "").strip(),
            "descripcion": str(item.get("descripcio") or "").strip() or None,
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": "; ".join(categories) or None,
            "procedimiento": None,
            "clasificaciones": classes, "estado": item.get("tags") or [],
            "url_documentos": [f"https://tauler.seu-e.cat/api/edictes/{doc_id}/evidencia?ens={ENS_ID}"],
        })
    return rows


def read_board(board_url: str, *, fetch: Callable[..., Any] = requests.post, timeout: int = 30,
               evidence_dir: str | Path | None = None) -> BoardResult:
    """Fetch every page from the public, unfiltered active+historic e-TAULER list."""
    parsed = urlparse(board_url)
    q = parse_qs(parsed.query)
    ens = (q.get("idEns") or [ENS_ID])[0]
    if parsed.hostname not in {"tauler.seu-e.cat", "www.seu-e.cat"} or ens != ENS_ID:
        raise ValueError(f"Unexpected Mollerussa e-TAULER URL: {board_url}")
    base_params = {"size": 25, "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca"}
    body = {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}
    by_id: dict[str, dict[str, Any]] = {}
    visited: set[int] = set()
    page = 0
    expected = None
    while True:
        if page in visited:
            return BoardResult(board_url, list(by_id.values()), len(visited), True)
        visited.add(page)
        params = {**base_params, "page": page}
        try:
            response = fetch(API_URL, params=params, json=body, timeout=timeout,
                             headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            response.raise_for_status()
            payload = response.json()
        except Exception:
            return BoardResult(board_url, list(by_id.values()), len(visited), True)
        if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
            return BoardResult(board_url, list(by_id.values()), len(visited), True)
        if evidence_dir:
            folder = Path(evidence_dir); folder.mkdir(parents=True, exist_ok=True)
            (folder / f"etauler-page-{page:04d}.json").write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        total_pages = payload.get("totalPages")
        if not isinstance(total_pages, int) or total_pages < 0:
            return BoardResult(board_url, list(by_id.values()), len(visited), True)
        if expected is None:
            expected = int(total_pages or 0)
        for row in parse_page(payload, board_url):
            by_id.setdefault(row["id"], row)
        if page + 1 >= expected:
            break
        if len(visited) >= 1000:
            return BoardResult(board_url, list(by_id.values()), len(visited), True)
        page += 1
    return BoardResult(board_url, list(by_id.values()), len(visited), False)


class MollerussaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.mollerussa.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, evidence_dir=self.config.get("evidence_dir"))

    @staticmethod
    def parse_projects(page_html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page_html, "html.parser")
        rows: dict[str, dict[str, Any]] = {}
        for a in soup.select("a[href]"):
            href = urljoin("https://www.mollerussa.cat/", a.get("href", ""))
            label = " ".join(a.get_text(" ", strip=True).split())
            path = urlparse(href).path
            if urlparse(href).hostname != "www.mollerussa.cat" or "/docs/Urbanisme/Planejament" not in path or not label.lower().endswith(".pdf"):
                continue
            ident = hashlib.sha256(href.encode()).hexdigest()[:16]
            rows.setdefault(ident, {
                "id": f"mollerussa-plan-{ident}", "municipio": "Mollerussa", "codigo_ine": "25137",
                "titulo": label[:-4], "tipo": "planeamiento_urbanistico", "fase": None,
                "fecha": None, "fecha_publicacion": None, "url": PLANNING_URL, "url_documento": href,
                "source": "ayuntamiento", "origen": "directorio_municipal_planeamiento",
                "descripcion": "Documento publicado en el directorio municipal de planeamiento; la fecha no está indicada en el listado.",
                "lat": None, "lon": None, "geometry": None, "publication_ready": False,
                "geometry_status": "El directorio publica documentos, sin geometría vinculada verificada.",
            })
        if not rows:
            raise ValueError("Mollerussa official planning directory has no readable PDF entries")
        return list(rows.values())

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        return self._write(out_jsonl, self.parse_projects(response.text))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
