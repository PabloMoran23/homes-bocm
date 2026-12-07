"""Official announcement sources and planning links for Almoster."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENTITY = "4301150006"
API = "https://tauler.seu-e.cat/api"
TAULER_HOME = "https://tauler.seu-e.cat/inici?idEns=4301150006"
MUNICIPAL_BOARD = "https://almoster.cat/taulell-anuncis/"
RPUC_URL = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43011"
USER_AGENT = "homes-municipio-anuncios/1.0"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


_MONTHS = {
    "gener": 1, "enero": 1, "febrer": 2, "febrero": 2, "marc": 3, "marzo": 3,
    "abril": 4, "maig": 5, "mayo": 5, "juny": 6, "junio": 6, "juliol": 7,
    "julio": 7, "agost": 8, "agosto": 8, "setembre": 9, "septiembre": 9,
    "octubre": 10, "novembre": 11, "noviembre": 11, "desembre": 12, "diciembre": 12,
}


def _mentioned_dates(value: str) -> list[str]:
    normalized = unicodedata.normalize("NFD", value.lower()).encode("ascii", "ignore").decode("ascii")
    found = set()
    for match in re.finditer(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", normalized):
        candidate = _iso(f"{int(match.group(1)):02d}/{int(match.group(2)):02d}/{match.group(3)}")
        if candidate:
            found.add(candidate)
    for match in re.finditer(r"\b(\d{1,2})\s*(?:de\s+|d['’]\s*)?([a-z]+)\s+(?:de\s+)?(\d{4})\b", normalized):
        month = _MONTHS.get(match.group(2))
        if month:
            candidate = _iso(f"{int(match.group(1)):02d}/{month:02d}/{match.group(3)}")
            if candidate:
                found.add(candidate)
    return sorted(found)


def _stable_id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:20]
    return f"almoster-{source}-{digest}"


def parse_rpuc(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Return registry entries explicitly assigned to Almoster."""
    records = []
    for item in data.get("llistat", []):
        if str(item.get("municipi") or "").strip().casefold() != "almoster":
            continue
        code = str(item.get("codi") or "").strip()
        title = str(item.get("tema") or item.get("nomComplet") or "").strip()
        if not code or not title:
            continue
        records.append({
            "id": _stable_id("rpuc", code), "municipio": "Almoster", "codigo_ine": "43011",
            "titulo": title, "tipo": item.get("instrumentca"), "url": RPUC_URL,
            "inventory_url": RPUC_URL, "source": "generalitat", "origen": "inventario_planeamiento",
            "fecha_publicacion": _iso(item.get("dataPublicacio")),
            "fecha_acuerdo": _iso(item.get("dataAprovacio")),
            "publication_ready": False, "geometry_status": "unavailable",
            "celdas": {"registro_id": code, "referencia": item.get("nomComplet"), "vigencia": item.get("vigencia"), "registrat": item.get("registrat")},
        })
    return records


