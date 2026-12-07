"""Official e-TAULER capture and planning inventory for Les Borges del Camp."""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=4303110007"
API_ROOT = "https://tauler.seu-e.cat/api"
SEU_BOARD_PAGE = (
    "https://seu-e.cat/ca/web/lesborgesdelcamp/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
)
PLANNING_PAGE = (
    "https://seu-e.cat/ca/web/lesborgesdelcamp/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"
)
RPUC_SEARCH = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43031"
PAGE_SIZE = 25
MAX_PAGES = 100
USER_AGENT = "homes-municipio-les-borges-del-camp/1.0"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except (ValueError, TypeError):
            pass
    return None


def _api_url(board_url: str) -> tuple[str, str]:
    parsed = urlparse(board_url)
    if parsed.scheme != "https" or parsed.hostname != "tauler.seu-e.cat":
        raise ValueError(f"Unexpected e-TAULER board URL: {board_url}")
    ens = parse_qs(parsed.query).get("idEns", [None])[0]
    if ens != "4303110007":
        raise ValueError(f"Unexpected e-TAULER entity id in board URL: {board_url}")
    return f"{parsed.scheme}://{parsed.netloc}/api", ens


def parse_evidence(xml_text: str) -> dict[str, str]:
    """Extract the published file name and expediente from AOC evidence XML."""
    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as exc:
        raise ValueError("Invalid e-TAULER evidence XML") from exc
    result: dict[str, str] = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "Parametre":
            continue
        name, value = node.get("nom"), (node.text or "").strip()
        if name in {"EXPEDIENT", "FITXER", "DATA-PUBLICACIO"} and value:
            result[name] = value
    return result


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None,
                 api_root: str = API_ROOT, ens: str = "4303110007",
                 evidence: dict[str, str] | None = None) -> dict[str, Any]:
    """Normalize one list item and its optional official detail response."""
    detail = detail or {}
    evidence = evidence or {}
    notice_id = str(item.get("id_edicte") or detail.get("id_edicte") or "").strip()
    title = str(detail.get("titol") or item.get("titol") or "").strip()
    if not notice_id or not title:
        raise ValueError("e-TAULER item is missing id_edicte or titol")
    board_notice = f"https://tauler.seu-e.cat/detall?idEns={ens}&idEdicte={notice_id}"
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    dates = {
        "fecha_publicacion": _iso(detail.get("data_publicacio") or item.get("data_publicacio")),
        "fecha_fin": _iso(detail.get("data_retirada") or item.get("data_retirada")),
    }
    attached = []
    for doc in detail.get("documents") or []:
        for key in ("uuidEdicte", "uuidDiligencia"):
            uuid = doc.get(key)
            if uuid:
                attached.append({
                    "id": str(uuid),
                    "url": f"{api_root}/documents/{uuid}/info?ens={ens}",
                    "tipo": key,
                })
    for attachment in detail.get("adjunts") or []:
        attached.append(attachment)
    refs = detail.get("referencies") or []
    procedencia = next((c.get("subcategoria") for c in classifications
                        if c.get("concepte", "").casefold() == "procedència" and c.get("subcategoria")), None)
    return {
        "id": f"les-borges-del-camp-tauler-{notice_id}",
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": board_notice,
        "titulo": title,
        "descripcion": detail.get("descripcio") or item.get("descripcio") or None,
        **dates,
        "categoria": classifications,
        "procedimiento": detail.get("procedimiento") or item.get("procedimiento") or None,
        "procedencia": procedencia,
        "expediente": evidence.get("EXPEDIENT") or detail.get("expediente") or None,
        "archivo": evidence.get("FITXER") or None,
        "evidencia": f"{api_root}/edictes/{notice_id}/evidencia?ens={ens}",
        "referencias": refs,
        "adjuntos": attached,
        "estado_publicacion": detail.get("tags") or item.get("tags") or [],
    }


