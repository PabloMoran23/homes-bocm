"""Official notice boards and current PGOU documents for Campezo/Kanpezu."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://www.kanpezu.eus/ayuntamiento/tablon-de-anuncios-ayuntamiento-campezo/"
GENERAL_BOARD_URL = "https://www.kanpezu.eus/ayuntamiento/tablon-de-anuncios-de-la-administracion-general/"
PGOU_PHASE_URL = "https://sites.google.com/view/pgoucampezo/faseak-fases/4-fasea-fase-4"
USER_AGENT = "homes-municipio-campezo/1.0 (public municipal notice capture)"
_DATE = re.compile(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)")
_LABELED_DATE = re.compile(
    r"(?i)\b(fecha(?:\s+de\s+publicaci[oó]n)?|publicaci[oó]n|desde|expira|fecha\s+fin|fin)\s*:\s*([^|;]+?)(?=\s+\b(?:fecha(?:\s+de\s+publicaci[oó]n)?|publicaci[oó]n|desde|expira|fin)\s*:|[|;]|$)"
)
_EXPEDIENTE = re.compile(r"(?i)\b(?:expediente|expte\.?|exp\.?)(?:\s*n[úu]m(?:ero)?\.?|\s*[:#])?\s*[:#]?\s*([\w./-]+)")


def _iso_date(raw: str) -> str | None:
    match = _DATE.search(raw)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _archive_panels(soup: BeautifulSoup):
    """Return every year tab and its content; tabs are the site's public archives."""
    container = soup.select_one(".tabcontainer")
    if container is None:
        raise ValueError("La página no contiene el archivo de tablón esperado")
    # WordPress nests these nodes, so direct-child selectors miss the archive.
    labels = [node.get_text(" ", strip=True) for node in container.select(".tab")]
    panels = container.select(":scope > .tab_content")
    if not panels:
        panels = container.select(".tab_content")
    if not panels:
        raise ValueError("El tablón no expone paneles de archivo")
    return [(labels[index] if index < len(labels) else str(index + 1), panel)
            for index, panel in enumerate(panels)]


def parse_board_page(html: str, board_url: str, source_key: str) -> list[dict]:
    """Parse all notice entries across the year tabs of one official board."""
    soup = BeautifulSoup(html, "html.parser")
    parsed: list[dict] = []
    for archive_year, panel in _archive_panels(soup):
        items = panel.select("li")
        if not items:
            # The Administration-general board uses paragraphs instead of list
            # items. Its date/expiry paragraph follows each linked notice.
            items = []
            for paragraph in panel.select("p"):
                if not any(a.get_text(" ", strip=True) for a in paragraph.select("a[href]")):
                    continue
                following = paragraph.find_next_sibling("p")
                if following and not following.select("a[href]"):
                    paragraph.append(BeautifulSoup(str(following), "html.parser"))
                items.append(paragraph)
        for item in items:
            item_text = " ".join(item.get_text(" ", strip=True).split())
            anchors = item.select("a[href]")
            attachment_links = []
            for anchor in anchors:
                link_title = " ".join(anchor.get_text(" ", strip=True).split())
                if not link_title:
                    continue
                href = urljoin(board_url, anchor.get("href", ""))
                if urlparse(href).scheme not in ("http", "https"):
                    continue
                attachment_links.append({"titulo": link_title or None, "url": href})

            # The first document link is the board item's primary notice. The
            # other links are kept as attachments, including BOTHA mirrors.
            title = attachment_links[0]["titulo"] if attachment_links else item_text
            if not title:
                continue
            primary_url = attachment_links[0]["url"] if attachment_links else board_url
            labeled_dates = {}
            for label, value in _LABELED_DATE.findall(item_text):
                parsed_date = _iso_date(value)
                if parsed_date:
                    key = "fecha_fin" if label.lower().startswith(("expira", "fecha fin", "fin")) else "fecha_publicacion"
                    labeled_dates.setdefault(key, parsed_date)
            expediente_match = _EXPEDIENTE.search(item_text)
            normalized = unquote(primary_url).split("#", 1)[0]
            identity = hashlib.sha256(f"{normalized}|{title}".encode("utf-8")).hexdigest()[:24]
            public_prefix = " ".join(item.find_all(string=True, recursive=False))
            public_prefix = " ".join(public_prefix.split())
            row = {
                "id": f"campezo-notice-{identity}",
                "fuente": "tablon_municipal",
                "sede": "kanpezu.eus",
                "url": primary_url,
                "url_fuente": board_url,
                "fuentes": [board_url],
                "titulo": title,
                "descripcion": item_text if item_text != title else None,
                "archivo": unquote(urlparse(primary_url).path.rsplit("/", 1)[-1]) if attachment_links else None,
                "expediente": expediente_match.group(1).rstrip(".,;") if expediente_match else None,
                "categoria": None,
                "procedimiento": None,
                "adjuntos": attachment_links,
                "anuncio_original": public_prefix or None,
                "archivo_anio": archive_year,
                "fecha_publicacion": labeled_dates.get("fecha_publicacion"),
                "fecha_fin": labeled_dates.get("fecha_fin"),
                "fuente_tablero": source_key,
            }
            parsed.append(row)
    return parsed


