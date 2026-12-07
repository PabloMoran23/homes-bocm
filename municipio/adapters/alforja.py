"""Public e-TAULER adapter for Alforja's complete municipal notice archive."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "4300940003"
API = "https://tauler.seu-e.cat/api"
BOARD = "https://tauler.seu.cat/inici.do?idens=4300940003"
PAGE_SIZE = 25
MAX_PAGES = 100


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    # List responses use ISO dates; detail responses use dd/mm/yyyy.
    if len(text) == 10 and text[4:5] == "-":
        return text
    parts = text.split("/")
    if len(parts) == 3 and len(parts[2]) == 4:
        try:
            return f"{int(parts[2]):04d}-{int(parts[1]):02d}-{int(parts[0]):02d}"
        except ValueError:
            return None
    return None


def _category(classifications: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    category = procedure = None
    for item in classifications:
        concept = str(item.get("concepte") or "").casefold()
        value = " / ".join(str(item.get(k)).strip() for k in ("categoria", "subcategoria") if item.get(k))
        if concept == "matèries":
            category = value or None
        elif concept == "tipus de documents":
            procedure = value or None
    return category, procedure


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one list item while retaining source classifications and links."""
    detail = detail or {}
    eid = str(item.get("id_edicte") or detail.get("id_edicte") or "")
    if not eid:
        raise ValueError("e-TAULER record lacks id_edicte")
    source_url = f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={eid}"
    classes = detail.get("classificacions") or item.get("classificacions") or []
    category, procedure = _category(classes)
    attachments = []
    for attachment in detail.get("adjunts") or []:
        uuid = str(attachment.get("uuid") or "")
        if not uuid:
            continue
        attachments.append({
            "titulo": attachment.get("descripcio"),
            "url": attachment.get("url") or f"{API}/documents/{uuid}/info?ens={ENS}",
            "uuid": uuid,
        })
    docs = []
    for document in detail.get("documents") or []:
        uuid = document.get("uuidEdicte")
        if uuid:
            docs.append({"uuid": uuid, "url": document.get("uuidEdicteUrl") or f"{API}/documents/{uuid}/info?ens={ENS}"})
        diligencia = document.get("uuidDiligencia")
        if diligencia:
            docs.append({"uuid": diligencia, "url": document.get("uuidDiligenciaUrl") or f"{API}/documents/{diligencia}/info?ens={ENS}"})
    title = str(item.get("titol") or detail.get("titol") or "")
    stable = f"alforja-etauler-{hashlib.sha256((ENS + ':' + eid).encode()).hexdigest()[:20]}"
    return {
        "id": stable,
        "fuente": "etauler_alforja",
        "documento_id": eid,
        "url": source_url,
        "url_fuente": source_url,
        "titulo": title,
        "descripcion": item.get("descripcio") or detail.get("descripcio"),
        "fecha_publicacion": _iso(item.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada") or detail.get("data_retirada")),
        "categoria": category,
        "procedimiento": procedure,
        "clasificaciones_originales": classes,
        "estado_original": item.get("tags") or detail.get("tags") or [],
        "referencias": detail.get("referencias") or [],
        "adjuntos": attachments,
        "documentos": docs,
    }


def read_board(board_url: str, *, get_json: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
               page_size: int = PAGE_SIZE, max_pages: int = MAX_PAGES) -> BoardResult:
    """Read every page (active and historic) and all available notice details."""
    if get_json is None:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-alforja/1.0"})

        def get_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
            response = session.get(url, params=params, timeout=30)
            response.raise_for_status()
            body = response.json()
            if not isinstance(body, dict):
                raise ValueError("e-TAULER returned a non-object response")
            return body

    rows: dict[str, dict[str, Any]] = {}
    truncated = False
    pages_visited = 0
    reported_pages: int | None = None
    for page in range(max_pages):
        try:
            listing = get_json(f"{API}/edictes", {
                "ens": ENS, "locale": "ca", "page": page, "size": page_size,
                "sort": "dataPublicacioEfectiva,desc",
            })
        except Exception:
            if page == 0:
                raise
            truncated = True
            break
        pages_visited += 1
        items = listing.get("edictes")
        if not isinstance(items, list):
            raise ValueError("e-TAULER response lacks edictes list")
        try:
            reported_pages = int(listing.get("totalPages", 1))
        except (TypeError, ValueError):
            truncated = True
            break
        for item in items:
            eid = str(item.get("id_edicte") or "")
            if not eid:
                truncated = True
                continue
            detail = None
            try:
                detail = get_json(f"{API}/edictes/{eid}", {"ens": ENS, "locale": "ca"})
                # Resolve each attachment through the official public document endpoint.
                for attachment in detail.get("adjunts") or []:
                    uuid = attachment.get("uuid")
                    if uuid:
                        try:
                            info = get_json(f"{API}/documents/{uuid}/info", {"ens": ENS})
                            if info.get("url"):
                                attachment["url"] = info["url"]
                        except Exception:
                            truncated = True
            except Exception:
                truncated = True
            row = parse_notice(item, detail)
            rows.setdefault(row["id"], row)
        if not items or page + 1 >= reported_pages:
            break
    else:
        truncated = True
    if reported_pages is None or pages_visited < reported_pages:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages_visited - 1), truncated=truncated)


class AlforjaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Official municipal POUM document; linked source is the Generalitat's RPUC.
        row = {
            "id": "alforja-poum-oficial",
            "municipio": "Alforja", "codigo_ine": "43009",
            "titulo": "Pla d'ordenació urbanística municipal d'Alforja (POUM)",
            "tipo": "POUM", "fase": "vigent (document municipal publicat)",
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": "https://www.alforja.cat/files/POUM_ALFORJA_CAT.pdf",
            "url_documento": "https://seu-e.cat/ca/web/alforja/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/normativa-d-urbanisme",
            "source": "ayuntamiento", "origen": "planejament_municipal",
            "publication_ready": False, "geometry_status": "No verified project geometry available",
        }
        return {**self._write(out_jsonl, [row]), "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
