"""Fuentes oficiales de planeamiento de Belmonte de Miranda."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

URBANISMO_URL = "https://www.belmontedemiranda.es/urbanismo"
NORMATIVA_URL = "https://www.belmontedemiranda.es/normativa-urbanistica"
RPGUR_URL = "https://www54.asturias.es/rpgur/action/gestionConsulta?idInstrumento=349&method=retrieve"
_DOCUMENT_HOST = "www.belmontedemiranda.es"
_DOC_ID = re.compile(r"/documents/\d+/\d+/[^/]+/([0-9a-f-]{36})(?:\?|$)", re.I)


class _Links(HTMLParser):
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
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((" ".join("".join(self._text).split()), self._href))
            self._href = None
            self._text = []


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._link_text = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)
        if self._href is not None:
            self._link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((" ".join("".join(self._link_text).split()), self._href))
            self._href = None
            self._link_text = []

def parse_planning_documents(document: str, page_url: str = URBANISMO_URL) -> list[dict]:
    """Return the complete set of municipal priority-plan document packages."""
    parser = _Links()
    parser.feed(document)
    candidates: dict[str, dict] = {}
    for title, href in parser.links:
        url = urljoin(page_url, href)
        parsed = urlparse(url)
        match = _DOC_ID.search(parsed.path)
        if parsed.scheme != "https" or parsed.hostname != _DOCUMENT_HOST or not match:
            continue
        if not ("documento de prioridades" in title.lower() or "plan general" in title.lower()):
            continue
        uid = match.group(1).lower()
        candidates.setdefault(uid, {
            "id": "belmonte-plan-" + hashlib.sha256(uid.encode()).hexdigest()[:20],
            "municipio": "Belmonte de Miranda",
            "codigo_ine": "33005",
            "titulo": title,
            "tipo": "planeamiento urbanístico municipal",
            "fase": "documento de prioridades",
            "fecha": None,
            "fecha_publicacion": None,
            "url": URBANISMO_URL,
            "url_documento": url,
            "source": "ayuntamiento",
            "origen": "documentacion_documento_prioridades_pgo",
            "descripcion": "Documento municipal enlazado desde la sección oficial de Urbanismo. La página no documenta una fecha de publicación ni aprobación definitiva.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se publica geometría vinculada al documento.",
        })
    if not candidates:
        raise ValueError("La página de Urbanismo ya no expone documentos oficiales de prioridades del PGO")
    return list(candidates.values())


def parse_rpgur_record(document: str, page_url: str = RPGUR_URL) -> dict:
    """Parse the official current plan record and its expressly dated publication."""
    parser = _Text()
    parser.feed(document)
    text = " ".join(" ".join(parser.parts).split())
    title_match = re.search(r"Denominación\s*:\s*(.*?)\s+Expediente\s*:", text, re.I)
    file_match = re.search(r"Expediente\s*:\s*(.*?)\s+Otros expte\.\s*:", text, re.I)
    status_match = re.search(r"Estado\s*:\s*(.*?)\s+Redactor\s*:", text, re.I)
    date_match = re.search(r"publicación BOPA Texto Refundido\s*:\s*(\d{2})/(\d{2})/(\d{4})", text, re.I)
    approval_match = re.search(r"acuerdo aprobación definitiva\s*:\s*(\d{2})/(\d{2})/(\d{4})", text, re.I)
    publication_match = re.search(r"publicación BOPA aprobación definitiva\s*:\s*(\d{2})/(\d{2})/(\d{4})", text, re.I)
    if not (title_match and file_match and status_match and date_match and approval_match and publication_match):
        raise ValueError("La ficha RPGUR no expone denominación, expediente, estado y publicación del texto refundido")
    day, month, year = date_match.groups()
    approval_day, approval_month, approval_year = approval_match.groups()
    publication_day, publication_month, publication_year = publication_match.groups()
    bopa_url = next((urljoin(page_url, href) for label, href in parser.links
                     if label.strip() == "13/02/2001" and urlparse(urljoin(page_url, href)).hostname == "sede.asturias.es"), None)
    if not bopa_url:
        raise ValueError("La ficha RPGUR ya no enlaza el anuncio BOPA del texto refundido")
    title = title_match.group(1).strip()
    return {
        "id": "belmonte-rpgur-349",
        "municipio": "Belmonte de Miranda",
        "codigo_ine": "33005",
        "titulo": title,
        "tipo": "Normas Subsidiarias de Planeamiento Municipal",
        "fase": status_match.group(1).strip(),
        "fecha": None,
        "fecha_aprob": f"{approval_year}-{approval_month}-{approval_day}",
        "fecha_publicacion": f"{publication_year}-{publication_month}-{publication_day}",
        "fecha_texto_refundido": f"{year}-{month}-{day}",
        "expediente": file_match.group(1).strip(),
        "url": page_url,
        "url_documento": bopa_url,
        "source": "rpgur_principado_asturias",
        "origen": "registro_planeamiento_vigente",
        "descripcion": "Ficha oficial del Registro de Planeamiento y Gestión Urbanística. La publicación del texto refundido se conserva por separado de la publicación de la aprobación definitiva.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se publica geometría como parte de esta ficha.",
    }


class BelmonteDeMirandaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or URBANISMO_URL)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(URBANISMO_URL, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-belmonte-de-miranda/1.0")
        })
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != _DOCUMENT_HOST:
                raise ValueError("Redirección inesperada fuera de la web municipal")
            body = response.read(3_000_001)
            if len(body) > 3_000_000:
                raise ValueError("La página municipal supera el límite de lectura")
            charset = response.headers.get_content_charset() or "utf-8"
        rows = parse_planning_documents(body.decode(charset))
        rpgur_request = Request(RPGUR_URL, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-belmonte-de-miranda/1.0")
        })
        with urlopen(rpgur_request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != "www54.asturias.es":
                raise ValueError("Redirección inesperada fuera del RPGUR oficial")
            rpgur_body = response.read(2_000_001)
            if len(rpgur_body) > 2_000_000:
                raise ValueError("La ficha RPGUR supera el límite de lectura")
            rpgur_charset = response.headers.get_content_charset() or "utf-8"
        rows.append(parse_rpgur_record(rpgur_body.decode(rpgur_charset)))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": URBANISMO_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias concedidas."}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._disabled(out_jsonl)
