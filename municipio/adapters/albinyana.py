"""Public planning inventory and feed configuration for Albinyana.

Public notices are read by the shared Gestiona reader configured in the
manifest. Planning records come from the Generalitat's RPUC municipal query.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

RPUC_BASE = "https://dtes.gencat.cat/RPUC-portal/rest/consulta"
RPUC_SEARCH = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43002"
RPUC_DETAIL_PAGE = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/consulta/detallExpedient/{}?set-locale=ca"
PAGE_SIZE = 100
MAX_PAGES = 20


def _get_json(endpoint: str, params: dict) -> dict:
    url = f"{RPUC_BASE}/{endpoint}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "homes-municipio-albinyana/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"RPUC returned HTTP {response.status}: {url}")
        return json.loads(response.read(5_000_001).decode("utf-8"))


def parse_planning_inventory(rows: list[dict], detail_by_code: dict[str, dict]) -> list[dict]:
    """Map RPUC results for Albinyana to project records, preserving source dates."""
    projects = {}
    for item in rows:
        if item.get("municipi", "").strip().casefold() != "albinyana":
            continue
        code = str(item.get("codi") or "")
        if not code:
            raise ValueError("RPUC Albinyana record has no stable expediente code")
        detail = detail_by_code.get(code)
        if not detail:
            raise ValueError(f"RPUC detail missing for Albinyana record {code}")
        expediente = str(detail.get("numComplet") or item.get("nomComplet") or "").strip()
        title = str(detail.get("tema") or item.get("tema") or "").strip()
        if not title:
            raise ValueError(f"RPUC Albinyana record {code} has no title")
        project_id = "albinyana-rpuc-" + hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
        documents = []
        for doc in detail.get("documents") or []:
            doc_id = doc.get("idDocument")
            if not doc_id:
                continue
            documents.append({
                "titulo": str(doc.get("nomDocument") or "Document RPUC"),
                "url": f"{RPUC_BASE}/documents?{urlencode({'documentId': doc_id, 'downloadType': 'inline', 'idioma': 'ca'})}",
            })
        projects[project_id] = {
            "id": project_id,
            "municipio": "Albinyana",
            "codigo_ine": "43002",
            "titulo": title,
            "tipo": str(detail.get("tipologiaCA") or item.get("instrumentca") or "planejament urbanístic").strip(),
            "fecha": None,
            "fecha_publicacion": detail.get("dataPublicacio") or None,
            "fecha_aprob": detail.get("dataAprovacio") or None,
            "url": RPUC_DETAIL_PAGE.format(detail.get("codintExp") or code),
            "inventory_url": RPUC_SEARCH,
            "source": "generalitat_rpuc",
            "origen": "registre_planejament_urbanistic_catalunya",
            "expediente": expediente or None,
            "vigente": item.get("vigencia") == "SI",
            "registrado": item.get("registrat") == "SI",
            "documentos": documents,
            "publication_ready": False,
            "geometry_status": "RPUC municipal listing has no verified geometry in this capture",
        }
    return list(projects.values())


class AlbinyanaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://albinyana.eadministracio.cat")

    @staticmethod
    def _empty(path: Path, reason: str) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        all_rows = []
        total = None
        for page in range(MAX_PAGES):
            result = _get_json("basica", {
                "municipi": "43002", "idioma": "ca", "firstRecord": page * PAGE_SIZE,
                "rpp": PAGE_SIZE, "sortDirection": "desc",
            })
            rows = result.get("llistat")
            if not isinstance(rows, list):
                raise ValueError("RPUC response has no llistat")
            reported = int(result.get("totals") or 0)
            if total is None:
                total = reported
            elif reported != total:
                raise ValueError("RPUC result total changed while paging")
            all_rows.extend(rows)
            if len(all_rows) >= total:
                break
            if not rows:
                raise ValueError("RPUC ended before all reported results were read")
        else:
            raise ValueError("RPUC result exceeds configured page limit")

        details = {}
        for item in all_rows:
            if item.get("municipi", "").strip().casefold() != "albinyana":
                continue
            code = str(item.get("codi") or "")
            details[code] = _get_json("detall", {
                "codiExpedient": code, "idioma": "ca", "cercaPublic": "false",
            })
        records = parse_planning_inventory(all_rows, details)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"status": "ok", "rows": len(records), "source": RPUC_SEARCH, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
