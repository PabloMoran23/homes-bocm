"""Public announcement board and published planning instruments for Ayala/Aiara."""
from __future__ import annotations

import ast
import hashlib
import html
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

MUNICIPAL_BOARD = "https://aiarakoudala.eus/es/ayuntamiento/tablon-de-anuncios"
BOARD_URL = "https://udalenegoitza.araba.eus/experta/web/tablonEdictos.do?opcion=0&entidad=AYALA&idioma=1"
BOARD_POST = "https://udalenegoitza.araba.eus/aiara/web/tablonEdictos.do"
PROJECTS_URL = "https://aiarakoudala.eus/es/ayuntamiento/areas-municipales/urbanismo"
USER_AGENT = "homes-municipio-ayala-anuncios/1.0"

_ENTRY = re.compile(r"listaJS\[j\]\s*=\s*(\[.*?\]);", re.S)
_DOC = re.compile(r"verDoc\((\d+)\);.*?>(.*?)</a>", re.S)
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+\d{1,2}:\d{2})?$")
_EMPTY = re.compile(r"no se han encontrado|no existen (?:edictos|anuncios)|sin resultados", re.I)


def _decode_js(value: str) -> str:
    value = value.replace(r"\/", "/")
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), value)


def _date(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _has_next_page(page: str) -> bool:
    return bool(re.search(r"(?:siguiente|next)[^<]{0,80}(?:p[aá]gina|page)|class=[\"']next[\"']", page, re.I))


def _result_entries(page: str) -> list[tuple[list[str], str]]:
    """Return the site's structured result arrays and their document markup."""
    matches = list(_ENTRY.finditer(page))
    entries: list[tuple[list[str], str]] = []
    for index, match in enumerate(matches):
        literal = re.sub(r"//\s*\d+", "", match.group(1)).replace(r"\/", "/")
        try:
            values = ast.literal_eval(literal)
        except (SyntaxError, ValueError) as exc:
            raise ValueError("El tablón devolvió un registro que no se pudo interpretar") from exc
        if not isinstance(values, list) or len(values) < 13:
            raise ValueError("El tablón devolvió un registro incompleto")
        end = matches[index + 1].start() if index + 1 < len(matches) else len(page)
        entries.append(([_decode_js(str(item)) for item in values], page[match.end():end]))
    return entries


def parse_board_page(page: str) -> list[dict]:
    """Parse one eXperta result response without filtering any publication."""
    entries = _result_entries(page)
    rows = []
    for values, block in entries:
        doc_id, reference, title, description = values[0], values[1], values[4], values[5]
        if not doc_id or not title:
            continue
        attachments = []
        for attachment_id, raw_label in _DOC.findall(block):
            label = _decode_js(raw_label)
            label = html.unescape(re.sub(r"<[^>]+>", " ", label)).strip()
            attachment_url = (
                "https://udalenegoitza.araba.eus/aiara/web/tablonEdictos.do"
                f"?opcion=6&idDoc={attachment_id}&entidad=AYALA&idioma=1"
            )
            attachments.append({"titulo": label or "Documento", "url": attachment_url})
        expediente = values[11].strip()
        row = {
            "id": f"ayala-experta-{doc_id}",
            "fuente": "experta-ayala",
            "sede": "udalenegoitza.araba.eus/aiara",
            "documento_id": doc_id,
            "url": BOARD_URL,
            "titulo": title.strip(),
            "fecha_publicacion": _date(values[6]),
            "fecha_fin": _date(values[7]),
            "expediente": expediente or None,
            "referencia": reference.strip() or None,
            "categoria": values[9].strip() or None,
            "procedimiento": values[10].strip() or None,
            "descripcion": html.unescape(re.sub(r"<[^>]+>", " ", description)).strip() or None,
            "url_boletin": values[12].strip() or None,
            "adjuntos": attachments,
        }
        rows.append(row)
    return rows


def parse_planning_page(page: str, url: str = PROJECTS_URL) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    heading = next((p for p in soup.select("p") if "Instrumentos de ordenación" in p.get_text(" ", strip=True)), None)
    if heading is None:
        raise ValueError("La página municipal ya no contiene el inventario de instrumentos urbanísticos")
    listing = heading.find_next("ul")
    if listing is None:
        raise ValueError("No se encontró la lista de instrumentos de ordenación")
    records = []
    for item in listing.find_all("li", recursive=False):
        title = item.find(string=True, recursive=False)
        title_text = " ".join(str(title or "").split()).rstrip(":")
        links = []
        for anchor in item.select("a[href]"):
            target = urljoin(url, anchor["href"])
            if urlparse(target).scheme in {"http", "https"}:
                links.append({"titulo": anchor.get_text(" ", strip=True), "url": target})
        if not title_text:
            title_text = " ".join(item.get_text(" ", strip=True).split())
        identity = hashlib.sha256((title_text + "|" + "|".join(d["url"] for d in links)).encode()).hexdigest()[:20]
        records.append({
            "id": f"ayala-plan-{identity}",
            "municipio": "Ayala / Aiara",
            "codigo_ine": "01010",
            "titulo": title_text,
            "tipo": "instrumento de ordenación urbanística",
            "url": url,
            "documentos": links,
            "source": "ayuntamiento",
            "origen": "inventario_municipal_de_instrumentos",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not records:
        raise ValueError("El inventario municipal de planeamiento no contiene instrumentos")
    return records


class AyalaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": USER_AGENT}
        initial = session.get(board_url, headers=headers, timeout=30)
        initial.raise_for_status()
        if "Expert@ TABLON DE EDICTOS" not in initial.content.decode("iso-8859-15", errors="replace"):
            raise ValueError("La URL no devolvió el tablón de edictos eXperta esperado")
        # Empty dates and empty select values remove the UI's default 90-day and
        # category filters so active publications of every type are requested.
        response = session.post(
            BOARD_POST,
            data={"opcion": "5", "tip_pub": "", "procedencia": "", "fechaDesde": "", "fechaHasta": "", "desc": "", "referencia": ""},
            headers={**headers, "Referer": board_url},
            timeout=45,
        )
        response.raise_for_status()
        page = response.content.decode("iso-8859-15", errors="replace")
        records = parse_board_page(page)
        if not records and not _EMPTY.search(BeautifulSoup(page, "html.parser").get_text(" ", strip=True)):
            raise ValueError("La consulta del tablón no confirmó una lista completa ni un resultado vacío")
        # eXperta currently returns the full filtered result in this one response.
        # An explicit next-page control is treated as an uncovered page.
        truncated = _has_next_page(page)
        if truncated:
            # Do not silently call a result complete if the site adds pagination.
            return BoardResult(board_url=board_url, anuncios=records, clicks=1, truncated=True)
        return BoardResult(board_url=board_url, anuncios=records, clicks=1, truncated=False)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PROJECTS_URL, headers={"User-Agent": USER_AGENT}, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(PROJECTS_URL).hostname:
            raise ValueError("Redirección inesperada en el inventario de planeamiento")
        return self._write(out_jsonl, parse_planning_page(response.text, response.url))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
