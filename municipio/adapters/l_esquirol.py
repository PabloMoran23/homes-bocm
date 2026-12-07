"""Public notice and planning capture for L'Esquirol."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_CODE = "825410007"  # EACAT entity code used by e-TAULER (INE: 08254)
API_ROOT = "https://tauler.seu-e.cat/api"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=825410007"
MUNICIPAL_BOARD_URL = "https://www.lesquirol.cat/node/483"
RPUC_URL = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/224101"
PAGE_SIZE = 25
MAX_PAGES = 100


def _http_json(url: str) -> dict[str, Any]:
    request = Request(url, headers={"User-Agent": "homes-municipio-l-esquirol/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=40) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError(f"Oversized e-TAULER response: {url}")
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Unexpected e-TAULER response: {url}")
    return payload


def _classification_fields(classifications: list[dict[str, Any]]) -> tuple[str | None, str | None, str | None]:
    """Return source subject, document type, and origin while preserving originals."""
    by_name = {str(item.get("concepte", "")).casefold(): item for item in classifications}
    subject = by_name.get("matèries") or by_name.get("materies")
    doc_type = by_name.get("tipus de documents")
    origin = by_name.get("procedència") or by_name.get("procedencia")
    def label(item: dict[str, Any] | None) -> str | None:
        if not item:
            return None
        values = [str(item.get(k) or "").strip() for k in ("categoria", "subcategoria")]
        return " / ".join(v for v in values if v) or None
    return label(subject), label(doc_type), label(origin)


def parse_notice(item: dict[str, Any]) -> dict[str, Any]:
    """Normalize one unfiltered e-TAULER listing item."""
    notice_id = str(item.get("id_edicte") or "").strip()
    title = str(item.get("titol") or "").strip()
    if not notice_id or not title:
        raise ValueError("e-TAULER item lacks id_edicte or titol")
    classifications = item.get("classificacions") or []
    if not isinstance(classifications, list):
        raise ValueError(f"Invalid classifications for e-TAULER edict {notice_id}")
    category, document_type, origin = _classification_fields(classifications)
    publication = item.get("data_publicacio")
    withdrawn = item.get("data_retirada")
    for label, value in (("data_publicacio", publication), ("data_retirada", withdrawn)):
        if value is not None:
            try:
                date.fromisoformat(str(value))
            except ValueError as exc:
                raise ValueError(f"Invalid {label} for e-TAULER edict {notice_id}: {value}") from exc
    return {
        "id": f"esquirol-etauler-{notice_id}",
        "fuente": "etauler_aoc",
        "fuente_id": notice_id,
        "url": f"https://tauler.seu-e.cat/detall?idEns={ENS_CODE}&idEdicte={notice_id}",
        "source_url": BOARD_URL,
        "titulo": title,
        "descripcion": str(item.get("descripcio") or "").strip() or None,
        "fecha_publicacion": str(publication) if publication else None,
        "fecha_fin": str(withdrawn) if withdrawn else None,
        "categoria": category,
        "tipo_documento": document_type,
        "procedencia": origin,
        "clasificacion_original": classifications,
        "estado_tablero": item.get("tags") or [],
        "expediente": None,
        "procedimiento": None,
        "adjuntos": [],
    }


def _document_uuids(detail: dict[str, Any]) -> list[str]:
    values: list[str] = []
    for collection in (detail.get("documents") or [], detail.get("adjunts") or []):
        if not isinstance(collection, list):
            continue
        for doc in collection:
            if not isinstance(doc, dict):
                continue
            for key in ("uuidEdicte", "uuidDiligencia", "uuidDocument", "uuidAdjunt", "uuid"):
                candidate = doc.get(key)
                if candidate and str(candidate) not in values:
                    values.append(str(candidate))
    return values


def _notice_link(notice_id: str) -> str:
    return f"https://tauler.seu-e.cat/detall?idEns={ENS_CODE}&idEdicte={notice_id}"


def _get_detail(notice_id: str, fetch: Callable[[str], dict[str, Any]]) -> dict[str, Any]:
    query = urlencode({"ens": ENS_CODE, "locale": "ca"})
    return fetch(f"{API_ROOT}/edictes/{notice_id}?{query}")


class _MunicipalBoardParser(HTMLParser):
    """Read the separately exposed static notice on the municipal board page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.after_separator = False
        self.in_heading = False
        self.heading_parts: list[str] = []
        self.headings: list[str] = []
        self.attachments: list[dict[str, str]] = []
        self.title = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "hr" and "double" in (attrs_dict.get("class") or "").split():
            self.after_separator = True
        if tag == "h3" and self.after_separator:
            self.in_heading = True
            self.heading_parts = []
        if tag == "a" and self.after_separator and attrs_dict.get("href"):
            href = str(attrs_dict["href"])
            if "btn" in (attrs_dict.get("class") or "").split():
                self.attachments.append({"titulo": "Descarregar arxiu PDF", "url": href})

    def handle_data(self, data: str) -> None:
        if self.in_heading:
            self.heading_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "h3" and self.in_heading:
            part = " ".join("".join(self.heading_parts).split())
            if part:
                self.headings.append(part)
            self.in_heading = False

    def record(self) -> dict[str, Any] | None:
        if not self.headings or not self.attachments:
            return None
        title = " ".join(self.headings)
        key = hashlib.sha256((MUNICIPAL_BOARD_URL + "|" + title).encode("utf-8")).hexdigest()[:20]
        return {
            "id": f"esquirol-municipal-board-{key}",
            "fuente": "web_municipal_tauler",
            "fuente_id": None,
            "url": MUNICIPAL_BOARD_URL,
            "source_url": MUNICIPAL_BOARD_URL,
            "titulo": title,
            "descripcion": None,
            "fecha_publicacion": None,
            "fecha_fin": None,
            "categoria": None,
            "tipo_documento": None,
            "procedencia": None,
            "clasificacion_original": [],
            "estado_tablero": [],
            "expediente": None,
            "procedimiento": None,
            "adjuntos": self.attachments,
        }


