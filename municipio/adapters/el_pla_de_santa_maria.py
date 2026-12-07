"""Public AOC e-TAULER capture for El Pla de Santa Maria."""
from __future__ import annotations

import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE = "43108"
ENS = "4310800000"
BASE = "https://tauler.seu-e.cat"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        match = _DMY.fullmatch(text)
        if not match:
            return None
        try:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            return None


def _request_text(request: urllib.request.Request, timeout: float = 30) -> str:
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("AOC e-TAULER response exceeds 2 MB")
        return raw.decode(response.headers.get_content_charset() or "utf-8")


class ElPlaDeSantaMariaAdapter(AyuntamientoAdapter):
    """Reads active and archived notices from the municipality's AOC e-TAULER."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://seu-e.cat/ca/web/pladesantamaria")

    @staticmethod
    def _parse_expedient(xml_text: str) -> dict[str, str]:
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError:
            return {}
        values = {}
        for node in root.iter():
            if node.tag.endswith("Parametre"):
                name = node.attrib.get("nom", "")
                value = (node.text or "").strip()
                if name in {"EXPEDIENT", "FITXER", "FITXER-RESUM"} and value:
                    values[name] = value
        return values

    @staticmethod
    def _normalize(detail: dict[str, Any], board_url: str, evidence_xml: str = "") -> dict[str, Any]:
        eid = str(detail.get("id_edicte") or "").strip()
        if not eid:
            raise ValueError("AOC e-TAULER notice is missing id_edicte")
        classifications = detail.get("classificacions") or []
        evidence = ElPlaDeSantaMariaAdapter._parse_expedient(evidence_xml)
        documents = []
        for group, records in (("documento", detail.get("documents") or []),
                               ("adjunto", detail.get("adjunts") or []),
                               ("referencia", detail.get("referencies") or [])):
            for record in records:
                if not isinstance(record, dict):
                    continue
                uid = record.get("uuidEdicte") or record.get("uuid")
                if not uid and not record.get("url"):
                    continue
                link = record.get("url")
                if not link and uid:
                    link = f"{BASE}/api/documents/{uid}/info?ens={ENS}"
                documents.append({
                    "tipo": group,
                    "url": link,
                    "titulo": record.get("descripcio") or record.get("nom") or group,
                    "uuid": uid,
                    "uuid_diligencia": record.get("uuidDiligencia"),
                })
                diligence = record.get("uuidDiligencia")
                if diligence:
                    documents.append({
                        "tipo": "diligencia",
                        "url": f"{BASE}/api/documents/{diligence}/info?ens={ENS}",
                        "titulo": "Diligencia de publicación",
                        "uuid": diligence,
                    })
        main_source = f"{BASE}/detall?idEns={ENS}&idEdicte={eid}"
        return {
            "id": f"aoc-etau-{ENS}-{eid}",
            "fuente": "aoc_etaule",
            "codigo_ens": ENS,
            "documento_id": eid,
            "url": main_source,
            "fuente_url": board_url,
            "url_evidencia": f"{BASE}/api/edictes/{eid}/evidencia?ens={ENS}",
            "titulo": str(detail.get("titol") or "").strip(),
            "descripcion": detail.get("descripcio") or "",
            "fecha_publicacion": _iso(detail.get("data_publicacio")),
            "fecha_fin": _iso(detail.get("data_retirada")),
            "expediente": evidence.get("EXPEDIENT"),
            "categoria": "; ".join(
                ": ".join(str(c.get(k) or "") for k in ("concepte", "categoria", "subcategoria") if c.get(k))
                for c in classifications if isinstance(c, dict)
            ),
            "clasificaciones_originales": classifications,
            "procedimiento": None,
            "adjuntos": documents,
            "nombre_archivo": evidence.get("FITXER"),
            "archivo_resumen": evidence.get("FITXER-RESUM"),
            "estado_origen": detail.get("tags") or [],
        }

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[urllib.request.Request], str] | None = None,
        page_size: int = 25,
    ) -> BoardResult:
        """Fetch every page with state 0 (active + historic), then notice details."""
        parsed = urlparse(board_url)
        ens_values = parse_qs(parsed.query).get("idEns") or parse_qs(parsed.query).get("idens")
        ens = ens_values[0] if ens_values else ENS
        if ens != ENS or parsed.scheme not in {"https", "http"}:
            raise ValueError(f"Unexpected AOC e-TAULER board URL: {board_url}")
        base = f"{parsed.scheme}://{parsed.netloc}"
        fetcher = fetch or _request_text
        page = 0
        clicks = 0
        truncated = False
        records: list[dict[str, Any]] = []
        total_pages: int | None = None
        expected_total: int | None = None
        while total_pages is None or page < total_pages:
            query = urlencode({"page": page, "size": page_size, "sort": "dataPublicacioEfectiva,desc",
                               "ens": ens, "locale": "ca"})
            request = urllib.request.Request(
                f"{base}/api/edictes?{query}",
                data=b'{"state":0}',
                headers={"User-Agent": "homes-municipio-el-pla-de-santa-maria/1.0",
                         "Accept": "application/json", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                response = json.loads(fetcher(request))
            except Exception:
                if page == 0:
                    raise
                truncated = True
                break
            if not isinstance(response, dict) or not isinstance(response.get("edictes"), list):
                if page == 0:
                    raise ValueError("AOC e-TAULER returned an invalid notice list")
                truncated = True
                break
            if total_pages is None:
                total_pages = int(response.get("totalPages") or 0)
                expected_total = int(response.get("totalEdictes") or 0)
                if total_pages == 0 and int(response.get("totalEdictes") or 0) > 0:
                    raise ValueError("AOC e-TAULER did not report pagination metadata")
            records.extend(response["edictes"])
            clicks += 1
            page += 1
            if page > 10000:
                truncated = True
                break

        notices: list[dict[str, Any]] = []
        seen: set[str] = set()
        def capture_notice(summary: dict[str, Any]) -> tuple[dict[str, Any] | None, bool]:
            eid = str(summary.get("id_edicte") or "")
            if not eid:
                return None, True
            detail_url = f"{base}/api/edictes/{eid}?ens={ens}&locale=ca"
            evidence_url = f"{base}/api/edictes/{eid}/evidencia?ens={ens}"
            try:
                detail = json.loads(fetcher(urllib.request.Request(detail_url, headers={"User-Agent": "homes-municipio-el-pla-de-santa-maria/1.0"})))
                evidence = ""
                failed = False
                try:
                    evidence = fetcher(urllib.request.Request(evidence_url, headers={"User-Agent": "homes-municipio-el-pla-de-santa-maria/1.0"}))
                except Exception:
                    failed = True
                return self._normalize(detail, board_url, evidence), failed
            except Exception:
                # Preserve the list record if its detail page is temporarily unavailable.
                fallback = {**summary, "data_publicacio": summary.get("data_publicacio"),
                            "data_retirada": summary.get("data_retirada"), "documents": []}
                try:
                    evidence = ""
                    try:
                        evidence = fetcher(urllib.request.Request(evidence_url, headers={"User-Agent": "homes-municipio-el-pla-de-santa-maria/1.0"}))
                    except Exception:
                        pass
                    return self._normalize(fallback, board_url, evidence), True
                except ValueError:
                    return None, True

        unique_records = []
        for summary in records:
            eid = str(summary.get("id_edicte") or "")
            if eid and eid not in seen:
                seen.add(eid)
                unique_records.append(summary)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for notice, failed in pool.map(capture_notice, unique_records):
                if notice is not None:
                    notices.append(notice)
                truncated = truncated or failed
        # A page response changing the reported count mid-read is a partial capture.
        if expected_total is not None and len(seen) < expected_total:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=notices, clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un feed municipal fiable de proyectos urbanísticos."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias municipales."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
