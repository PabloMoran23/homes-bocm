"""Public AOC e-TAULER reader for Cruïlles, Monells i Sant Sadurní de l'Heura."""
from __future__ import annotations

import json
import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from xml.etree import ElementTree
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1790110007"
BOARD_URL = "https://tauler.seu.cat/inici.do?idens=1790110007"
API_ROOT = "https://tauler.seu-e.cat/api"
URBANISME_URL = "https://www.cmss.cat/ca/serveis-ajuntament/urbanisme/"
PLANNING_RECORD_URL = "https://www.cmss.cat/ca/pla-parcial-urbanistic-del-sector-sup-cr3-de-cruilles/"
PLANNING_URL = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html"
_MONTHS = {
    "gener": 1, "febrer": 2, "marc": 3, "abril": 4, "maig": 5, "juny": 6,
    "juliol": 7, "agost": 8, "setembre": 9, "octubre": 10,
    "novembre": 11, "desembre": 12,
}


class _PlanningPage(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tag: str | None = None
        self.parts: list[str] = []
        self.blocks: list[tuple[str, str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        if tag in {"h1", "p", "a"}:
            self.tag, self.parts = tag, []
            self.href = dict(attrs).get("href") if tag == "a" else None

    def handle_data(self, data: str):
        if self.tag:
            self.parts.append(data)

    def handle_endtag(self, tag: str):
        if tag == self.tag:
            self.blocks.append((tag, " ".join("".join(self.parts).split()), getattr(self, "href", None)))
            self.tag = None


def parse_planning_record(page: str) -> list[dict[str, Any]]:
    """Parse the municipality's named SUP CR3 planning record and its source PDF."""
    parsed = _PlanningPage()
    parsed.feed(page)
    titles = [text for tag, text, _ in parsed.blocks if tag == "h1" and "pla parcial urbanístic del sector sup cr3" in text.lower()]
    approvals = [text for tag, text, _ in parsed.blocks if tag == "p" and "aprovat provisionalment pel ple" in text.lower()]
    documents = [(text, href) for tag, text, href in parsed.blocks if tag == "a" and "projecte pp cr3 diligenciat i signat" in text.lower()]
    if len(titles) != 1 or len(approvals) != 1 or len(documents) != 1 or not documents[0][1]:
        raise ValueError("Municipal SUP CR3 planning record changed or is incomplete")
    date_match = re.search(r"\b(\d{1,2})\s+d['’]?(\w+)\s+de\s+(\d{4})\b", approvals[0].lower())
    if not date_match or date_match.group(2) not in _MONTHS:
        raise ValueError("Municipal SUP CR3 page lacks an explicit supported approval date")
    try:
        approval_date = date(int(date_match.group(3)), _MONTHS[date_match.group(2)], int(date_match.group(1))).isoformat()
    except ValueError as exc:
        raise ValueError("Municipal SUP CR3 page has an invalid approval date") from exc
    doc_url = urljoin(PLANNING_RECORD_URL, documents[0][1])
    if urlsplit(doc_url).scheme != "https" or urlsplit(doc_url).hostname != "docs.hoobaweb.com":
        raise ValueError("Unexpected SUP CR3 planning document URL")
    record_id = hashlib.sha256(PLANNING_RECORD_URL.encode()).hexdigest()[:20]
    return [{
        "id": f"cruilles-proy-{record_id}", "municipio": "Cruïlles, Monells i Sant Sadurní de l'Heura",
        "codigo_ine": "17901", "titulo": titles[0], "tipo": "planeamiento_urbanistico",
        "fase": "aprobación provisional", "fecha": None, "fecha_aprob": approval_date,
        "url": PLANNING_RECORD_URL, "url_documento": doc_url,
        "documentos": [{"titulo": documents[0][0], "url": doc_url}],
        "source": "ayuntamiento", "origen": "planejament_municipal",
        "descripcion": approvals[0], "lat": None, "lon": None, "geometry": None,
        "publication_ready": False, "geometry_status": "No verified project geometry available from this source",
    }]


def _request_json(url: str, payload: dict[str, Any] | None = None) -> Any:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    headers = {"User-Agent": "homes-municipio-anuncios/1.0", "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    with urlopen(Request(url, data=data, headers=headers), timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))


def _request_text(url: str) -> str:
    with urlopen(Request(url, headers={"User-Agent": "homes-municipio-anuncios/1.0"}), timeout=45) as response:
        return response.read().decode("utf-8", errors="replace")


def parse_notice_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """Return source notices and the API's advertised total for a page."""
    notices = payload.get("edictes")
    if not isinstance(notices, list) or not isinstance(payload.get("totalEdictes"), int):
        raise ValueError("Invalid e-TAULER page response")
    return notices, payload["totalEdictes"]


def _as_iso(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _classification_fields(items: Any) -> tuple[str | None, str | None]:
    if not isinstance(items, list):
        return None, None
    categories = []
    procedures = []
    for item in items:
        if not isinstance(item, dict):
            continue
        concept, category, sub = (str(item.get(k) or "").strip() for k in ("concepte", "categoria", "subcategoria"))
        text = " / ".join(x for x in (category, sub) if x)
        if concept == "Matèries" and text:
            categories.append(text)
        elif text:
            procedures.append(f"{concept}: {text}" if concept else text)
    return ("; ".join(categories) or None, "; ".join(procedures) or None)


class CruillesMonellsSantSadurniAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.cmss.cat")
        self._get = (config or {}).get("get_json") or _request_json
        self._get_text = (config or {}).get("get_text") or _request_text

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read both current and historic public notices, without category filters."""
        if urlsplit(board_url).hostname not in {"tauler.seu.cat", "tauler.seu-e.cat"}:
            raise ValueError(f"Unexpected official e-TAULER host: {board_url}")
        base = f"{API_ROOT}/edictes"
        page_size = 100
        page = 0
        total: int | None = None
        seen_pages: set[tuple[str, ...]] = set()
        notices: dict[str, dict[str, Any]] = {}
        truncated = False
        while page < 1000:
            query = urlencode({"page": page, "size": page_size, "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca"})
            batch, advertised = parse_notice_page(self._get(f"{base}?{query}", {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}))
            if total is None:
                total = advertised
            elif total != advertised:
                truncated = True
            keys = tuple(str(item.get("id_edicte") or "") for item in batch)
            if not batch or keys in seen_pages:
                if len(notices) < (total or 0):
                    truncated = True
                break
            seen_pages.add(keys)
            for item in batch:
                notice_id = str(item.get("id_edicte") or "").strip()
                if notice_id:
                    notices.setdefault(notice_id, item)
            page += 1
            if len(notices) >= (total or 0):
                break
        else:
            truncated = True
        if total is None or len(notices) != total:
            truncated = True

        notices_ordered = list(notices.items())

        def fetch_detail(pair: tuple[str, dict[str, Any]]) -> tuple[str, dict[str, Any], bool]:
            notice_id, summary = pair
            try:
                detail = self._get(f"{base}/{notice_id}?{urlencode({'ens': ENS_ID, 'locale': 'ca'})}")
                return notice_id, detail, False
            except Exception:
                return notice_id, summary, True

        # Keep network latency bounded while preserving the API's deterministic order.
        with ThreadPoolExecutor(max_workers=12) as pool:
            detailed = list(pool.map(fetch_detail, notices_ordered))
        details_by_id = {notice_id: (detail, failed) for notice_id, detail, failed in detailed}

        attachment_jobs: list[tuple[str, dict[str, Any], str]] = []
        for notice_id, detail, _ in detailed:
            for attachment in detail.get("adjunts", []) if isinstance(detail.get("adjunts"), list) else []:
                if isinstance(attachment, dict) and attachment.get("uuid"):
                    attachment_url = f"{API_ROOT}/documents/{attachment['uuid']}/info?{urlencode({'ens': ENS_ID})}"
                    attachment_jobs.append((notice_id, attachment, attachment_url))

        def fetch_attachment(job: tuple[str, dict[str, Any], str]) -> tuple[str, str, dict[str, str], bool]:
            notice_id, attachment, attachment_url = job
            link = attachment_url
            failed = False
            try:
                info = self._get(attachment_url)
                link = str(info.get("url") or attachment_url)
            except Exception:
                failed = True
            return notice_id, str(attachment.get("uuid")), {
                "title": str(attachment.get("descripcio") or ""),
                "url": link,
                "document_id": str(attachment["uuid"]),
            }, failed

        with ThreadPoolExecutor(max_workers=12) as pool:
            resolved_attachments = list(pool.map(fetch_attachment, attachment_jobs))
        attachments_by_id: dict[str, list[dict[str, str]]] = {}
        for notice_id, _, attachment, failed in resolved_attachments:
            attachments_by_id.setdefault(notice_id, []).append(attachment)
            truncated = truncated or failed

        evidence_base = f"{API_ROOT}/edictes"
        def fetch_evidence(notice_id: str) -> tuple[str, str | None, str | None, bool]:
            try:
                xml = self._get_text(f"{evidence_base}/{notice_id}/evidencia?ens={ENS_ID}")
                root = ElementTree.fromstring(xml)
                values = {node.get("nom"): node.text or "" for node in root.iter() if node.tag.endswith("Parametre")}
                if not values:
                    return notice_id, None, None, True
                return notice_id, (values.get("EXPEDIENT") or values.get("EXPEDIENTE") or None), values.get("FITXER") or None, False
            except Exception:
                return notice_id, None, None, True

        with ThreadPoolExecutor(max_workers=12) as pool:
            evidence_rows = list(pool.map(fetch_evidence, [notice_id for notice_id, _ in notices_ordered]))
        evidence_by_id = {notice_id: (expediente, filename) for notice_id, expediente, filename, _ in evidence_rows}
        if any(failed for _, _, _, failed in evidence_rows):
            truncated = True

        records: list[dict[str, Any]] = []
        for notice_id, summary in notices_ordered:
            detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={notice_id}"
            detail, detail_failed = details_by_id[notice_id]
            truncated = truncated or detail_failed
            expediente, filename = evidence_by_id.get(notice_id, (None, None))
            category, procedure = _classification_fields(detail.get("classificacions", summary.get("classificacions")))
            title = str(detail.get("titol") or summary.get("titol") or "").strip()
            identity = hashlib.sha256(f"{ENS_ID}|{notice_id}".encode()).hexdigest()[:24]
            records.append({
                "id": f"aoc-etauler-{identity}",
                "fuente": "aoc_etauler",
                "sede": "tauler.seu-e.cat",
                "documento_id": notice_id,
                "url": detail_url,
                "titulo": title,
                "descripcion": detail.get("descripcio") or summary.get("descripcio"),
                "fecha_publicacion": _as_iso(detail.get("data_publicacio") or summary.get("data_publicacio")),
                "fecha_fin": _as_iso(detail.get("data_retirada") or summary.get("data_retirada")),
                "categoria": category,
                "procedimiento": procedure,
                "classificacions": detail.get("classificacions", summary.get("classificacions", [])),
                "estado": ", ".join(detail.get("tags", summary.get("tags", []))),
                "expediente": expediente,
                "archivo": filename,
                "adjuntos": attachments_by_id.get(notice_id, []),
                "referencias": detail.get("referencies", []),
                "fuente_detalle": f"{API_ROOT}/edictes/{notice_id}?ens={ENS_ID}&locale=ca",
                "fuente_evidencia": f"{API_ROOT}/edictes/{notice_id}/evidencia?ens={ENS_ID}",
            })
        return BoardResult(board_url=board_url, anuncios=records, clicks=max(page - 1, 0), truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No s'ha verificat un registre públic de llicències")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipality publishes a named plan page with an explicit approval
        # milestone and a signed project document. Keep it separate from notices.
        rows = parse_planning_record(self._get_text(PLANNING_RECORD_URL))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_RECORD_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
