"""Vilallonga del Camp records from the official Catalan planning register."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

RPUC_SEARCH = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
RPUC_DETAIL = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/detall"
RPUC_DOCUMENT = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents"
RPUC_PUBLIC = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&municipiSel=43166"
MUNICIPALITY = "Vilallonga del Camp"
INE = "43166"
PAGE_SIZE = 100
MAX_PAGES = 20
ETAULER_API = "https://tauler.seu-e.cat/api"
ETAULER_ENS = "4316650006"
ETAULER_LIST = ETAULER_API + "/edictes"
ETAULER_PAGE_SIZE = 10
ETAULER_MAX_PAGES = 100


def parse_projects(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert a page from the public RPUC search API to project rows."""
    if not isinstance(payload, dict) or not isinstance(payload.get("llistat"), list):
        raise ValueError("RPUC response has no llistat")
    rows = {}
    for item in payload["llistat"]:
        if not isinstance(item, dict) or item.get("municipi") != MUNICIPALITY:
            continue
        code = str(item.get("codi") or "").strip()
        title = str(item.get("tema") or item.get("instrumentca") or "").strip()
        if not code or not title:
            continue
        identity = f"rpuc-{INE}-{code}"
        raw_date = item.get("data")
        published = str(raw_date)[:10] if raw_date else None
        rows[identity] = {
            "id": "vilallonga-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": MUNICIPALITY,
            "codigo_ine": INE,
            "titulo": title,
            "tipo": item.get("instrumentca"),
            "fase": "vigent" if item.get("vigencia") == "SI" else None,
            "fecha": None,
            "fecha_publicacion": None,
            "data_rpuc": published,
            "url": RPUC_PUBLIC,
            "url_documento": f"{RPUC_DETAIL}?codiExpedient={code}&idioma=ca&cercaPublic=false",
            "source": "generalitat_rpuc",
            "origen": "registre_planejament_urbanistic_de_catalunya",
            "expediente": item.get("nomComplet"),
            "rpuc_codigo": code,
            "vigencia": item.get("vigencia"),
            "publication_ready": False,
            "geometry_status": "No hi ha geometria vinculada a aquest registre.",
        }
    return list(rows.values())


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_etauler(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert one official e-TAULER page, preserving every published notice."""
    if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
        raise ValueError("e-TAULER response has no edictes")
    rows = []
    for item in payload["edictes"]:
        if not isinstance(item, dict) or not item.get("id_edicte"):
            continue
        record_id = str(item["id_edicte"])
        classifications = item.get("classificacions") or []
        categories = []
        for value in classifications:
            label = str(value.get("categoria") or "").strip()
            subcategory = str(value.get("subcategoria") or "").strip()
            concept = str(value.get("concepte") or "").strip()
            if label:
                categories.append(f"{concept}: {label}" + (f" / {subcategory}" if subcategory and subcategory != label else ""))
        rows.append({
            "id": f"etauler-{ETAULER_ENS}-{record_id}",
            "origen": "e-tauler-arxiu",
            "documento_id": record_id,
            "url": f"https://tauler.seu-e.cat/detall?idEns={ETAULER_ENS}&idEdicte={record_id}",
            "titulo": str(item.get("titol") or "").strip(),
            "descripcion": item.get("descripcio"),
            "categoria": " | ".join(dict.fromkeys(categories)) or None,
            "fecha_publicacion": _iso_date(item.get("data_publicacio")),
            "fecha_fin": _iso_date(item.get("data_retirada")),
            "estado": ", ".join(item.get("tags") or []) or None,
            "classificacions": classifications,
        })
    return rows


class VilallongaDelCampAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union current Gestiona notices and the complete municipal e-TAULER archive."""
        current = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        rows = {record["id"]: record for record in current.anuncios}
        truncated = current.truncated
        archive_pages = 0
        try:
            owner = requests.get(f"{ETAULER_API}/ens/{ETAULER_ENS}", timeout=30).json()
            if owner.get("codiEns") != ETAULER_ENS or owner.get("nomComplert") != f"Ajuntament de {MUNICIPALITY}":
                raise ValueError("e-TAULER owner identity did not match Vilallonga del Camp")
            page = 0
            seen_pages: set[int] = set()
            total_pages: int | None = None
            while page < ETAULER_MAX_PAGES:
                response = requests.get(
                    ETAULER_LIST,
                    params={"ens": ETAULER_ENS, "locale": "ca", "page": page, "size": ETAULER_PAGE_SIZE},
                    timeout=30,
                )
                response.raise_for_status()
                payload = response.json()
                current_page = int(payload.get("currentPage", page))
                total_pages = int(payload.get("totalPages", 1))
                if current_page in seen_pages:
                    truncated = True
                    break
                seen_pages.add(current_page)
                archive_pages += 1
                for record in parse_etauler(payload):
                    row_id = record["documento_id"]
                    try:
                        detail_response = requests.get(
                            f"{ETAULER_LIST}/{row_id}",
                            params={"ens": ETAULER_ENS, "locale": "ca"},
                            timeout=30,
                        )
                        detail_response.raise_for_status()
                        detail = detail_response.json()
                        files = []
                        for item in detail.get("documents", []):
                            for key in ("uuidEdicte", "uuidDiligencia"):
                                document_uuid = item.get(key)
                                if document_uuid:
                                    files.append({
                                        "titulo": "Edicte" if key == "uuidEdicte" else "Diligència",
                                        "url": f"{ETAULER_API}/documents/{document_uuid}/info?ens={ETAULER_ENS}",
                                    })
                        for item in detail.get("adjunts", []):
                            document_uuid = item.get("uuidDocument") or item.get("uuid")
                            if document_uuid:
                                files.append({
                                    "titulo": item.get("nom") or item.get("titol") or "Adjunt",
                                    "url": f"{ETAULER_API}/documents/{document_uuid}/info?ens={ETAULER_ENS}",
                                })
                        record["documentos"] = files
                    except (requests.RequestException, ValueError, TypeError):
                        truncated = True
                    rows.setdefault(record["id"], record)
                if len(seen_pages) >= total_pages:
                    break
                page += 1
            else:
                truncated = True
            if total_pages is not None and len(seen_pages) < total_pages:
                truncated = True
        except (requests.RequestException, ValueError, TypeError, KeyError):
            # Keep current Gestiona rows while marking the missing archive coverage.
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=current.clicks + max(archive_pages - 1, 0),
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        records: dict[str, dict[str, Any]] = {}
        total: int | None = None
        for page in range(MAX_PAGES):
            params = {
                "municipi": INE,
                "idioma": "ca",
                "firstRecord": page * PAGE_SIZE,
                "rpp": PAGE_SIZE,
                "sortDirection": "desc",
            }
            response = requests.get(
                RPUC_SEARCH,
                params=params,
                timeout=30,
                headers={"User-Agent": self.config.get("user_agent", "homes-municipio-vilallonga-del-camp/1.0")},
            )
            response.raise_for_status()
            payload = response.json()
            total = int(payload.get("totals", 0))
            for record in parse_projects(payload):
                detail_response = requests.get(
                    RPUC_DETAIL,
                    params={"codiExpedient": record["rpuc_codigo"], "idioma": "ca", "cercaPublic": "false"},
                    timeout=30,
                    headers={"User-Agent": self.config.get("user_agent", "homes-municipio-vilallonga-del-camp/1.0")},
                )
                detail_response.raise_for_status()
                detail = detail_response.json()
                if detail.get("municipi") != MUNICIPALITY:
                    raise ValueError(f"RPUC detail municipality mismatch for {record['rpuc_codigo']}")
                record["fecha_aprob"] = _iso_date(detail.get("dataAprovacio"))
                record["fecha_publicacion"] = _iso_date(detail.get("dataPublicacio"))
                record["documentos"] = [
                    {
                        "titulo": document.get("nomDocument"),
                        "url": f"{RPUC_DOCUMENT}?documentId={document['idDocument']}&downloadType=1&idioma=ca",
                    }
                    for document in detail.get("documents", [])
                    if document.get("idDocument")
                ]
                records[record["id"]] = record
            if (page + 1) * PAGE_SIZE >= total:
                break
        else:
            raise ValueError("RPUC pagination reached the configured page limit")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(records), "source": RPUC_PUBLIC, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
