"""Public AOC e-TAULER and Catalan planning registry readers for Avinyó."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_HOME = "https://tauler.seu-e.cat/inici?idEns=801210007"
BOARD_API = "https://tauler.seu-e.cat/api"
ENS_ID = "801210007"
PLANNING_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
PLANNING_URL = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html"
USER_AGENT = "homes-municipio-avinyo/1.0"


def _json(url: str, *, data: bytes | None = None) -> Any:
    req = Request(url, data=data, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        **({"Content-Type": "application/json"} if data is not None else {}),
    })
    with urlopen(req, timeout=30) as response:
        body = response.read(2_000_001)
    if len(body) > 2_000_000:
        raise ValueError(f"Oversized response from {url}")
    return json.loads(body.decode("utf-8"))


def parse_notice(item: dict[str, Any]) -> dict[str, Any]:
    """Normalize one official API row without imposing subject or date filters."""
    raw_id = str(item.get("id_edicte") or "").strip()
    if not raw_id:
        raise ValueError("e-TAULER notice is missing id_edicte")
    published = item.get("data_publicacio")
    withdrawn = item.get("data_retirada")
    # API list uses ISO; detail can use DD/MM/YYYY.
    def norm_date(value: Any) -> str | None:
        if not value:
            return None
        value = str(value).strip()
        try:
            return date.fromisoformat(value[:10]).isoformat()
        except ValueError:
            try:
                day, month, year = value[:10].split("/")
                return date(int(year), int(month), int(day)).isoformat()
            except (ValueError, TypeError):
                return None
    classes = item.get("classificacions") or []
    categories = [
        ": ".join(str(v) for v in (c.get("concepte"), c.get("categoria"), c.get("subcategoria")) if v)
        for c in classes if isinstance(c, dict)
    ]
    notice_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={raw_id}"
    attachment_ids: list[tuple[str, str]] = []
    for doc in item.get("documents") or []:
        if isinstance(doc, dict):
            for key, label in (("uuidEdicte", "Edicte publicat"), ("uuidDiligencia", "Diligència")):
                if doc.get(key):
                    attachment_ids.append((str(doc[key]), label))
    for doc in item.get("adjunts") or []:
        if isinstance(doc, dict) and doc.get("uuid"):
            attachment_ids.append((str(doc["uuid"]), str(doc.get("descripcio") or "Adjunt")))
    attachments = [
        {"titulo": label, "url": f"{BOARD_API}/documents/{uuid}/info?ens={ENS_ID}", "documento_id": uuid}
        for uuid, label in dict.fromkeys(attachment_ids)
    ]
    return {
        "id": f"etauler-avinyo-{raw_id}",
        "fuente": "aoc_etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": raw_id,
        "url": notice_url,
        "titulo": str(item.get("titol") or "").strip(),
        "descripcion": str(item.get("descripcio") or "").strip() or None,
        "fecha_publicacion": norm_date(published),
        "fecha_fin": norm_date(withdrawn),
        "categoria": " | ".join(categories) or None,
        "procedimiento": None,
        "expediente": None,
        "estado_original": item.get("tags"),
        "clasificaciones_originales": classes,
        "adjuntos": attachments,
        "url_detalle_api": f"{BOARD_API}/edictes/{raw_id}?ens={ENS_ID}&locale=ca",
    }


def read_etauler(board_url: str, *, fetch: Callable[[str], Any] = _json,
                 fetch_detail: Callable[[str], Any] = _json,
                 page_limit: int = 60) -> BoardResult:
    """Read every available current and archived page from AOC's public API."""
    params = {"ens": ENS_ID, "locale": "ca", "page": 0}
    first = fetch(f"{BOARD_API}/edictes?{urlencode(params)}")
    if not isinstance(first, dict) or not isinstance(first.get("edictes"), list):
        raise ValueError("Unexpected e-TAULER list response")
    total_pages = int(first.get("totalPages") or 0)
    notices: dict[str, dict[str, Any]] = {}
    raw_notices: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    for page in range(min(total_pages, page_limit)):
        data = first if page == 0 else fetch(f"{BOARD_API}/edictes?{urlencode({'ens': ENS_ID, 'locale': 'ca', 'page': page})}")
        if not isinstance(data, dict) or not isinstance(data.get("edictes"), list):
            truncated = True
            break
        if int(data.get("currentPage", page)) != page or not data["edictes"]:
            truncated = True
            break
        pages_visited += 1
        for item in data["edictes"]:
            raw_id = str(item.get("id_edicte") or "")
            raw_notices.setdefault(raw_id, item)
    # Detail lookups expose the official attached document UUIDs. Bound the
    # parallelism and retain list rows if an individual detail endpoint fails.
    def get_detail(raw_id: str) -> tuple[str, Any]:
        url = f"{BOARD_API}/edictes/{raw_id}?ens={ENS_ID}&locale=ca"
        return raw_id, fetch_detail(url)
    details: dict[str, Any] = {}
    with ThreadPoolExecutor(max_workers=20) as pool:
        futures = {pool.submit(get_detail, raw_id): raw_id for raw_id in raw_notices}
        for future in as_completed(futures):
            raw_id = futures[future]
            try:
                _, detail = future.result()
                details[raw_id] = detail if isinstance(detail, dict) else {}
            except Exception:
                truncated = True
    for raw_id, item in raw_notices.items():
        merged = {**item, **details.get(raw_id, {})}
        row = parse_notice(merged)
        notices.setdefault(row["id"], row)
    if total_pages > page_limit:
        truncated = True
    # The exposed service currently reports a 600-record/60-page ceiling. Do
    # not claim completeness when the listing is exactly at that boundary.
    if total_pages >= page_limit and len(notices) >= page_limit * 10:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(notices.values()),
                       clicks=pages_visited, truncated=truncated)


def parse_planning(payload: dict[str, Any]) -> list[dict[str, Any]]:
    records = payload.get("llistat") or []
    output = []
    for record in records:
        if record.get("municipi", "").strip().casefold() != "avinyó":
            continue
        code = str(record.get("codi") or "").strip()
        if not code:
            continue
        source_url = f"{PLANNING_URL}#/consulta/detallExpedient/{code}"
        raw_date = record.get("data")
        planning_date = str(raw_date)[:10] if raw_date else None
        output.append({
            "id": "avinyo-rpuc-" + hashlib.sha256(code.encode()).hexdigest()[:16],
            "municipio": "Avinyó", "codigo_ine": "08012",
            "titulo": str(record.get("tema") or record.get("instrumentca") or "Planejament urbanístic"),
            "tipo": record.get("instrumentca"), "fase": None,
            "fecha": planning_date, "fecha_publicacion": record.get("dataPublicacio"),
            "fecha_aprob": record.get("dataAprovacio"),
            "url": PLANNING_URL, "url_documento": source_url,
            "source": "RPUC", "origen": "planejament_municipal",
            "expediente": record.get("nomComplet"), "rpuc_id": code,
            "descripcion": None, "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registre no proporciona geometria de l'expedient",
        })
    return output


class AvinyoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.avinyo.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_etauler(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        payload = _json(PLANNING_API + "?" + urlencode({
            "municipi": "08012", "idioma": "ca", "firstRecord": 1, "rpp": 100,
        }))
        rows = parse_planning(payload)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