def parse_municipal_board(html: str) -> dict[str, Any] | None:
    parser = _MunicipalBoardParser()
    parser.feed(html)
    return parser.record()


def _is_same_compostage_notice(first: dict[str, Any], second: dict[str, Any]) -> bool:
    def text(record: dict[str, Any]) -> str:
        return " ".join(str(record.get(k) or "") for k in ("titulo", "descripcion")).casefold()
    primary, municipal = text(first), text(second)
    return all(token in primary and token in municipal for token in ("juvanteny", "compostatge"))


class LEsquirolAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the full official AOC board, the municipal board page, and POUM feed."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.lesquirol.cat")
        self.fetch_json: Callable[[str], dict[str, Any]] = _http_json
        self.fetch_text: Callable[[str], str] = self._http_text
        self.max_pages = MAX_PAGES

    @staticmethod
    def _http_text(url: str) -> str:
        request = Request(url, headers={"User-Agent": "homes-municipio-l-esquirol/1.0"})
        with urlopen(request, timeout=40) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError(f"Oversized municipal notice page: {url}")
        return raw.decode("utf-8", errors="replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        pages = 0
        api_base = f"{API_ROOT}/edictes"
        try:
            first = self.fetch_json(f"{api_base}?{urlencode({'page': 0, 'size': PAGE_SIZE, 'sort': 'dataPublicacioEfectiva,desc', 'ens': ENS_CODE, 'locale': 'ca'})}")
            total = int(first["totalEdictes"])
            total_pages = int(first["totalPages"])
            if total < 0 or total_pages < 0:
                raise ValueError("Negative e-TAULER page count")
            if total_pages > self.max_pages:
                total_pages = self.max_pages
                truncated = True
            page_data = [(0, first)]
            for page in range(1, total_pages):
                try:
                    payload = self.fetch_json(f"{api_base}?{urlencode({'page': page, 'size': PAGE_SIZE, 'sort': 'dataPublicacioEfectiva,desc', 'ens': ENS_CODE, 'locale': 'ca'})}")
                    page_data.append((page, payload))
                except (OSError, HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError):
                    truncated = True
                    break
            for page_number, payload in page_data:
                pages += 1
                items = payload.get("edictes")
                if not isinstance(items, list):
                    truncated = True
                    break
                if int(payload.get("totalEdictes", -1)) != total:
                    truncated = True
                for item in items:
                    if not isinstance(item, dict):
                        truncated = True
                        continue
                    try:
                        row = parse_notice(item)
                    except (ValueError, TypeError):
                        truncated = True
                        continue
                    rows.setdefault(row["id"], row)
                if page_number > 0 and not items and page_number < total_pages:
                    truncated = True
                    break
            if len(rows) < total:
                truncated = True
            # Add document evidence via stable public metadata endpoints. Keep
            # the non-expiring endpoint rather than its short-lived signed URL.
            captured_rows = list(rows.values())
            def read_detail(row: dict[str, Any]) -> tuple[dict[str, Any], list[str] | None]:
                try:
                    return row, _document_uuids(_get_detail(str(row["fuente_id"]), self.fetch_json))
                except (OSError, HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError, KeyError):
                    return row, None
            # Keep the request load modest; executor.map keeps source ordering
            # deterministic while still making a complete board practical.
            with ThreadPoolExecutor(max_workers=4) as pool:
                detail_results = list(pool.map(read_detail, captured_rows))
            for row, uuids in detail_results:
                if uuids is None:
                    truncated = True
                    continue
                for uuid in uuids:
                    info_url = f"{API_ROOT}/documents/{uuid}/info?ens={ENS_CODE}"
                    row["adjuntos"].append({"titulo": "Document de l'edicte", "url": info_url, "uuid": uuid})
        except (OSError, HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError, KeyError, TypeError):
            return BoardResult(board_url=board_url, anuncios=[], clicks=pages, truncated=True)

        # The municipal Drupal page publishes one separate notice with its own
        # attached PDF. Merge it with the matching e-TAULER archive item.
        try:
            municipal = parse_municipal_board(self.fetch_text(MUNICIPAL_BOARD_URL))
            if municipal:
                match = next((r for r in rows.values() if _is_same_compostage_notice(r, municipal)), None)
                if match:
                    for attachment in municipal["adjuntos"]:
                        if attachment not in match["adjuntos"]:
                            match["adjuntos"].append(attachment)
                    if MUNICIPAL_BOARD_URL not in match.get("source_urls", []):
                        match.setdefault("source_urls", [match["source_url"]]).append(MUNICIPAL_BOARD_URL)
                else:
                    rows[municipal["id"]] = municipal
        except (OSError, HTTPError, URLError, TimeoutError, ValueError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=pages, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipality's official urbanism link resolves to this specific
        # RPUC plan record. No geometries or dates are emitted without source
        # evidence; this is the current-plan feed, not an inferred project list.
        row = {
            "id": "esquirol-rpuc-224101",
            "municipio": "L'Esquirol",
            "codigo_ine": "08254",
            "titulo": "Pla d'ordenació urbanística municipal de L'Esquirol (POUM)",
            "tipo": "planeamiento_urbanistico",
            "fase": None,
            "fecha": None,
            "fecha_publicacion": "2008-02-29",
            "url": "https://www.lesquirol.cat/",
            "url_documento": RPUC_URL,
            "source": "ayuntamiento_rpuc",
            "origen": "planejament_municipal_vigent",
            "rpuc_id": "224101",
            "descripcion": "Enllaç oficial d'Urbanisme de l'Ajuntament a la fitxa de planejament del RPUC.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
        }
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
