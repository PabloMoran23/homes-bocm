"""Bellvei portal adapter.

Public notices are read through the shared Gestiona reader configured in the
municipal manifest. The adapter only fulfils the common portal contract; no
public licence register or verified local planning inventory was found.
"""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_APP = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/"
RPUC_DETAIL = RPUC_APP + "#/consulta/detallExpedient/"
RPUC_DOWNLOAD = RPUC_API + "/documents"
RPUC_HEADERS = {
    "User-Agent": "homes-municipio-bellvei/1.0",
    "Referer": RPUC_APP,
    "Accept": "application/json",
}


def _get_json(url: str) -> dict | list:
    request = Request(url, headers=RPUC_HEADERS)
    with urlopen(request, timeout=30) as response:
        raw = response.read(4_000_001)
        if len(raw) > 4_000_000:
            raise ValueError("RPUC response exceeds bounded response size")
        data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, (dict, list)):
        raise ValueError("Unexpected RPUC response")
    return data


def _parse_iso(value):
    if not value:
        return None
    try:
        from datetime import date
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def parse_project_page(payload: dict) -> list[dict]:
    """Keep only records assigned to Bellvei; omit cross-municipal results."""
    listing = payload.get("llistat")
    if not isinstance(listing, list):
        raise ValueError("RPUC project response has no result list")
    result = []
    for item in listing:
        if not isinstance(item, dict) or item.get("municipi", "").strip().casefold() != "bellvei":
            continue
        code = str(item.get("codi") or "").strip()
        if not code:
            continue
        title = " — ".join(
            part.strip() for part in (item.get("instrumentca"), item.get("tema")) if part and part.strip()
        )
        if not title:
            continue
        result.append({
            "id": "bellvei-rpuc-" + hashlib.sha256(code.encode("utf-8")).hexdigest()[:16],
            "municipio": "Bellvei",
            "codigo_ine": "43024",
            "titulo": title,
            "tipo": item.get("instrumentca"),
            "expediente": item.get("nomComplet"),
            "descripcion": item.get("tema"),
            "url": RPUC_DETAIL + code,
            "url_documento": RPUC_DETAIL + code,
            "source": "rpuc",
            "origen": "planejament_rpuc",
            "rpuc_id": code,
            "publication_ready": False,
            "geometry_status": "RPUC inventory record; no project geometry supplied",
        })
    return result


def _attachments(payload: dict) -> list[dict]:
    documents = payload.get("documents")
    if not isinstance(documents, list):
        return []
    out = []
    for doc in documents:
        if not isinstance(doc, dict) or not doc.get("idDocument"):
            continue
        query = urlencode({"documentId": doc["idDocument"], "downloadType": "1", "idioma": "ca"})
        out.append({
            "nombre": doc.get("nomDocument"),
            "url": RPUC_DOWNLOAD + "?" + query,
        })
    return out

class BellveiAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://bellvei.eadministracio.cat")

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        rows = []
        total = None
        offset = 0
        page_size = 100
        for _ in range(50):
            query = urlencode({
                "municipi": "43024", "idioma": "ca", "firstRecord": offset,
                "rpp": page_size,
            })
            payload = _get_json(RPUC_API + "/basica?" + query)
            if not isinstance(payload, dict) or not isinstance(payload.get("llistat"), list):
                raise ValueError("Unexpected RPUC listing response")
            if total is None:
                total = int(payload.get("totals") or 0)
            rows.extend(parse_project_page(payload))
            got = len(payload["llistat"])
            if offset + got >= total or got == 0:
                break
            offset += got
        else:
            raise ValueError("RPUC project listing exceeded the 50-page cap")

        # Retrieve dates and individual public document URLs for each project.
        for row in rows:
            query = urlencode({"codiExpedient": row["rpuc_id"], "idioma": "ca", "cercaPublic": "false"})
            detail = _get_json(RPUC_API + "/detall?" + query)
            if not isinstance(detail, dict):
                raise ValueError(f"Unexpected RPUC detail response for {row['rpuc_id']}")
            if detail.get("municipi", "").strip().casefold() != "bellvei":
                raise ValueError(f"RPUC municipality mismatch for {row['rpuc_id']}")
            row["fecha_aprob"] = _parse_iso(detail.get("dataAprovacio"))
            row["fecha_publicacion"] = _parse_iso(detail.get("dataPublicacio"))
            row["adjuntos"] = _attachments(detail)

        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_APP, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