def parse_etauler_page(data: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for item in data.get("edictes", []):
        eid = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not eid or not title:
            continue
        detail = f"https://tauler.seu-e.cat/detall?idEns={ENTITY}&idEdicte={eid}"
        classification = item.get("classificacions") or []
        categories = [x for x in classification if x.get("categoria")]
        category = " / ".join(dict.fromkeys(str(x["categoria"]) for x in categories)) or None
        procedure = " / ".join(dict.fromkeys(str(x["subcategoria"]) for x in categories if x.get("subcategoria"))) or None
        rows.append({
            "id": _stable_id("etauler", eid), "fuente": "etauler_aoc", "fuente_origen": "etauler_aoc", "documento_id": eid,
            "url": detail, "titulo": title, "descripcion": (item.get("descripcio") or "").strip() or None,
            "fecha_publicacion": _iso(item.get("data_publicacio")), "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": category, "procedimiento": procedure,
            "celdas": {"clasificaciones": classification, "tags": item.get("tags", [])},
        })
    return rows


def parse_municipal_board(page: str, page_url: str = MUNICIPAL_BOARD) -> list[dict[str, Any]]:
    """Capture every linked published item in the official municipal board page."""
    soup = BeautifulSoup(page, "html.parser")
    # Elementor publishes this archive as accordion records, not as a regular
    # table. Walk its notice entries plus any document links in other widgets.
    root = soup.body or soup
    for node in root.select("header, footer, nav, .elementor-location-header, .elementor-location-footer"):
        node.decompose()
    rows: dict[str, dict[str, Any]] = {}
    current_category = "Anuncis i edictes"
    for node in root.select("h2, h3, .elementor-accordion-item, .elementor-widget-text-editor, .elementor-widget-image a[href]"):
        if node.name in {"h2", "h3"}:
            current_category = node.get_text(" ", strip=True) or current_category
            continue
        if "elementor-accordion-item" in (node.get("class") or []):
            heading = node.select_one(".elementor-tab-title")
            body = node.select_one(".elementor-tab-content")
            title = heading.get_text(" ", strip=True) if heading else ""
            context = " ".join(body.get_text(" ", strip=True).split()) if body else ""
            attachments = []
            for anchor in (body or node).select("a[href]"):
                href = urljoin(page_url, anchor.get("href", "").strip())
                if urlparse(href).hostname in {"almoster.cat", "www.almoster.cat"} and "/wp-content/uploads/" in urlparse(href).path:
                    attachments.append(href)
            identity = "|".join((title, context))
            rid = _stable_id("web", identity)
            rows[rid] = {
                "id": rid, "fuente": "web_municipal", "fuente_origen": "web_municipal", "documento_id": None,
                "url": page_url, "titulo": title or context[:180] or "Anunci municipal",
                "categoria": current_category, "descripcion": context or None,
                "adjuntos": list(dict.fromkeys(attachments)), "fechas_mencionadas": _mentioned_dates(context),
            }
            continue
        for anchor in ([node] if node.name == "a" else node.select("a[href]")):
            href = urljoin(page_url, anchor.get("href", "").strip())
            parsed = urlparse(href)
            if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"almoster.cat", "www.almoster.cat"}:
                continue
            if not ("/wp-content/uploads/" in parsed.path or ".pdf" in parsed.path.lower() or ".doc" in parsed.path.lower()):
                continue
            title = anchor.get_text(" ", strip=True)
            widget = node if "elementor-widget-text-editor" in (node.get("class") or []) else anchor.parent
            context = " ".join(widget.get_text(" ", strip=True).split()) if widget else ""
            if not title or title.lower() in {"publicació", "descarrega l’anunci", "descarrega l'informe", "descarrega"}:
                title = " ".join(context.replace(anchor.get_text(" ", strip=True), " ").split()) or Path(parsed.path).name
            identity = href
            record = rows.setdefault(_stable_id("web", identity), {
                "id": _stable_id("web", identity), "fuente": "web_municipal", "fuente_origen": "web_municipal", "documento_id": None,
                "url": page_url, "titulo": title, "categoria": current_category,
                "descripcion": context or None, "adjuntos": [],
                "fechas_mencionadas": _mentioned_dates(context),
            })
            if href not in record["adjuntos"]:
                record["adjuntos"].append(href)
    return list(rows.values())


