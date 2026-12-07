"""Adapter shell for Muíños; notices use the shared Gestiona board reader."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


EMPLOYMENT_INDEX = "https://www.concellomuinos.com/concursos-y-oposiciones"
NEWS_PAGE = "https://www.concellomuinos.com/noticias"
SIOTUGA_ROOT = "https://siotuga.xunta.gal/siotuga/"
SIOTUGA_INVENTORY = SIOTUGA_ROOT + "inventario"
_DATE = re.compile(r"(?<!\d)(?:(\d{4})[-_]?([01]\d)[-_]?([0-3]\d)|(\d{1,2})[/-](\d{1,2})[/-](\d{4}))(?!\d)")
_DATE_CATEGORY = re.compile(r"^\d{8}[_-]([^_]+)[_-]", re.I)
_PAGE_PATH = re.compile(r"/(?:oposiciones-y-concursos|copia-de-oposiciones-y-concursos|bolsa-de-empleo|oferta-empleo)[^/?#]*$", re.I)


def _iso_from_title(title: str) -> str | None:
    match = _DATE.search(title)
    if not match:
        return None
    if match.group(1):
        year, month, day = map(int, match.group(1, 2, 3))
    else:
        day, month, year = map(int, match.group(4, 5, 6))
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_notice_archive_page(page: str, page_url: str) -> list[dict[str, Any]]:
    """Extract every official PDF notice linked from a municipal archive page."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for grid in soup.select('[data-testid="mesh-container-content"]'):
        procedure = None
        for component in grid.find_all(recursive=False):
            paragraph = component.find("p", recursive=True)
            if paragraph and paragraph.get_text(" ", strip=True):
                procedure = paragraph.get_text(" ", strip=True)
            for anchor in component.select('a[href]'):
                target = urljoin(page_url, anchor.get("href", ""))
                if urlparse(target).hostname != "www.concellomuinos.com" or not re.search(r"\.pdf(?:$|[?#])", target, re.I):
                    continue
                title = (anchor.get("title") or anchor.get("aria-label") or anchor.get_text(" ", strip=True)).strip()
                if not title:
                    title = target.rsplit("/", 1)[-1].split("?", 1)[0]
                identity = "muinos-web|" + target
                rec_id = "muinos-web-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
                category_match = _DATE_CATEGORY.search(title)
                rows.setdefault(rec_id, {
                    "id": rec_id,
                    "fuente": "web_municipal",
                    "sede": "www.concellomuinos.com",
                    "url": page_url,
                    "url_documento": target,
                    "titulo": title,
                    "fecha_publicacion": _iso_from_title(title),
                    "expediente": None,
                    "categoria": category_match.group(1) if category_match else None,
                    "descripcion": None,
                    "procedimiento": procedure,
                    "adjuntos": [{"titulo": title, "url": target}],
                })
    return list(rows.values())


def parse_notice_gallery(page: str, page_url: str) -> tuple[list[dict[str, Any]], bool]:
    """Capture images exposed in the municipal “Bandos | Anuncios” gallery."""
    soup = BeautifulSoup(page, "html.parser")
    heading = next((h for h in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
                    if h.get_text(" ", strip=True).casefold() == "bandos | anuncios"), None)
    if heading is None:
        return [], True
    grid = heading.find_parent(attrs={"data-testid": "mesh-container-content"})
    gallery = grid.select_one('[data-testid="slide-show-gallery"]') if grid else None
    if gallery is None:
        return [], True
    images = []
    seen = set()
    for image in gallery.select("img[src]"):
        target = image.get("src", "").strip()
        if not target:
            continue
        target = target.split("/v1/", 1)[0] if "/v1/" in target else target
        target = urljoin(page_url, target)
        if target in seen:
            continue
        seen.add(target)
        alt = (image.get("alt") or "").strip()
        asset = target.rsplit("/", 1)[-1]
        title = alt or asset
        rec_id = "muinos-gallery-" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:24]
        images.append({
            "id": rec_id,
            "fuente": "web_municipal",
            "sede": "www.concellomuinos.com",
            "url": page_url,
            "url_documento": target,
            "titulo": title,
            "fecha_publicacion": _iso_from_title(title),
            "expediente": None,
            "categoria": "Bandos | Anuncios",
            "descripcion": None,
            "procedimiento": None,
            "adjuntos": [{"titulo": title, "url": target}],
        })
    # Wix renders only some carousel slides in server markup while showing a
    # total in the gallery controls. Keep the accessible slides and flag the gap.
    text = gallery.get_text(" ", strip=True)
    total = re.search(r"\b\d+\s*/\s*(\d+)\b", text)
    incomplete = bool(total and int(total.group(1)) > len(images))
    return images, incomplete


