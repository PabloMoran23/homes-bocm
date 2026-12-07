"""Public notice board and planning inventory for Gurb."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=810000000"
API = "https://tauler.seu-e.cat/api"
ENS = "810000000"
PLANNING_URL = "https://www.gurb.cat/ajuntament/normativa/urbanisme/planejament-urbanistic-en-tramit"
BASE_HEADERS = {"User-Agent": "homes-municipio-gurb/1.0"}


def _iso(value: Any) -> str | None:
    if not value:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)):
        try:
            return date.fromisoformat(str(value)).isoformat()
        except ValueError:
            return None
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", str(value).strip())
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


def _category(classifications: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [dict(c) for c in classifications or []]


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail = detail or {}
    notice_id = str(item.get("id_edicte") or detail.get("id_edicte") or "")
    if not notice_id:
        raise ValueError("e-Tauler notice lacks id_edicte")
    title = str(detail.get("titol") or item.get("titol") or "").strip()
    url = f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={notice_id}"
    classifications = _category(detail.get("classificacions") or item.get("classificacions") or [])
    docs = []
    for doc in detail.get("documents", []):
        for key, label in (("uuidEdicte", "edicte"), ("uuidDiligencia", "diligència")):
            uuid = doc.get(key)
            if uuid:
                docs.append({"tipo": label, "documento_id": uuid,
                             "url": f"{API}/documents/{uuid}/info?ens={ENS}"})
    for attachment in detail.get("adjunts", []):
        docs.append(dict(attachment))
    return {
        "id": "gurb-etauler-" + hashlib.sha256(f"{ENS}|{notice_id}".encode()).hexdigest()[:20],
        "fuente": "etauler_aoc", "sede": "tauler.seu-e.cat", "documento_id": notice_id,
        "url": url, "titulo": title,
        "descripcion": detail.get("descripcio") or item.get("descripcio") or None,
        "fecha_publicacion": _iso(detail.get("data_publicacio") or item.get("data_publicacio")),
        "fecha_fin": _iso(detail.get("data_retirada") or item.get("data_retirada")),
        "categoria": classifications,
        "procedimiento": None,
        "documentos": docs,
        "referencias": detail.get("referencias") or [],
        "estado_tablero": (detail.get("tags") or item.get("tags") or [None])[0],
    }


def _notice_params(page: int, size: int) -> str:
    return urlencode({"page": page, "size": size, "sort": "dataPublicacioEfectiva,desc",
                     "ens": ENS, "locale": "ca"})


def read_board(board_url: str = BOARD_URL, *, session=None, page_size: int = 100,
               max_pages: int = 1000, fetch_details: bool = True) -> BoardResult:
    """Read every current and archived public notice from the official AOC board."""
    session = session or requests.Session()
    session.headers.update(BASE_HEADERS)
    records: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    for state in ("1", "2"):
        first_total: int | None = None
        page = 0
        while page < max_pages:
            try:
                response = session.post(
                    f"{API}/edictes?{_notice_params(page, page_size)}",
                    json={"destacat": None, "cerca": "", "conceptes": [], "state": state}, timeout=45)
                response.raise_for_status()
                payload = response.json()
            except (requests.RequestException, ValueError):
                truncated = True
                break
            if not isinstance(payload.get("edictes"), list) or not isinstance(payload.get("totalEdictes"), int):
                raise ValueError("Unexpected e-Tauler listing response")
            pages += 1
            total = payload["totalEdictes"]
            if first_total is None:
                first_total = total
            items = payload["edictes"]
            details: dict[str, dict[str, Any]] = {}
            if fetch_details:
                def get_detail(notice_id: str) -> tuple[str, dict[str, Any] | None]:
                    try:
                        detail_response = session.get(
                            f"{API}/edictes/{notice_id}?ens={ENS}&locale=ca", timeout=45)
                        detail_response.raise_for_status()
                        return notice_id, detail_response.json()
                    except (requests.RequestException, ValueError):
                        return notice_id, None

                with ThreadPoolExecutor(max_workers=8) as pool:
                    for notice_id, detail in pool.map(get_detail, [str(x.get("id_edicte") or "") for x in items]):
                        if detail is None:
                            # The listing page is the completeness boundary. A
                            # detail failure removes only optional metadata; the
                            # public notice page remains linked on the record.
                            continue
                        else:
                            details[notice_id] = detail
            for item in items:
                notice_id = str(item.get("id_edicte") or "")
                if not notice_id:
                    truncated = True
                    continue
                detail = details.get(notice_id, {})
                record = parse_notice(item, detail)
                records.setdefault(record["id"], record)
            if not items:
                if page * page_size < total:
                    truncated = True
                break
            if (page + 1) * page_size >= total:
                break
            page += 1
        else:
            truncated = True
    return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=pages, truncated=truncated)


def parse_planning(html: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for a in soup.select("a[href]"):
        title = a.get_text(" ", strip=True)
        if not title or "modific" not in title.lower():
            continue
        href = a["href"]
        if "/planejament-urbanistic-en-tramit/" not in href:
            continue
        url = requests.compat.urljoin(source_url, href)
        parent = a
        context = " ".join(parent.parent.get_text(" ", strip=True).split())
        m = re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", context)
        published = None
        if m:
            try:
                published = date(int(m[3]), int(m[2]), int(m[1])).isoformat()
            except ValueError:
                pass
        key = "gurb-plan-" + hashlib.sha256(url.encode()).hexdigest()[:16]
        rows[key] = {"id": key, "municipio": "Gurb", "codigo_ine": "08100", "titulo": title,
                     "tipo": "planeamiento_urbanistico", "fase": None, "fecha": None,
                     "fecha_publicacion": published, "url": url, "inventory_url": source_url,
                     "source": "ayuntamiento", "origen": "planejament_urbanistic_en_tramit",
                     "descripcion": None, "lat": None, "lon": None, "geometry": None,
                     "publication_ready": False, "geometry_status": "No se publica geometría asociada"}
    if not rows:
        raise ValueError("Gurb planning inventory did not expose its reviewed plan links")
    return list(rows.values())


class GurbAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, headers=BASE_HEADERS, timeout=45)
        response.raise_for_status()
        rows = parse_planning(response.text, response.url)
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
