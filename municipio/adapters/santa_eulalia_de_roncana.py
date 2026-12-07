"""Public reader for Santa Eulàlia de Ronçana's official e-TAULER."""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "824820002"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=824820002"
API_ROOT = "https://tauler.seu-e.cat/api"
MUNICIPAL_POUM_URL = "https://www.ser.cat/ajuntament/informacio-oficial/planejament-urbanistic/poum.html"
PLANNING_PUBLICATION_DATE = "2015-09-17"
USER_AGENT = "homes-municipio-santa-eulalia-de-roncana/1.0"


def _json_request(url: str, *, timeout: float = 35) -> dict[str, Any]:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as response:
        value = json.loads(response.read().decode(response.headers.get_content_charset() or "utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Unexpected e-TAULER JSON at {url}")
    return value


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _text_request(url: str, *, timeout: float = 35) -> str:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/xml,text/xml"})
    with urlopen(req, timeout=timeout) as response:
        return response.read().decode(response.headers.get_content_charset() or "utf-8")


def parse_evidence(xml: str) -> dict[str, str]:
    """Extract evidence identifiers explicitly printed by the signed certificate."""
    root = ElementTree.fromstring(xml)
    values = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] == "Parametre" and node.get("nom"):
            values[node.attrib["nom"].upper()] = (node.text or "").strip()
    return values


