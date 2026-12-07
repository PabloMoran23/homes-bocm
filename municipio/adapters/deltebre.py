"""Official Deltebre planning inventory and public notice board readers."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=4390180001"
API_ROOT = "https://tauler.seu-e.cat/api"
ENS_ID = "4390180001"
MUNICIPAL_BOARD_URL = "https://deltebre.cat/elementor-33715/"
PLANNING_URL = "https://deltebre.cat/planificacio-territorial/"
PAGE_SIZE = 100
MAX_PAGES = 1000
USER_AGENT = "homes-municipio-deltebre/1.0 (public municipal records)"


def _request_json(url: str, *, method: str = "GET", body: dict[str, Any] | None = None) -> Any:
    response = requests.request(
        method, url, json=body, timeout=40,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    response.raise_for_status()
    return response.json()


def _stable_id(source: str, document: str) -> str:
    return f"deltebre-{source}-" + hashlib.sha256(document.encode("utf-8")).hexdigest()[:20]


def _date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    from datetime import datetime
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _classification_fields(items: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    categories = []
    for item in items:
        # A classification subcategory is not an administrative procedure.
        if item.get("concepte") not in ("Matèries", "Materias"):
            continue
        category = item.get("categoria")
        if category and category not in categories:
            categories.append(str(category))
    return ("; ".join(categories) or None, None)


def parse_municipal_board(html: str, page_url: str = MUNICIPAL_BOARD_URL) -> list[dict[str, Any]]:
    """Parse the single-notice municipality website mirror without filtering."""
    soup = BeautifulSoup(html, "html.parser")
    heading = next((h for h in soup.select("h1,h2,h3") if "tauler d'edictes" in h.get_text(" ", strip=True).lower()), None)
    if heading is None:
        raise ValueError("The municipal edicts page no longer exposes its board heading")
    # The current item is rendered in the same page content as the board heading.
    root = soup.select_one(".entry-content") or soup
    text = " ".join(root.get_text(" ", strip=True).split())
    anchors = [a for a in root.select("a[href]") if "consulta l'edicte" in a.get_text(" ", strip=True).lower()]
    notices = []
    for anchor in anchors:
        title_block = next((node for node in root.select(".elementor-widget-text-editor")
                            if "Anunci" in node.get_text(" ", strip=True)), None)
        title = " ".join(title_block.get_text(" ", strip=True).split()) if title_block else None
        before = text
        # This mirror exposes explicit beginning/end dates beside the notice.
        dates = re.findall(r"\b(\d{1,2}/\d{1,2}/\d{4})\b", before)
        target = urljoin(page_url, anchor.get("href", ""))
        notices.append({
            "id": _stable_id("web", target), "fuente": "web_municipal",
            "url": page_url, "url_documento": target, "titulo": title,
            "descripcion": title,
            "fecha_publicacion": _date(dates[0]) if dates else None,
            "fecha_fin": _date(dates[1]) if len(dates) > 1 else None,
            "celdas": {},
        })
    if not notices:
        # A truly empty page needs a recognizable board region.
        return []
    return notices


def _parse_api_notice(item: dict[str, Any]) -> dict[str, Any]:
    notice_id = str(item.get("id_edicte") or "").strip()
    title = str(item.get("titol") or "").strip()
    if not notice_id or not title:
        raise ValueError("e-TAULER record is missing its notice ID or title")
    classifications = item.get("classificacions") or []
    category, procedure = _classification_fields(classifications)
    return {
        "id": _stable_id("etauler", notice_id), "fuente": "etauler",
        "sede": "tauler.seu-e.cat", "documento_id": notice_id,
        "url": f"https://tauler.seu-e.cat/detall/{notice_id}?idEns={ENS_ID}",
        "url_detalle_api": f"{API_ROOT}/edictes/{notice_id}?ens={ENS_ID}&locale=ca",
        "titulo": title, "descripcion": item.get("descripcio"),
        "fecha_publicacion": _date(item.get("data_publicacio")),
        "fecha_fin": _date(item.get("data_retirada")),
        "categoria": category, "procedimiento": procedure,
        "clasificaciones_originales": classifications,
        "etiquetas_originales": item.get("tags") or [],
    }


def _merge_notice_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Union multiple municipal views, preferring API IDs and retaining URLs."""
    union: dict[str, dict[str, Any]] = {}
    mirror_keys: dict[tuple[str, str], str] = {}
    for record in records:
        title = re.sub(r"\s+", " ", str(record.get("titulo") or "")).casefold()
        identity = (title, str(record.get("fecha_publicacion") or ""))
        key = str(record.get("id")) if record.get("fuente") == "etauler" else "mirror:" + "|".join(identity)
        match_key = key if record.get("fuente") == "etauler" else mirror_keys.get(identity)
        existing = union.get(match_key) if match_key else None
        if existing:
            sources = list(existing.get("urls_mirror") or [])
            for url in (record.get("url"), record.get("url_documento")):
                if url and url not in sources and url not in (existing.get("url"), existing.get("url_documento")):
                    sources.append(url)
            existing["urls_mirror"] = sources
            for field in ("descripcion", "categoria", "procedimiento", "adjuntos"):
                if not existing.get(field) and record.get(field):
                    existing[field] = record[field]
            continue
        union[key] = dict(record)
        if record.get("fuente") == "etauler":
            mirror_keys[identity] = key
    return list(union.values())


