"""Public notice capture for Ajuntament de Les.

The municipal WordPress notice page is a curated file list. Its official
e-TAULER mirror exposes the complete public/historical list through a paginated
JSON API. Records from both are retained, including all subjects.
"""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_PAGE = "https://les.es/index.php/tablero-anuncios/"
TAULER_PAGE = "https://tauler.seu.cat/inici.do?idens=2512140003"
TAULER_API = "https://tauler.seu-e.cat/api"
ENS_ID = "2512140003"
LOCALE = "ca"
PAGE_SIZE = 100
MAX_PAGES = 100
USER_AGENT = "homes-municipio-les/1.0 (public notice capture)"
ARCHIVE_URLS = ("http://www.les.es/anuncios.html", "http://www.les.es/edictos.html")


def _clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def _stable_id(source: str, identity: str) -> str:
    return f"les-{source}-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def parse_municipal_page(markup: str) -> list[dict[str, Any]]:
    """Parse all file blocks in the official municipal notice page."""
    soup = BeautifulSoup(markup, "html.parser")
    article = soup.select_one("article#post-27 .entry-content")
    if article is None:
        raise ValueError("Municipal notice page no longer contains its expected file list")
    rows: list[dict[str, Any]] = []
    for block in article.select(".wp-block-file"):
        link = block.select_one("a[href]")
        if not link:
            continue
        url = urljoin(BOARD_PAGE, link.get("href", ""))
        if urlparse(url).scheme not in {"http", "https"}:
            continue
        title = _clean(link.get_text(" ", strip=True))
        if not title:
            continue
        # The page provides file titles and links, but no publication dates,
        # categories, or procedure fields. Do not infer them from upload paths.
        rows.append({
            "id": _stable_id("web", url.split("?", 1)[0]),
            "fuente_original": "Tablero Anuncios municipal",
            "fuente_url": BOARD_PAGE,
            "url": url,
            "titulo": title,
            "fecha_publicacion": None,
            "fecha_fin": None,
            "expediente": None,
            "categoria": None,
            "descripcion": None,
            "procedimiento": None,
            "clasificaciones": [],
            "documentos": [{"titulo": title, "url": url}],
        })
    return rows


def _classification_value(classifications: list[dict[str, Any]], concept: str) -> str | None:
    for item in classifications:
        if _clean(item.get("concepte")).casefold() == concept.casefold():
            return _clean(item.get("categoria")) or None
    return None


