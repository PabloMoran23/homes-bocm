"""Peralada's public AOC e-TAULER and municipal public-planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1713280001"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API = "https://tauler.seu-e.cat/api"
MUNICIPAL_BOARD = "https://peralada.org/seu-electronica/taulell-danuncis/"
TRANSPARENCY_BOARD = (
    "https://seu-e.cat/ca/web/peralada/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
)
PLANNING_SOURCE = MUNICIPAL_BOARD
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
        except ValueError:
            return None
    match = _DMY.fullmatch(text)
    if not match:
        return None
    try:
        return datetime(int(match[3]), int(match[2]), int(match[1])).date().isoformat()
    except ValueError:
        return None


def parse_notice_list(payload: dict[str, Any], ens_id: str, state: str) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-TAULER result page."""
    rows = []
    for item in payload.get("edictes", []):
        edict_id = str(item.get("id_edicte") or "").strip()
        if not edict_id:
            continue
        rows.append({
            "id": "etauler-peralada-" + hashlib.sha256(edict_id.encode("utf-8")).hexdigest()[:24],
            "fuente": "etauler",
            "ens_id": ens_id,
            "documento_id": edict_id,
            "url": f"https://tauler.seu-e.cat/detall?idEns={quote(ens_id)}&idEdicte={quote(edict_id)}",
            "titulo": str(item.get("titol") or "").strip(),
            "descripcion": str(item.get("descripcio") or "").strip() or None,
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": [
                {k: c.get(k) for k in ("concepte", "categoria", "subcategoria", "tipus") if c.get(k) is not None}
                for c in item.get("classificacions", [])
            ],
            "estado_tablero": "ACTIU" if state == "1" else "HISTORIC",
            "etiquetas_origen": item.get("tags") or [],
        })
    return rows


def _absolute_document_url(session: requests.Session, uuid: str, ens_id: str) -> str:
    response = session.get(f"{API}/documents/{quote(uuid, safe='')}/info", params={"ens": ens_id}, timeout=30)
    response.raise_for_status()
    data = response.json()
    url = data.get("url")
    if not isinstance(url, str) or not url.startswith("https://"):
        raise ValueError(f"Document endpoint did not return a public HTTPS URL for {uuid}")
    return url


