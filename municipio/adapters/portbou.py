"""Public AOC e-TAULER adapter for Portbou (active notices and archive)."""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1713870005"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API_ROOT = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 25
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            from datetime import date
            return date.fromisoformat(text).isoformat()
    except ValueError:
        return None
    match = _DMY.fullmatch(text)
    if match:
        from datetime import date
        day, month, year = (int(part) for part in match.groups())
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    return None


def parse_list_page(payload: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
    """Validate and expose one unfiltered page from the public e-TAULER API."""
    total = payload.get("totalEdictes")
    rows = payload.get("edictes")
    if not isinstance(total, int) or total < 0 or not isinstance(rows, list):
        raise ValueError("Invalid e-TAULER list response")
    if any(not isinstance(row, dict) or not row.get("id_edicte") or not row.get("titol") for row in rows):
        raise ValueError("Invalid e-TAULER notice row")
    return total, rows


def _first_classification(detail: dict[str, Any], concept: str) -> dict[str, Any] | None:
    return next((row for row in detail.get("classificacions", [])
                 if row.get("concepte") == concept), None)


def parse_notice(row: dict[str, Any], detail: dict[str, Any], expediente: str | None = None,
                 archivo: str | None = None) -> dict[str, Any]:
    """Map the original published metadata without classifying the notice."""
    notice_id = str(row["id_edicte"])
    classifications = detail.get("classificacions") or row.get("classificacions") or []
    matter = next((c for c in classifications if c.get("concepte") == "Matèries"), None)
    procedure = next((c for c in classifications if c.get("concepte") == "Tipus de Document"), None)
    documents = detail.get("documents") or []
    attachments = detail.get("adjunts") or []
    document_links = []
    for doc in documents:
        for key in ("uuidEdicte", "uuidDiligencia"):
            uuid = doc.get(key)
            if uuid:
                document_links.append({
                    "tipo": key,
                    "url": f"{API_ROOT}/documents/{urllib.parse.quote(str(uuid), safe='')}/info?ens={ENS_ID}",
                })
    for attachment in attachments:
        uuid = attachment.get("uuidDocument") or attachment.get("uuid")
        if uuid:
            document_links.append({
                "tipo": "adjunto",
                "url": f"{API_ROOT}/documents/{urllib.parse.quote(str(uuid), safe='')}/info?ens={ENS_ID}",
            })
    public_detail = f"https://tauler.seu-e.cat/detall/{urllib.parse.quote(notice_id, safe='_')}?idEns={ENS_ID}"
    return {
        "id": f"etauler-{notice_id}",
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": public_detail,
        "source_url": f"{API_ROOT}/edictes/{urllib.parse.quote(notice_id, safe='_')}?ens={ENS_ID}&locale=ca",
        "titulo": str(detail.get("titol") or row["titol"]),
        "descripcion": detail.get("descripcio") or row.get("descripcio"),
        "fecha_publicacion": _iso(row.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(row.get("data_retirada") or detail.get("data_retirada")),
        "expediente": expediente,
        "archivo": archivo,
        "categoria": matter.get("categoria") if matter else None,
        "subcategoria": matter.get("subcategoria") if matter else None,
        "procedimiento": procedure.get("categoria") if procedure else None,
        "procedimiento_detalle": procedure.get("subcategoria") if procedure else None,
        "clasificaciones_originales": classifications,
        "estado_original": row.get("tags") or detail.get("tags") or [],
        "documentos": document_links,
        "referencias": detail.get("referencies") or [],
        "esmena": detail.get("esmena"),
        "esmenat": detail.get("esmenat"),
    }


def _request_json(url: str, timeout: float) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-portbou/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode(response.headers.get_content_charset() or "utf-8"))


def _evidence_fields(xml_text: str) -> tuple[str | None, str | None]:
    root = ET.fromstring(xml_text)
    values = {node.attrib.get("nom"): node.text for node in root.iter() if node.tag.endswith("Parametre")}
    # AOC uses the Catalan spelling EXPEDIENT in the signed XML.
    return values.get("EXPEDIENT") or values.get("EXPEDIENTE") or None, values.get("FITXER") or None


class PortbouAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://seu-e.cat/ca/web/portbou")

    def read_anuncios(self, board_url: str, *, fetch_json: Callable[[str], dict[str, Any]] | None = None,
                      fetch_text: Callable[[str], str] | None = None) -> BoardResult:
        """Return the unfiltered union in the dedicated AOC e-TAULER archive."""
        parsed = urllib.parse.urlparse(board_url)
        if parsed.scheme != "https" or parsed.hostname not in {"tauler.seu-e.cat", "tauler.seu.cat"}:
            raise ValueError("Unexpected Portbou e-TAULER host")
        query = urllib.parse.parse_qs(parsed.query)
        if query.get("idEns", [ENS_ID])[0] != ENS_ID:
            raise ValueError("e-TAULER URL is not the Portbou board")
        timeout = float(self.config.get("request_timeout_s") or 30)
        get_json = fetch_json or (lambda url: _request_json(url, timeout))
        evidence_dir = self.config.get("evidence_dir")
        evidence_path = Path(evidence_dir) if evidence_dir else None
        if evidence_path:
            (evidence_path / "etauler_pages").mkdir(parents=True, exist_ok=True)
            (evidence_path / "etauler_details.jsonl").write_text("", encoding="utf-8")
            (evidence_path / "etauler_evidencias.jsonl").write_text("", encoding="utf-8")

        page = 0
        total: int | None = None
        rows_by_id: dict[str, dict[str, Any]] = {}
        # The municipal CMS also exposes a separate public notice page. Its host
        # refused direct requests during discovery, so this source-level gap is
        # retained even when every e-TAULER page is read successfully.
        truncated = True
        visited: set[int] = set()
        while True:
            if page in visited:
                truncated = True
                break
            visited.add(page)
            params = urllib.parse.urlencode({
                "ens": ENS_ID, "locale": "ca", "page": page, "size": PAGE_SIZE,
                "sort": "dataPublicacioEfectiva,desc",
            })
            try:
                payload = get_json(f"{API_ROOT}/edictes?{params}")
                page_total, page_rows = parse_list_page(payload)
            except Exception:
                truncated = True
                break
            if total is None:
                total = page_total
            elif total != page_total:
                truncated = True
                total = max(total, page_total)
            if evidence_path:
                (evidence_path / "etauler_pages" / f"page-{page:03d}.json").write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            for row in page_rows:
                rows_by_id.setdefault(str(row["id_edicte"]), row)
            if len(rows_by_id) >= total:
                break
            if not page_rows:
                truncated = True
                break
            page += 1
        if total is None:
            raise RuntimeError("Portbou e-TAULER list could not be read")

        def capture_one(item: tuple[str, dict[str, Any]]) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str | None, str | None, bool, bool]:
            notice_id, row = item
            detail_url = f"{API_ROOT}/edictes/{urllib.parse.quote(notice_id, safe='_')}?ens={ENS_ID}&locale=ca"
            try:
                detail = get_json(detail_url)
            except Exception:
                return None, None, None, None, True, False
            evidence_url = f"{API_ROOT}/edictes/{urllib.parse.quote(notice_id, safe='_')}/evidencia?ens={ENS_ID}"
            try:
                # The signed public evidence supplies the file and expediente identifiers.
                xml_text = (fetch_text or (lambda url: _request_text(url, timeout)))(evidence_url)
                expediente, archivo = _evidence_fields(xml_text)
                return row, detail, xml_text, "\0".join((expediente or "", archivo or "")), False, False
            except Exception:
                return row, detail, None, None, False, True

        # AOC returns hundreds of archive entries. Bounded parallel public reads
        # keep a full capture practical without changing output order.
        with ThreadPoolExecutor(max_workers=12) as pool:
            captured = list(pool.map(capture_one, rows_by_id.items()))
        records: list[dict[str, Any]] = []
        if evidence_path:
            with (evidence_path / "etauler_details.jsonl").open("a", encoding="utf-8") as details_path, \
                 (evidence_path / "etauler_evidencias.jsonl").open("a", encoding="utf-8") as evidences_path:
                for (notice_id, _), result in zip(rows_by_id.items(), captured):
                    row, detail, xml_text, file_fields, detail_failed, evidence_failed = result
                    if detail_failed:
                        truncated = True
                        continue
                    details_path.write(json.dumps({"id_edicte": notice_id, "response": detail}, ensure_ascii=False) + "\n")
                    if evidence_failed:
                        truncated = True
                    elif xml_text is not None:
                        evidences_path.write(json.dumps({"id_edicte": notice_id,
                            "url": f"{API_ROOT}/edictes/{urllib.parse.quote(notice_id, safe='_')}/evidencia?ens={ENS_ID}",
                            "xml": xml_text}, ensure_ascii=False) + "\n")
                    expediente, archivo = (file_fields or "\0").split("\0", 1)
                    records.append(parse_notice(row, detail, expediente or None, archivo or None))
        else:
            for (notice_id, _), result in zip(rows_by_id.items(), captured):
                row, detail, xml_text, file_fields, detail_failed, evidence_failed = result
                if detail_failed:
                    truncated = True
                    continue
                if evidence_failed:
                    truncated = True
                expediente, archivo = (file_fields or "\0").split("\0", 1)
                records.append(parse_notice(row, detail, expediente or None, archivo or None))
        if len(rows_by_id) != total or len(records) != len(rows_by_id):
            truncated = True
        return BoardResult(board_url=BOARD_URL, anuncios=records, clicks=max(0, len(visited) - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)


def _request_text(url: str, timeout: float) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-portbou/1.0", "Accept": "application/xml,text/xml"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode(response.headers.get_content_charset() or "utf-8")
