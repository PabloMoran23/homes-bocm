"""Public Arratzua-Ubarrundia eXperta notice board and PGOU inventory."""
from __future__ import annotations

import ast
import hashlib
import html
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = (
    "https://udalenegoitza.araba.eus/arratzua-ubarrundia/web/"
    "tablonEdictos.do?opcion=0&entidad=ARRAZUA&idioma=1"
)
BOARD_FORM_URL = "https://udalenegoitza.araba.eus/arratzua-ubarrundia/web/tablonEdictos.do?entidad=ARRAZUA&idioma=1"
PLANNING_PAGE = "https://arratzua-ubarrundia.eus/es/ayuntamiento/normativa-municipal/normativa-urbanistica"
PLANNING_LINK = "https://web.araba.eus/es/urbanismo/planeamiento-urbanistico"
_LIST_ITEM = re.compile(r"listaJS\[j\]\s*=\s*(\[.*?\])\s*;", re.S)
_ATTACHMENT = re.compile(r'verDoc\((\d+)\).*?>([^<]*)</a>', re.S | re.I)
_ISO_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+\d{1,2}:\d{2})?$")
_USER_AGENT = "homes-municipio-arratzua-ubarrundia/1.0"


def _iso_date(value: str) -> str | None:
    match = _ISO_DMY.match(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _js_array(source: str) -> list[str]:
    """Decode the board's array of quoted JavaScript strings."""
    source = re.sub(r",\s*//[^\r\n]*", ",", source)
    value = ast.literal_eval(source.replace("\\/", "/"))
    if not isinstance(value, list):
        raise ValueError("eXperta list item is not an array")
    return [str(item) if item is not None else "" for item in value]


def _js_unescape(value: str) -> str:
    try:
        return ast.literal_eval('"' + value + '"')
    except (SyntaxError, ValueError):
        return value


def parse_board_response(body: str, board_url: str) -> list[dict]:
    """Parse one eXperta response, preserving all rows and source fields."""
    if "function cargarLista()" not in body or 'parent.jQuery("#listaTablon")' not in body:
        raise ValueError("response is not an eXperta notice-board result")

    rows = []
    matches = list(_LIST_ITEM.finditer(body))
    for index, match in enumerate(matches):
        fields = _js_array(match.group(1))
        if len(fields) < 12:
            raise ValueError("incomplete eXperta notice row")
        source_id = fields[0].strip()
        title = html.unescape(fields[4]).strip()
        if not source_id or not title:
            continue

        identity = f"udalenegoitza.araba.eus|ARRAZUA|{source_id}"
        rows.append({
            "id": "arratzua-ubarrundia-edict-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "eXperta_Araba",
            "fuente_id": source_id,
            "url": board_url,
            "titulo": title,
            "descripcion": html.unescape(fields[4]).strip(),
            "fecha_publicacion": _iso_date(fields[6]),
            "fecha_fin": _iso_date(fields[7]),
            "categoria": html.unescape(fields[8]).strip() or None,
            "expediente": html.unescape(fields[11]).strip() or None,
            "referencia": html.unescape(fields[1]).strip() or None,
            "procedimiento": None,
            "adjuntos": [],
        })

    # eXperta first emits its data arrays and then renders their matching HTML
    # blocks. Pair each block with its notice by the rendered title.
    render_blocks = re.findall(r'dHtml\s*\+=\s*"<h6>(.*?)</h6>";(.*?)(?=dHtml\s*\+=\s*"<hr>")', body, re.S)
    for row, (raw_title, segment) in zip(rows, render_blocks):
        rendered_title = html.unescape(_js_unescape(raw_title))
        if rendered_title.strip() != row["titulo"]:
            continue
        for doc in _ATTACHMENT.finditer(segment):
            doc_id, label = doc.groups()
            row["adjuntos"].append({
                "titulo": html.unescape(_js_unescape(label)).strip(),
                "url": (
                    "https://udalenegoitza.araba.eus/arratzua-ubarrundia/web/"
                    f"tablonEdictos.do?opcion=6&idDoc={doc_id}&entidad=ARRAZUA&idioma=1"
                ),
                "documento_id": doc_id,
            })
    return rows


class ArratzuaUbarrundiaAyuntamientoAdapter(AyuntamientoAdapter):
    """eXperta board reader plus the official municipal planning index."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != "udalenegoitza.araba.eus":
            raise ValueError(f"unexpected eXperta board host: {board_url}")
        session = requests.Session()
        headers = {"User-Agent": _USER_AGENT}
        page = session.get(board_url, timeout=35, headers=headers)
        page.raise_for_status()
        if urlparse(page.url).hostname != "udalenegoitza.araba.eus":
            raise ValueError(f"unexpected eXperta redirect: {page.url}")

        # The public board defaults to a rolling 90-day range. Widen it so
        # notices in the exposed historical range are included as well.
        response = session.post(
            BOARD_FORM_URL,
            params={"entidad": "ARRAZUA", "idioma": "1"},
            data={
                "opcion": "5", "idDoc": "", "tip_pub": "", "procedencia": "",
                "fechaDesde": "01/01/1900", "fechaHasta": "31/12/2099",
                "desc": "", "referencia": "",
            },
            timeout=45,
            headers=headers,
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != "udalenegoitza.araba.eus":
            raise ValueError(f"unexpected eXperta result redirect: {response.url}")
        rows = parse_board_response(response.content.decode("iso-8859-15", errors="replace"), board_url)
        # This eXperta result is one server-rendered result set; it exposes no
        # page controls or continuation token. The wide date query is complete.
        return BoardResult(board_url=board_url, anuncios=rows, clicks=1, truncated=False)

    @staticmethod
    def parse_planning_inventory(source_html: str) -> list[dict]:
        soup = BeautifulSoup(source_html, "html.parser")
        rows = []
        for link in soup.select("section.documents a[href]"):
            title = link.get_text(" ", strip=True)
            target = urljoin(PLANNING_PAGE, link.get("href", ""))
            if title != "Plan General de Ordenación Urbana (PGOU) y sus modificaciones":
                continue
            if target != PLANNING_LINK:
                raise ValueError(f"unexpected official planning destination: {target}")
            rows.append({
                "id": "arratzua-ubarrundia-pgou",
                "municipio": "Arratzua-Ubarrundia",
                "codigo_ine": "01008",
                "titulo": title,
                "tipo": "planeamiento_urbanistico",
                "url": target,
                "inventory_url": PLANNING_PAGE,
                "source": "ayuntamiento_y_diputacion",
                "origen": "normativa_urbanistica_municipal",
                "publication_ready": False,
                "geometry_status": "unavailable",
            })
        if len(rows) != 1:
            raise ValueError("municipal PGOU link is missing or ambiguous")
        return rows

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(PLANNING_PAGE, timeout=35, headers={"User-Agent": _USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "arratzua-ubarrundia.eus":
            raise ValueError(f"unexpected planning page redirect: {response.url}")
        rows = self.parse_planning_inventory(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        import json
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_PGOU_index"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
