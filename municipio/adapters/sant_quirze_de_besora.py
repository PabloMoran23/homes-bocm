"""Public e-Tauler reader for Sant Quirze de Besora."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=823780001"
API_ROOT = "https://tauler.seu-e.cat/api"
ENS_ID = "823780001"
PAGE_SIZE = 25
USER_AGENT = "homes-municipio-sant-quirze-de-besora/1.0"
PLAN_URL = "https://www.ajsantquirze.cat/ajuntament/plans-i-campanyes/1979-pla-dordenacio-urbanistica-municipal-poum.html?lang=ca"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(value[:19], fmt).date().isoformat()
            except ValueError:
                continue
    return None


def _get_json(url: str, *, data: dict[str, Any] | None = None,
              fetch: Callable[..., Any] = urlopen) -> dict[str, Any]:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=body, headers=headers)
    with fetch(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Unexpected e-Tauler response from {url}")
    return payload


def _get_evidence(url: str, *, fetch: Callable[..., Any] = urlopen) -> dict[str, str]:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/xml"})
    with fetch(request, timeout=30) as response:
        root = ElementTree.fromstring(response.read())
    values: dict[str, str] = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] == "Parametre" and node.get("nom"):
            values[node.attrib["nom"]] = (node.text or "").strip()
    return values


class _PlanPage(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._anchor: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._anchor = []

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if self._href is not None:
            self._anchor.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((" ".join("".join(self._anchor).split()), self._href))
            self._href = None


def parse_plan_page(page: str) -> dict[str, Any]:
    parsed = _PlanPage()
    parsed.feed(page)
    text = " ".join(" ".join(parsed.text).split())
    if "Pla d'Ordenació Urbanística Municipal (POUM)" not in text or "2009 / 037690 / N" not in text:
        raise ValueError("The official POUM page no longer exposes the verified plan record")
    approval_match = re.search(r"Data aprovació:\s*(\d{2}/\d{2}/\d{4})", text)
    publication_match = re.search(r"Data publicació:\s*(\d{2}/\d{2}/\d{4})", text)
    approval_date = _iso(approval_match.group(1)) if approval_match else None
    publication_date = _iso(publication_match.group(1)) if publication_match else None
    if not approval_date or not publication_date:
        raise ValueError("The official POUM page no longer exposes its explicit approval/publication dates")
    docs = [{"titulo": title, "url": urljoin(PLAN_URL, href)}
            for title, href in parsed.links if title and "/media/repository/POUM/" in href]
    if len(docs) < 5:
        raise ValueError("The official POUM page no longer exposes the plan documents")
    return {
        "id": "sant-quirze-de-besora-plan-" + hashlib.sha256("2009 / 037690 / N".encode()).hexdigest()[:16],
        "municipio": "Sant Quirze de Besora", "codigo_ine": "08237",
        "titulo": "Pla d'Ordenació Urbanística Municipal (POUM) de Sant Quirze de Besora",
        "tipo": "POUM", "fase": "aprobación definitiva", "fecha": None,
        "fecha_publicacion": publication_date, "fecha_aprob": approval_date,
        "url": PLAN_URL, "url_documento": next((d["url"] for d in docs if "Document unitari" in d["titulo"]), PLAN_URL),
        "source": "ayuntamiento", "origen": "planejament_municipal",
        "expediente": "2009 / 037690 / N",
        "descripcion": "POUM municipal. La página oficial informa aprobación definitiva por la Comisión de Urbanismo de la Catalunya Central; publica acuerdo y documentación del plan.",
        "documentos": docs,
        "lat": None, "lon": None, "geometry": None,
        "publication_ready": False,
        "geometry_status": "No verified project geometry available from the official plan page",
    }


def _detail_url(edict_id: str) -> str:
    return f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={edict_id}"


def _normalise_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail = detail or {}
    notice_id = str(item.get("id_edicte") or detail.get("id_edicte") or "")
    if not notice_id:
        raise ValueError("e-Tauler notice has no id_edicte")
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    categories = [
        {k: c.get(k) for k in ("concepte", "categoria", "subcategoria") if c.get(k) is not None}
        for c in classifications if isinstance(c, dict)
    ]
    documents = detail.get("documents") or []
    attachments = detail.get("adjunts") or []
    document_links = []
    for doc in [*documents, *attachments]:
        if not isinstance(doc, dict):
            continue
        uuid = doc.get("uuidDocument") or doc.get("uuidEdicte")
        if uuid:
            document_links.append({
                "id": str(uuid),
                "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
                "tipo": "adjunto" if doc in attachments else "documento",
            })
    raw_categories = [c.get("categoria") for c in categories if c.get("categoria")]
    procedure = [c.get("subcategoria") for c in categories if c.get("subcategoria")]
    title = str(item.get("titol") or detail.get("titol") or "").strip()
    source_url = _detail_url(notice_id)
    evidence_url = f"{API_ROOT}/edictes/{notice_id}/evidencia?ens={ENS_ID}"
    # The source document key is stable and globally unique within e-Tauler.
    stable_id = hashlib.sha256(f"etauler:{ENS_ID}:{notice_id}".encode()).hexdigest()[:24]
    return {
        "id": f"etauler-sant-quirze-{stable_id}",
        "fuente": "etauler",
        "sede": "tauler.seu-e.cat",
        "ens_id": ENS_ID,
        "documento_id": notice_id,
        "url": source_url,
        "url_evidencia": evidence_url,
        "titulo": title,
        "expediente": detail.get("_evidence", {}).get("EXPEDIENT"),
        "archivo": detail.get("_evidence", {}).get("FITXER"),
        "descripcion": item.get("descripcio") or item.get("descripcion") or "",
        "fecha_publicacion": _iso(item.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada") or detail.get("data_retirada")),
        "categoria": raw_categories,
        "procedimiento": procedure,
        "clasificaciones_originales": categories,
        "estado_original": item.get("tags") or detail.get("tags") or [],
        "documentos": document_links,
        "referencias": detail.get("referencies") or [],
        "esmena": detail.get("esmena") or {},
        "esmenat": detail.get("esmenat") or {},
    }


class SantQuirzeDeBesoraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ajsantquirze.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Fetch all e-Tauler records (state 0 includes active and archived notices)."""
        return self._read_anuncios(board_url)

    @staticmethod
    def _read_anuncios(board_url: str, *, fetch: Callable[..., Any] = urlopen) -> BoardResult:
        del board_url  # the configured official URL is the entry point; API is fixed to this ENS
        rows: dict[str, dict[str, Any]] = {}
        all_items: dict[str, dict[str, Any]] = {}
        pages_seen: set[tuple[int, tuple[str, ...]]] = set()
        total: int | None = None
        page = 0
        truncated = False
        while True:
            query = urlencode({"page": page, "size": PAGE_SIZE,
                               "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca"})
            listing = _get_json(f"{API_ROOT}/edictes?{query}", data={
                "conceptes": [], "cerca": "", "destacat": None, "state": "0",
            }, fetch=fetch)
            if not isinstance(listing.get("edictes"), list) or not isinstance(listing.get("totalEdictes"), int):
                raise ValueError("e-Tauler response omitted edictes or totalEdictes")
            total = listing["totalEdictes"] if total is None else total
            items = listing["edictes"]
            if not items and page * PAGE_SIZE < total:
                truncated = True
                break
            page_ids = tuple(str(i.get("id_edicte") or "") for i in items)
            page_key = (page, page_ids)
            if page_key in pages_seen:
                truncated = True
                break
            pages_seen.add(page_key)
            if not items:
                break
            for item in items:
                notice_id = str(item.get("id_edicte") or "")
                if not notice_id:
                    truncated = True
                    continue
                all_items.setdefault(notice_id, item)
            if len(all_items) >= total:
                break
            if len(items) < PAGE_SIZE:
                truncated = True
                break
            page += 1
        def read_detail(pair: tuple[str, dict[str, Any]]) -> tuple[str, dict[str, Any], dict[str, Any] | None]:
            notice_id, item = pair
            try:
                detail = _get_json(
                    f"{API_ROOT}/edictes/{notice_id}?{urlencode({'ens': ENS_ID, 'locale': 'ca'})}",
                    fetch=fetch,
                )
                detail["_evidence"] = _get_evidence(
                    f"{API_ROOT}/edictes/{notice_id}/evidencia?ens={ENS_ID}", fetch=fetch
                )
                return notice_id, item, detail
            except (OSError, URLError, HTTPError, ValueError, json.JSONDecodeError, ElementTree.ParseError):
                return notice_id, item, None

        # Individual details are independent. Bound concurrency and retain the
        # original listing order for deterministic output.
        details: dict[str, dict[str, Any] | None] = {}
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(read_detail, pair) for pair in all_items.items()]
            for future in as_completed(futures):
                notice_id, _item, detail = future.result()
                details[notice_id] = detail
        for notice_id, item in all_items.items():
            detail = details.get(notice_id)
            if detail is None:
                truncated = True
            rows[notice_id] = _normalise_notice(item, detail)
        return BoardResult(board_url=BOARD_URL, anuncios=list(rows.values()),
                           clicks=max(0, page), truncated=truncated or (total is not None and len(rows) < total))

    # The project has no verified public planning feed; these abstract methods
    # satisfy the portal interface while the manifest disables those pipelines.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLAN_URL, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            page = response.read(2_000_001)
            if len(page) > 2_000_000:
                raise ValueError("Official POUM page exceeded bounded response size")
            record = parse_plan_page(page.decode(response.headers.get_content_charset() or "utf-8"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": PLAN_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