def read_sources(
    board_url: str = TAULER_HOME,
    *,
    get: Callable[..., Any] = requests.get,
    page_size: int = 100,
    max_pages: int = 100,
) -> BoardResult:
    """Read the AOC archive and the municipality's own published board page."""
    session_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    session = requests.Session()
    session.headers.update(session_headers)
    pages = 0
    truncated = False
    collected: dict[str, dict[str, Any]] = {}
    total_pages: int | None = None
    for page in range(max_pages):
        url = f"{API}/edictes?size={page_size}&page={page}&sort=dataPublicacioEfectiva%2Cdesc&ens={ENTITY}&locale=ca"
        response = get(url, timeout=40, headers=session_headers)
        response.raise_for_status()
        data = response.json()
        pages += 1
        page_rows = parse_etauler_page(data)
        if not page_rows and data.get("totalEdictes", 0):
            truncated = True
            break
        for row in page_rows:
            collected.setdefault(row["id"], row)
        total_pages = int(data.get("totalPages", 0))
        if page + 1 >= total_pages:
            break
        if not page_rows or int(data.get("currentPage", page)) != page:
            truncated = True
            break
    else:
        truncated = True
    if total_pages is not None and pages < total_pages:
        truncated = True

    # Detail records carry the document UUIDs and evidence attachments omitted
    # from the compact paginated list. Keep stable official URLs, not expiring
    # object-store links.
    etauler_rows = [row for row in collected.values() if row.get("fuente") == "etauler_aoc"]

    def enrich(row: dict[str, Any]) -> bool:
        detail_url = f"{API}/edictes/{row['documento_id']}?ens={ENTITY}&locale=ca"
        try:
            detail_response = get(detail_url, timeout=40, headers=session_headers)
            detail_response.raise_for_status()
            detail = detail_response.json()
            row["adjuntos"] = [
                f"{API}/documents/{doc['uuidEdicte']}/info?ens={ENTITY}"
                for doc in detail.get("documents", []) if doc.get("uuidEdicte")
            ] + [
                f"{API}/documents/{doc['uuid']}/info?ens={ENTITY}"
                for doc in detail.get("adjunts", []) if doc.get("uuid")
            ]
            row["celdas"]["referencias"] = detail.get("referencies", [])
            row["celdas"]["tags"] = detail.get("tags", row["celdas"].get("tags", []))
            if not row.get("descripcion") and detail.get("descripcio"):
                row["descripcion"] = str(detail["descripcio"]).strip() or None
            return True
        except (requests.RequestException, ValueError, KeyError):
            return False

    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = [pool.submit(enrich, row) for row in etauler_rows]
        detail_results = [future.result() for future in as_completed(futures)]
        if not all(detail_results):
            truncated = True

    wp_response = get(MUNICIPAL_BOARD, timeout=40, headers={"User-Agent": USER_AGENT})
    wp_response.raise_for_status()
    wp_rows = parse_municipal_board(wp_response.text, wp_response.url)
    # When the municipal web archive mirrors an e-TAULER item, collapse it by
    # exact normalized title and retain both source and attachment URLs.
    def title_key(row: dict[str, Any]) -> str:
        value = re.sub(r"[^a-z0-9]+", " ", row.get("titulo", "").lower())
        return " ".join(value.split())

    existing_by_title = {title_key(row): row for row in collected.values() if title_key(row)}
    for row in wp_rows:
        match = existing_by_title.get(title_key(row))
        if match:
            match.setdefault("fuentes_secundarias", []).append({"fuente": row["fuente_origen"], "url": row["url"]})
            match["adjuntos"] = list(dict.fromkeys(match.get("adjuntos", []) + row.get("adjuntos", [])))
            continue
        collected.setdefault(row["id"], row)
        existing_by_title[title_key(row)] = row
    return BoardResult(board_url=board_url, anuncios=list(collected.values()), clicks=max(0, pages - 1), truncated=truncated)


class AlmosterAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_sources(board_url)

    def _empty(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "publication_ready": False}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._empty(out_jsonl), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica",
            params={"municipi": "43011", "idioma": "ca", "firstRecord": 0, "rpp": 1000, "sortDirection": "desc"},
            timeout=40,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        )
        response.raise_for_status()
        data = response.json()
        records = parse_rpuc(data)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"count": len(records), "written": len(records), "publication_ready": False,
                "coverage": "RPUC_entries_explicitly_assigned_to_Almoster", "source_url": RPUC_URL,
                "registry_results": data.get("totals")}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
