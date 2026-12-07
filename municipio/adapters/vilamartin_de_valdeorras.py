"""Lectores públicos del Concello de Vilamartín de Valdeorras y SIOTUGA."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://vilamartindevaldeorras.sedelectronica.gal/board/"
EXPOSURE_URL = "https://nuevo.vilamartindevaldeorras.es/procedimentos-en-exposicion-publica/"
PLANNING_URL = "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32088"
SIOTUGA_BASE = "https://siotuga.xunta.gal/siotuga/"
SIOTUGA_IOT_URL = "https://siotuga.xunta.gal/siotuga/assets/iot/queryIotInv.php"
SIOTUGA_DOCUMENTS_URL = "https://siotuga.xunta.gal/siotuga/assets/inventario/query_document.php"
USER_AGENT = "homes-municipio-vilamartin-de-valdeorras/1.0"
MAX_PAGES = 100


def _text(node: Any) -> str:
    return " ".join(node.stripped_strings) if node else ""


def _iso_date(value: str) -> str | None:
    value = (value or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y", "%d-%B-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_board_page(page: str, page_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all published rows from an esPublico/e-sede board page."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        raise ValueError(f"No se encontró la tabla del tablón en {page_url}")
    records: list[dict[str, Any]] = []
    for row in table.select("tbody tr"):
        cells = {cell.get("class", [""])[0]: _text(cell) for cell in row.select("td[class]")}
        title_cell = row.select_one("td.class_name")
        link = title_cell.select_one("a[href]") if title_cell else None
        title = _text(title_cell)
        if not title or not link:
            continue
        document_url = urljoin(page_url, link.get("href", ""))
        match = re.search(r"/preview-document/([0-9a-f-]{36})(?:$|[/?#])", document_url, re.I)
        if not match:
            raise ValueError(f"Documento oficial sin identificador reconocible: {document_url}")
        doc_id = match.group(1).lower()
        records.append({
            "id": f"vilamartin-board-{doc_id}",
            "fuente": "sedelectronica.gal",
            "sede": urlparse(page_url).netloc,
            "documento_id": doc_id,
            "url": document_url,
            "fuente_url": page_url,
            "titulo": title,
            "expediente": cells.get("class_folderCode", "") or None,
            "procedimiento": cells.get("class_folderName", "") or None,
            "categoria": cells.get("class_boardCategory", "") or None,
            "descripcion": cells.get("class_description", "") or None,
            "fecha_publicacion": _iso_date(cells.get("class_dateFrom", "")),
            "adjuntos": [],
        })
    return records


def _next_page(page: str, page_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    for anchor in soup.select('a[rel~="next"], .pagination a[href], nav.pagination a[href]'):
        label = _text(anchor).lower()
        rel = anchor.get("rel", [])
        if "next" in rel or label in {"siguiente", "seguinte", "next", "›", "→", "»"}:
            href = anchor.get("href", "")
            return urljoin(page_url, href) if href and href != "#" else None
    return None


def parse_exposure_page(page: str, page_url: str = EXPOSURE_URL) -> list[dict[str, Any]]:
    """Return current procedure notices explicitly published for public review."""
    soup = BeautifulSoup(page, "html.parser")
    text = _text(soup.select_one("main") or soup.select_one(".entry-content") or soup)
    if not any(_text(node).lower() == "procedementos en curso" for node in soup.select("h2, h3")):
        raise ValueError(f"La página ya no expone el listado de procedimientos en curso: {page_url}")
    title = "Procedementos en Exposición Pública"
    candidates = soup.select("main h2, main h3, .entry-content h2, .entry-content h3")
    current_titles: list[str] = []
    current_descriptions: list[str] = []
    in_current_list = False
    for node in candidates:
        heading = _text(node)
        normalized = heading.lower()
        if node.name == "h2":
            in_current_list = normalized == "procedementos en curso"
        elif in_current_list:
            if "como presentar" in normalized or normalized.startswith("contacto"):
                in_current_list = False
            elif heading:
                current_titles.append(heading)
                card = node.parent.parent if node.parent and node.parent.parent else node.parent
                current_descriptions.append(_text(card) or text)
    # This page is specifically the active public-exposure list. Keep its explicit
    # current items without deriving a publication date the page does not provide.
    rows = []
    for item_title, item_description in zip(current_titles, current_descriptions):
        marker = hashlib.sha256(f"{page_url}|{item_title}".encode()).hexdigest()[:20]
        rows.append({
            "id": f"vilamartin-exposure-{marker}",
            "fuente": "web_municipal_exposicion_publica",
            "url": page_url,
            "fuente_url": page_url,
            "titulo": item_title,
            "categoria": "Urbanismo · Participación Pública",
            "procedimiento": "Información pública",
            "descripcion": item_description,
            "fecha_publicacion": None,
            "adjuntos": [],
        })
    # On a single-item page whose heading is not exposed as h2/h3, the active
    # status and named ordinance are still represented in the page content.
    if not rows and "vixente" in text.lower():
        match = re.search(r"Ordenanza Municipal de Prevención e Control de Incendios", text, re.I)
        if match:
            item_title = match.group(0)
            marker = hashlib.sha256(f"{page_url}|{item_title}".encode()).hexdigest()[:20]
            rows.append({
                "id": f"vilamartin-exposure-{marker}", "fuente": "web_municipal_exposicion_publica",
                "url": page_url, "fuente_url": page_url, "titulo": item_title,
                "categoria": "Urbanismo · Participación Pública", "procedimiento": "Información pública",
                "descripcion": text, "fecha_publicacion": None, "adjuntos": [],
            })
    return rows


def parse_siotuga_plan(data: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Map SIOTUGA's municipality-specific urban-planning document feed."""
    rows = []
    for item in data:
        name = str(item.get("docnome") or "").strip()
        if not name:
            continue
        identity = str(item.get("id") or item.get("docnome"))
        rows.append({
            "id": "vilamartin-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Vilamartín de Valdeorras", "codigo_ine": "32088",
            "titulo": name, "tipo": str(item.get("figura") or "planeamiento urbanístico"),
            "fecha": None,
            "fecha_aprob": _iso_date(item.get("fechaaddef", "")),
            "fecha_publicacion": _iso_date(item.get("fechadog", "") or item.get("fechabop", "")),
            "fecha_publicacion_bop": _iso_date(item.get("fechabop", "")),
            "fecha_publicacion_normativa_bop": _iso_date(item.get("fechanormativabop", "")),
            "url": PLANNING_URL, "source": "ayuntamiento", "origen": "inventario_siotuga",
            "siotuga_id": identity, "estado": item.get("estado"),
            "descripcion": item.get("incidencias_iuris") or item.get("estado_observ"),
            "publication_ready": False, "geometry_status": "No se obtuvo geometría de parcela del inventario",
        })
    if not rows:
        raise ValueError("SIOTUGA no devolvió registros de planeamiento para el municipio")
    return rows


