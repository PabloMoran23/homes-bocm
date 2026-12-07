"""Periana public notice board on the Diputación de Málaga electronic office.

The municipal Gestiona ``/board/`` route is currently disabled. The official
Diputación mirror exposes Periana's own notice list and its public document
lookup endpoint; this adapter captures every row and any associated files.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.malaga.es/periana/tablon-de-anuncios/"
MUNICIPAL_SITE_BOARD_URL = "https://www.periana.es/tablon-de-anuncios/"
MAX_PAGES = 100
USER_AGENT = "homes-municipio-periana/1.0 (public notice capture)"


def _iso_date(raw: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", raw or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _normalize(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(fragment="").geturl()


def parse_page(page_html: str, page_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one official list page, retaining every notice regardless of topic."""
    soup = BeautifulSoup(page_html, "html.parser")
    table = soup.select_one("table.grid")
    if table is None:
        raise ValueError(f"No se encontró la tabla oficial de anuncios: {page_url}")
    rows: list[dict[str, Any]] = []
    for tr in table.select("tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 4:
            continue
        values = [" ".join(cell.get_text(" ", strip=True).split()) for cell in cells[:4]]
        values = [re.sub(r"^(?:FECHA|TÍTULO|TITULO|UNIDAD TRAMITADORA|DESCRIPCIÓN|DESCRIPCION):\s*", "", value, flags=re.I) for value in values]
        published = _iso_date(values[0])
        title, unit, description = values[1:]
        form = tr.select_one("form[id^='form_']")
        form_id = form.select_one("input[name='ID']") if form else None
        record_id = form_id.get("value", "").strip() if form_id else ""
        if not title or not record_id:
            raise ValueError(f"Anuncio sin título o identificador en {page_url}")
        stable = "periana-sede-malaga-" + hashlib.sha256(record_id.encode("utf-8")).hexdigest()[:20]
        rows.append({
            "id": stable,
            "fuente": "sede_malaga_periana",
            "sede": "sede.malaga.es/periana",
            "documento_id": record_id,
            "url": page_url,
            "titulo": title,
            "fecha_publicacion": published,
            "unidad_tramitadora": unit,
            "descripcion": description,
        })

    # Follow only explicit same-host pagination links exposed by the source.
    next_pages = []
    for anchor in soup.select("a[href]"):
        label = " ".join(anchor.get_text(" ", strip=True).split()).lower()
        href = anchor.get("href", "")
        target = _normalize(urljoin(page_url, href))
        parsed = urlparse(target)
        current = urlparse(page_url)
        pagination_hint = bool(re.search(r"(?:page|pagina|pag|offset|start)=\d+", target, re.I))
        next_hint = label in {"siguiente", "next", "›", "»", "siguiente página"}
        if parsed.scheme in {"http", "https"} and parsed.netloc == current.netloc and (pagination_hint or next_hint):
            if target != _normalize(page_url):
                next_pages.append(target)
    return rows, list(dict.fromkeys(next_pages))


def _attachment_metadata(session: requests.Session, board_url: str, row: dict[str, Any]) -> list[dict[str, Any]]:
    """Read the public attachment index for one notice (no account required)."""
    detail_url = urljoin(board_url, "obtener_docs.php")
    response = session.post(
        detail_url,
        data={"ID": row["documento_id"], "ID_TKN": row["_token"]},
        headers={"X-Requested-With": "XMLHttpRequest", "Referer": board_url},
        timeout=30,
    )
    response.raise_for_status()
    try:
        docs = response.json()
    except (ValueError, json.JSONDecodeError) as exc:
        raise ValueError(f"Documento index no JSON para {row['documento_id']}") from exc
    if docs == 0 or docs == "0" or docs is None:
        return []
    if not isinstance(docs, list):
        raise ValueError(f"Documento index con formato inesperado para {row['documento_id']}")
    result = []
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        doc_id = str(doc.get("DOC_NUM") or "")
        filename = str(doc.get("NOM_FCH") or doc.get("NOM") or "")
        if not doc_id:
            continue
        result.append({
            "id": "periana-doc-" + hashlib.sha256(f"{row['documento_id']}|{doc_id}".encode()).hexdigest()[:20],
            "titulo": str(doc.get("NOM") or filename),
            "nombre_archivo": filename,
            "fecha_documento": str(doc.get("FEC") or "") or None,
            "documento_id": doc_id,
            # The source requires a public POST token for download rather than
            # exposing a reusable file URL in the notice HTML.
            "url": detail_url,
            "metodo": "POST getDocumentProcessFile_DOC",
            "url_descarga": urljoin(board_url, "../process.php?p=getDocumentProcessFile_DOC&t=0000"),
        })
    return result


class PerianaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the dedicated Periana board hosted by Diputación de Málaga."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.malaga.es/periana")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        pending = [board_url]
        seen: set[str] = set()
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        # A second official municipal-domain board URL is referenced in public
        # municipal notices. If it is inaccessible or exposes unparsed content,
        # retain the mirror results but mark the union as partial.
        try:
            website_board = requests.get(MUNICIPAL_SITE_BOARD_URL, timeout=30, headers={"User-Agent": USER_AGENT})
            if website_board.status_code not in {404, 410}:
                truncated = True
        except requests.RequestException:
            truncated = True
        while pending:
            page_url = _normalize(pending.pop(0))
            if page_url in seen:
                continue
            if pages >= MAX_PAGES:
                truncated = True
                break
            seen.add(page_url)
            try:
                response = session.get(page_url, timeout=30)
                response.raise_for_status()
                parsed, next_pages = parse_page(response.text, response.url)
            except Exception:
                if pages == 0:
                    raise
                truncated = True
                continue
            pages += 1
            soup = BeautifulSoup(response.text, "html.parser")
            forms = {f.select_one("input[name='ID']").get("value"): f
                     for f in soup.select("table.grid tr form[id^='form_']")
                     if f.select_one("input[name='ID']")}
            for record in parsed:
                form = forms[record["documento_id"]]
                token = form.select_one("input[id^='ID_TKN']")
                if token is None:
                    record["documentos"] = []
                    record["error_adjuntos"] = "Falta token público para consultar los documentos asociados"
                    truncated = True
                else:
                    record["_token"] = token.get("value", "")
                    try:
                        record["documentos"] = _attachment_metadata(session, response.url, record)
                    except Exception as exc:
                        record["documentos"] = []
                        record["error_adjuntos"] = f"{type(exc).__name__}: {exc}"[:300]
                        truncated = True
                    record.pop("_token", None)
                rows.setdefault(record["id"], record)
            for next_url in next_pages:
                if next_url in seen:
                    truncated = True
                elif next_url not in pending:
                    pending.append(next_url)
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un feed municipal fiable de planeamiento; la página de planeamiento municipal no expone un inventario estructurado vigente."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

