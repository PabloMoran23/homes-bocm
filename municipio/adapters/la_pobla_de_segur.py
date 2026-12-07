"""Public notice reader for La Pobla de Segur's AOC e-TAULER."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "2517130008"
API = "https://tauler.seu-e.cat/api"
RPUC_API = "https://dtes.gencat.cat/RPUC-portal/rest/consulta"
RPUC_SEARCH = "https://dtes.gencat.cat/RPUC-portal/rest/consulta/avancada"
RPUC_PUBLIC_PAGE = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/llistatResultats"
RPUC_MUNICIPAL_REFERENCE = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=25171&reqCode=cerca"
PAGE_SIZE = 10
MAX_PAGES = 200
RPUC_PAGE_SIZE = 100
USER_AGENT = "homes-municipio-la-pobla-de-segur/1.0"


def _request(url: str, *, data: bytes | None = None, timeout: int = 45) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json, application/xml, text/xml"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        body = response.read(8_000_001)
    if len(body) > 8_000_000:
        raise ValueError(f"Oversized response: {url}")
    return body


def _iso(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S.%f"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _classifications(values: Any) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    original = values if isinstance(values, list) else []
    categories: list[str] = []
    procedures: list[str] = []
    for item in original:
        if not isinstance(item, dict):
            continue
        category = str(item.get("categoria") or "").strip()
        subcategory = str(item.get("subcategoria") or "").strip()
        concept = str(item.get("concepte") or "").strip()
        if category and category not in categories:
            categories.append(category)
        if subcategory and subcategory not in procedures:
            procedures.append(subcategory)
        # Preserve the source's concept/category values without editorial mapping.
        item.setdefault("concepte", concept)
    return original, categories, procedures


class LaPoblaDeSegurAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.lapobladesegur.cat")

    def _json(self, url: str) -> dict[str, Any]:
        value = json.loads(_request(url).decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError(f"Unexpected JSON object at {url}")
        return value

    def _rpuc_json(self, url: str) -> dict[str, Any]:
        value = json.loads(_request(url).decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError(f"Unexpected RPUC response at {url}")
        return value

    def _detail(self, edict_id: str) -> tuple[dict[str, Any] | None, str | None]:
        url = f"{API}/edictes/{urllib.parse.quote(edict_id)}?ens={ENS}&locale=ca"
        try:
            return self._json(url), None
        except Exception as exc:  # noqa: BLE001 - retain list entries when details fail
            return None, f"{type(exc).__name__}: {exc}"

    def _evidence(self, edict_id: str) -> tuple[dict[str, str], str | None]:
        url = f"{API}/edictes/{urllib.parse.quote(edict_id)}/evidencia?ens={ENS}"
        try:
            root = ET.fromstring(_request(url))
            values = {
                node.attrib["nom"]: (node.text or "").strip()
                for node in root.iter()
                if node.tag.rsplit("}", 1)[-1] == "Parametre" and node.get("nom")
            }
            return values, None
        except Exception as exc:  # noqa: BLE001 - evidence supplements the board list
            return {}, f"{type(exc).__name__}: {exc}"

    def _document_url(self, document_uuid: str) -> tuple[str | None, str | None]:
        url = f"{API}/documents/{urllib.parse.quote(document_uuid)}/info?ens={ENS}"
        try:
            info = self._json(url)
            return (str(info["url"]) if info.get("url") else None), None
        except Exception as exc:  # noqa: BLE001
            return None, f"{type(exc).__name__}: {exc}"

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return every active and historic record exposed by the municipal e-TAULER."""
        page = 0
        total: int | None = None
        records: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        truncated = False
        while page < MAX_PAGES:
            params = urllib.parse.urlencode({
                "page": page,
                "size": PAGE_SIZE,
                "sort": "dataPublicacioEfectiva,desc",
                "ens": ENS,
                "locale": "ca",
            })
            response = self._json(f"{API}/edictes?{params}")
            items = response.get("edictes")
            if not isinstance(items, list):
                truncated = True
                break
            if total is None:
                try:
                    total = int(response["totalEdictes"])
                except (KeyError, TypeError, ValueError):
                    truncated = True
                    break
            if not items and len(records) < total:
                truncated = True
                break
            for item in items:
                if not isinstance(item, dict) or not item.get("id_edicte"):
                    truncated = True
                    continue
                record_id = str(item["id_edicte"])
                if record_id in seen_ids:
                    truncated = True
                    continue
                seen_ids.add(record_id)
                records.append(item)
            if len(records) >= total:
                break
            page += 1
        else:
            truncated = True
        if total is not None and len(records) != total:
            truncated = True

        # Detail records carry the original attachment IDs. Keep list data even
        # if a detail endpoint is temporarily unavailable.
        details: dict[str, dict[str, Any] | None] = {}
        evidence: dict[str, dict[str, str]] = {}
        errors: dict[str, list[str]] = {}
        with ThreadPoolExecutor(max_workers=8) as pool:
            tasks = {}
            for item in records:
                eid = str(item["id_edicte"])
                tasks[pool.submit(self._detail, eid)] = (eid, "detail")
                tasks[pool.submit(self._evidence, eid)] = (eid, "evidence")
            for future in as_completed(tasks):
                eid, kind = tasks[future]
                value, error = future.result()
                if error:
                    errors.setdefault(eid, []).append(f"{kind}: {error}")
                elif kind == "detail":
                    details[eid] = value
                else:
                    evidence[eid] = value or {}

        output: list[dict[str, Any]] = []
        for item in records:
            eid = str(item["id_edicte"])
            detail = details.get(eid) or {}
            original_classifications, categories, procedures = _classifications(
                item.get("classificacions") or detail.get("classificacions")
            )
            proof = evidence.get(eid, {})
            docs = []
            for document in (detail.get("documents") or []) + (detail.get("adjunts") or []):
                if not isinstance(document, dict):
                    continue
                document_id = document.get("uuidEdicte") or document.get("uuidDiligencia")
                docs.append({
                    **document,
                    "id": document_id,
                    "url": (
                        f"{API}/documents/{urllib.parse.quote(str(document_id))}/info?ens={ENS}"
                        if document_id else None
                    ),
                })
            identity = f"{ENS}|{eid}"
            output.append({
                "id": "aoc-etauler-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
                "fuente": "aoc_etauler",
                "sede": "tauler.seu-e.cat",
                "documento_id": eid,
                "url": f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={urllib.parse.quote(eid)}",
                "url_tablero": board_url,
                "titulo": item.get("titol") or detail.get("titol") or "",
                "descripcion": item.get("descripcio") or detail.get("descripcio"),
                "fecha_publicacion": _iso(item.get("data_publicacio")),
                "fecha_fin": _iso(item.get("data_retirada")),
                "expediente": proof.get("EXPEDIENT") or None,
                "archivo": proof.get("FITXER") or None,
                "categoria": categories,
                "procedimiento": procedures,
                "clasificaciones_originales": original_classifications,
                "estado_original": item.get("tags") or detail.get("tags") or [],
                "adjuntos": docs,
                "evidencia_url": f"{API}/edictes/{urllib.parse.quote(eid)}/evidencia?ens={ENS}",
                "evidencia": proof,
                "errores_detalle": errors.get(eid, []),
            })
        # Missing detail/evidence is a metadata gap; keep available notices and
        # mark the result partial so downstream never treats this capture complete.
        if any(errors.values()):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=output, clicks=page, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No separate public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def _read_rpuc_projects(self) -> list[dict[str, Any]]:
        offset = 0
        total: int | None = None
        listed: list[dict[str, Any]] = []
        seen: set[str] = set()
        while offset < 100_000:
            params = urllib.parse.urlencode({
                "municipi": "25171",
                "idioma": "ca",
                "firstRecord": offset,
                "rpp": RPUC_PAGE_SIZE,
                "sortColumn": "data",
                "sortDirection": "desc",
            })
            response = self._rpuc_json(f"{RPUC_SEARCH}?{params}")
            items = response.get("llistat")
            if not isinstance(items, list):
                raise ValueError("RPUC response has no llistat records")
            if total is None:
                total = int(response.get("totals", 0))
            if not items and offset < total:
                raise ValueError("RPUC pagination ended before its advertised total")
            for item in items:
                if not isinstance(item, dict) or not item.get("codi"):
                    raise ValueError("RPUC returned a record without its stable codi")
                record_id = str(item["codi"])
                if record_id in seen:
                    raise ValueError("RPUC returned a repeated record across pages")
                seen.add(record_id)
                listed.append(item)
            offset += len(items)
            if offset >= total:
                break
        else:
            raise ValueError("RPUC pagination reached the configured 100000-record cap")
        if total is not None and len(listed) != total:
            raise ValueError(f"RPUC returned {len(listed)} of {total} records")

        details: dict[str, dict[str, Any]] = {}
        errors: dict[str, str] = {}

        def detail(codi: str) -> tuple[str, dict[str, Any] | None, str | None]:
            query = urllib.parse.urlencode({
                "codiExpedient": codi,
                "idioma": "ca",
                "cercaPublic": "true",
            })
            try:
                return codi, self._rpuc_json(f"{RPUC_API}/detall?{query}"), None
            except Exception as exc:  # noqa: BLE001 - keep the index record on detail errors
                return codi, None, f"{type(exc).__name__}: {exc}"

        with ThreadPoolExecutor(max_workers=6) as pool:
            for future in as_completed([pool.submit(detail, str(item["codi"])) for item in listed]):
                codi, value, error = future.result()
                if value:
                    details[codi] = value
                if error:
                    errors[codi] = error

        projects = []
        for item in listed:
            codi = str(item["codi"])
            full = details.get(codi, {})
            documents = full.get("documents") or []
            projects.append({
                "id": f"rpuc-{codi}",
                # The query is scoped to La Pobla; RPUC's row label can instead
                # name a related municipality or a wider territorial plan.
                "municipio": "La Pobla de Segur",
                "codigo_ine": "25171",
                "titulo": item.get("tema") or full.get("tema") or item.get("instrumentca") or "",
                "tipo": item.get("instrumentca") or full.get("instrumentca"),
                "fase": full.get("vigencia") or item.get("vigencia"),
                "fecha": _iso(item.get("data")),
                "fecha_publicacion": _iso(full.get("dataPublicacio") or item.get("dataPublicacio")),
                "fecha_aprob": _iso(full.get("dataAprovacio") or item.get("dataAprovacio")),
                "url": RPUC_MUNICIPAL_REFERENCE,
                "url_documento": f"{RPUC_API}/detall?" + urllib.parse.urlencode({
                    "codiExpedient": codi, "idioma": "ca", "cercaPublic": "true",
                }),
                "source": "ayuntamiento",
                "origen": "rpuc_generalitat",
                "rpuc_id": codi,
                "expediente": full.get("numComplet") or item.get("numComplet"),
                "descripcion": item.get("tema") or full.get("tema"),
                "documentos": [
                    {
                        **document,
                        "url": (
                            f"{RPUC_API}/documents?" + urllib.parse.urlencode({
                                "documentId": document.get("idDocument"),
                                "downloadType": "attachment",
                                "idioma": "ca",
                            })
                        ) if document.get("idDocument") else None,
                    }
                    for document in documents if isinstance(document, dict)
                ],
                "municipi_font": item.get("municipi") or full.get("municipi"),
                "detalle_error": errors.get(codi),
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "RPUC no proporciona geometría en el índice de consulta",
            })
        return projects

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        rows = self._read_rpuc_projects()
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {
            "status": "ok",
            "rows": len(rows),
            "source": RPUC_MUNICIPAL_REFERENCE,
            "publication_ready": False,
            "complete": not any(row.get("detalle_error") for row in rows),
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return result
