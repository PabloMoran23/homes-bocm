"""Public AOC e-TAULER reader for Castellví de Rosanes."""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "806670005"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=806670005"
API_ROOT = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 100
MAX_PAGES = 100
USER_AGENT = "homes-municipio-castellvi-de-rosanes/1.0"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f%z"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        return None


def _category(classifications: list[dict[str, Any]]) -> str | None:
    # Keep the source's subject classification and publication procedure intact.
    parts = []
    for item in classifications:
        if item.get("concepte") == "Matèries":
            parts.extend(str(item[k]) for k in ("categoria", "subcategoria") if item.get(k))
    return " / ".join(parts) or None


def parse_page(payload: dict[str, Any], board_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], int]:
    """Normalize one unfiltered e-TAULER response page."""
    if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
        raise ValueError("e-TAULER returned an invalid edict page")
    rows = []
    for item in payload["edictes"]:
        edict_id = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not edict_id or not title:
            raise ValueError("e-TAULER row lacks its public identifier or title")
        classifications = item.get("classificacions") or []
        detail_url = f"{API_ROOT}/edictes/{urllib.parse.quote(edict_id, safe='_')}?ens={ENS_ID}&locale=ca"
        record: dict[str, Any] = {
            "id": f"etauler-{edict_id}",
            "fuente": "etauler-aoc",
            "sede": "tauler.seu-e.cat",
            "documento_id": edict_id,
            "url": detail_url,
            "url_tablero": board_url,
            "titulo": title,
            "descripcion": item.get("descripcio") or None,
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": _category(classifications),
            "clasificaciones_originales": classifications,
            "estado_original": item.get("tags") or [],
            "procedimiento": next((
                " / ".join(str(c[k]) for k in ("categoria", "subcategoria") if c.get(k))
                for c in classifications if c.get("concepte") == "Decret convocatòria"
            ), None),
            "url_detalle": detail_url,
        }
        expediente = re.search(r"\b(?:X\d{4}\d+|\d{4}-\w+-\d+)\b", title + " " + (record["descripcion"] or ""), re.I)
        if expediente:
            record["expediente"] = expediente.group(0)
        rows.append(record)
    try:
        total = int(payload["totalEdictes"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("e-TAULER response does not confirm the list total") from exc
    return rows, total


def parse_evidence(xml: str) -> dict[str, str]:
    """Extract expediente and published filename from AOC signed evidence XML."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return {}
    values = {}
    for node in root.iter():
        if node.tag.endswith("Parametre"):
            name, value = node.get("nom"), (node.text or "").strip()
            if name in {"EXPEDIENT", "FITXER"} and value:
                values[name] = value
    return values


class CastellviDeRosanesAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BOARD_URL)

    @staticmethod
    def _fetch(request: urllib.request.Request, timeout: float = 30) -> str:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError("AOC e-TAULER response exceeds 2 MB")
        return body.decode("utf-8")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[urllib.request.Request], str] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"Unexpected Castellví municipal board URL: {board_url}")
        fetch = fetch or self._fetch
        by_id: dict[str, dict[str, Any]] = {}
        expected_total: int | None = None
        page = 0
        pages = 0
        truncated = False
        while page < MAX_PAGES:
            params = urllib.parse.urlencode({
                "page": page, "size": PAGE_SIZE,
                "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca",
            })
            request = urllib.request.Request(
                f"{API_ROOT}/edictes?{params}",
                # e-TAULER uses state=0 for its unfiltered public list, including
                # both ACTIU and HISTORIC records. Values 1 and 2 omit archives.
                data=json.dumps({"concepte": None, "categoria": None, "subcategoria": None,
                                 "cerca": "", "destacat": None, "state": "0"}).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": self.config.get("user_agent", USER_AGENT)},
            )
            try:
                payload = json.loads(fetch(request))
                rows, total = parse_page(payload, board_url)
            except Exception:
                if page == 0:
                    raise
                truncated = True
                break
            if expected_total is None:
                expected_total = total
            elif total != expected_total:
                truncated = True
                break
            pages += 1
            before = len(by_id)
            for row in rows:
                by_id.setdefault(row["id"], row)
            if not rows:
                if len(by_id) < expected_total:
                    truncated = True
                break
            if len(by_id) >= expected_total:
                break
            if len(by_id) == before:
                truncated = True  # repeated page / pagination loop
                break
            page += 1
            sleep(0.0)
        else:
            truncated = True
        if expected_total is not None and len(by_id) < expected_total:
            truncated = True

        # Add official, stable evidence/document links. Detail failures leave the
        # list available but explicitly mark the union as incomplete. Bounded
        # concurrency keeps a public archive read practical without excessive load.
        def enrich(record: dict[str, Any]) -> bool:
            try:
                detail_req = urllib.request.Request(record["url"], headers={"User-Agent": USER_AGENT})
                detail = json.loads(fetch(detail_req))
                record["descripcion"] = detail.get("descripcio") or record.get("descripcion")
                record["clasificaciones_originales"] = detail.get("classificacions") or record["clasificaciones_originales"]
                record["categoria"] = _category(record["clasificaciones_originales"])
                files = []
                for doc in detail.get("documents") or []:
                    uuid = doc.get("uuidEdicte")
                    if uuid:
                        files.append({"tipo": "documento", "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}"})
                for attachment in detail.get("adjunts") or []:
                    uuid = attachment.get("uuid")
                    if uuid:
                        files.append({"tipo": "adjunto", "titulo": attachment.get("descripcio"),
                                      "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}"})
                if files:
                    record["adjuntos"] = files
                evidence_url = f"{API_ROOT}/edictes/{urllib.parse.quote(record['documento_id'], safe='_')}/evidencia?ens={ENS_ID}"
                evidence_req = urllib.request.Request(evidence_url, headers={"User-Agent": USER_AGENT})
                evidence = parse_evidence(fetch(evidence_req))
                if evidence.get("EXPEDIENT"):
                    record["expediente"] = evidence["EXPEDIENT"]
                if evidence.get("FITXER"):
                    record["fichero_evidencia"] = evidence["FITXER"]
                record["url_evidencia"] = evidence_url
                return True
            except Exception:
                return False
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = [pool.submit(enrich, record) for record in by_id.values()]
            for future in as_completed(futures):
                try:
                    if not future.result():
                        truncated = True
                except Exception:
                    truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)

    # Planning notices are already captured separately as public announcements;
    # there is no verified, comprehensive planning register to populate projects.
    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified complete public planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