def parse_list_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
        raise ValueError("Unexpected e-TAULER list response")
    try:
        pages = int(payload["totalPages"])
        total = int(payload["totalEdictes"])
        current = int(payload["currentPage"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("e-TAULER list response has no pagination metadata") from exc
    if pages < 0 or current < 0 or pages > MAX_PAGES:
        raise ValueError(f"Unexpected e-TAULER page count: {pages}")
    return payload["edictes"], pages, total


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((" ".join("".join(self._text).split()), self._href))
            self._href = None
            self._text = []


def parse_planning_inventory(html: str, page_url: str = PLANNING_PAGE) -> list[dict[str, str]]:
    parser = _Links()
    parser.feed(html)
    rows: dict[str, dict[str, str]] = {}
    for title, href in parser.links:
        target = urljoin(page_url, href)
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname not in {"seu-e.cat", "www.seu-e.cat"}:
            continue
        if not parsed.path.startswith("/documents/635351/6958221/"):
            continue
        if not title:
            continue
        rows.setdefault(target, {"titulo": title, "url": target})
    if not rows:
        raise ValueError("Official planning page no longer exposes POUM documents")
    return list(rows.values())


class LesBorgesDelCampAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.lesborgesdelcamp.cat")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
        self._thread_local = threading.local()

    def _thread_session(self) -> requests.Session:
        session = getattr(self._thread_local, "session", None)
        if session is None:
            session = requests.Session()
            session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
            self._thread_local.session = session
        return session

    def _json(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        response = self._thread_session().get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError(f"Unexpected JSON from {response.url}")
        return data

    def _evidence(self, api_root: str, ens: str, notice_id: str) -> dict[str, str]:
        response = self._thread_session().get(
            f"{api_root}/edictes/{notice_id}/evidencia", params={"ens": ens}, timeout=30,
        )
        response.raise_for_status()
        return parse_evidence(response.text)

    def _read_detail(self, api_root: str, ens: str, notice_id: str,
                     item: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        try:
            detail = self._json(f"{api_root}/edictes/{notice_id}", {"ens": ens, "locale": "ca"})
        except (requests.RequestException, ValueError, KeyError):
            try:
                evidence = self._evidence(api_root, ens, notice_id)
            except (requests.RequestException, ValueError):
                evidence = {}
            # AOC may deny the detail of a withdrawn notice while still serving
            # its public listing and signed evidence record.
            return parse_notice(item, None, api_root, ens, evidence), True
        try:
            evidence = self._evidence(api_root, ens, notice_id)
        except (requests.RequestException, ValueError):
            evidence = {}
            return parse_notice(item, detail, api_root, ens), True
        return parse_notice(item, detail, api_root, ens, evidence), False

    def _html(self, url: str) -> str:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(url).hostname:
            raise ValueError(f"Unexpected redirect while reading {url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        api_root, ens = _api_url(board_url)
        page_count: int | None = None
        total_expected: int | None = None
        items_by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        pages_read = 0
        seen_pages: set[tuple[int, tuple[str, ...]]] = set()
        for page in range(MAX_PAGES):
            payload = self._json(f"{api_root}/edictes", {
                "page": page, "size": PAGE_SIZE,
                "sort": "dataPublicacioEfectiva,desc", "ens": ens, "locale": "ca",
            })
            items, reported_pages, total = parse_list_page(payload)
            pages_read += 1
            if page_count is None:
                page_count, total_expected = reported_pages, total
            elif reported_pages != page_count or total != total_expected:
                truncated = True
            ids = tuple(str(item.get("id_edicte") or "") for item in items)
            if (page, ids) in seen_pages:
                truncated = True
                break
            seen_pages.add((page, ids))
            previous_size = len(items_by_id)
            for item in items:
                if item.get("id_edicte"):
                    items_by_id.setdefault(str(item["id_edicte"]), item)
            if page >= reported_pages - 1:
                break
            if not items or not ids or len(ids) != len(set(ids)) or len(items_by_id) == previous_size:
                truncated = True
                break
        else:
            truncated = True
        if page_count is None:
            raise ValueError("e-TAULER did not return a listing page")
        if pages_read < page_count or len(items_by_id) < (total_expected or 0):
            truncated = True

        notices: list[dict[str, Any]] = []
        pairs = list(items_by_id.items())
        with ThreadPoolExecutor(max_workers=8) as pool:
            details = pool.map(lambda pair: self._read_detail(api_root, ens, pair[0], pair[1]), pairs)
            for notice, failed in details:
                notices.append(notice)
                truncated = truncated or failed
        if total_expected == 0 and items_by_id:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=notices,
                           clicks=max(0, pages_read - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        documents = parse_planning_inventory(self._html(PLANNING_PAGE))
        row = {
            "id": "les-borges-del-camp-poum-rpuc-43031",
            "municipio": "Les Borges del Camp",
            "codigo_ine": "43031",
            "titulo": "Pla d'Ordenació Urbanística Municipal (POUM) de Les Borges del Camp",
            "tipo": "planeamiento urbanístico vigente",
            "url": PLANNING_PAGE,
            "url_documento": RPUC_SEARCH,
            "source": "ayuntamiento",
            "origen": "inventario_municipal_planeamiento",
            "documentos": documents,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría de proyectos individuales",
        }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "documentos": len(documents), "source": PLANNING_PAGE}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public licence register configured"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
