"""Public notice board reader for Granja de Torrehermosa.

The Diputación de Badajoz portal supplies the municipality's official tablon
as JSON. Its DataTables paging is client side; each request returns the full
record array, which is walked in UI-sized pages here to avoid dropping rows.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any, Callable, Iterable
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&ent_id=37&idioma=1"
HOME_URL = "https://accede.dip-badajoz.es/portal/entidades.do?ent_id=37&idioma=1"
API_URL = "https://accede.dip-badajoz.es/sede/tablonElectronico.do?ent_id=37&idioma=1"
PAGE_SIZE = 10
MAX_SUBSECTIONS = 100
_TOKEN = re.compile(r"value=['\"]([^'\"]+)['\"]\s+name=['\"]CSRFToken['\"]", re.I)


def _iso(value: str | None) -> str | None:
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _pages(rows: list[dict[str, Any]], size: int = PAGE_SIZE) -> Iterable[list[dict[str, Any]]]:
    """Yield the pages shown by the board's client-side DataTables widget."""
    if size < 1:
        raise ValueError("page size must be positive")
    for offset in range(0, len(rows), size):
        yield rows[offset:offset + size]


def parse_payload(payload: dict[str, Any], board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Normalize all source documents and expediente notices in one payload."""
    if payload.get("error"):
        raise ValueError(f"tablón returned an error: {payload.get('msgError') or payload['error']}")
    if not isinstance(payload.get("listaDocumentos"), list) or not isinstance(payload.get("listaExpedientes"), list):
        raise ValueError("tablón response lacks public document/expediente arrays")
    records: dict[str, dict[str, Any]] = {}
    for kind, key in (("documento", "listaDocumentos"), ("expediente", "listaExpedientes")):
        raw_rows = payload[key]
        for page in _pages(raw_rows):
            for item in page:
                if kind == "documento":
                    doc_id = str(item.get("docId") or item.get("docCveCodificado") or "").strip()
                    title = str(item.get("docNom") or "").strip()
                    if not doc_id or not title:
                        raise ValueError("public document row has no stable document id or title")
                    target = urllib.parse.urljoin("https://accede.dip-badajoz.es/", str(item.get("docUrl") or "").replace("&amp;", "&"))
                    identity = f"documento|{doc_id}"
                    rec: dict[str, Any] = {
                        "documento_id": doc_id,
                        "url": target,
                        "titulo": title,
                        "fecha_publicacion": _iso(item.get("docFpu")),
                        "fecha_fin": _iso(item.get("docFca")),
                        "adjuntos": [target] if target else [],
                        "raw": {k: v for k, v in item.items() if k not in {"docUrl"}},
                    }
                    if item.get("docCve"):
                        rec["csv"] = item["docCve"]
                else:
                    doc_id = str(item.get("idExp") or "").strip()
                    title = str(item.get("nombre") or "").strip()
                    if not doc_id or not title:
                        raise ValueError("public expediente row has no stable id or title")
                    identity = f"expediente|{doc_id}"
                    rec = {
                        "expediente": f"{item.get('anno', '')}/{item.get('codigo', '')}".strip("/"),
                        "documento_id": doc_id,
                        "url": board_url,
                        "titulo": title,
                        "fecha_publicacion": _iso(item.get("fechaPublicacion")),
                        "fecha_fin": _iso(item.get("fechaCaducidad")),
                        "procedimiento": item.get("tipoDes") or None,
                        "raw": dict(item),
                    }
                stable_id = "badajoz-granja-" + hashlib.sha256(f"{board_url}|{identity}".encode()).hexdigest()[:24]
                rec.update({"id": stable_id, "fuente": "tablon_diputacion", "sede": "accede.dip-badajoz.es", "url_fuente": board_url})
                records.setdefault(stable_id, rec)
    return list(records.values())


class GranjaDeTorrehermosaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://accede.dip-badajoz.es")
        self._opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())

    def _fetch_text(self, url: str, data: bytes | None = None, headers: dict[str, str] | None = None) -> str:
        request = urllib.request.Request(url, data=data, headers={"User-Agent": "homes-municipio-granja-de-torrehermosa/1.0", **(headers or {})})
        with self._opener.open(request, timeout=40) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError(f"public source exceeds the 4 MB response limit: {url}")
            return body.decode(charset, "replace")

    def _fetch_payload(self, subseccion: str, token: str, referer: str) -> dict[str, Any]:
        data = urllib.parse.urlencode({
            "opcion": "consultar", "opc_id": "268", "ent_id": "37",
            "subseccion": subseccion, "CSRFToken": token,
        }).encode()
        raw = self._fetch_text(API_URL, data, {"Referer": referer, "X-Requested-With": "XMLHttpRequest", "Accept": "application/json"})
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("tablón returned a non-object JSON response")
        return parsed

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Fetch the specific public listing, using its session token for AJAX.
        html = self._fetch_text(board_url)
        token_match = _TOKEN.search(html)
        if not token_match:
            raise ValueError(f"public board did not expose a CSRF token: {board_url}")
        token = token_match.group(1)
        queue = ["TABLONVIRTUAL"]
        seen: set[str] = set()
        rows: dict[str, dict[str, Any]] = {}
        requests = 0
        truncated = False
        while queue:
            subsection = queue.pop(0)
            if subsection in seen:
                truncated = True
                continue
            if len(seen) >= MAX_SUBSECTIONS:
                truncated = True
                break
            seen.add(subsection)
            try:
                payload = self._fetch_payload(subsection, token, board_url)
                requests += 1
                parsed = parse_payload(payload, board_url)
            except Exception:
                truncated = True
                continue
            for record in parsed:
                rows.setdefault(record["id"], record)
            for child in payload.get("listaSubsecciones") or []:
                code = str(child.get("cod") or "").strip() if isinstance(child, dict) else ""
                if code:
                    if code in seen or code in queue:
                        truncated = True
                    else:
                        queue.append(code)
        if not requests:
            raise ValueError(f"no public board page could be read: {board_url}")
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, requests - 1), truncated=truncated)

    # This municipality has a verified planning record at the Junta de
    # Extremadura's official SITEX register. Keep the standard project output
    # with the currently verified plan record and no invented geometry.
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._sitex_projects()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=36619"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def _sitex_projects(self) -> list[dict[str, Any]]:
        url = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
        content = self._fetch_text(url)
        from html.parser import HTMLParser

        class RegistryRows(HTMLParser):
            def __init__(self):
                super().__init__(convert_charrefs=True)
                self.in_row = False
                self.in_cell = False
                self.in_anchor = False
                self.cell: list[str] = []
                self.row: list[str] = []
                self.href = ""
                self.rows: list[tuple[list[str], str]] = []

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                attrs_map = dict(attrs)
                if tag == "tr":
                    self.in_row, self.row, self.href = True, [], ""
                elif tag == "td" and self.in_row:
                    self.in_cell, self.cell = True, []
                elif tag == "a" and self.in_row:
                    self.in_anchor = True
                    self.href = attrs_map.get("href") or self.href

            def handle_data(self, data: str) -> None:
                if self.in_cell and data.strip():
                    self.cell.append(" ".join(data.split()))

            def handle_endtag(self, tag: str) -> None:
                if tag == "td" and self.in_cell:
                    self.row.append(" ".join(self.cell).strip())
                    self.in_cell = False
                elif tag == "a":
                    self.in_anchor = False
                elif tag == "tr" and self.in_row:
                    if self.row:
                        self.rows.append((self.row, self.href))
                    self.in_row = False

        parser = RegistryRows()
        parser.feed(content)
        records: list[dict[str, Any]] = []
        for cells, href in parser.rows:
            # RIPU table columns: deposit reference/date, plan reference,
            # municipality, current status, detail link.
            if len(cells) < 5 or cells[3].strip().casefold() != "granja de torrehermosa":
                continue
            deposit = _iso(cells[1])
            pto_id = re.search(r"ptofigura=(\d+)", href)
            if not pto_id:
                continue
            reference = cells[2]
            records.append({
                "id": f"granja-sitex-{pto_id.group(1)}", "municipio": "Granja de Torrehermosa",
                "codigo_ine": "06059", "titulo": f"Instrumento de planeamiento {reference}",
                "tipo": reference.split(".", 1)[0], "fase": cells[4], "fecha": None,
                "fecha_aprob": None, "fecha_publicacion": None, "fecha_deposito": deposit,
                "url": url, "url_documento": urllib.parse.urljoin("https://sitex.juntaex.es", href),
                "source": "ayuntamiento", "origen": "SITEX", "referencia_planeamiento": reference,
                "lat": None, "lon": None, "geometry": None, "publication_ready": False,
                "geometry_status": "El registro no aporta geometría en esta fila",
            })
        if not records:
            raise ValueError("SITEX RIPU no expuso filas verificables de Granja de Torrehermosa")
        return records

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
