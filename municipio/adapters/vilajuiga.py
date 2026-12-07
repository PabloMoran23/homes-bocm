"""Public AOC e-TAULER reader and municipal planning inventory for Vilajuïga."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://tauler.seu-e.cat/inici?idEns=1722350006"
API = "https://tauler.seu-e.cat/api/edictes"
DETAIL = "https://tauler.seu-e.cat/detall"
DOCUMENT_API = "https://tauler.seu-e.cat/api/documents"
POUM = "https://www.vilajuiga.cat/ca/informacio-municipal/poum/"


def _fetch(url: str, *, data: bytes | None = None) -> bytes:
    req = Request(url, data=data, headers={"User-Agent": "homes-municipio-vilajuiga/1.0", "Accept": "application/json,text/html,*/*"})
    with urlopen(req, timeout=35) as response:
        return response.read(4_000_001)


def _safe_date(value: Any) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def _classification(value: dict[str, Any]) -> str | None:
    parts = [str(value[key]).strip() for key in ("categoria", "subcategoria") if value.get(key)]
    return " / ".join(parts) or None


def parse_edictes(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for item in payload.get("edictes", []):
        uid = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not uid or not title:
            continue
        classifications = item.get("classificacions") or []
        category = next((_classification(c) for c in classifications if c.get("concepte") == "Matèries"), None)
        procedure = next((_classification(c) for c in classifications if c.get("concepte") == "Procedència"), None)
        description = str(item.get("descripcio") or "").strip()
        expediente = (re.search(r"\b(?:Exp\.?\s*)?([A-Z]\d{6,}(?:[-/]\d+)?)\b", description, re.I) or [None, None])[1]
        docurl = f"{DETAIL}?{urlencode({'idEns': '1722350006', 'idEdicte': uid})}"
        rows.append({
            "id": "vilajuiga-etauler-" + hashlib.sha256(uid.encode()).hexdigest()[:20],
            "fuente": "aoc_etauler", "sede": "tauler.seu-e.cat", "documento_id": uid,
            "url": docurl, "url_fuente": BOARD, "titulo": title, "descripcion": description or None,
            "fecha_publicacion": _safe_date(item.get("data_publicacio")),
            "fecha_fin": _safe_date(item.get("data_retirada")), "expediente": expediente,
            "categoria": category, "procedimiento": procedure,
            "clasificaciones_originales": classifications,
            "documentos": [], "tags": item.get("tags") or [],
        })
    return rows


class VilajuigaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.vilajuiga.cat")

    @classmethod
    def parse_page(cls, payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
        rows = parse_edictes(payload)
        try:
            total, pages = int(payload["totalEdictes"]), int(payload["totalPages"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("e-TAULER response lacks total counts") from exc
        return rows, total, pages

    def read_anuncios(self, board_url: str) -> BoardResult:
        query = {"ens": "1722350006", "locale": "ca", "page": 0, "size": 25, "sort": "dataPublicacioEfectiva,desc"}
        output: dict[str, dict[str, Any]] = {}
        expected_total = expected_pages = None
        visited = 0
        truncated = False
        while expected_pages is None or visited < expected_pages:
            query["page"] = visited
            data = _fetch(API + "?" + urlencode(query))
            if len(data) > 4_000_000:
                truncated = True
                break
            try:
                payload = json.loads(data)
                rows, total, pages = self.parse_page(payload)
            except (ValueError, json.JSONDecodeError):
                truncated = True
                break
            if expected_pages is None:
                expected_total, expected_pages = total, pages
                if expected_pages <= 0 and expected_total:
                    truncated = True
                    break
            elif total != expected_total or pages != expected_pages:
                truncated = True
            visited += 1
            if not rows:
                truncated = expected_total != 0 or visited < expected_pages
                break
            for row in rows:
                output.setdefault(row["id"], row)
        if expected_total is not None and len(output) != expected_total:
            truncated = True
        # Document UUIDs are exposed by each public notice detail endpoint.
        # Link to AOC's stable public document endpoint, not its temporary S3 URL.
        for row in output.values():
            try:
                detail_url = f"{API}/{row['documento_id']}?" + urlencode({"ens": "1722350006", "locale": "ca"})
                detail = json.loads(_fetch(detail_url))
                row["documentos"] = [
                    {"titulo": "Document publicat", "url": f"{DOCUMENT_API}/{doc.get('uuidEdicte')}/info?ens=1722350006"}
                    for doc in detail.get("documents", []) if doc.get("uuidEdicte")
                ] + [
                    {"titulo": "Diligència de publicació", "url": f"{DOCUMENT_API}/{doc.get('uuidDiligencia')}/info?ens=1722350006"}
                    for doc in detail.get("documents", []) if doc.get("uuidDiligencia")
                ]
                row["referencies"] = detail.get("referencies") or []
            except Exception:  # noqa: BLE001 - preserve list data, flag incomplete detail evidence
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(output.values()), clicks=visited, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No separate public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Retain the verified current plan itself as the normal project output.
        raw = _fetch(POUM).decode("utf-8", "replace")
        parser = _Links()
        parser.feed(raw)
        files = [x for x in parser.links if "docs.hoobaweb.com/2063/" in x[1] or "drive.google.com/file/d/" in x[1]]
        if not files:
            raise ValueError("Vilajuïga POUM page no longer exposes planning documents")
        rows = [{"id": "vilajuiga-poum-current", "municipio": "Vilajuïga", "codigo_ine": "17223",
                 "titulo": "Planejament urbanístic vigent (POUM) de Vilajuïga", "tipo": "planeamiento_urbanistico",
                 "fase": None, "fecha": None, "fecha_publicacion": None, "url": POUM,
                 "source": "ayuntamiento", "origen": "planejament_municipal", "lat": None, "lon": None,
                 "geometry": None, "publication_ready": False,
                 "documentos": [{"titulo": title, "url": url} for title, url in files]}]
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": POUM, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href = ""
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href") or ""
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((" ".join("".join(self.text).split()), urljoin(POUM, self.href)))
            self.href = ""

