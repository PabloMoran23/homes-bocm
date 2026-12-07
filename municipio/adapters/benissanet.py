"""Benissanet official e-TAULER reader and municipal planning inventory."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=4302650006"
API_BASE = "https://tauler.seu-e.cat/api"
POUM_URL = "https://www.benissanet.cat/poum/"
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_RPuc = re.compile(r"https?://ptop\.gencat\.cat/rpucportal/AppJava/cercaExpedient\.do\?[^\"']*codintExp=(\d+)[^\"']*", re.I)


def _date(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    if _ISO.fullmatch(value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            return None
    match = _DMY.fullmatch(value)
    if match:
        try:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            return None
    return None


def parse_notice(summary: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one unfiltered e-TAULER item, retaining source categories."""
    detail = detail or {}
    edict_id = str(summary.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not edict_id:
        raise ValueError("e-TAULER notice missing id_edicte")
    title = str(detail.get("titol") or summary.get("titol") or "").strip()
    if not title:
        raise ValueError(f"e-TAULER notice {edict_id} missing title")
    classifications = detail.get("classificacions") or summary.get("classificacions") or []
    cats = [
        {k: item.get(k) for k in ("concepte", "categoria", "subcategoria", "tipus") if item.get(k) is not None}
        for item in classifications if isinstance(item, dict)
    ]
    documents = []
    for doc in detail.get("documents") or []:
        for kind in ("uuidEdicte", "uuidDiligencia"):
            uuid = doc.get(kind)
            if uuid:
                documents.append({
                    "tipo": "edicte" if kind == "uuidEdicte" else "diligencia",
                    "documento_id": uuid,
                    "url": f"{API_BASE}/documents/{uuid}/info?ens=4302650006",
                })
    for attachment in detail.get("adjunts") or []:
        if isinstance(attachment, dict):
            documents.append({
                "tipo": "adjunto",
                "documento_id": attachment.get("uuidDocument") or attachment.get("uuid"),
                "titulo": attachment.get("titol") or attachment.get("nom"),
                "url": attachment.get("url") or attachment.get("link"),
                "raw": attachment,
            })
    detail_url = f"https://tauler.seu-e.cat/detall?idEns=4302650006&idEdicte={edict_id}"
    return {
        "id": f"benissanet-etauler-{edict_id}",
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": edict_id,
        "url": detail_url,
        "titulo": title,
        "descripcion": str(detail.get("descripcio") or summary.get("descripcio") or "").strip() or None,
        "fecha_publicacion": _date(detail.get("data_publicacio") or summary.get("data_publicacio")),
        "fecha_fin": _date(detail.get("data_retirada") or summary.get("data_retirada")),
        "categoria": next((x.get("categoria") for x in cats if x.get("concepte", "").lower() == "matèries"), None),
        "procedimiento": next((x.get("categoria") for x in cats if x.get("concepte", "").lower() == "procedència"), None),
        "clasificaciones_origen": cats,
        "tags_origen": detail.get("tags") or summary.get("tags") or [],
        "adjuntos": documents,
        "metadata_origen": {k: detail[k] for k in ("referencias", "referencies", "esmena", "esmenat", "descipcio_esmena") if k in detail},
    }


def collect_notices(
    fetch_json: Callable[[str], dict[str, Any]],
    *,
    board_url: str = BOARD_URL,
    max_pages: int = 1000,
) -> BoardResult:
    """Read all API pages including historical items and retain partial rows."""
    from urllib.parse import urlparse
    from urllib.parse import parse_qs

    query = parse_qs(urlparse(board_url).query)
    ens = (query.get("idEns") or query.get("idens") or ["4302650006"])[0]
    if ens != "4302650006":
        raise ValueError(f"Unexpected e-TAULER entity code: {ens}")
    endpoint = f"{API_BASE}/edictes?ens={ens}&locale=ca"
    collected: dict[str, dict[str, Any]] = {}
    truncated = False
    page = 1
    expected_total: int | None = None
    expected_pages: int | None = None
    while page <= max_pages:
        payload = fetch_json(f"{endpoint}&page={page}")
        if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
            truncated = True
            break
        if expected_total is None:
            expected_total = int(payload.get("totalEdictes") or 0)
            expected_pages = int(payload.get("totalPages") or 0)
        entries = payload["edictes"]
        if not entries:
            break
        for summary in entries:
            edict_id = str(summary.get("id_edicte") or "")
            if not edict_id:
                truncated = True
                continue
            try:
                detail = fetch_json(f"{API_BASE}/edictes/{edict_id}?ens={ens}&locale=ca")
            except Exception:
                detail = None
                truncated = True
            try:
                row = parse_notice(summary, detail)
            except (TypeError, ValueError):
                truncated = True
                continue
            collected.setdefault(row["id"], row)
        if expected_pages and page >= expected_pages:
            break
        if expected_pages is None and len(entries) < 10:
            break
        page += 1
    if page > max_pages:
        truncated = True
    if expected_pages is not None and page < expected_pages:
        truncated = True
    if expected_total is not None and len(collected) != expected_total:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(collected.values()), clicks=max(0, page - 1), truncated=truncated)


def parse_planning_inventory(html: str) -> list[dict[str, Any]]:
    """Parse the dated municipal POUM inventory and its official RPUC links."""
    soup = BeautifulSoup(html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for table_row in soup.select("table tr"):
        cells = table_row.find_all(["td", "th"], recursive=False)
        if len(cells) < 4:
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        if len(values) < 4 or values[0].lower() == "municipi":
            continue
        title, published, description = values[1], values[2], values[3]
        if not title or not description:
            continue
        link = table_row.find("a", href=_RPuc)
        if not link:
            continue
        url = urljoin(POUM_URL, link["href"])
        match = _RPuc.search(url)
        if not match:
            continue
        item_id = match.group(1)
        rows.setdefault(item_id, {
            "id": f"benissanet-poum-rpuc-{item_id}",
            "municipio": "Benissanet", "codigo_ine": "43026",
            "titulo": title, "tipo": values[1], "fecha": _date(published),
            "fecha_publicacion": _date(published), "descripcion": description,
            "url": POUM_URL, "url_documento": url,
            "source": "ayuntamiento", "origen": "inventario_planeamiento_municipal",
            "publication_ready": False, "geometry_status": "No se publican coordenadas verificadas en la fuente",
        })
    if not rows:
        raise ValueError("Benissanet POUM page exposes no verified dated planning records")
    return list(rows.values())


class BenissanetAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.benissanet.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-benissanet/1.0"), "Accept": "application/json"})

        def fetch_json(url: str) -> dict[str, Any]:
            response = session.get(url, timeout=35)
            response.raise_for_status()
            return response.json()

        return collect_notices(fetch_json, board_url=board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(POUM_URL, timeout=35, headers={"User-Agent": "homes-municipio-benissanet/1.0"})
        response.raise_for_status()
        if response.url.split("/", 3)[2] != "www.benissanet.cat":
            raise ValueError("Unexpected redirect while reading Benissanet POUM")
        return {**self._write(out_jsonl, parse_planning_inventory(response.text)), "source": POUM_URL}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
