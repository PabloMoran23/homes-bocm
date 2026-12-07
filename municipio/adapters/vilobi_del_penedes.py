"""Vilobí del Penedès AOC e-Tauler and current RPUC planning record."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_PAGE = "https://www.vilobi.cat/ajuntament/anuncis-edictes"
E_TAULER_API = "https://tauler.seu-e.cat/api"
E_TAULER_ORIGIN = "https://tauler.seu-e.cat"
ENS_ID = "830410007"
RPUC_INDEX = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=08304"
RPUC_DOCUMENT = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=266021&downloadType=1&idioma=ca"
RPUC_PLAN = {
    "id": "vilobi-del-penedes-plan-266021",
    "municipio": "Vilobí del Penedès",
    "codigo_ine": "08304",
    "titulo": "Text refós del Pla d'Ordenació Urbanística Municipal de Vilobí del Penedès",
    "tipo": "POUM",
    "fase": "vigent",
    "fecha": None,
    "fecha_aprob": "2013-11-06",
    "fecha_publicacion": "2014-01-24",
    "url": RPUC_INDEX,
    "url_documento": RPUC_DOCUMENT,
    "source": "RPUC",
    "origen": "planejament_municipal",
    "publication_ready": False,
    "geometry_status": "No s'ha verificat geometria vinculada a aquest instrument.",
}
DEFAULT_PAGE_SIZE = 25
MAX_PAGES = 100


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_municipal_notice_page(page: str, page_url: str = BOARD_PAGE) -> list[dict[str, Any]]:
    """Parse named notices published directly on the municipal notices page."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for heading in soup.find_all(["h2", "h3", "h4", "div"]):
        if heading.name == "div" and "subtitle" not in (heading.get("class") or []):
            continue
        title = " ".join(heading.get_text(" ", strip=True).split())
        if not title or not any(token in title.casefold() for token in ("oferta pública", "oferta publica")):
            continue
        description = ""
        sibling = heading.find_next_sibling()
        while sibling and sibling.name not in ("h2", "h3", "h4") and not (sibling.name == "div" and "subtitle" in (sibling.get("class") or [])):
            if sibling.name in ("p", "div"):
                description = " ".join(sibling.get_text(" ", strip=True).split())
                if description:
                    break
            sibling = sibling.find_next_sibling()
        key = hashlib.sha256((page_url + "|" + title).encode("utf-8")).hexdigest()[:20]
        rows.append({
            "id": f"vilobi-web-{key}",
            "fuente_origen": "municipio",
            "url": page_url,
            "titulo": title,
            "descripcion": description or None,
            "fecha_publicacion": None,
        })
    return rows


def _classification_fields(detail: dict[str, Any]) -> tuple[str | None, list[dict[str, Any]]]:
    classifications = detail.get("classificacions") or []
    original = [item for item in classifications if isinstance(item, dict)]
    categories = list(dict.fromkeys(str(item["categoria"]) for item in original if item.get("categoria")))
    return ("; ".join(categories) if categories else None), original


def _expediente_from_title(title: Any) -> str | None:
    match = re.search(r"\b(?:EXP|EXPEDIENT|EXPEDIENTE)\b\.?\s*[:#-]?\s*([A-Z0-9][A-Z0-9./_-]*)", str(title or ""), re.I)
    return match.group(1) if match else None