def read_etauler(board_url: str = BOARD_URL, *, session: requests.Session | None = None,
                 page_size: int = 25, max_pages: int = 100) -> BoardResult:
    """Read all current and historical notices through the public e-TAULER API."""
    session = session or requests.Session()
    parsed = urlparse(board_url)
    ens_id = (parsed.query and dict(x.split("=", 1) for x in parsed.query.split("&") if "=" in x).get("idEns")) or ENS_ID
    if parsed.hostname not in {"tauler.seu-e.cat", "tauler.seu.cat"} or ens_id != ENS_ID:
        raise ValueError(f"Unexpected e-TAULER board URL: {board_url}")
    by_id: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    for state in ("1", "2"):
        page = 0
        expected_pages: int | None = None
        while True:
            if pages_visited >= max_pages:
                truncated = True
                break
            response = session.post(
                f"{API}/edictes",
                params={"page": page, "size": page_size, "sort": "dataPublicacioEfectiva,desc",
                        "ens": ens_id, "locale": "ca"},
                json={"conceptes": [], "cerca": "", "destacat": None, "state": state},
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()
            if not isinstance(result.get("edictes"), list) or not isinstance(result.get("totalPages"), int):
                raise ValueError("Unexpected e-TAULER list response")
            pages_visited += 1
            expected_pages = result["totalPages"]
            rows = parse_notice_list(result, ens_id, state)
            previous = len(by_id)
            for record in rows:
                by_id.setdefault(record["documento_id"], record)
            if page + 1 >= expected_pages:
                break
            if not rows or len(by_id) == previous:
                truncated = True
                break
            page += 1
        if truncated:
            break

    # Detail pages carry full field formats, procedure classifications and file UUIDs.
    # Fetch independent public pages concurrently; preserve list ordering in the result.
    records = list(by_id.values())

    def enrich(record: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        try:
            detail_session = requests.Session() if session.__class__ is requests.Session else session
            detail_response = detail_session.get(
                f"{API}/edictes/{quote(record['documento_id'], safe='')}",
                params={"ens": ens_id, "locale": "ca"}, timeout=30,
            )
            detail_response.raise_for_status()
            detail = detail_response.json()
            record["categoria"] = [
                {k: c.get(k) for k in ("concepte", "categoria", "subcategoria", "tipus") if c.get(k) is not None}
                for c in detail.get("classificacions", [])
            ]
            record["fecha_publicacion"] = _iso(detail.get("data_publicacio")) or record["fecha_publicacion"]
            record["fecha_fin"] = _iso(detail.get("data_retirada")) or record["fecha_fin"]
            record["titulo"] = str(detail.get("titol") or record["titulo"]).strip()
            record["descripcion"] = str(detail.get("descripcio") or record.get("descripcion") or "").strip() or None
            record["referencias"] = detail.get("referencies") or []
            procedure = detail.get("procediment") or detail.get("procedimiento")
            if procedure:
                record["procedimiento"] = procedure
            expediente = detail.get("num_expedient") or detail.get("numExpedient") or detail.get("expediente")
            if expediente:
                record["expediente"] = expediente
            documents = []
            for doc in detail.get("documents", []):
                uuid = doc.get("uuidEdicte")
                if uuid:
                    documents.append({
                        "tipo": "edicto", "uuid": uuid,
                        "source_url": f"{API}/documents/{quote(uuid, safe='')}/info?ens={quote(ens_id)}",
                        "url": _absolute_document_url(detail_session, uuid, ens_id),
                    })
            for attachment in detail.get("adjunts", []):
                uuid = attachment.get("uuid") or attachment.get("uuidDocument")
                if uuid:
                    documents.append({
                        "tipo": "adjunto", "descripcion": attachment.get("descripcio"),
                        "source_url": f"{API}/documents/{quote(uuid, safe='')}/info?ens={quote(ens_id)}",
                        "url": _absolute_document_url(detail_session, uuid, ens_id),
                    })
            record["adjuntos"] = documents
            return record, False
        except (requests.RequestException, ValueError, KeyError) as exc:
            record["detalle_error"] = type(exc).__name__
            return record, True

    with ThreadPoolExecutor(max_workers=12) as pool:
        enriched = list(pool.map(enrich, records))
    truncated = truncated or any(failed for _, failed in enriched)
    return BoardResult(board_url=board_url, anuncios=[record for record, _ in enriched], clicks=pages_visited, truncated=truncated)


def parse_planning_inventory(html: str, source_url: str = PLANNING_SOURCE) -> list[dict[str, Any]]:
    """Extract current public-information plans/projects from the municipal index."""
    soup = BeautifulSoup(html, "html.parser")
    results: dict[str, dict[str, Any]] = {}
    # The official page presents a separate block for projects in public information.
    # Keep its linked project documents without deriving approval/publication dates.
    markers = [a for a in soup.select("a") if "projectes municipals en informació pública" in a.get_text(" ", strip=True).lower()]
    if not markers:
        raise ValueError("Municipal public-information projects section is missing")
    root = markers[0].parent.parent
    for link in root.select("a[href]"):
        title = link.get_text(" ", strip=True)
        target = urljoin(source_url, link.get("href", ""))
        if not title or link.get("href", "").strip() in {"", "#"} or target.endswith("#") or urlparse(target).scheme not in {"http", "https"}:
            continue
        if "project" not in title.lower() and "pla local" not in title.lower() and "peu" not in title.lower():
            continue
        if target.startswith("http://www.ddgi.cat/"):
            target = "https://www.ddgi.cat/" + target[len("http://www.ddgi.cat/"):]
        key = "peralada-proy-" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:18]
        results.setdefault(key, {"id": key, "municipio": "Peralada", "codigo_ine": "17132",
            "titulo": title, "tipo": "projecte en informació pública", "fecha": None,
            "fecha_publicacion": None, "url": source_url, "url_documento": target,
            "source": "ayuntamiento", "origen": "projectes_municipals_en_informacio_publica",
            "publication_ready": False, "geometry_status": "No verified project geometry available"})
    if not results:
        raise ValueError("No linked projects found in municipal public-information section")
    return list(results.values())


class PeraladaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_etauler(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_SOURCE, timeout=30, headers={"User-Agent": "homes-municipio-peralada/1.0"})
        response.raise_for_status()
        return self._write(out_jsonl, parse_planning_inventory(response.text))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
