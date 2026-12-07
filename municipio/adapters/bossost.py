"""Complete public capture of Bossòst's official e-TAULER edict board."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=2505950006"
SEU_E_PAGE = (
    "https://seu-e.cat/ca/web/bossost/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/"
    "tauler-d-edictes-i-anuncis"
)
API_ROOT = "https://tauler.seu-e.cat/api"
ENS_ID = "2505950006"
PAGE_SIZE = 10
MAX_PAGES = 100
USER_AGENT = "homes-municipio-bossost/1.0"
# A second, older municipal seat is indexed publicly but currently loops on
# redirects. Its potential notices cannot be unioned with the accessible AOC board.
LEGACY_BOARD_GAP = True


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        pass
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if match:
        try:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            return None
    return None


def _request(url: str, *, timeout: float = 30) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json, application/xml"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status}: {url}")
        body = response.read(4_000_001)
    if len(body) > 4_000_000:
        raise ValueError(f"Response exceeded 4 MB: {url}")
    return body


def _get_json(url: str) -> dict[str, Any]:
    data = json.loads(_request(url).decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Unexpected JSON object from {url}")
    return data


def _api_url(path: str, **params: Any) -> str:
    return f"{API_ROOT}{path}?{urllib.parse.urlencode(params)}"


def collect_pages(
    fetch_json: Callable[[str], dict[str, Any]], *, max_pages: int = MAX_PAGES
) -> tuple[list[dict[str, Any]], int, bool]:
    """Fetch every unfiltered e-TAULER archive page, guarding loops and caps."""
    records: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    total_pages: int | None = None
    expected_total: int | None = None
    truncated = False
    pages = 0
    for page in range(max_pages):
        url = _api_url("/edictes", page=page, ens=ENS_ID, locale="ca")
        if url in visited:
            truncated = True
            break
        visited.add(url)
        payload = fetch_json(url)
        pages += 1
        items = payload.get("edictes")
        total = payload.get("totalEdictes")
        if not isinstance(items, list) or not isinstance(total, int):
            truncated = True
            break
        total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        expected_total = total
        if not items and total:
            truncated = True
            break
        for item in items:
            if not isinstance(item, dict) or item.get("id_edicte") is None:
                truncated = True
                continue
            key = str(item["id_edicte"])
            records.setdefault(key, item)
        if page + 1 >= total_pages:
            break
    else:
        truncated = True
    if total_pages is not None and pages < total_pages:
        truncated = True
    if expected_total is not None and len(records) < expected_total and pages >= (total_pages or 0):
        # A duplicate or malformed page can make the archive appear complete.
        truncated = True
    return list(records.values()), pages, truncated


def _xml_metadata(body: bytes) -> dict[str, str]:
    """Read official signed-evidence values without interpreting document text."""
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return {}
    out: dict[str, str] = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] == "Parametre":
            key = node.attrib.get("nom", "").upper()
            value = (node.text or "").strip()
            if key and value:
                out[key] = value
    return out


def parse_notice(
    listing: dict[str, Any],
    detail: dict[str, Any] | None = None,
    evidence: dict[str, str] | None = None,
    attachments: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Normalize one unfiltered source record; category is preserved verbatim."""
    detail = detail or {}
    evidence = evidence or {}
    edict_id = str(listing.get("id_edicte") or detail.get("id_edicte") or "")
    if not edict_id:
        raise ValueError("e-TAULER record lacks id_edicte")
    title = detail.get("titol") or listing.get("titol") or ""
    description = detail.get("descripcio") or listing.get("descripcio") or None
    categories = detail.get("classificacions") or listing.get("classificacions") or []
    date_published = _iso(detail.get("data_publicacio") or listing.get("data_publicacio"))
    date_end = _iso(detail.get("data_retirada") or listing.get("data_retirada"))
    url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={urllib.parse.quote(edict_id)}"
    row: dict[str, Any] = {
        "id": f"bossost-etauler-{ENS_ID}-{edict_id}",
        "fuente": "etauler_seu_cat",
        "sede": "tauler.seu-e.cat",
        "documento_id": edict_id,
        "url": url,
        "url_tablero": BOARD_URL,
        "url_mirror_municipal": SEU_E_PAGE,
        "titulo": title,
        "descripcion": description,
        "fecha_publicacion": date_published,
        "fecha_fin": date_end,
        "expediente": evidence.get("EXPEDIENT") or None,
        "archivo_origen": evidence.get("FITXER") or None,
        "categoria": categories,
        "procedimiento": None,
        "adjuntos": attachments or [],
        "estado_origen": listing.get("tags") or detail.get("tags") or [],
        "raw": {"listado": listing, "detalle": detail, "evidencia": evidence},
    }
    published_evidence = evidence.get("DATA-PUBLICACIO")
    if not date_published and published_evidence:
        row["fecha_publicacion"] = _iso(published_evidence)
    return row


def read_board(
    *,
    fetch_json: Callable[[str], dict[str, Any]] = _get_json,
    fetch_bytes: Callable[[str], bytes] = _request,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    listing, pages, truncated = collect_pages(fetch_json, max_pages=max_pages)
    def full_record(item: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        edict_id = str(item["id_edicte"])
        detail_url = _api_url(f"/edictes/{urllib.parse.quote(edict_id)}", ens=ENS_ID, locale="ca")
        evidence_url = _api_url(f"/edictes/{urllib.parse.quote(edict_id)}/evidencia", ens=ENS_ID)
        try:
            detail = fetch_json(detail_url)
            evidence = _xml_metadata(fetch_bytes(evidence_url))
            files: list[dict[str, Any]] = []
            for document in detail.get("documents") or []:
                doc_id = document.get("uuidEdicte") if isinstance(document, dict) else None
                if not doc_id:
                    continue
                info_url = _api_url(f"/documents/{urllib.parse.quote(str(doc_id))}/info", ens=ENS_ID)
                info = fetch_json(info_url)
                if info.get("url"):
                    resolver_url = _api_url(
                        f"/documents/{urllib.parse.quote(str(doc_id))}/info", ens=ENS_ID
                    )
                    files.append({
                        "titulo": evidence.get("FITXER") or "Documento publicado",
                        "url": info["url"],
                        "url_resolver": resolver_url,
                        "tipo": info.get("type"),
                        "tamano": info.get("size"),
                        "documento_id": str(doc_id),
                    })
            for attachment in detail.get("adjunts") or []:
                if isinstance(attachment, dict) and attachment.get("url"):
                    files.append(attachment)
            return parse_notice(item, detail, evidence, files), False
        except Exception:
            # Preserve the listing item, but signal that one of the source's
            # exposed detail/evidence pages could not be fully read.
            return parse_notice(item), True

    # Detail, evidence and document metadata are independent public read-only
    # requests. Bounded concurrency keeps a full archive capture practical;
    # executor.map retains the original page order for deterministic output.
    with ThreadPoolExecutor(max_workers=8) as pool:
        captured = list(pool.map(full_record, listing))
    rows = [row for row, failed in captured]
    truncated = truncated or any(failed for _, failed in captured)
    return BoardResult(
        board_url=BOARD_URL,
        anuncios=rows,
        clicks=max(0, pages - 1),
        truncated=truncated or LEGACY_BOARD_GAP,
    )


class BossostAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://bossost.es/ajuntament/")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") not in {BOARD_URL.rstrip("/"), "https://tauler.seu-e.cat/inici.do?idEns=2505950006"}:
            raise ValueError(f"Unexpected Bossòst official board URL: {board_url}")
        return read_board()

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
