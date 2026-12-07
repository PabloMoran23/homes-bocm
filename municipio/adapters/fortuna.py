"""Lectores públicos del tablón Expert@ y del PGMO de Fortuna."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.fortuna.regiondemurcia.es/web/tablonEdictos.do?entidad=30020&idioma=1&opcion=0"
BOARD_POST_URL = "https://sede.fortuna.regiondemurcia.es/web/tablonEdictos.do?entidad=30020&idioma=1"
PLANNING_PAGE = "https://www.aytofortuna.es/es/index.asp?c=cjlurb&op=oftec&sc=serv"
PGMO_PDF = "https://www.aytofortuna.es/es/arch/oftec/PLANOS%20ALEGACIONES%20Y%20ERRORES%20MATERIALES.pdf"
USER_AGENT = "homes-municipio-fortuna/1.0 (public municipal notice capture)"
_ARRAY_START = re.compile(r"listaJS\s*\[\s*j\s*\]\s*=\s*\[")
_DOC = re.compile(r'verDoc\((\d+)\);.*?</i>\s*([^<]+)</a>', re.S)


def _js_string(source: str, pos: int) -> tuple[str, int]:
    """Read a single-quoted JS string and decode the escapes used by the JSP."""
    if source[pos] != "'":
        raise ValueError("expected JS string")
    pos += 1
    out: list[str] = []
    while pos < len(source):
        char = source[pos]
        pos += 1
        if char == "'":
            return "".join(out), pos
        if char != "\\":
            out.append(char)
            continue
        if pos >= len(source):
            break
        escaped = source[pos]
        pos += 1
        if escaped == "u" and pos + 4 <= len(source):
            try:
                out.append(chr(int(source[pos:pos + 4], 16)))
                pos += 4
                continue
            except ValueError:
                pass
        out.append({"/": "/", "'": "'", '"': '"', "\\": "\\", "n": "\n", "r": "\r", "t": "\t"}.get(escaped, escaped))
    raise ValueError("unterminated JS string")


def parse_notice_arrays(source: str) -> list[list[str]]:
    """Parse all notice arrays from one response (the JSP embeds a full list)."""
    rows: list[list[str]] = []
    for match in _ARRAY_START.finditer(source):
        pos = match.end()
        values: list[str] = []
        while pos < len(source):
            while pos < len(source) and (source[pos].isspace() or source[pos] == ","):
                pos += 1
            if pos >= len(source) or source[pos] == "]":
                break
            if source.startswith("//", pos):
                end = source.find("\n", pos)
                if end < 0:
                    break
                pos = end + 1
                continue
            if source[pos] != "'":
                break
            value, pos = _js_string(source, pos)
            values.append(value)
        if len(values) >= 12:
            rows.append(values)
    return rows


def _iso_date(value: str) -> str | None:
    value = value.strip()
    if not value:
        return None
    try:
        return datetime.strptime(value[:10], "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def _attachments(fragment: str) -> list[dict[str, str]]:
    attachments = []
    for match in _DOC.finditer(fragment):
        doc_id, title = match.groups()
        try:
            title = json.loads('"' + title.replace('\\"', '"').replace('"', '\\"') + '"')
        except json.JSONDecodeError:
            pass
        url = f"https://sede.fortuna.regiondemurcia.es/web/tablonEdictos.do?entidad=30020&idioma=1&opcion=6&idDoc={doc_id}"
        attachments.append({"titulo": html.unescape(title).strip(), "url": url})
    return attachments


def parse_board_page(source: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Extract the source rows without filtering by category, topic, or date."""
    arrays = parse_notice_arrays(source)
    assignments = list(_ARRAY_START.finditer(source))
    by_id: dict[str, dict[str, Any]] = {}
    for index, values in enumerate(arrays):
        if len(values) < 12:
            continue
        internal_id, publication_ref, public_type, public_category, title, description, published, withdrawn, organ, department, _unused2, expediente = values[:12]
        if not title.strip():
            continue
        start = assignments[index].start() if index < len(assignments) else 0
        end = assignments[index + 1].start() if index + 1 < len(assignments) else len(source)
        documents = _attachments(source[start:end])
        stable_key = publication_ref.strip() or internal_id.strip()
        identity = hashlib.sha256(f"fortuna|{urlparse(board_url).netloc}|{stable_key}".encode()).hexdigest()[:20]
        row: dict[str, Any] = {
            "id": f"fortuna-tablon-{identity}",
            "fuente": "fortuna_tablon_edictos",
            "sede": urlparse(board_url).netloc,
            "url": board_url,
            "titulo": html.unescape(title).strip(),
            "descripcion": re.sub(r"\s+", " ", BeautifulSoup(description, "html.parser").get_text(" ", strip=True)),
            "fecha_publicacion": _iso_date(published),
            "fecha_publicacion_fuente": published.strip() or None,
            "fecha_retirada": _iso_date(withdrawn),
            "fecha_retirada_fuente": withdrawn.strip() or None,
            "referencia": publication_ref.strip() or None,
            "expediente": expediente.strip() or None,
            "tipo_publicacion": public_type.strip() or None,
            "categoria": public_category.strip() or None,
            "organo": organ.strip() or None,
            "procedencia": department.strip() or organ.strip() or None,
            "documentos": documents,
            "documento_ids": [item["url"].rsplit("=", 1)[-1] for item in documents],
            "registro_fuente_id": internal_id.strip() or None,
        }
        by_id.setdefault(row["id"], row)
    return list(by_id.values())


