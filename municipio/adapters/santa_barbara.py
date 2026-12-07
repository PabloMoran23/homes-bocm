"""Public AOC e-TAULER capture for Santa Bàrbara (active plus archive)."""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from xml.etree import ElementTree
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "4313840003"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=4313840003"
API_URL = "https://tauler.seu-e.cat/api/edictes?ens=4313840003&locale=ca"
DETAIL_URL = "https://tauler.seu-e.cat/detall?idEns=4313840003&idEdicte="
PAGE_SIZE = 25


def parse_page(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-TAULER response page."""
    records = payload.get("edictes")
    if not isinstance(records, list):
        raise ValueError("e-TAULER page has no edictes list")
    result = []
    for item in records:
        if not isinstance(item, dict) or not item.get("id_edicte"):
            raise ValueError("e-TAULER item has no stable id_edicte")
        doc_id = str(item["id_edicte"])
        url = DETAIL_URL + doc_id
        cats = item.get("classificacions") or []
        category = "; ".join(
            " / ".join(str(c[k]) for k in ("concepte", "categoria", "subcategoria") if c.get(k))
            for c in cats if isinstance(c, dict)
        )
        row = {
            "id": "aoc-santabarbara-" + hashlib.sha256((ENS_ID + ":" + doc_id).encode()).hexdigest()[:20],
            "fuente": "aoc_e-tauler", "ens_id": ENS_ID, "documento_id": doc_id,
            "url": url, "titulo": item.get("titol") or "",
            "descripcion": item.get("descripcio") or "",
            "fecha_publicacion": item.get("data_publicacio") or None,
            "fecha_fin": item.get("data_retirada") or None,
            "categoria": category or None,
            "procedimiento": None,
            "estado_original": ", ".join(item.get("tags") or []) or None,
            "clasificaciones_originales": cats,
        }
        for key in ("expediente", "procedimiento"):
            if item.get(key):
                row[key] = item[key]
        result.append(row)
    return result


def read_etailer(board_url: str, *, fetch: Callable[[Request], bytes] | None = None,
                  page_size: int = PAGE_SIZE, max_pages: int = 1000) -> BoardResult:
    """Read every current and historical municipal notice; fail closed on gaps."""
    fetch = fetch or (lambda req: urlopen(req, timeout=40).read())
    by_id: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    total: int | None = None
    for page in range(max_pages):
        params = urlencode({"page": page, "size": page_size, "sort": "dataPublicacioEfectiva,desc"})
        body = {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}
        req = Request(API_URL + "&" + params, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json", "Accept": "application/json",
            "User-Agent": "homes-municipio-santa-barbara/1.0", "Referer": board_url,
        })
        try:
            response = fetch(req)
            payload = json.loads(response.decode("utf-8") if isinstance(response, bytes) else response)
            rows = parse_page(payload)
        except (HTTPError, URLError, OSError, ValueError, json.JSONDecodeError, ElementTree.ParseError):
            truncated = True
            break
        if total is None:
            total = int(payload.get("totalEdictes", 0))
        pages += 1
        for row in rows:
            by_id.setdefault(row["id"], row)
        if len(by_id) >= total:
            break
        if not rows:
            truncated = True
            break
    else:
        truncated = True
    if total is None:
        truncated = True
    elif len(by_id) < total:
        truncated = True
    # Detail records expose attached official documents even though the public
    # list response only contains their notice metadata.
    rows = list(by_id.values())
    def detail(row: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
        req = Request(f"https://tauler.seu-e.cat/api/edictes/{row['documento_id']}?ens={ENS_ID}&locale=ca",
                      headers={"Accept": "application/json", "User-Agent": "homes-municipio-santa-barbara/1.0"})
        try:
            data = fetch(req)
            record = json.loads(data.decode("utf-8") if isinstance(data, bytes) else data)
            if not isinstance(record, dict):
                return row["id"], None
            files = []
            for collection in (record.get("documents") or [], record.get("adjunts") or []):
                for doc in collection:
                    if not isinstance(doc, dict):
                        continue
                    uuid = doc.get("uuidDocument") or doc.get("uuidEdicte") or doc.get("uuid")
                    if uuid:
                        files.append({"documento_id": uuid, "url": f"https://tauler.seu-e.cat/api/documents/{uuid}/info?ens={ENS_ID}"})
            evidence_req = Request(f"https://tauler.seu-e.cat/api/edictes/{row['documento_id']}/evidencia?ens={ENS_ID}",
                                   headers={"Accept": "application/xml", "User-Agent": "homes-municipio-santa-barbara/1.0"})
            evidence = fetch(evidence_req)
            xml = ElementTree.fromstring(evidence)
            params = {node.get("nom"): (node.text or "").strip()
                      for node in xml.iter() if node.tag.rsplit("}", 1)[-1] == "Parametre"}
            metadata: dict[str, Any] = {"url_adjuntos": files}
            if params.get("EXPEDIENT"):
                metadata["expediente"] = params["EXPEDIENT"]
            if params.get("FITXER"):
                for file in files:
                    file["nombre"] = params["FITXER"]
            return row["id"], metadata
        except (HTTPError, URLError, OSError, ValueError, json.JSONDecodeError, ElementTree.ParseError):
            return row["id"], None

    detail_gaps = False
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(detail, row) for row in rows]
        for future in as_completed(futures):
            row_id, metadata = future.result()
            if metadata is None:
                detail_gaps = True
                continue
            by_id[row_id].update(metadata)
    truncated = truncated or detail_gaps
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)


class SantaBarbaraAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.santabarbara.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_etailer(board_url)

    def _disabled(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning feed; see RESEARCH.md"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)
