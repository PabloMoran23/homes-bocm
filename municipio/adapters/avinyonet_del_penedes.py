"""Public AOC e-TAULER reader for Avinyonet del Penedès."""
from __future__ import annotations

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=801370005"
API_ROOT = "https://tauler.seu-e.cat/api"
ENS_ID = "801370005"
PAGE_SIZE = 10
MAX_PAGES = 100
USER_AGENT = "homes-municipio-anuncios/1.0"
PLANNING_ROOT = "https://avinyonetdelpenedes-prd.diba.cat/seu-electronica/informacio-oficial/urbanisme-obra-publica-i-cartografia"
PLANNING_PAGES = (
    ("planells-franja-prevencio-incendis-provisional", "planeamiento urbanístico"),
    ("poum", "POUM"),
    ("modificacions-del-poum", "modificación del POUM"),
    ("plans-directors", "plan director"),
    ("cataleg-de-masies-i-cases-rurals", "catálogo de masías y casas rurales"),
    ("cataleg-de-camins", "catálogo de caminos"),
    ("projectes-i-obres-municipals", "proyecto municipal"),
)


class TaulerReadError(RuntimeError):
    """The official public e-TAULER endpoint could not be read completely."""


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.href = ""
        self.parts: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href") or ""
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((self.href, " ".join("".join(self.parts).split())))
            self.href = ""
            self.parts = []


def _request_json(url: str, *, timeout: float = 35) -> Any:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read(5_000_001).decode("utf-8"))