def parse_planning_inventory(html: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    allowed = re.compile(r"^(?:Modificació\s+\d{3}-\d{2}|Modificació del catàleg de masies|Nucli (?:Jesús i Maria|La Cava|Riumar))$", re.I)
    for anchor in soup.select("a[href]"):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        href = urljoin(page_url, anchor["href"])
        if not allowed.match(title) or not re.match(r"^https://deltebre\.cat/wordpress/wp-content/uploads/.+\.pdf(?:\?.*)?$", href, re.I):
            continue
        key = _stable_id("plan", href)
        records.setdefault(key, {
            "id": key, "municipio": "Deltebre", "codigo_ine": "43901",
            "titulo": title, "tipo": "documento de planeamiento urbanístico",
            "url": href, "url_fuente": page_url, "source": "ayuntamiento",
            "origen": "inventario_planeamiento", "fecha": None,
            "publication_ready": False,
            "geometry_status": "No se ha verificado geometría vinculada al documento.",
        })
    if not records:
        raise ValueError("No named planning documents found on Deltebre's official inventory")
    return list(records.values())


class DeltebreAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://deltebre.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read all current and historical e-TAULER pages and the municipal mirror."""
        board_url = board_url or BOARD_URL
        notices: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        payload = {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}
        first_url = f"{API_ROOT}/edictes?page=0&size={PAGE_SIZE}&sort=dataPublicacioEfectiva%2Cdesc&ens={ENS_ID}&locale=ca"
        try:
            first = _request_json(first_url, method="POST", body=payload)
            total = int(first.get("totalEdictes", -1))
            if total < 0 or not isinstance(first.get("edictes"), list):
                raise ValueError("The e-TAULER response did not confirm a complete notice list")
            pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
            if pages > MAX_PAGES:
                pages = MAX_PAGES
                truncated = True
            responses = [first]
            for page in range(1, pages):
                url = f"{API_ROOT}/edictes?page={page}&size={PAGE_SIZE}&sort=dataPublicacioEfectiva%2Cdesc&ens={ENS_ID}&locale=ca"
                try:
                    responses.append(_request_json(url, method="POST", body=payload))
                    clicks += 1
                except Exception:
                    truncated = True
                    break
            expected_pages = min(pages, len(responses))
            for page_index, response in enumerate(responses):
                if int(response.get("currentPage", page_index)) != page_index:
                    truncated = True
                for item in response.get("edictes", []):
                    row = _parse_api_notice(item)
                    notices[row["id"]] = row
            if len(responses) < pages or len(notices) < min(total, expected_pages * PAGE_SIZE):
                truncated = True
            if len(notices) < total:
                truncated = True
        except Exception as exc:
            raise RuntimeError(f"Could not read the public e-TAULER listing at {board_url}: {exc}") from exc

        rows = list(notices.values())
        try:
            response = requests.get(MUNICIPAL_BOARD_URL, timeout=40, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            rows.extend(parse_municipal_board(response.text, response.url))
        except Exception:
            truncated = True
        merged = _merge_notice_records(rows)
        return BoardResult(board_url=board_url, anuncios=merged, clicks=clicks, truncated=truncated)

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
