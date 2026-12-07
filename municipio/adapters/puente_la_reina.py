"""Public notice board reader for Puente la Reina / Gares (Sedipualb@)."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse, parse_qs

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD = "https://sedeelectronica.puentelareina.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
RSS = "https://sedeelectronica.puentelareina.es/tablondeanuncios/tablon_rss.aspx"
BASE = "https://sedeelectronica.puentelareina.es/tablondeanuncios/"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
SIUN_DEFAULT_API = "https://administracionelectronica.navarra.es/SIUN_Consulta/api/"
DATE_RANGE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})\s*-\s*(\d{1,2}/\d{1,2}/\d{4})")
DMY = re.compile(r"\d{1,2}/\d{1,2}/\d{4}")


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def _notice_id(url: str) -> str | None:
    value = parse_qs(urlparse(url).query).get("id", [None])[0]
    return value if value and value.isdigit() else None


def parse_list(html: str, page_url: str = BOARD) -> list[dict[str, Any]]:
    """Parse all notice rows from one official list/archive page."""
    soup = BeautifulSoup(html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="anuncio.aspx?id="]'):
        url = urljoin(page_url, anchor.get("href", ""))
        code = _notice_id(url)
        if not code:
            continue
        tr = anchor.find_parent("tr")
        if tr is None:
            continue
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all(["td", "th"], recursive=False)]
        if not cells:
            cells = [cell.get_text(" ", strip=True) for cell in tr.select("td, th")]
        title = anchor.get_text(" ", strip=True)
        if not title:
            title = next((text for text in cells if text and not DATE_RANGE.search(text)), "")
        date_text = next((text for text in cells if DATE_RANGE.search(text)), "")
        date_match = DATE_RANGE.search(date_text)
        published = _iso(date_match.group(1)) if date_match else None
        end = _iso(date_match.group(2)) if date_match else None
        rows[code] = {
            "id": f"sedipualba-pr31206-{code}",
            "fuente": "sedipualba",
            "sede": "sedeelectronica.puentelareina.es",
            "documento_id": code,
            "url": url,
            "titulo": title,
            "fecha_publicacion": published,
            "fecha_fin": end,
            "celdas": {"fecha_texto": date_text} if date_text else {},
        }
    return list(rows.values())


def parse_detail(html: str, detail_url: str) -> dict[str, Any]:
    """Extract detail dates, source category and publicly linked documents."""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    out: dict[str, Any] = {}
    start = re.search(r"Expuesto\s+(?:actualmente|anteriormente)\s+desde\s+el\s+d[ií]a\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    end = re.search(r"al\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if start:
        out["fecha_publicacion"] = _iso(start.group(1))
    if end:
        out["fecha_fin"] = _iso(end.group(1))
    code = re.search(r"C[oó]digo\s+de\s+anuncio\s*:\s*(\d+)", text, re.I)
    if code:
        out["expediente"] = code.group(1)
    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select('a[href]'):
        href = urljoin(detail_url, anchor.get("href", ""))
        parsed = urlparse(href)
        if parsed.hostname != urlparse(BASE).hostname or "/documento.aspx" not in parsed.path:
            continue
        label = anchor.get_text(" ", strip=True)
        key = href
        attachments.setdefault(key, {"titulo": label or "Documento del anuncio", "url": href})
    if attachments:
        out["adjuntos"] = list(attachments.values())
    # Keep description only when the page exposes a distinct descriptive field.
    for label in soup.select("label, .campoNombre, .etiqueta"):
        if "descripci" in label.get_text(" ", strip=True).lower():
            value = label.find_next(class_=re.compile("campo|valor|dato", re.I))
            if value and value.get_text(" ", strip=True):
                out["descripcion"] = value.get_text(" ", strip=True)
                break
    return out


def parse_rss(content: bytes) -> list[dict[str, Any]]:
    """Parse the seat's published-notices RSS feed as a second public index."""
    root = ET.fromstring(content)
    out = []
    for item in root.findall("./channel/item"):
        link = (item.findtext("link") or "").strip()
        code = _notice_id(link)
        title = (item.findtext("title") or "").strip()
        if not code or not title:
            continue
        published = None
        date_text = (item.findtext("pubDate") or "").strip()
        if date_text:
            try:
                published = parsedate_to_datetime(date_text).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                pass
        out.append({
            "id": f"sedipualba-pr31206-{code}",
            "fuente": "sedipualba",
            "sede": "sedeelectronica.puentelareina.es",
            "documento_id": code,
            "url": link,
            "titulo": title,
            "fecha_publicacion": published,
            "fecha_fin": None,
            "celdas": {"rss_pub_date": date_text} if date_text else {},
        })
    return out