def build_project_rows(
    territorial: list[dict[str, Any]],
    municipal: list[dict[str, Any]],
    details: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Normalize SIOTUGA's municipal planning inventory without inferred dates."""
    rows: dict[str, dict[str, Any]] = {}
    source_url = SIOTUGA_INVENTORY + "?inv=1&idconcello=32051"
    for record in territorial:
        if not any(str(scope).startswith("32051 ") for scope in record.get("ambitos", [])):
            continue
        native_id = str(record.get("id") or record.get("permalink") or "")
        if not native_id:
            continue
        rows["muinos-siotuga-iot-" + native_id] = {
            "id": "muinos-siotuga-iot-" + native_id,
            "municipio": "Muíños", "codigo_ine": "32051",
            "titulo": record.get("nome") or record.get("codigo") or "",
            "tipo": record.get("figura"), "fase": record.get("estado"),
            "fecha": None, "fecha_publicacion": record.get("data_ad_dog"),
            "fecha_aprob": record.get("data_ad"), "url": source_url,
            "url_documento": source_url, "source": "SIOTUGA",
            "origen": "inventario_municipal_planeamiento",
            "codigo_fuente": record.get("codigo"), "siotuga_id": native_id,
            "permalink": record.get("permalink"),
            "ambitos": record.get("ambitos") or [],
            "descripcion": record.get("estado_observ"),
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se expone geometría en el inventario consultado",
        }
    for record in municipal:
        native_id = str(record.get("id") or "")
        if not native_id:
            continue
        detail = details.get(native_id, {})
        general = detail.get("datos_xerais") or {}
        attachments = []
        root = str(general.get("filesroot") or "")
        folder = str(general.get("folder") or "")
        for element in detail.get("elementos") or []:
            for component in element.get("componentes") or []:
                path = str(component.get("pathesperado") or "").strip()
                if path:
                    attachments.append({
                        "titulo": component.get("descripcion") or path,
                        "url": urljoin(SIOTUGA_ROOT, root + folder + "/documents/" + path),
                    })
        rec_id = "muinos-siotuga-doc-" + native_id
        rows[rec_id] = {
            "id": rec_id,
            "municipio": "Muíños", "codigo_ine": "32051",
            "titulo": record.get("docnome") or general.get("denominacion") or "",
            "tipo": record.get("figura") or general.get("figura"), "fase": None,
            "fecha": None, "fecha_publicacion": record.get("fechadog") or general.get("fechadog"),
            "fecha_aprob": record.get("fechaaddef") or general.get("fechaaddef"),
            "url": source_url,
            "url_documento": attachments[0]["url"] if attachments else source_url,
            "url_ficha": source_url + "&iddoc=" + native_id,
            "source": "SIOTUGA", "origen": "inventario_municipal_planeamiento",
            "siotuga_id": native_id,
            "descripcion": record.get("incidencias_iuris"),
            "adjuntos": attachments,
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se expone geometría en el inventario consultado",
        }
    return list(rows.values())


class MuinosAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concellomuinos.sedelectronica.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the official Gestiona board and exposed municipal notice pages."""
        rows: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        try:
            board = read_board(board_url)
            clicks += board.clicks + 1
            truncated = board.truncated
            rows.update((row["id"], row) for row in board.anuncios)
        except Exception:  # noqa: BLE001 - retain records from other official lists
            truncated = True

        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-muinos/1.0")})
        try:
            index_response = session.get(EMPLOYMENT_INDEX, timeout=45)
            index_response.raise_for_status()
            clicks += 1
            index_soup = BeautifulSoup(index_response.text, "html.parser")
            archive_urls = {EMPLOYMENT_INDEX}
            for anchor in index_soup.select("a[href]"):
                target = urljoin(EMPLOYMENT_INDEX, anchor["href"])
                if urlparse(target).hostname == "www.concellomuinos.com" and _PAGE_PATH.search(urlparse(target).path):
                    archive_urls.add(target)
            archive_urls = sorted(archive_urls)
            if len(archive_urls) > 20:
                archive_urls = archive_urls[:20]
                truncated = True
        except (requests.RequestException, ValueError):
            archive_urls = []
            truncated = True

        for page_url in archive_urls:
            if page_url == EMPLOYMENT_INDEX:
                page = index_response.text
            else:
                try:
                    response = session.get(page_url, timeout=45)
                    response.raise_for_status()
                    page = response.text
                    clicks += 1
                except requests.RequestException:
                    truncated = True
                    continue
            for row in parse_notice_archive_page(page, page_url):
                rows.setdefault(row["id"], row)

        try:
            response = session.get(NEWS_PAGE, timeout=45)
            response.raise_for_status()
            clicks += 1
            gallery_rows, gallery_incomplete = parse_notice_gallery(response.text, NEWS_PAGE)
            truncated = truncated or gallery_incomplete
            for row in gallery_rows:
                rows.setdefault(row["id"], row)
        except requests.RequestException:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(
            json.dumps({"source": SIOTUGA_INVENTORY, "rows": result["rows"], "complete": True}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return result

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-muinos/1.0")})
        response = session.get(SIOTUGA_INVENTORY, timeout=45)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        token_input = soup.select_one("#token")
        if token_input is None or not token_input.get("value"):
            raise ValueError("SIOTUGA inventory did not expose a public query token")
        token = token_input["value"]
        territorial_response = session.get(
            SIOTUGA_ROOT + "assets/iot/queryIotInv.php",
            params={"parameters": "id<100000", "id_concello": "32051", "token": token},
            timeout=45,
        )
        territorial_response.raise_for_status()
        territorial = territorial_response.json()
        municipal = []
        for class_id in ("14", "13", "16", "18"):
            class_response = session.post(
                SIOTUGA_ROOT + "assets/inventario/query_document.php",
                data={"id": "32051", "token": token, "idclase": class_id},
                timeout=45,
            )
            class_response.raise_for_status()
            value = class_response.json()
            if isinstance(value, list):
                municipal.extend(value)
        details = {}
        for record in municipal:
            native_id = str(record.get("id") or "")
            if not native_id:
                continue
            detail_response = session.post(
                SIOTUGA_ROOT + "assets/inventario/getIOTPU.php",
                data={"iddoc": native_id, "idp": "0", "lang": "gl_ES", "token": token},
                timeout=45,
            )
            detail_response.raise_for_status()
            detail = detail_response.json()
            if isinstance(detail, dict):
                details[native_id] = detail
        rows = build_project_rows(territorial, municipal, details)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {
            "status": "ok", "rows": len(rows), "source": SIOTUGA_INVENTORY,
            "publication_ready": False,
            "coverage": "municipal_and_applicable_territorial_planning_inventory",
        }
