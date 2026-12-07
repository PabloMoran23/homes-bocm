"""Coripe municipal electronic notice board and planning document inventory."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://sede.coripe.es/tablon-1.0/do/entradaPublica?ine=41035"
PLANNING_URL = "https://www.coripe.es/es/ayuntamiento/plan-basico-de-ordenacion-municipal/"
USER_AGENT = "homes-municipio-coripe/1.0 (+public municipal data capture)"
MAX_PAGES = 100


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _iso(value: str) -> str | None:
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _parse_listing(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str], int | None, bool]:
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table#row")
    if table is None:
        raise ValueError(f"Not a Coripe electronic notice listing: {page_url}")
    records: list[dict[str, Any]] = []
    for row in table.select("tbody tr"):
        cells = [_clean(cell.get_text(" ", strip=True)) for cell in row.find_all("td", recursive=False)]
        if len(cells) < 12:
            continue
        ine, ref, category, doc_path = cells[:4]
        title, procedure, published, _, permanent_id, expires = cells[5:11]
        if ine != "41035" or not ref or not title:
            continue
        document_url = urljoin(page_url, doc_path)
        identity = f"41035|{ref}|{permanent_id or doc_path}"
        published_iso = _iso(published)
        records.append({
            "id": "coripe-tablon-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "tablon_municipal",
            "sede": "sede.coripe.es",
            "referencia": ref,
            "titulo": title,
            "categoria": category or None,
            "fecha_publicacion": published_iso,
            "fecha_fin": _iso(expires),
            "descripcion": title,
            "url": document_url,
            "url_listado": BOARD_URL,
            "adjuntos": [{"titulo": title, "url": document_url}],
            "estado_diligencia": cells[4] or None,
            "origen": procedure or None,
            "url_permanente_id": permanent_id or None,
            "fecha_publicacion_fuente": published or None,
            "celdas_fuente": {"codigo_entidad": ine, "referencia": ref, "categoria": category,
                              "extracto": title, "origen": procedure, "fecha": published,
                              "caducidad": expires},
        })
    next_urls: list[str] = []
    pager = table.find_parent("div", class_="displaytag")
    if pager:
        for anchor in pager.select("a[href]"):
            label = _clean(anchor.get_text(" ", strip=True)).lower()
            if label in {">", "siguiente", "next", "›", "»"}:
                href = anchor.get("href", "")
                if href and not href.startswith("javascript:"):
                    next_urls.append(urljoin(page_url, href))
    total = None
    count_text = _clean(soup.get_text(" ", strip=True))
    count = re.search(r"Registros:\s*(\d+)", count_text, re.I)
    if count:
        total = int(count.group(1))
    empty_confirmed = "Registros: 0" in count_text and "table#row" in page
    return records, list(dict.fromkeys(next_urls)), total, empty_confirmed


class CoripeAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != "sede.coripe.es":
            raise ValueError(f"Unexpected Coripe board host: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        pending = [board_url]
        seen_pages: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        while pending:
            if len(seen_pages) >= MAX_PAGES:
                truncated = True
                break
            current = pending.pop(0)
            if current in seen_pages:
                truncated = True
                continue
            seen_pages.add(current)
            try:
                response = session.get(current, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != "sede.coripe.es":
                    raise ValueError("Board redirected outside official municipal domain")
                rows, next_urls, declared_total, empty_confirmed = _parse_listing(response.text, response.url)
            except Exception:
                if records:
                    truncated = True
                    break
                raise
            for record in rows:
                records.setdefault(record["id"], record)
            for next_url in next_urls:
                if next_url in seen_pages:
                    truncated = True
                elif next_url not in pending:
                    pending.append(next_url)
            if not rows and not next_urls and not empty_confirmed:
                raise ValueError("The municipal board returned no notices without confirming an empty listing")
            if declared_total is not None and not pending and len(records) != declared_total:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(seen_pages)-1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.coripe.es":
            raise ValueError("Planning page redirected outside official municipal domain")
        soup = BeautifulSoup(response.text, "html.parser")
        documents: dict[str, dict[str, Any]] = {}
        for anchor in soup.select("a[href]"):
            title = _clean(anchor.get_text(" ", strip=True))
            url = urljoin(response.url, anchor["href"])
            parsed = urlparse(url)
            if parsed.hostname != "www.coripe.es" or not parsed.path.lower().endswith(".pdf"):
                continue
            if "/.galleries/pbom-fase-iii/" not in parsed.path.lower() and "etablonedicto_41035_" not in parsed.path.lower():
                continue
            key = "coripe-plan-" + hashlib.sha256(url.encode()).hexdigest()[:20]
            documents.setdefault(key, {"id": key, "municipio": "Coripe", "codigo_ine": "41035",
                "titulo": title or "Documento del Plan Básico de Ordenación Municipal de Coripe",
                "tipo": "planeamiento_urbanistico", "url": url, "inventory_url": PLANNING_URL,
                "source": "ayuntamiento", "origen": "PBOM fase III", "publication_ready": False,
                "geometry_status": "unavailable"})
        if not documents:
            raise ValueError("No Coripe PBOM documents found on the official planning page")
        return self._write(out_jsonl, list(documents.values()))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