class PuenteLaReinaAdapter(AyuntamientoAdapter):
    """Unions the active official board and every public archive page."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._read_proyectos()
        self._write_jsonl(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": "siun-navarra"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text(json.dumps({"source": "siun-navarra", "rows": result["rows"]}, ensure_ascii=False, indent=2), encoding="utf-8")
        return result

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def _read_proyectos(self) -> list[dict[str, Any]]:
        api = str(self.config.get("siun_api_base") or SIUN_DEFAULT_API).rstrip("/") + "/"
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-puente-la-reina/1.0")})
        municipal = session.get(urljoin(api, "Municipios"), timeout=40)
        municipal.raise_for_status()
        municipality = next((item for item in municipal.json()
                             if "PUENTE LA REINA" in item.get("denominacion", "").upper()
                             and "GARES" in item.get("denominacion", "").upper()), None)
        if municipality is None:
            raise RuntimeError("SIUN no devuelve Puente la Reina / Gares en su catálogo municipal")
        municipality_id = int(municipality["idMunicipio"])
        filters = {
            "municipios": [municipality_id],
            "entidadesPoblacion": [],
            "tiposInstrumento": [],
            "aprobadoPosterior": True,
        }
        page_size = 25
        first = session.post(urljoin(api, "Instrumentos/PG/default/false/0/25"), json=filters, timeout=40)
        first.raise_for_status()
        response = first.json()
        info = response.get("pagedInfo") or {}
        total = int(info.get("totalElements", len(response.get("currentPage") or [])))
        if total > 2500:
            raise RuntimeError(f"SIUN lista {total} instrumentos; revisar el límite del adaptador")
        summaries = list(response.get("currentPage") or [])
        for offset in range(page_size, total, page_size):
            page = session.post(urljoin(api, f"Instrumentos/PG/default/false/{offset}/{page_size}"), json=filters, timeout=40)
            page.raise_for_status()
            summaries.extend(page.json().get("currentPage") or [])
        if len(summaries) < total:
            raise RuntimeError(f"SIUN devolvió {len(summaries)} de {total} instrumentos")
        rows: list[dict[str, Any]] = []
        for summary in summaries:
            instrument_id = int(summary["idInstrumento"])
            detail_response = session.get(urljoin(api, f"Instrumentos/{instrument_id}"), timeout=40)
            detail_response.raise_for_status()
            detail = detail_response.json()
            documents = [
                {"titulo": document.get("denominacion") or "Documento", "url": document["rutaFichero"]}
                for document in detail.get("instrumentosDocumentos", [])
                if document.get("rutaFichero", "").startswith(("https://", "http://"))
            ]
            procedures = []
            for step in detail.get("tramites", []):
                procedures.append({
                    key: ((step.get(key) or "")[:10] if key in ("fecha", "fechaResolucion") else step.get(key))
                    for key in ("fecha", "fechaResolucion", "numBon", "numAnuncio", "descripcion")
                    if step.get(key) is not None
                } | {
                    key: step.get(key, {}).get("denominacion")
                    for key in ("fase", "resolucion", "observaciones", "administracionActuante")
                    if isinstance(step.get(key), dict) and step[key].get("denominacion")
                })
            fecha_aprob = (detail.get("fechaDefinitiva") or "")[:10] or None
            fecha_inicio = (detail.get("fechaInicial") or "")[:10] or None
            rows.append({
                "id": f"siun-pr31206-{instrument_id}",
                "municipio": "Puente la Reina / Gares",
                "titulo": detail.get("denominacion") or summary.get("denominacion") or "",
                "tipo": "planeamiento_urbanistico",
                "tipo_instrumento": (detail.get("tipoInstrumento") or {}).get("denominacion")
                if isinstance(detail.get("tipoInstrumento"), dict)
                else (detail.get("tipoInstrumento") or summary.get("tipoInstrumento")),
                "fecha": fecha_aprob,
                "fecha_aprob": fecha_aprob,
                "fecha_inicio": fecha_inicio,
                "url": f"https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumento/{instrument_id}",
                "source": "siun-navarra",
                "origen": "inventario_planeamiento_municipal",
                "expediente": detail.get("numExpediente"),
                "descripcion": detail.get("descripcion"),
                "documentos": documents,
                "procedimiento": procedures,
                "vigente": bool(detail.get("vigencia")),
                "anulado": bool(detail.get("anulado")),
                "extinguido": bool(detail.get("extinguido")),
            })
        return sorted(rows, key=lambda row: row["id"])

    def _evidence(self, name: str, content: str) -> None:
        directory = self.config.get("evidence_dir")
        if directory:
            path = Path(str(directory)) / "puente-la-reina" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-puente-la-reina/1.0")})
        seen: dict[str, dict[str, Any]] = {}
        truncated = False
        pages_visited = 0

        def fetch(url: str, name: str) -> str:
            response = session.get(url, timeout=40)
            response.raise_for_status()
            body = response.text
            self._evidence(name, body)
            return body

        # Current notices list.
        active = fetch(board_url, "active-list.html")
        pages_visited += 1
        active_rows = parse_list(active, board_url)
        if not active_rows and "Tablón de anuncios" not in active:
            raise RuntimeError(f"La respuesta no parece el tablón oficial: {board_url}")
        for row in active_rows:
            seen.setdefault(row["documento_id"], row)

        # Official RSS is another exposed index of currently published notices.
        # Union it with the HTML list so one presentation cannot hide a record.
        rss_url = str(self.config.get("rss_url") or RSS)
        try:
            response = session.get(rss_url, timeout=40)
            response.raise_for_status()
            rss_content = response.content
            self._evidence("active-rss.xml", response.text)
            pages_visited += 1
            for row in parse_rss(rss_content):
                seen.setdefault(row["documento_id"], row)
        except (requests.RequestException, ET.ParseError):
            truncated = True

        # Public archive: ASP.NET page selector lists all exposed pages. Do not
        # use date, category or keyword filters.
        archive_url = str(self.config.get("archive_url") or ARCHIVE)
        first = fetch(archive_url, "archive-page-001.html")
        pages_visited += 1
        soup = BeautifulSoup(first, "html.parser")
        options = soup.select(f'select[name="{PAGE_SELECT}"] option')
        if not options:
            truncated = True
        total_pages = len(options) or 1
        if total_pages > 100:
            total_pages = 100
            truncated = True
        archive_pages = [first]
        for page_index in range(1, total_pages):
            form = soup.select_one("form")
            if form is None:
                truncated = True
                break
            payload: dict[str, str] = {}
            for field in form.select('input[type="hidden"][name]'):
                payload[field["name"]] = field.get("value", "")
            for select in form.select("select[name]"):
                selected = select.select_one("option[selected]") or select.select_one("option")
                payload[select["name"]] = selected.get("value", "") if selected else ""
            payload[PAGE_SELECT] = str(page_index)
            payload["__EVENTTARGET"] = PAGE_SELECT
            payload["__EVENTARGUMENT"] = ""
            try:
                response = session.post(archive_url, data=payload, timeout=40)
                response.raise_for_status()
                body = response.text
                self._evidence(f"archive-page-{page_index + 1:03d}.html", body)
            except requests.RequestException:
                truncated = True
                break
            pages_visited += 1
            new_soup = BeautifulSoup(body, "html.parser")
            selected = new_soup.select_one(f'select[name="{PAGE_SELECT}"] option[selected]')
            if selected is None or selected.get("value") != str(page_index):
                truncated = True
                break
            soup = new_soup
            archive_pages.append(body)

        for archive_html in archive_pages:
            for row in parse_list(archive_html, archive_url):
                seen.setdefault(row["documento_id"], row)

        # Detail pages carry official publication timestamps and attachment URLs.
        for code, row in list(seen.items()):
            detail_url = row["url"]
            try:
                detail_html = fetch(detail_url, f"notice-{code}.html")
                pages_visited += 1
                detail = parse_detail(detail_html, detail_url)
                for key, value in detail.items():
                    if value and (not row.get(key) or key == "adjuntos"):
                        row[key] = value
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(seen.values()), clicks=max(0, pages_visited - 1), truncated=truncated)
