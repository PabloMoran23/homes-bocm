"""Adapter shell for the official La Fuente de San Esteban Gestiona board."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from datetime import datetime
from html import unescape
from urllib.request import Request, urlopen
from html.parser import HTMLParser
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


DIPUTACION_BOARD = (
    "https://www.lasalina.es/Aplicaciones/GestorInter.jsp?"
    "prestacion=anunciosayuntamientos&funcion=lstAnuncios&codmun=135"
)
MUNICIPAL_URBANISMO = "https://lafuentedesanesteban.es/urbanismo/"
DIPUTACION_PLANNING = (
    "https://www.lasalina.es/Aplicaciones/GestorInter.jsp?"
    "codMunicipio=135&funcion=VerNormasUrbanisticas&"
    "nombre=Fuente+de+San+Esteban+(La)&prestacion=NormasUrbanisticas"
)


class _PlanningTables(HTMLParser):
    """Extract each explicitly labeled document row from the official archive."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self.row: list[list[str]] = []
        self.cell: list[str] | None = None
        self.href: str | None = None
        self.in_link = False
        self.current_link_text: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "tr":
            self.row = []
        elif tag == "td":
            self.cell = []
        elif tag == "a" and attrs_dict.get("href"):
            self.href = attrs_dict["href"]
            self.current_link_text = []
            self.in_link = True

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell.append(data)
        if self.in_link:
            self.current_link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.in_link:
            self.links.append((self.href or "", " ".join("".join(self.current_link_text).split())))
            self.in_link = False
            self.href = None
        elif tag == "td" and self.cell is not None:
            self.row.append(self.cell)
            self.cell = None
        elif tag == "tr" and self.row:
            cells = [" ".join("".join(part).split()) for part in self.row]
            if len(cells) >= 2:
                label = re.sub(r"\s*:\s*$", "", cells[0]).strip()
                value = cells[1]
                if label and value:
                    self.rows.append({"label": label, "value": value})


def _iso_dmy(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value)
    if not match:
        return None
    try:
        return datetime(int(match[3]), int(match[2]), int(match[1])).date().isoformat()
    except ValueError:
        return None


def parse_planning_archive(html: str, municipal_html: str) -> dict[str, Any]:
    if not re.search(r"<h1[^>]*>\s*Informaci[oó]n Urban[ií]stica Municipal\s*</h1>", html, re.I):
        raise ValueError("Diputación page is not the municipal planning archive")
    if not re.search(r"NORMAS URBAN[IÍ]STICAS", municipal_html, re.I):
        raise ValueError("Municipal urbanism page no longer identifies its municipal norms")
    definitive = re.search(r"Aprobaci[oó]n\s+DEFINITIVA\s+de\s+Normas\s+urban[ií]sticas\s*\((\d{1,2})[-.]([A-Za-zÁÉÍÓÚáéíóú]+)[-.](\d{4})\)", municipal_html, re.I)
    if not definitive:
        raise ValueError("Municipal page no longer exposes the explicit definitive approval date")
    month_names = {
        "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
        "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
    }
    month = month_names.get(definitive[2].lower())
    if not month:
        raise ValueError("Unknown month in municipal planning approval date")
    approval_date = datetime(int(definitive[3]), month, int(definitive[1])).date().isoformat()
    # The source contains one row-value pair per document. Re-read records
    # table-by-table to retain each document's own date, title and type.
    docs: list[dict[str, Any]] = []
    for table in re.findall(r'<table\b[^>]*class="[^"]*table[^"]*"[^>]*>(.*?)</table>', html, re.I | re.S):
        table_parser = _PlanningTables()
        table_parser.feed(table)
        fields: dict[str, str] = {}
        for item in table_parser.rows:
            fields[item["label"].casefold()] = item["value"]
        doc_href = next((href for href, _ in table_parser.links if href), None)
        if not fields.get("titulo") or not doc_href:
            continue
        document_url = unescape(doc_href).replace(" ", "%20")
        if document_url.startswith("http://"):
            document_url = "https://" + document_url[len("http://"):]
        doc_date = _iso_dmy(fields.get("fecha", ""))
        identity = "|".join((document_url, fields.get("titulo", ""), fields.get("fecha", ""), fields.get("tipo", "")))
        docs.append({
            "id": "lasalina-plandoc-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20],
            "titulo": fields["titulo"],
            "descripcion": fields.get("descripción", fields.get("descripcion", "")),
            "categoria": fields.get("tipo"),
            "fecha": doc_date,
            "url": document_url,
        })
    if not docs:
        raise ValueError("Diputación planning archive exposes no document rows")
    # The municipal entry links the official BOCYL text for the definitive plan.
    bocyl = re.search(r'<a\b[^>]*href="([^\"]+)"[^>]*>\s*Normas Urban[ií]sticas Municipales\s+en el BOCYL', municipal_html, re.I)
    plan_url = urljoin(MUNICIPAL_URBANISMO, unescape(bocyl.group(1))) if bocyl else MUNICIPAL_URBANISMO
    canonical = MUNICIPAL_URBANISMO + "|" + DIPUTACION_PLANNING
    return {
        "id": "la-fuente-de-san-esteban-plan-" + hashlib.sha256(canonical.encode()).hexdigest()[:16],
        "municipio": "La Fuente de San Esteban",
        "codigo_ine": "37135",
        "titulo": "Normas Urbanísticas Municipales de La Fuente de San Esteban",
        "tipo": "Normas urbanísticas municipales",
        "fase": "aprobación definitiva",
        "fecha": None,
        "fecha_aprob": approval_date,
        "fecha_publicacion": None,
        "url": MUNICIPAL_URBANISMO,
        "url_documento": plan_url,
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "documentos": docs,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No verified project geometry available from these document feeds",
    }