def parse_pgou_phase(html: str, page_url: str = PGOU_PHASE_URL) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    headings = [" ".join(h.get_text(" ", strip=True).split()) for h in soup.select("h1, h2, h3, h4")]
    if not any("FASE 4: Aprobación inicial" in heading for heading in headings):
        raise ValueError("La página oficial del PGOU ya no acredita la fase 4 de aprobación inicial")
    docs = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        host = urlparse(href).hostname or ""
        if host not in {"drive.google.com", "docs.google.com"}:
            continue
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if not title:
            continue
        docs.setdefault(href.split("?", 1)[0], {"titulo": title, "url": href})
    if not docs:
        raise ValueError("La página del PGOU no expone documentos públicos")
    return {
        "id": "campezo-proy-pgou-fase-4",
        "municipio": "Campezo / Kanpezu",
        "codigo_ine": "01017",
        "titulo": "Plan General de Ordenación Urbana de Campezo/Kanpezu — aprobación inicial (fase 4)",
        "tipo": "planeamiento_urbanistico",
        "fase": "aprobación inicial",
        "fecha": None,
        "fecha_publicacion": None,
        "url": page_url,
        "url_fuente": BOARD_URL,
        "source": "ayuntamiento",
        "origen": "PGOU municipal publicado en micrositio dedicado",
        "documentos": list(docs.values()),
        "publication_ready": False,
        "geometry_status": "No se verificó geometría de parcelas o actuaciones; se capturan el instrumento y sus documentos públicos.",
    }


class CampezoAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures the municipal and administration-general boards without filters."""

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.kanpezu.eus")
        self.timeout = float(self.config.get("timeout", 40))
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        if "text/html" not in response.headers.get("Content-Type", "text/html"):
            raise ValueError(f"Respuesta no HTML en {url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        # board_url is the configured municipal board. The linked second list
        # is also official and is included in the union as required by scope.
        sources = [(board_url, "municipal"), (GENERAL_BOARD_URL, "administracion_general")]
        by_id: dict[str, dict] = {}
        truncated = False
        pages_ok = 0
        errors: list[str] = []
        for url, source_key in sources:
            try:
                rows = parse_board_page(self._get(url), url, source_key)
                pages_ok += 1
                for row in rows:
                    existing = by_id.get(row["id"])
                    if existing:
                        if url not in existing["fuentes"]:
                            existing["fuentes"].append(url)
                    else:
                        by_id[row["id"]] = row
            except Exception as exc:
                errors.append(f"{url}: {type(exc).__name__}: {exc}")
                truncated = True
        if not pages_ok:
            raise RuntimeError("No se pudo leer ninguno de los tablones oficiales de Campezo: " + "; ".join(errors))
        if pages_ok != len(sources):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=pages_ok - 1, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        row = parse_pgou_phase(self._get(PGOU_PHASE_URL))
        return {**self._write(out_jsonl, [row]), "source": PGOU_PHASE_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "disabled": True,
                "reason": "El sitio municipal publica procedimientos y formularios, pero no se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