def parse_siotuga_inventory(data: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Map SIOTUGA plans and projects whose official scope includes this town."""
    rows = []
    for item in data:
        identity = str(item.get("id") or "").strip()
        name = str(item.get("nome") or "").strip()
        if not identity or not name:
            continue
        affected = [str(area) for area in item.get("ambitos", []) if str(area).startswith("32088 ")]
        # The API is explicitly filtered to this council; keep project-wide plans
        # if the source omits an ambitos list, and otherwise require the exact code.
        if item.get("ambitos") and not affected:
            continue
        rows.append({
            "id": "vilamartin-siotuga-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Vilamartín de Valdeorras", "codigo_ine": "32088",
            "titulo": name, "tipo": str(item.get("figura") or "planeamiento urbanístico"),
            "fecha": None, "fecha_aprob": _iso_date(item.get("data_ad", "")),
            "fecha_publicacion": _iso_date(item.get("data_ad_dog", "")),
            "url": PLANNING_URL, "source": "ayuntamiento", "origen": "inventario_siotuga",
            "siotuga_id": identity, "codigo": item.get("codigo"), "estado": item.get("estado"),
            "descripcion": item.get("estado_incidencias") or item.get("estado_observ"),
            "ambitos": affected, "publication_ready": False,
            "geometry_status": "No se obtuvo geometría del instrumento en el inventario",
        })
    return rows


class VilamartinDeValdeorrasAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://vilamartindevaldeorras.sedelectronica.gal")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=40)
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        current = board_url
        pages = 0
        truncated = False
        delay = float(self.config.get("request_delay_s", 0.2))
        while current and pages < MAX_PAGES:
            if current in visited:
                truncated = True
                break
            visited.add(current)
            try:
                page = self._get(current)
                page_rows = parse_board_page(page, current)
            except Exception:
                if pages == 0:
                    raise
                truncated = True
                break
            pages += 1
            for record in page_rows:
                rows.setdefault(record["id"], record)
            next_url = _next_page(page, current)
            if next_url:
                current = next_url
                if delay:
                    time.sleep(delay)
            else:
                current = ""
        if current:
            truncated = True

        # A second official municipal page exposes a current procedure in public
        # consultation. Its un-dated source remains explicit in the record.
        try:
            for record in parse_exposure_page(self._get(EXPOSURE_URL), EXPOSURE_URL):
                rows.setdefault(record["id"], record)
        except Exception:
            truncated = True

        # Keep attachment/document URLs exposed by the official preview page.
        for record in list(rows.values()):
            if record.get("documento_id"):
                try:
                    preview = BeautifulSoup(self._get(record["url"]), "html.parser")
                    attachments = []
                    for node in preview.select("iframe[src], embed[src], object[data]"):
                        target = urljoin(record["url"], node.get("src") or node.get("data") or "")
                        if target.startswith(("http://", "https://")):
                            attachments.append({"titulo": "Documento publicado", "url": target})
                    record["adjuntos"] = attachments
                except Exception:
                    # The notice and its official preview URL remain valid even if
                    # its optional PDF metadata endpoint is unavailable.
                    truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        page = BeautifulSoup(self._get(PLANNING_URL), "html.parser")
        token = page.select_one("#token")
        if not token or not token.get("value"):
            raise ValueError("SIOTUGA no expuso el token del inventario municipal")
        iot_response = self.session.get(
            SIOTUGA_IOT_URL,
            params={"parameters": "id<100000", "id_concello": "32088", "token": token["value"]}, timeout=40,
        )
        iot_response.raise_for_status()
        docs_response = self.session.post(
            SIOTUGA_DOCUMENTS_URL,
            data={"id": "32088", "token": token["value"], "idclase": "14"}, timeout=40,
        )
        docs_response.raise_for_status()
        rows_by_id = {row["id"]: row for row in parse_siotuga_inventory(iot_response.json())}
        for row in parse_siotuga_plan(docs_response.json()):
            rows_by_id.setdefault(row["id"], row)
        rows = list(rows_by_id.values())
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No se verificó un registro público de licencias concedidas")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