class VilobiDelPenedesAdapter(AyuntamientoAdapter):
    """Reads all active and archived municipal e-Tauler notices without filters."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "", session: Any = None):
        super().__init__(slug, config, base_url or "https://www.vilobi.cat")
        self.session = session or requests.Session()

    def read_anuncios(self, board_url: str) -> BoardResult:
        parsed = urlparse(board_url)
        query = parse_qs(parsed.query)
        ens_id = (query.get("idEns") or [ENS_ID])[0]
        if ens_id != ENS_ID:
            raise ValueError(f"Unexpected e-Tauler entity id: {ens_id}")
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-vilobi-del-penedes/1.0")}
        truncated = False
        list_pages_visited = 0
        try:
            landing = self.session.get(board_url, headers=headers, timeout=30)
            landing.raise_for_status()
        except Exception as exc:
            raise RuntimeError(f"AOC e-Tauler landing page failed: {exc}") from exc

        records: dict[str, dict[str, Any]] = {}
        reported_pages: int | None = None
        api_headers = {**headers, "Accept": "application/json"}
        for page_no in range(MAX_PAGES):
            params = {"page": page_no, "size": DEFAULT_PAGE_SIZE,
                      "sort": "dataPublicacioEfectiva,desc", "ens": ens_id, "locale": "ca"}
            try:
                response = self.session.post(
                    f"{E_TAULER_API}/edictes", params=params,
                    json={"conceptes": [], "cerca": "", "destacat": None, "state": "0"},
                    headers=api_headers, timeout=30,
                )
                response.raise_for_status()
                payload = response.json()
            except Exception:
                truncated = True
                break
            list_pages_visited += 1
            items = payload.get("edictes")
            if not isinstance(items, list):
                truncated = True
                break
            total = payload.get("totalPages")
            if isinstance(total, int):
                reported_pages = total
            if page_no > 0 and not items:
                truncated = True
                break
            before = len(records)
            for item in items:
                if not isinstance(item, dict) or not item.get("id_edicte"):
                    truncated = True
                    continue
                doc_id = str(item["id_edicte"])
                records.setdefault(doc_id, dict(item))
            if len(records) == before and items:
                truncated = True
                break
            if reported_pages is not None and page_no + 1 >= reported_pages:
                break
            if len(items) < DEFAULT_PAGE_SIZE and reported_pages is None:
                break
        else:
            truncated = True
        if reported_pages is not None and list_pages_visited < reported_pages:
            truncated = True

        rows: list[dict[str, Any]] = []
        for doc_id, item in records.items():
            detail: dict[str, Any] = {}
            try:
                response = self.session.get(
                    f"{E_TAULER_API}/edictes/{doc_id}",
                    params={"ens": ens_id, "locale": "ca"}, headers=api_headers, timeout=30,
                )
                response.raise_for_status()
                detail = response.json()
            except Exception:
                truncated = True
            category, original_categories = _classification_fields(detail or item)
            item_date = item.get("data_publicacio") or detail.get("data_publicacio")
            removed_date = item.get("data_retirada") or detail.get("data_retirada")
            attachments = []
            for document in detail.get("documents") or []:
                uuid = document.get("uuidEdicte") if isinstance(document, dict) else None
                if uuid:
                    attachments.append({
                        "url": f"{E_TAULER_API}/documents/{uuid}/info?ens={ens_id}",
                        "document_id": uuid,
                    })
            for attachment in detail.get("adjunts") or []:
                if isinstance(attachment, dict):
                    attachments.append(attachment)
            rows.append({
                "id": f"etauler-{ens_id}-{doc_id}",
                "fuente_origen": "etauler",
                "documento_id": doc_id,
                "url": f"{E_TAULER_ORIGIN}/v2/detall?idEns={ens_id}&idEdicte={doc_id}",
                "titulo": item.get("titol") or detail.get("titol"),
                "descripcion": item.get("descripcio") or detail.get("descripcio") or None,
                "fecha_publicacion": _iso_date(item_date),
                "fecha_fin": _iso_date(removed_date),
                "categoria": category,
                "categorias_originales": original_categories,
                "procedimiento": None,
                "expediente": _expediente_from_title(item.get("titol") or detail.get("titol")),
                "estado_origen": item.get("tags") or detail.get("tags"),
                "adjuntos": attachments,
            })

        # The municipal page also displays a named job notice alongside its AOC link.
        # Keep it when it is not already represented by the e-Tauler listing.
        try:
            response = self.session.get(BOARD_PAGE, headers=headers, timeout=30)
            response.raise_for_status()
            extra = parse_municipal_notice_page(response.text)
            existing = {re.sub(r"\W+", " ", str(row.get("titulo", "")).casefold()).strip() for row in rows}
            for row in extra:
                key = re.sub(r"\W+", " ", str(row.get("titulo", "")).casefold()).strip()
                if key not in existing:
                    rows.append(row)
                    existing.add(key)
        except Exception:
            truncated = True

        return BoardResult(board_url=board_url, anuncios=rows, clicks=max(0, list_pages_visited - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(RPUC_PLAN, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": RPUC_INDEX, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
