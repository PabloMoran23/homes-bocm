"""Public Lorquí eXperta/PAEMUR notice board reader."""
from __future__ import annotations

import hashlib
import html
import json
import ast
import re
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.lorqui.regiondemurcia.es/web/tablonEdictos.do?opcion=0&entidad=30025&idioma=1"
BOARD_ACTION = "https://sede.lorqui.regiondemurcia.es/web/tablonEdictos.do?entidad=30025&idioma=1"
PLANNING_URL = "https://sitmurcia.carm.es/planeamiento-urbanistico"
_ARRAY = re.compile(r"listaJS\[j\]\s*=\s*\[(.*?)\]\s*;", re.S)
_DOC = re.compile(r"verDoc\((\d+)\)")
_TEXT = re.compile(r"<[^>]+>")
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_PAGE = re.compile(r"(?:pagina|page)=(\d+)", re.I)


def _iso(value: str) -> str | None:
    match = _DMY.search(value)
    if not match:
        return None
    try:
        d, m, y = map(int, match.groups())
        return date(y, m, d).isoformat()
    except ValueError:
        return None


def parse_notice_page(source: str, page_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse one result document; records are embedded in the portal's JS arrays."""
    arrays = list(_ARRAY.finditer(source))
    rows = []
    for index, match in enumerate(arrays):
        fragment = re.sub(r"//\s*\d+", "", match.group(1)).replace(r"\/", "/")
        try:
            fields = ast.literal_eval("[" + fragment + "]")
        except (ValueError, SyntaxError) as exc:
            raise ValueError("PAEMUR returned an unreadable notice record") from exc
        if len(fields) < 12:
            raise ValueError("PAEMUR notice record has an unexpected shape")
        # Document IDs are emitted in the rendered block immediately following
        # each JS row. Keep every attachment without downloading its contents.
        end = arrays[index + 1].start() if index + 1 < len(arrays) else len(source)
        doc_ids = list(dict.fromkeys(_DOC.findall(source[match.end():end])))
        record_id, publication_ref, _, _, title, expanded, published, withdrawn, office, description, procedure, expediente = fields[:12]
        title = html.unescape(str(title or "")).strip()
        if not title:
            continue
        attachments = [
            f"https://sede.lorqui.regiondemurcia.es/web/tablonEdictos.do?opcion=6&idDoc={doc}&entidad=30025&idioma=1"
            for doc in doc_ids
        ]
        stable_key = str(record_id or publication_ref or hashlib.sha256(title.encode()).hexdigest())
        rows.append({
            "id": f"lorqui-edictos-{stable_key}",
            "fuente": "paemur_lorqui",
            "sede": "sede.lorqui.regiondemurcia.es",
            "documento_id": str(record_id),
            "referencia_publicacion": str(publication_ref or ""),
            "url": page_url,
            "titulo": title,
            "descripcion": html.unescape(str(description or expanded or "")).strip(),
            "fecha_publicacion": _iso(str(published or "")),
            "fecha_fin": _iso(str(withdrawn or "")),
            "expediente": html.unescape(str(expediente or "")).strip() or None,
            "categoria": None,
            "procedimiento": html.unescape(str(procedure or "")).strip() or None,
            "organo": html.unescape(str(office or "")).strip() or None,
            "adjuntos": attachments,
            "raw": {"campos_portal": fields},
        })
    return rows


def _next_page(source: str, current_page: int) -> str | None:
    """Return a real next-page link when the portal emits one."""
    for href in re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', source, re.I | re.S):
        url, label = href
        text = html.unescape(_TEXT.sub(" ", label)).strip().lower()
        page_match = _PAGE.search(html.unescape(url))
        if page_match and int(page_match.group(1)) > current_page and ("siguiente" in text or int(page_match.group(1)) == current_page + 1):
            return urllib.parse.urljoin(BOARD_URL, html.unescape(url))
    return None


class LorquiAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ayuntamientodelorqui.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-lorqui/1.0")}
        timeout = float(self.config.get("timeout", 45))
        pages: list[str] = []
        urls: list[str] = []
        # The official page applies a recent-date default on first render.
        # Submit blank dates and blank type/procedencia/text filters to request
        # the complete public active board, irrespective of subject.
        first = opener.open(urllib.request.Request(board_url, headers=headers), timeout=timeout).read(2_000_001)
        truncated = len(first) > 2_000_000
        initial = first.decode("iso-8859-15", "replace")
        if "Expert@ TABLON DE EDICTOS" not in initial and "Tabl&oacute;n de Edictos" not in initial:
            raise ValueError("Official Lorquí eXperta board page is not available")
        form = {
            "opcion": "5", "idDoc": "", "tip_pub": "", "procedencia": "",
            "fechaDesde": "", "fechaHasta": "", "desc": "", "referencia": "",
        }
        request = urllib.request.Request(
            BOARD_ACTION, data=urllib.parse.urlencode(form).encode("ascii"),
            headers={**headers, "Referer": board_url, "Content-Type": "application/x-www-form-urlencoded"},
        )
        response = opener.open(request, timeout=timeout).read(2_000_001)
        if len(response) > 2_000_000:
            truncated = True
        pages.append(response.decode("iso-8859-15", "replace"))
        urls.append(board_url)
        # Follow exposed pagination links, guarding loops and repeated pages.
        seen = {board_url}
        page_num = 1
        while (next_url := _next_page(pages[-1], page_num)):
            if next_url in seen or page_num >= 100:
                truncated = True
                break
            seen.add(next_url)
            page_num += 1
            try:
                body = opener.open(urllib.request.Request(next_url, headers={**headers, "Referer": board_url}), timeout=timeout).read(2_000_001)
            except OSError:
                truncated = True
                break
            if len(body) > 2_000_000:
                truncated = True
            pages.append(body.decode("iso-8859-15", "replace"))
            urls.append(next_url)
            if len(body) > 2_000_000:
                break
        notices: dict[str, dict[str, Any]] = {}
        for page, page_url in zip(pages, urls):
            for row in parse_notice_page(page, page_url):
                notices.setdefault(row["id"], row)
        if not notices and not re.search(r"sin resultados|no existen edictos|no se han encontrado", " ".join(pages), re.I):
            raise ValueError("Lorquí board returned neither notices nor a confirmed empty-list message")
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=len(pages) - 1, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # CARM's official IDERM/STR page identifies the current general-plan
        # layer and its municipal update date. It is an index snapshot; detailed
        # instrument modification files remain in the official URBMurcia viewer.
        record = {
            "id": "lorqui-planeamiento-iderm-general-2006",
            "municipio": "Lorquí", "codigo_ine": "30025",
            "titulo": "Planeamiento general municipal de Lorquí (visor IDERM-STR)",
            "tipo": "planeamiento general", "fase": None,
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": PLANNING_URL,
            "url_documento": "https://urbmurcia.carm.es/urbmurcia/faces/pla/query.jsp",
            "source": "CARM-IDERM-STR", "origen": "planeamiento_municipal",
            "descripcion": "El índice oficial de SIT Murcia/IDERM indica que Lorquí dispone de información de planeamiento general en el visor, actualizada en marzo de 2006. La consulta de expedientes y modificaciones se realiza en URBMurcia.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "El índice territorial no entrega geometría municipal en este registro; consulte el visor oficial.",
        }
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