class _MunicipalLinks(HTMLParser):
    """Collect visible links in the Diputación's dedicated municipal notice page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href:
            title = " ".join("".join(self._text).split())
            if title:
                self.links.append((self._href, title))
            self._href = None
            self._text = []


class LaFuenteDeSanEstebanAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://lafuentedesanesteban.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the Gestiona board with the Diputación's municipal-only list."""
        primary = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        by_id = {row["id"]: row for row in primary.anuncios}
        truncated = primary.truncated
        try:
            req = Request(DIPUTACION_BOARD, headers={
                "User-Agent": self.config.get("user_agent", "homes-municipio-la-fuente-de-san-esteban/1.0")
            })
            with urlopen(req, timeout=35) as response:
                raw = response.read(3_000_001)
                if len(raw) > 3_000_000:
                    raise ValueError("Diputación municipal notice page exceeds size limit")
                page = raw.decode(response.headers.get_content_charset() or "utf-8", "replace")
            if not re.search(r"<h1[^>]*>\s*Municipio:\s*Fuente de San Esteban\s*\(La\)", page, re.I):
                raise ValueError("Diputación response is not the verified La Fuente de San Esteban page")
            normalized = re.sub(r"\s+", " ", page).casefold()
            if "no se dispone de anuncios para este municipio" not in normalized:
                heading = re.search(r"<h4[^>]*>\s*Anuncios del municipio\s*</h4>(.*?)(?=<a\b[^>]*>\s*P[aá]gina Web Oficial del Municipio)", page, re.I | re.S)
                if not heading:
                    raise ValueError("Diputación notice section is not recognizable")
                links = _MunicipalLinks()
                links.feed(heading.group(1))
                if not links.links:
                    raise ValueError("Diputación page changed; no recognizable notice links or empty-state")
                for href, title in links.links:
                    if href.startswith(("#", "javascript:")):
                        continue
                    absolute = href if href.startswith(("http://", "https://")) else "https://www.lasalina.es" + (href if href.startswith("/") else "/" + href)
                    key = f"{absolute}|{title}"
                    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:20]
                    by_id.setdefault(digest, {
                        "id": "lasalina-37135-" + digest,
                        "fuente": "lasalina_anuncios_municipales",
                        "municipio": "La Fuente de San Esteban",
                        "url": absolute,
                        "fuente_url": DIPUTACION_BOARD,
                        "titulo": title,
                    })
        except Exception:
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=primary.clicks,
            truncated=truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        municipal = self._fetch(MUNICIPAL_URBANISMO)
        archive = self._fetch(DIPUTACION_PLANNING)
        record = parse_planning_archive(archive, municipal)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
        return {
            "status": "ok", "rows": 1, "documents": len(record["documentos"]),
            "sources": [MUNICIPAL_URBANISMO, DIPUTACION_PLANNING],
            "publication_ready": False,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def _fetch(self, url: str) -> str:
        req = Request(url, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-la-fuente-de-san-esteban/1.0")
        })
        with urlopen(req, timeout=35) as response:
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError(f"Planning source exceeds size limit: {url}")
            return body.decode(response.headers.get_content_charset() or "utf-8", "replace")