def merge_notice_pages(pages: Iterable[str], board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Merge any server pages if a future version of the board adds pagination."""
    merged: dict[str, dict[str, Any]] = {}
    for page in pages:
        for row in parse_board_page(page, board_url):
            merged.setdefault(row["id"], row)
    return list(merged.values())


class FortunaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": USER_AGENT}
        initial = session.get(board_url, timeout=40, headers=headers)
        initial.raise_for_status()
        # Clear both date fields to ask the board for the full publicly searchable range.
        # No type, category, department, or text filters are submitted.
        response = session.post(
            BOARD_POST_URL,
            data={"opcion": "5", "idDoc": "", "tip_pub": "", "procedencia": "",
                  "fechaDesde": "01/01/1900", "fechaHasta": "31/12/2099", "desc": "", "referencia": ""},
            timeout=40,
            headers=headers,
        )
        response.raise_for_status()
        rows = parse_board_page(response.text, board_url)
        if not rows:
            text = BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True).lower()
            if not any(marker in text for marker in ("no se han encontrado", "sin resultados", "no existen anuncios")):
                raise ValueError("La respuesta pública no confirma un tablón vacío ni contiene anuncios")
        # The public JSP returns the complete query result in one response and exposes no pager.
        return BoardResult(board_url=board_url, anuncios=rows, clicks=0, truncated=False)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_PAGE, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser", from_encoding="ISO-8859-15")
        matching = [a for a in soup.select("a[href]") if "pgmo" in a.get_text(" ", strip=True).lower()]
        if not matching:
            raise ValueError("La página municipal de Urbanismo ya no enlaza el PGMO")
        row = {
            "id": "fortuna-pgmo-" + hashlib.sha256(PGMO_PDF.encode()).hexdigest()[:16],
            "municipio": "Fortuna",
            "codigo_ine": "30020",
            "titulo": "Plan General Municipal de Ordenación de Fortuna (PGMO)",
            "tipo": "PGMO",
            "url": PLANNING_PAGE,
            "url_documento": PGMO_PDF,
            "source": "ayuntamiento",
            "origen": "documentacion_oficina_tecnica",
            "fecha": None,
            "fecha_publicacion": None,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El inventario municipal publica el instrumento general, sin geometría de proyectos individuales.",
        }
        result = self._write(Path(out_jsonl), [row])
        return {**result, "source": PLANNING_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