def parse_notice(record: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one official API item without translating its original labels."""
    detail = detail or {}
    notice_id = str(record.get("id_edicte") or detail.get("id_edicte") or "")
    if not notice_id:
        raise ValueError("e-TAULER notice missing id_edicte")
    url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={notice_id}"
    labels = detail.get("classificacions") or record.get("classificacions") or []
    categories = [
        {k: item.get(k) for k in ("concepte", "categoria", "subcategoria", "tipus") if item.get(k) is not None}
        for item in labels if isinstance(item, dict)
    ]
    docs = []
    for group in (detail.get("documents") or [], detail.get("adjunts") or []):
        for doc in group:
            if not isinstance(doc, dict):
                continue
            doc_id = doc.get("uuidEdicte") or doc.get("uuidDocument") or doc.get("uuid")
            if doc_id:
                docs.append({
                    "id": str(doc_id),
                    "url": f"{API_ROOT}/documents/{doc_id}/info?ens={ENS_ID}",
                    "diligencia_id": doc.get("uuidDiligencia"),
                })
    refs = detail.get("referencias") or []
    return {
        "id": f"etauler-{ENS_ID}-{notice_id}",
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": url,
        "url_fuente": BOARD_URL,
        "titulo": detail.get("titol") or record.get("titol") or "",
        "descripcion": detail.get("descripcio") or record.get("descripcio"),
        "fecha_publicacion": _iso(detail.get("data_publicacio") or record.get("data_publicacio")),
        "fecha_fin": _iso(detail.get("data_retirada") or record.get("data_retirada")),
        "categoria": categories,
        "procedimiento": detail.get("procediment") or detail.get("procedimiento") or record.get("procediment") or record.get("procedimiento"),
        "estado_original": detail.get("tags") or record.get("tags") or [],
        "referencias": refs,
        "adjuntos": docs,
        "expediente": None,
        "evidencia_url": f"{API_ROOT}/edictes/{notice_id}/evidencia?ens={ENS_ID}",
        "fichero": None,
    }


class SantaEulaliaDeRoncanaAdapter(AyuntamientoAdapter):
    """Captures the whole official e-TAULER list and its public archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ser.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlsplit(board_url).hostname != "tauler.seu-e.cat":
            raise ValueError(f"Unexpected official board URL: {board_url}")
        ens_id = str(self.config.get("board_id") or ENS_ID)
        if ens_id != ENS_ID:
            raise ValueError(f"Unexpected e-TAULER entity: {ens_id}")
        page_size = 100
        pages: list[dict[str, Any]] = []
        records: list[dict[str, Any]] = []
        page = 0
        total_pages = 1
        truncated = False
        while page < total_pages:
            query = urlencode({"ens": ens_id, "locale": "ca", "page": page, "size": page_size,
                               "sort": "dataPublicacioEfectiva,desc"})
            try:
                data = _json_request(f"{API_ROOT}/edictes?{query}")
            except Exception:
                truncated = True
                break
            batch = data.get("edictes")
            if not isinstance(batch, list) or not isinstance(data.get("totalPages"), int):
                truncated = True
                break
            pages.append(data)
            records.extend(x for x in batch if isinstance(x, dict))
            total_pages = data["totalPages"]
            if page >= total_pages or (not batch and page + 1 < total_pages):
                truncated = True
                break
            page += 1

        details: dict[str, dict[str, Any]] = {}
        evidences: dict[str, dict[str, str]] = {}
        def get_detail(rec: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, str]]:
            doc_id = str(rec["id_edicte"])
            query = urlencode({"ens": ens_id, "locale": "ca"})
            detail_url = f"{API_ROOT}/edictes/{doc_id}?{query}"
            last_error = None
            for attempt in range(3):
                try:
                    detail = _json_request(detail_url)
                    break
                except Exception as exc:
                    last_error = exc
                    if attempt == 2:
                        raise
                    time.sleep(0.5 * (attempt + 1))
            else:  # pragma: no cover - guarded by the final raise above
                raise last_error  # type: ignore[misc]
            try:
                evidence = parse_evidence(_text_request(f"{API_ROOT}/edictes/{doc_id}/evidencia?ens={ens_id}"))
            except Exception:
                # The notice and its detail remain captured; certificate metadata
                # can be absent while the document endpoint is still available.
                evidence = {}
            return doc_id, detail, evidence
        with ThreadPoolExecutor(max_workers=10) as pool:
            futures = {pool.submit(get_detail, r): str(r.get("id_edicte", "")) for r in records if r.get("id_edicte")}
            for future in as_completed(futures):
                try:
                    key, value, evidence = future.result()
                    details[key] = value
                    evidences[key] = evidence
                except Exception:
                    truncated = True
        notices = [parse_notice(r, details.get(str(r.get("id_edicte")))) for r in records]
        for notice in notices:
            evidence = evidences.get(notice["documento_id"], {})
            notice["expediente"] = evidence.get("EXPEDIENT") or None
            notice["fichero"] = evidence.get("FITXER") or None
        # A duplicate across pages is a pagination anomaly; retain one stable row and mark the gap.
        unique: dict[str, dict[str, Any]] = {}
        for notice in notices:
            if notice["id"] in unique:
                truncated = True
            unique.setdefault(notice["id"], notice)
        expected = pages[0].get("totalEdictes") if pages else None
        if expected is not None and len(unique) != expected:
            truncated = True
        self._save_evidence(board_url, pages, details, evidences)
        return BoardResult(board_url=board_url, anuncios=list(unique.values()), clicks=max(0, len(pages) - 1), truncated=truncated)

    def _save_evidence(self, board_url: str, pages: list[dict[str, Any]], details: dict[str, dict[str, Any]], evidences: dict[str, dict[str, str]]) -> None:
        evidence = self.config.get("evidence_dir")
        if not evidence:
            return
        root = Path(str(evidence))
        if not root.is_absolute():
            root = Path(__file__).resolve().parents[2] / root
        root.mkdir(parents=True, exist_ok=True)
        (root / "etauler-pages.json").write_text(json.dumps({"board_url": board_url, "pages": pages}, ensure_ascii=False, indent=2), encoding="utf-8")
        with (root / "etauler-details.jsonl").open("w", encoding="utf-8") as f:
            for key in sorted(details, key=lambda x: int(x)):
                f.write(json.dumps({"id_edicte": key, "detalle": details[key], "evidencia": evidences.get(key, {})}, ensure_ascii=False) + "\n")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipal POUM page gives its official publication date and points to RPUC.
        row = {
            "id": "ser-poum-08248",
            "municipio": "Santa Eulàlia de Ronçana", "codigo_ine": "08248",
            "titulo": "Pla d'ordenació urbanística municipal (POUM)", "tipo": "POUM",
            "fase": "aprobación definitiva", "fecha": None,
            "fecha_publicacion": PLANNING_PUBLICATION_DATE,
            "url": MUNICIPAL_POUM_URL,
            "url_documento": "https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/",
            "source": "ayuntamiento", "origen": "planejament_municipal",
            "descripcion": "POUM aprobado definitivamente y publicado en el DOGC núm. 6958 el 17/09/2015; documentación de planeamiento en el RPUC.",
            "lat": None, "lon": None, "geometry": None, "publication_ready": False,
            "geometry_status": "No se ha verificado geometría de proyectos en las fuentes consultadas.",
        }
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
