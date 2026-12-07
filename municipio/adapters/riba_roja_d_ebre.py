"""Readers for Riba-roja d'Ebre's official e-TAULER and RPUC records."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=4312510007"
ENS_ID = "4312510007"
BOARD_API = "https://tauler.seu-e.cat/api"
PLANNING_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
PLANNING_SEARCH_URL = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/llistatResultats"
USER_AGENT = "homes-municipio-riba-roja-d-ebre/1.0"
PAGE_SIZE = 25
MAX_PAGES = 100


def _iso_dmy(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if match:
        day, month, year = (int(part) for part in match.groups())
        try:
            from datetime import date
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    return None


def _evidence_params(xml_text: str) -> dict[str, str]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return {}
    return {
        node.attrib["nom"]: (node.text or "").strip()
        for node in root.iter()
        if node.tag.rsplit("}", 1)[-1] == "Parametre" and "nom" in node.attrib
    }


class RibaRojaDEbreAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the complete e-TAULER listing and current RPUC planning inventory."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://seu-e.cat/ca/web/riba-rojadebre")

    def _json_request(self, url: str, payload: dict[str, Any] | None = None) -> Any:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers)
        with urllib.request.urlopen(request, timeout=40) as response:
            if response.status != 200:
                raise OSError(f"HTTP {response.status} for {url}")
            return json.loads(response.read(4_000_000).decode("utf-8"))

    @staticmethod
    def _detail_url(edicte_id: str) -> str:
        return f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={urllib.parse.quote(edicte_id)}"

    def _parse_notice(self, item: dict[str, Any], detail: dict[str, Any] | None) -> dict[str, Any]:
        detail = detail or {}
        edicte_id = str(item.get("id_edicte") or detail.get("id_edicte") or "")
        if not edicte_id:
            raise ValueError("e-TAULER notice missing id_edicte")
        categories = detail.get("classificacions") or item.get("classificacions") or []
        original_categories = [
            {key: value for key, value in entry.items() if value is not None}
            for entry in categories if isinstance(entry, dict)
        ]
        subject_categories = [
            entry.get("categoria") for entry in original_categories
            if entry.get("concepte", "").casefold() == "matèries" and entry.get("categoria")
        ]
        attachments: list[dict[str, Any]] = []
        document_ids = []
        for doc in detail.get("documents") or []:
            document_id = str(doc.get("uuidEdicte") or "")
            if not document_id:
                continue
            document_ids.append(document_id)
            info_url = f"{BOARD_API}/documents/{urllib.parse.quote(document_id)}/info?ens={ENS_ID}"
            try:
                info = self._json_request(info_url)
                attachments.append({
                    "id": document_id,
                    "url": info.get("url") or info_url,
                    "source_url": info_url,
                    "tipo": info.get("type"),
                    "tamano": info.get("size"),
                })
            except Exception:
                # The stable resolver remains useful even when its temporary URL
                # cannot be resolved during this read.
                attachments.append({"id": document_id, "url": info_url, "source_url": info_url})
        for doc in detail.get("adjunts") or []:
            if isinstance(doc, dict):
                attachments.append({key: value for key, value in doc.items() if value is not None})

        evidence_url = f"{BOARD_API}/edictes/{urllib.parse.quote(edicte_id)}/evidencia?ens={ENS_ID}"
        evidence: dict[str, str] = {}
        if detail:
            try:
                response = urllib.request.urlopen(
                    urllib.request.Request(evidence_url, headers={"User-Agent": USER_AGENT}), timeout=30
                )
                evidence = _evidence_params(response.read(1_000_000).decode("utf-8", "replace"))
            except Exception:
                pass
        publication = _iso_dmy(detail.get("data_publicacio") or item.get("data_publicacio"))
        withdrawal = _iso_dmy(detail.get("data_retirada") or item.get("data_retirada"))
        title = str(detail.get("titol") or item.get("titol") or "").strip()
        record: dict[str, Any] = {
            "id": f"etauler-{ENS_ID}-{edicte_id}",
            "fuente": "etauler_aoc",
            "sede": "tauler.seu-e.cat",
            "documento_id": edicte_id,
            "url": self._detail_url(edicte_id),
            "url_tablero": BOARD_URL,
            "titulo": title,
            "descripcion": detail.get("descripcio") or item.get("descripcio") or None,
            "fecha_publicacion": publication,
            "fecha_fin": withdrawal,
            "categoria": subject_categories[0] if subject_categories else None,
            "categorias_originales": original_categories,
            "procedimiento": None,
            "clasificacion_original": original_categories,
            "tags_originales": detail.get("tags") or item.get("tags") or [],
            "expediente": evidence.get("EXPEDIENT") or None,
            "archivo": evidence.get("FITXER") or None,
            "adjuntos": attachments,
            "documentos": document_ids,
            "evidencia_url": evidence_url,
            "referencias": detail.get("referencies") or [],
            "esmena": detail.get("esmena") or None,
            "esmenat": detail.get("esmenat") or None,
        }
        return {key: value for key, value in record.items() if value is not None}

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read active and archived notices through the public e-TAULER API."""
        if urllib.parse.urlparse(board_url).hostname not in {"tauler.seu-e.cat", "tauler.seu.cat"}:
            raise ValueError(f"Unexpected Riba-roja notice-board host: {board_url}")
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        page = 0
        total_pages: int | None = None
        while page < MAX_PAGES:
            query = urllib.parse.urlencode({
                "page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc",
                "ens": ENS_ID, "locale": "ca",
            })
            try:
                result = self._json_request(f"{BOARD_API}/edictes?{query}", {
                    "conceptes": [], "cerca": "", "destacat": None, "state": "0",
                })
            except Exception:
                truncated = True
                break
            items = result.get("edictes")
            if not isinstance(items, list):
                truncated = True
                break
            total = int(result.get("totalEdictes") or 0)
            total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
            if total == 0:
                # The public API confirms the empty result by supplying the count.
                break
            def capture_item(item: dict[str, Any]) -> tuple[dict[str, Any] | None, bool]:
                edicte_id = str(item.get("id_edicte") or "")
                if not edicte_id:
                    return None, True
                try:
                    detail = self._json_request(
                        f"{BOARD_API}/edictes/{urllib.parse.quote(edicte_id)}?ens={ENS_ID}&locale=ca"
                    )
                except Exception:
                    detail = None
                    failed = True
                else:
                    failed = False
                try:
                    row = self._parse_notice(item, detail)
                    return row, failed
                except Exception:
                    return None, True
            # Details, document links, and signed evidence are independent per
            # notice; bounded concurrency keeps a complete board practical.
            with ThreadPoolExecutor(max_workers=12) as executor:
                for row, failed in executor.map(capture_item, items):
                    truncated = truncated or failed
                    if row:
                        records.setdefault(row["id"], row)
            if page + 1 >= total_pages:
                break
            if not items:
                truncated = True
                break
            page += 1
        else:
            truncated = True
        if total_pages is not None and page + 1 < total_pages:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=page, truncated=truncated)

    @staticmethod
    def parse_planning(payload: dict[str, Any]) -> list[dict[str, Any]]:
        records: dict[str, dict[str, Any]] = {}
        for item in payload.get("llistat", []):
            municipality = str(item.get("municipi") or "").strip().casefold()
            if municipality != "riba-roja d'ebre":
                continue
            code = str(item.get("codi") or "").strip()
            if not code:
                continue
            url = f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/{urllib.parse.quote(code)}"
            pub_date = _iso_dmy(str(item.get("dataPublicacio") or "").split(" ")[0])
            approved = _iso_dmy(str(item.get("dataAprovacio") or "").split(" ")[0])
            record = {
                "id": "riba-roja-rpuc-" + hashlib.sha256(code.encode()).hexdigest()[:16],
                "municipio": "Riba-roja d'Ebre", "codigo_ine": "43125",
                "titulo": str(item.get("tema") or item.get("instrumentca") or "Instrument de planejament"),
                "tipo": item.get("instrumentca"), "fase": None,
                "fecha": None, "fecha_publicacion": pub_date, "fecha_aprob": approved,
                # The RPUC response labels this field only as "data"; retain
                # its date without assigning publication/approval semantics.
                "data_rpuc": _iso_dmy(str(item.get("data") or "").split(" ")[0]),
                "url": PLANNING_SEARCH_URL, "url_documento": url,
                "source": "ayuntamiento", "origen": "RPUC", "rpuc_id": code,
                "descripcion": item.get("tema"), "lat": None, "lon": None,
                "geometry": None, "publication_ready": False,
                "geometry_status": "RPUC inventory record; no project geometry verified",
            }
            records[code] = record
        return list(records.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        query = urllib.parse.urlencode({"municipi": "43125", "idioma": "ca", "firstRecord": 1, "rpp": 100})
        response = self._json_request(f"{PLANNING_API}?{query}")
        rows = self.parse_planning(response)
        if not rows:
            raise ValueError("RPUC did not return verifiable Riba-roja d'Ebre planning records")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_SEARCH_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