def _request_text(url: str, *, timeout: float = 35) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/xml,text/xml,*/*"})
    with urlopen(request, timeout=timeout) as response:
        return response.read(2_000_001).decode("utf-8", "replace")


def _date(value: Any) -> str | None:
    """Normalize only dates explicitly supplied by e-TAULER."""
    if not value:
        return None
    text = str(value).strip()
    if len(text) >= 10 and text[4:5] == "-" and text[7:8] == "-":
        return text[:10]
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _http_json(url: str, fetch: Callable[[str], Any] | None) -> Any:
    return fetch(url) if fetch else _request_json(url)


def _api_url(path: str, **params: Any) -> str:
    return f"{API_ROOT}/{path}?{urlencode(params)}"


def _classifications(items: Any) -> list[dict[str, Any]]:
    return [
        {key: value for key, value in item.items() if value is not None}
        for item in (items or []) if isinstance(item, dict)
    ]


def _normalize_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail = detail or {}
    ident = str(item.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not ident:
        raise ValueError("e-TAULER record lacks id_edicte")
    title = str(detail.get("titol") or item.get("titol") or "").strip()
    publication = _date(detail.get("data_publicacio") or item.get("data_publicacio"))
    removal = _date(detail.get("data_retirada") or item.get("data_retirada"))
    classifications = _classifications(detail.get("classificacions") or item.get("classificacions"))
    categories = [
        "/".join(str(c.get(k, "")).strip() for k in ("concepte", "categoria", "subcategoria") if c.get(k))
        for c in classifications
    ]
    files = []
    for d in detail.get("documents") or []:
        uuid = d.get("uuidEdicte")
        if uuid:
            files.append({
                "document_id": uuid,
                "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
                "tipo": "documento",
            })
        uuid_d = d.get("uuidDiligencia")
        if uuid_d:
            files.append({
                "document_id": uuid_d,
                "url": f"{API_ROOT}/documents/{uuid_d}/info?ens={ENS_ID}",
                "tipo": "diligencia",
            })
    for attachment in detail.get("adjunts") or []:
        if isinstance(attachment, dict):
            files.append({k: v for k, v in attachment.items() if v is not None})
    return {
        "id": f"aoc-etauler-avinyonet-{ident}",
        "fuente": "aoc-etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": ident,
        "url": f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={ident}",
        "url_api": _api_url(f"edictes/{ident}", ens=ENS_ID, locale="ca"),
        "titulo": title,
        "descripcion": detail.get("descripcio") or item.get("descripcio") or None,
        "fecha_publicacion": publication,
        "fecha_fin": removal,
        "expediente": detail.get("expedient") or detail.get("numero_expedient") or None,
        "categoria": categories,
        "clasificaciones_originales": classifications,
        "procedimiento": None,
        "estado_publicacion": (detail.get("tags") or item.get("tags") or []),
        "referencias": detail.get("referencies") or [],
        "adjuntos": files,
        "url_evidencia": f"{API_ROOT}/edictes/{ident}/evidencia?ens={ENS_ID}",
    }


def parse_notice_pages(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Parse list responses deterministically; exported for fixture tests."""
    notices: dict[str, dict[str, Any]] = {}
    for page in pages:
        for item in page.get("edictes", []):
            if not isinstance(item, dict):
                continue
            notice = _normalize_notice(item)
            # The service includes a NO_VISIBLE tombstone in this municipality's
            # archive response. It is not a public notice and has no public page.
            if "NO_VISIBLE" in (item.get("tags") or []):
                continue
            notices.setdefault(notice["id"], notice)
    return list(notices.values())


@dataclass
class _Page:
    data: dict[str, Any]
    url: str


def read_anuncios(
    board_url: str = BOARD_URL,
    *,
    fetch: Callable[[str], Any] | None = None,
    delay_s: float = 0.0,
    max_pages: int = MAX_PAGES,
    evidence_dir: Path | None = None,
) -> BoardResult:
    """Read every current and archived page exposed by the official e-TAULER API."""
    pages: list[_Page] = []
    truncated = False
    page_number = 0
    expected_pages: int | None = None
    while page_number < max_pages:
        url = _api_url("edictes", ens=ENS_ID, locale="ca", page=page_number, size=PAGE_SIZE)
        try:
            data = _http_json(url, fetch)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            if page_number == 0:
                raise TaulerReadError(f"official e-TAULER page {page_number} failed: {exc}") from exc
            truncated = True
            break
        if not isinstance(data, dict) or not isinstance(data.get("edictes"), list):
            if page_number == 0:
                raise TaulerReadError("official e-TAULER response is not a notice list")
            truncated = True
            break
        pages.append(_Page(data, url))
        if expected_pages is None:
            expected_pages = int(data.get("totalPages") or 0)
            if expected_pages < 1 and data.get("totalEdictes") == 0:
                expected_pages = 1
        if page_number + 1 >= expected_pages:
            break
        page_number += 1
        if delay_s:
            time.sleep(delay_s)
    else:
        truncated = True
    if expected_pages is not None and len(pages) < expected_pages:
        truncated = True

    notices: dict[str, dict[str, Any]] = {}
    detail_errors = 0
    details_evidence: dict[str, dict[str, Any]] = {}
    all_items = [item for page in pages for item in page.data["edictes"]
                 if isinstance(item, dict) and "NO_VISIBLE" not in (item.get("tags") or [])]

    def read_detail(item: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], str | None, str | None]:
        ident = str(item.get("id_edicte") or "").strip()
        if not ident:
            return _normalize_notice(item), {}, None, "notice has no id_edicte"
        try:
            detail = _http_json(_api_url(f"edictes/{ident}", ens=ENS_ID, locale="ca"), fetch)
            if not isinstance(detail, dict):
                raise ValueError("detail is not an object")
            record = _normalize_notice(item, detail)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
            return _normalize_notice(item), {}, None, str(exc)[:240]
        if fetch is not None:
            return record, detail, None, None
        try:
            evidence_xml = _request_text(record["url_evidencia"])
            root = ElementTree.fromstring(evidence_xml)
            evidence_fields = {
                el.get("nom"): (el.text or "").strip()
                for el in root.iter() if el.tag.rsplit("}", 1)[-1] == "Parametre"
            }
            if evidence_fields.get("EXPEDIENT"):
                record["expediente"] = evidence_fields["EXPEDIENT"]
            if evidence_fields.get("FITXER"):
                record["archivo"] = evidence_fields["FITXER"]
            return record, {**detail, "evidence_xml": evidence_xml}, None, None
        except (HTTPError, URLError, TimeoutError, OSError, ElementTree.ParseError) as exc:
            return record, detail, str(exc)[:240], None

    if fetch is None:
        # Preserve source order with executor.map while avoiding a long serial
        # crawl of the archive's per-notice detail and evidence endpoints.
        with ThreadPoolExecutor(max_workers=10) as pool:
            details = list(pool.map(read_detail, all_items))
    else:
        details = [read_detail(item) for item in all_items]
    for (record, detail, evidence_error, detail_error) in details:
        ident = record["documento_id"]
        if detail:
            details_evidence[ident] = detail
            if "evidence_xml" in detail:
                details_evidence[f"{ident}-evidence"] = {"xml": detail.pop("evidence_xml")}
        if evidence_error:
            detail_errors += 1
            truncated = True
            record["evidencia_error"] = evidence_error
        if detail_error:
            detail_errors += 1
            truncated = True
            record["detalle_error"] = detail_error
        notices.setdefault(record["id"], record)

    if evidence_dir:
        evidence_dir.mkdir(parents=True, exist_ok=True)
        for i, page in enumerate(pages):
            (evidence_dir / f"avinyonet-etauler-page-{i:03}.json").write_text(
                json.dumps(page.data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        (evidence_dir / "avinyonet-etauler-details.json").write_text(
            json.dumps(details_evidence, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (evidence_dir / "avinyonet-etauler-capture.json").write_text(
            json.dumps({"board_url": board_url, "pages_visited": len(pages),
                        "expected_pages": expected_pages, "detail_errors": detail_errors,
                        "rows": len(notices), "truncated": truncated}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=max(0, len(pages) - 1), truncated=truncated)


class AvinyonetDelPenedesAdapter(AyuntamientoAdapter):
    @staticmethod
    def parse_planning_page(page_url: str, body: str, kind: str) -> list[dict[str, Any]]:
        parsed = _Links()
        parsed.feed(body)
        records: dict[str, dict[str, Any]] = {}
        for href, title in parsed.links:
            target = urljoin(page_url, href)
            p = urlparse(target)
            if p.scheme != "https" or p.hostname not in {"avinyonetdelpenedes-prd.diba.cat", "www.avinyonet.org"}:
                continue
            if not (p.path.lower().endswith((".pdf", ".doc", ".docx")) or "/media/repository/" in p.path.lower()):
                continue
            if not title:
                title = p.path.rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("_", " ")
            canonical = target.split("#", 1)[0]
            ident = "avinyonet-plan-" + hashlib.sha256(canonical.encode()).hexdigest()[:20]
            records.setdefault(ident, {
                "id": ident, "municipio": "Avinyonet del Penedès", "codigo_ine": "08013",
                "titulo": title, "tipo": kind, "fase": None, "fecha": None,
                "fecha_publicacion": None, "url": page_url, "url_documento": canonical,
                "source": "ayuntamiento", "origen": "inventario_municipal_planeamiento",
                "lat": None, "lon": None, "geometry": None,
                "publication_ready": False, "geometry_status": "No se publica geometría verificable junto al documento.",
            })
        return list(records.values())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows: dict[str, dict[str, Any]] = {}
        pages_visited = []
        for slug, kind in PLANNING_PAGES:
            page_url = f"{PLANNING_ROOT}/{slug}"
            request = Request(page_url, headers={"User-Agent": USER_AGENT})
            with urlopen(request, timeout=35) as response:
                if urlparse(response.url).hostname != "avinyonetdelpenedes-prd.diba.cat":
                    raise ValueError(f"Unexpected planning source redirect: {response.url}")
                body = response.read(2_000_001).decode("utf-8", "replace")
            for record in self.parse_planning_page(response.url, body, kind):
                rows.setdefault(record["id"], record)
            pages_visited.append(page_url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "pages_visited": pages_visited,
                "coverage": "municipal_official_planning_document_inventory", "publication_ready": False}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        evidence = self.config.get("evidence_dir")
        return read_anuncios(board_url, delay_s=float(self.config.get("request_delay_s") or 0.15),
                             evidence_dir=Path(evidence) if evidence else None)
