"""eTauler archive capture and municipal RPUC planning reference."""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_ID = "1790320002"
BOARD_API = "https://tauler.seu-e.cat/api"
BOARD_HOME = "https://tauler.seu-e.cat/inici?idEns=1790320002"
BOARD_PAGE_SIZE = 25
PLANNING_SOURCE = (
    "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html"
    "#/consulta/cercaPublic?reqCode=cerca&tema=&comarcaSel=34&municipiSel=17903&fromPage=load"
)
PLANNING_REFERENCE = "https://seu-e.cat/ca/web/santjuliadellloribonmati/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"


def _classification_fields(items: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    """Return the published document type and subject while preserving all labels."""
    category = next((str(x["categoria"]) for x in items if x.get("concepte") == "Matèries" and x.get("categoria")), None)
    procedure = next((str(x["subcategoria"]) for x in items if x.get("concepte") == "Tipus de Document" and x.get("subcategoria")), None)
    if procedure is None:
        procedure = next((str(x["categoria"]) for x in items if x.get("concepte") == "Tipus de Document" and x.get("categoria")), None)
    return category, procedure


def parse_notice_page(payload: dict[str, Any], board_id: str = BOARD_ID) -> list[dict[str, Any]]:
    """Normalize one unfiltered eTauler API page; useful for deterministic tests."""
    rows = []
    for item in payload.get("edictes", []):
        edict_id = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not edict_id or not title:
            continue
        categories = item.get("classificacions") or []
        category, procedure = _classification_fields(categories)
        identity = f"{board_id}|{edict_id}"
        row: dict[str, Any] = {
            "id": "etauler-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "etauler_aoc",
            "sede": board_id,
            "documento_id": edict_id,
            "url": f"https://tauler.seu-e.cat/detall?idEns={board_id}&idEdicte={edict_id}",
            "titulo": title,
            "descripcion": item.get("descripcio") or None,
            "fecha_publicacion": item.get("data_publicacio") or None,
            "fecha_fin": item.get("data_retirada") or None,
            "categoria": category,
            "procedimiento": procedure,
            "clasificaciones_originales": categories,
            "etiquetas_originales": item.get("tags") or [],
            "expediente": None,
            "adjuntos": [],
        }
        rows.append(row)
    return rows


def _request_json(session: requests.Session, url: str, *, method: str = "get", json_body: Any = None) -> dict[str, Any]:
    response = getattr(session, method)(url, json=json_body, timeout=35)
    response.raise_for_status()
    value = response.json()
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value


class SantJuliaDelLlorIBonmatiAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://stjuliabonmati.cat")
        self.board_id = str(self.config.get("board_id") or BOARD_ID)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-sant-julia/1.0")})

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read every eTauler page, including its public historic archive."""
        # Visit the official entry URL first to initialize the public service session.
        home = self.session.get(board_url or BOARD_HOME, timeout=35)
        home.raise_for_status()
        page = 0
        total: int | None = None
        seen: set[str] = set()
        by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        while True:
            query = urlencode({"page": page, "size": BOARD_PAGE_SIZE,
                               "sort": "dataPublicacioEfectiva,desc", "ens": self.board_id, "locale": "ca"})
            try:
                result = _request_json(self.session, f"{BOARD_API}/edictes?{query}")
            except Exception:
                truncated = True
                break
            count = result.get("totalEdictes")
            if not isinstance(count, int) or count < 0:
                truncated = True
                break
            if total is None:
                total = count
            elif count != total:
                truncated = True
                total = max(total, count)
            items = result.get("edictes")
            if not isinstance(items, list):
                truncated = True
                break
            if not items:
                if page * BOARD_PAGE_SIZE < total:
                    truncated = True
                break
            row_batch = parse_notice_page({"edictes": items}, self.board_id)
            if not row_batch:
                truncated = True
                break
            new_ids = set()
            valid_items = [i for i in items if i.get("id_edicte") and i.get("titol")]
            details: list[dict[str, Any] | None] = []
            def fetch_detail(item: dict[str, Any]) -> dict[str, Any] | None:
                edict_id = str(item["id_edicte"])
                detail_url = f"{BOARD_API}/edictes/{edict_id}?ens={self.board_id}&locale=ca"
                try:
                    # Individual sessions avoid sharing mutable cookies across workers.
                    if type(self.session) is requests.Session:
                        with requests.Session() as session:
                            session.headers.update(self.session.headers)
                            return _request_json(session, detail_url)
                    return _request_json(self.session, detail_url)
                except Exception:
                    return None
            with ThreadPoolExecutor(max_workers=12) as executor:
                details = list(executor.map(fetch_detail, valid_items))
            for row, item, detail in zip(row_batch, valid_items, details):
                edict_id = row["documento_id"]
                if edict_id in seen:
                    truncated = True
                    continue
                seen.add(edict_id)
                new_ids.add(edict_id)
                if detail is not None:
                    row["descripcion"] = detail.get("descripcio") or row["descripcion"]
                    cats = detail.get("classificacions")
                    if cats:
                        row["clasificaciones_originales"] = cats
                        row["categoria"], row["procedimiento"] = _classification_fields(cats)
                    for field, key in (("esmena", "esmena"), ("esmenat", "esmenat"), ("referencies", "referencias"), ("documents", "documentos"), ("adjunts", "adjuntos")):
                        if detail.get(field):
                            row[key] = detail[field]
                    row["documentos"] = []
                    for document in (detail.get("documents") or []) + (detail.get("adjunts") or []):
                        for doc_key in ("uuidEdicte", "uuidDiligencia", "uuid"):
                            document_id = document.get(doc_key)
                            if document_id:
                                row["documentos"].append({
                                    "id": document_id,
                                    "url": f"{BOARD_API}/documents/{document_id}/info?ens={self.board_id}",
                                })
                else:
                    truncated = True
                by_id[edict_id] = row
            if len(new_ids) != len(row_batch):
                truncated = True
                break
            if len(seen) >= total:
                break
            page += 1
            if page > 10000:
                truncated = True
                break
        return BoardResult(board_url=board_url or BOARD_HOME, anuncios=list(by_id.values()), clicks=page + 1, truncated=truncated)

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_SOURCE, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipal e-TRAM page links directly to the RPUC query for INE 17903.
        # The RPUC search is a public inventory, but its Angular result API is not a
        # stable public capture contract; expose the verified municipal feed itself.
        key = "sant-julia-del-llor-i-bonmati-plan-inventory"
        row = {
            "id": key, "municipio": "Sant Julià del Llor i Bonmatí", "codigo_ine": "17903",
            "titulo": "Inventari municipal de planejament urbanístic (RPUC)",
            "tipo": "inventario de planeamiento urbanístico", "url": PLANNING_SOURCE,
            "inventory_url": PLANNING_REFERENCE, "source": "ayuntamiento",
            "origen": "inventario_planeamiento", "fecha": None, "fecha_publicacion": None,
            "lat": None, "lon": None, "geometry": None, "publication_ready": False,
            "geometry_status": "El registro público RPUC enlazado no proporciona geometría en esta página",
        }
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
