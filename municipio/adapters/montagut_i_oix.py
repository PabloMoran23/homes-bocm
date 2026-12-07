"""Public notice and planning sources for Montagut i Oix."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1710960009"
ETAULER = "https://tauler.seu-e.cat"
ACTIVE_API = f"{ETAULER}/api/edictes"
BOARD_URL = "https://tauler.seu.cat/inici.do?idens=1710960009"
MUNICIPAL_EDICTS = "https://montagut-oix.cat/seu-electronica/edictes/"
PLANNING_URL = "https://montagut-oix.cat/urbanisme/"
USER_AGENT = "homes-municipio-montagut-i-oix/1.0"


class _Anchors(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href: str | None = None
        self.parts: list[str] = []
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if self.href is not None:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href is not None:
            self.links.append((self.href, " ".join("".join(self.parts).split())))
            self.href = None


class _PlanningContent(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.paragraph = False
        self.parts: list[str] = []
        self.plans: list[dict[str, Any]] = []
        self.current: int | None = None
        self.in_list_item = False
        self.in_link = False
        self.href = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "p":
            self.paragraph, self.parts = True, []
        elif tag == "li":
            self.in_list_item = True
        elif tag == "a" and self.in_list_item:
            self.in_link = True
            self.href = str(dict(attrs).get("href") or "")

    def handle_data(self, data: str) -> None:
        if self.paragraph:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "p" and self.paragraph:
            value = " ".join("".join(self.parts).split())
            marker = re.match(r"([1-4])\.\s+(.+)", value)
            if marker:
                self.plans.append({"title": marker.group(2).strip(" ."), "documents": []})
                self.current = len(self.plans) - 1
            self.paragraph = False
        elif tag == "a" and self.in_link:
            if self.current is not None and self.href:
                absolute = urljoin(PLANNING_URL, self.href)
                if absolute.lower().endswith(".pdf"):
                    self.plans[self.current]["documents"].append(absolute)
            self.in_link = False
        elif tag == "li":
            self.in_list_item = False


def _http(url: str, *, data: bytes | None = None, headers: dict[str, str] | None = None,
          timeout: float = 30) -> bytes:
    request_headers = {"User-Agent": USER_AGENT, **(headers or {})}
    with urlopen(Request(url, data=data, headers=request_headers), timeout=timeout) as response:
        body = response.read(4_000_001)
    if len(body) > 4_000_000:
        raise ValueError(f"response too large: {url}")
    return body


def _api_page(fetch: Callable[..., bytes], page: int, state: str, size: int = 100) -> dict[str, Any]:
    query = urlencode({"page": page, "size": size, "sort": "dataPublicacioEfectiva,desc",
                       "ens": ENS_ID, "locale": "ca"})
    url = f"{ACTIVE_API}?{query}"
    payload = json.dumps({"conceptes": [], "cerca": "", "destacat": None, "state": state}).encode()
    result = json.loads(fetch(url, data=payload,
                              headers={"Content-Type": "application/json", "Accept": "application/json"}))
    if not isinstance(result, dict) or not isinstance(result.get("edictes"), list):
        raise ValueError(f"unexpected e-TAULER response at page {page}, state {state}")
    return result


def _classification_fields(classifications: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    subject = next((x for x in classifications if x.get("concepte") == "Matèries"), {})
    doc_type = next((x for x in classifications if x.get("concepte") == "Tipus de Document"), {})
    category = " / ".join(str(v) for v in (subject.get("categoria"), subject.get("subcategoria")) if v)
    procedure = " / ".join(str(v) for v in (doc_type.get("categoria"), doc_type.get("subcategoria")) if v)
    return category or None, procedure or None


def _etauler_record(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    identity = str(item.get("id_edicte") or "")
    if not identity:
        raise ValueError("e-TAULER notice without id_edicte")
    classifications = item.get("classificacions") or []
    category, procedure = _classification_fields(classifications)
    detail = detail or {}
    attachment_ids: list[str] = []
    for document in (detail.get("documents") or []) + (detail.get("adjunts") or []):
        doc_id = document.get("uuidEdicte") or document.get("uuidDiligencia") or document.get("uuid")
        if doc_id and doc_id not in attachment_ids:
            attachment_ids.append(str(doc_id))
    item_id = identity
    title = str(item.get("titol") or "").strip()
    if not title:
        raise ValueError(f"e-TAULER notice {identity} without title")
    return {
        "id": f"etauler-{ENS_ID}-{item_id}",
        "fuente": "etauler",
        "fuente_origen": "AOC e-TAULER",
        "documento_id": item_id,
        "url": f"{ETAULER}/detall?idEns={ENS_ID}&idEdicte={item_id}",
        "titulo": title,
        "descripcion": item.get("descripcio"),
        "fecha_publicacion": item.get("data_publicacio") or None,
        "fecha_fin": item.get("data_retirada") or None,
        "categoria": category,
        "procedimiento": procedure,
        "adjuntos": [f"{ETAULER}/api/documents/{doc_id}/info?ens={ENS_ID}" for doc_id in attachment_ids],
        "clasificaciones_originales": classifications,
        "estado_original": (item.get("tags") or [None])[0],
    }


def _bop_records(html: str) -> list[dict[str, Any]]:
    parser = _Anchors()
    parser.feed(html)
    records: list[dict[str, Any]] = []
    for href, title in parser.links:
        absolute = urljoin(MUNICIPAL_EDICTS, href)
        if not re.fullmatch(r"https://ssl4\.ddgi\.cat/bopV1/pdf/\d{4}/\d+/\d+\.pdf", absolute):
            continue
        if "MONTAGUT I OIX" not in title.upper():
            continue
        doc_id = absolute.rsplit("/", 1)[-1].removesuffix(".pdf")
        records.append({
            "id": f"ddgi-bop-montagut-oix-{doc_id}",
            "fuente": "ddgi_bop_municipal_mirror",
            "fuente_origen": "Espejo municipal del BOP de Girona (DDGI)",
            "documento_id": doc_id,
            "url": absolute,
            "titulo": title,
            "descripcion": None,
            "fecha_publicacion": None,
            "fecha_fin": None,
            "categoria": None,
            "procedimiento": None,
            "adjuntos": [absolute],
        })
    return records


class MontagutIOixAdapter(AyuntamientoAdapter):
    """Adapter for the AOC e-TAULER and dedicated municipal DDGI mirror."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://montagut-oix.cat")
        self.fetch = self.config.get("fetch_bytes") or _http

    def _detail_record(self, item: dict[str, Any]) -> dict[str, Any]:
        identity = str(item.get("id_edicte") or "")
        url = f"{ACTIVE_API}/{identity}?{urlencode({'ens': ENS_ID, 'locale': 'ca'})}"
        detail = json.loads(self.fetch(url, headers={"Accept": "application/json"}))
        if not isinstance(detail, dict) or detail.get("id_edicte") != identity:
            raise ValueError(f"unexpected e-TAULER detail for {identity}")
        return _etauler_record(item, detail)

    def _add_api_items(self, items: list[dict[str, Any]], by_id: dict[str, dict[str, Any]]) -> bool:
        """Fetch detail pages for stable document links; report any metadata gaps."""
        failed = False
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(self._detail_record, item): item for item in items}
            for future in as_completed(futures):
                try:
                    rec = future.result()
                except (OSError, HTTPError, URLError, ValueError, KeyError, TypeError):
                    failed = True
                    # Preserve the notice itself if a detail page is temporarily unavailable.
                    rec = _etauler_record(futures[future])
                by_id.setdefault(rec["id"], rec)
        return failed

    def read_anuncios(self, board_url: str) -> BoardResult:
        by_id: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        for state in ("1", "2"):
            try:
                first = _api_page(self.fetch, 0, state)
                total_pages = int(first.get("totalPages") or 1)
                pages += 1
                truncated |= self._add_api_items(first["edictes"], by_id)
                for page in range(1, total_pages):
                    try:
                        payload = _api_page(self.fetch, page, state)
                        pages += 1
                        truncated |= self._add_api_items(payload["edictes"], by_id)
                    except (OSError, HTTPError, URLError, ValueError, KeyError, TypeError):
                        truncated = True
                        break
                # The API's total pages are authoritative. Reject a changed/inconsistent paging response.
                if total_pages < 1:
                    truncated = True
            except (OSError, HTTPError, URLError, ValueError, KeyError, TypeError):
                truncated = True

        # This is the municipality's own dedicated page for its DDGI-hosted BOP
        # notices. It is not a crawl of the general provincial gazette.
        try:
            mirror_html = self.fetch(MUNICIPAL_EDICTS).decode("utf-8", "replace")
            pages += 1
            for rec in _bop_records(mirror_html):
                by_id.setdefault(rec["id"], rec)
        except (OSError, HTTPError, URLError, ValueError):
            truncated = True

        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=pages, truncated=truncated)

    @staticmethod
    def parse_projects(html: str) -> list[dict[str, Any]]:
        """Capture the four named planning instruments linked by the town."""
        parsed = _PlanningContent()
        parsed.feed(html)
        # The source puts each instrument heading in a paragraph. Keep those
        # headings only, excluding adjacent attachment link captions.
        outputs = []
        for plan in parsed.plans:
            title = plan["title"]
            if not title:
                continue
            key = hashlib.sha256(title.encode()).hexdigest()[:16]
            outputs.append({
                "id": f"montagut-oix-plan-{key}", "municipio": "Montagut i Oix",
                "codigo_ine": "17109", "titulo": title, "tipo": "planeamiento urbanístico",
                "fase": None, "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
                "url": PLANNING_URL, "url_documento": "http://ptop.gencat.cat/rpucportal/inici/ca/index.html",
                "documentos": plan["documents"],
                "source": "ayuntamiento", "origen": "planejament_municipal", "descripcion": None,
                "lat": None, "lon": None, "geometry": None, "publication_ready": False,
                "geometry_status": "No se publica geometría asociada en la ficha municipal.",
            })
        if not outputs:
            raise ValueError("Montagut i Oix planning page no longer exposes numbered plan entries")
        return outputs

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        html = self.fetch(PLANNING_URL).decode("utf-8", "replace")
        rows = self.parse_projects(html)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Licencias disabled for this municipality"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
