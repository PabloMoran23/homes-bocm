"""Public AOC e-TAULER reader for Riudecols, including its historic archive."""
from __future__ import annotations

import hashlib
import json
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "4312860009"
API = "https://tauler.seu-e.cat/api"
BOARD = "https://tauler.seu-e.cat/inici?idEns=4312860009"
PAGE_SIZE = 1000
USER_AGENT = "homes-municipio-riudecols/1.0"


def _request(url: str, *, timeout: float = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json, application/xml"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


def _date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw[:10], fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _flat(value: Any) -> str | None:
    return " / ".join(str(part).strip() for part in value if part) if value else None


def parse_page(payload: dict[str, Any], source_url: str) -> list[dict[str, Any]]:
    """Normalize AOC's public edictes response without applying subject filters."""
    rows = []
    for item in payload.get("edictes", []):
        identity = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not identity or not title:
            continue
        cats = item.get("classificacions") or []
        labels = [
            " / ".join(str(c.get(k, "")).strip() for k in ("concepte", "categoria", "subcategoria") if c.get(k))
            for c in cats
        ]
        detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={identity}"
        rows.append({
            "id": f"aoc-riudecols-{identity}",
            "fuente": "aoc_e-tauler",
            "sede": "tauler.seu-e.cat",
            "documento_id": identity,
            "url": detail_url,
            "source_url": source_url,
            "titulo": title,
            "descripcion": item.get("descripcio") or None,
            "fecha_publicacion": _date(item.get("data_publicacio")),
            "fecha_fin": _date(item.get("data_retirada")),
            "categoria": " | ".join(labels) or None,
            "procedimiento": None,
            "estado_origen": ", ".join(item.get("tags") or []) or None,
            "clasificaciones_origen": cats,
            "expediente": None,
            "archivo": None,
            "adjuntos": [],
            "url_evidencia": f"{API}/edictes/{identity}/evidencia?ens={ENS}",
        })
    return rows


def _enrich(rec: dict[str, Any], fetch: Callable[[str], bytes]) -> None:
    """Add expediente/file/attachment references from the record's official evidence."""
    detail_url = f"{API}/edictes/{rec['documento_id']}?ens={ENS}&locale=ca"
    detail = json.loads(fetch(detail_url))
    docs = detail.get("documents") or []
    rec["adjuntos"] = [
        {
            "url": f"{API}/documents/{doc['uuidEdicte']}/info?ens={ENS}",
            "documento_id": doc["uuidEdicte"],
            "titulo": "Document publicat",
        }
        for doc in docs if doc.get("uuidEdicte")
    ]
    if detail.get("classificacions"):
        rec["clasificaciones_origen"] = detail["classificacions"]
    evidence_url = rec["url_evidencia"]
    evidence = fetch(evidence_url)
    try:
        root = ET.fromstring(evidence)
    except ET.ParseError:
        return
    for node in root.iter():
        name = node.attrib.get("nom", "").upper()
        value = (node.text or "").strip()
        if name == "EXPEDIENT":
            rec["expediente"] = value or None
        elif name == "FITXER":
            rec["archivo"] = value or None


class RiudecolsAyuntamientoAdapter(AyuntamientoAdapter):
    slug = "riudecols"

    def __init__(self, slug: str = "riudecols", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.riudecols.cat")
        self.fetch = (config or {}).get("fetch") or _request
        self.max_pages = int((config or {}).get("max_pages", 1000))
        self.enrich_records = bool((config or {}).get("enrich_records", True))

    def read_anuncios(self, board_url: str) -> BoardResult:
        parsed = __import__("urllib.parse", fromlist=["urlparse"]).urlparse(board_url)
        if parsed.scheme != "https" or parsed.hostname not in {"tauler.seu-e.cat", "tauler.seu.cat"}:
            raise ValueError(f"Unexpected official e-TAULER URL: {board_url}")
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        total = None
        while pages < self.max_pages:
            query = urlencode({"ens": ENS, "locale": "ca", "page": pages, "size": PAGE_SIZE,
                               "sort": "dataPublicacioEfectiva,desc"})
            payload = json.loads(self.fetch(f"{API}/edictes?{query}"))
            page_rows = parse_page(payload, board_url)
            if total is None:
                total = int(payload.get("totalEdictes", 0))
            pages += 1
            for rec in page_rows:
                rows.setdefault(rec["id"], rec)
            total_pages = int(payload.get("totalPages", 1))
            if pages >= total_pages:
                break
            if not page_rows or int(payload.get("currentPage", pages - 1)) != pages - 1:
                truncated = True
                break
        else:
            truncated = True
        if total is not None and len(rows) < total:
            truncated = True
        if not rows and total != 0:
            raise ValueError(f"e-TAULER returned no notices but did not confirm an empty board: {board_url}")
        if self.enrich_records:
            records = list(rows.values())
            def enrich_one(rec: dict[str, Any]) -> bool:
                try:
                    _enrich(rec, self.fetch)
                    return True
                except Exception:
                    return False
            # Public detail/evidence resources are independent. A small fixed
            # pool keeps a full archive capture practical while preserving row order.
            with ThreadPoolExecutor(max_workers=8) as pool:
                if not all(pool.map(enrich_one, records)):
                    truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Generalitat RPUC basic search, explicitly scoped to Riudecols. It is
        # the municipal planning register referenced by the municipality's own
        # transparency pages.
        url = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=43128&idioma=ca"
        payload = json.loads(self.fetch(url))
        rows = []
        for item in payload.get("llistat", []):
            if item.get("municipi") != "Riudecols" or item.get("vigencia") != "SI":
                continue
            code = str(item.get("codi") or "").strip()
            if not code:
                continue
            date = None
            raw_date = item.get("data")
            if raw_date:
                try:
                    date = datetime.strptime(raw_date[:10], "%Y-%m-%d").date().isoformat()
                except ValueError:
                    pass
            rows.append({
                "id": f"riudecols-rpuc-{code}", "municipio": "Riudecols", "codigo_ine": "43128",
                "titulo": (item.get("tema") or item.get("instrumentca") or "").strip(),
                "tipo": "planeamiento_urbanistico", "fecha": date, "fecha_publicacion": date,
                "expediente": item.get("nomComplet"), "url": url,
                "detalle_url": f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/consulta/detallExpedient/{code}",
                "source": "generalitat_rpuc", "origen": "planejament_urbanistic_vigent",
                "publication_ready": False, "geometry_status": "unavailable",
            })
        if not rows:
            raise ValueError(f"RPUC returned no current planning records for Riudecols: {url}")
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