def normalize_edict(row: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail = detail or {}
    edict_id = str(row.get("id_edicte") or detail.get("id_edicte") or "")
    if not edict_id:
        raise ValueError("e-TAULER record has no id_edicte")
    title = _clean(detail.get("titol") or row.get("titol"))
    description = _clean(detail.get("descripcio") or row.get("descripcio")) or None
    classifications = detail.get("classificacions") or row.get("classificacions") or []
    public_date = detail.get("data_publicacio") or row.get("data_publicacio")
    end_date = detail.get("data_retirada") or row.get("data_retirada")
    # API list dates are ISO; detail dates are dd/mm/YYYY.
    def iso_date(value: Any) -> str | None:
        text = _clean(value)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return text
        match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
        if match:
            day, month, year = match.groups()
            return f"{year}-{int(month):02d}-{int(day):02d}"
        return None

    documents: list[dict[str, Any]] = []
    for item in (detail.get("documents") or []) + (detail.get("adjunts") or []):
        if not isinstance(item, dict):
            continue
        for field, label in (("uuidEdicte", "Edicte"), ("uuidDiligencia", "Diligència"), ("uuid", "Adjunt")):
            document_id = item.get(field)
            if document_id:
                info_url = f"{TAULER_API}/documents/{quote(str(document_id), safe='')}/info?ens={ENS_ID}"
                documents.append({"titulo": label, "url": info_url, "documento_id": str(document_id)})
        if item.get("url"):
            documents.append({"titulo": _clean(item.get("nom") or item.get("titol") or "Adjunt"), "url": item["url"]})

    detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={quote(edict_id)}"
    return {
        "id": f"les-etauler-{edict_id}",
        "documento_id": edict_id,
        "fuente_original": "e-TAULER Ajuntament de Les",
        "fuente_url": TAULER_PAGE,
        "url": detail_url,
        "titulo": title,
        "fecha_publicacion": iso_date(public_date),
        "fecha_fin": iso_date(end_date),
        "expediente": None,
        "categoria": _classification_value(classifications, "Matèries"),
        "descripcion": description,
        "procedimiento": _classification_value(classifications, "Procediments"),
        "clasificaciones": classifications,
        "estado_fuente": list(detail.get("tags") or row.get("tags") or []),
        "documentos": documents,
    }


class LesAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipal notice page and dedicated official e-TAULER."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://les.es")
        self.session = (config or {}).get("session") or requests

    def _get_json(self, url: str, **kwargs: Any) -> dict[str, Any]:
        response = self.session.get(url, timeout=30, headers={"User-Agent": USER_AGENT}, **kwargs)
        response.raise_for_status()
        value = response.json()
        if not isinstance(value, dict):
            raise ValueError(f"Expected a JSON object from {url}")
        return value

    def _get_page(self, url: str) -> str:
        response = self.session.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict[str, Any]] = {}
        visited = 0
        truncated = False
        failures: list[str] = []
        confirmed_empty = False

        # Dedicated current municipal page, including every exposed file block.
        try:
            for record in parse_municipal_page(self._get_page(BOARD_PAGE)):
                records.setdefault(record["id"], record)
            visited += 1
        except Exception as exc:  # retain data from the other official feed
            truncated = True
            failures.append(f"municipal page: {type(exc).__name__}: {exc}")

        # The official e-TAULER listing includes current and historic public
        # notices. Follow every server-reported page and each detail to preserve
        # the source classifications and attachment identifiers.
        page = 0
        total_pages: int | None = None
        while page < MAX_PAGES and (total_pages is None or page < total_pages):
            try:
                listing = self._get_json(
                    f"{TAULER_API}/edictes",
                    params={"ens": ENS_ID, "locale": LOCALE, "size": PAGE_SIZE, "page": page},
                )
                visited += 1
                edicts = listing.get("edictes")
                if not isinstance(edicts, list):
                    raise ValueError("e-TAULER response has no edict list")
                response_page = listing.get("currentPage", page)
                total_pages = int(listing.get("totalPages", 1))
                declared_total = int(listing.get("totalEdictes", -1))
                if response_page != page:
                    raise ValueError(f"e-TAULER returned page {response_page}, expected {page}")
                if page == 0 and declared_total == 0 and not edicts:
                    confirmed_empty = True
                if not edicts and declared_total != 0 and page < total_pages:
                    raise ValueError(f"e-TAULER page {page} unexpectedly empty")
                def get_detail(source_row: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None, Exception | None]:
                    edict_id = str(source_row.get("id_edicte") or "")
                    if not edict_id:
                        return source_row, None, ValueError("record has no id_edicte")
                    try:
                        detail = self._get_json(
                            f"{TAULER_API}/edictes/{quote(edict_id, safe='')}",
                            params={"ens": ENS_ID, "locale": LOCALE},
                        )
                        return source_row, detail, None
                    except Exception as exc:
                        return source_row, None, exc

                with ThreadPoolExecutor(max_workers=8) as pool:
                    futures = [pool.submit(get_detail, source_row) for source_row in edicts]
                    for future in as_completed(futures):
                        source_row, detail, error = future.result()
                        if detail is not None:
                            visited += 1
                        if error is not None:
                            truncated = True
                            failures.append(f"edict {source_row.get('id_edicte')}: {type(error).__name__}: {error}")
                        record = normalize_edict(source_row, detail)
                        records.setdefault(record["id"], record)
                page += 1
            except Exception as exc:
                truncated = True
                failures.append(f"e-TAULER page {page}: {type(exc).__name__}: {exc}")
                break
        if total_pages is not None and page < total_pages:
            truncated = True

        # These archive links are explicitly offered by the municipality's
        # transparency page. A current 404 is a verified archival coverage gap.
        for archive_url in ARCHIVE_URLS:
            try:
                response = self.session.get(archive_url, timeout=30, headers={"User-Agent": USER_AGENT})
                visited += 1
                if response.status_code >= 400:
                    truncated = True
                    failures.append(f"legacy archive {archive_url}: HTTP {response.status_code}")
            except Exception as exc:
                truncated = True
                failures.append(f"legacy archive {archive_url}: {type(exc).__name__}: {exc}")

        self.last_capture = {"pages_visited": visited, "failures": failures}
        if not records and not confirmed_empty:
            raise RuntimeError("No notice records captured; " + "; ".join(failures[:5]))
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, visited - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No dedicated reliable planning inventory was found; planning notices are captured in anuncios")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No public register of granted licences was verified")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
