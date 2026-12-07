"""Lectura pública dels taulers oficials d'Artesa de Lleida.

El tauler Gestiona es llegeix amb el lector compartit. El tauler e-TAULER de
l'AOC es consulta també via la seva API pública, que exposa pàgines i l'arxiu.
"""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

TAULER_SOURCE = "https://tauler.seu-e.cat"
TAULER_ENS = "2503340003"
TAULER_LISTING = f"{TAULER_SOURCE}/inici?idEns={TAULER_ENS}"
PAGE_SIZE = 10
MAX_PAGES = 100


def _request_json(url: str, *, timeout: float = 30) -> dict[str, Any]:
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "homes-municipio-artesa-de-lleida/1.0"})
    with urlopen(request, timeout=timeout) as response:
        value = json.loads(response.read().decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Resposta JSON inesperada: {url}")
    return value


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _classifications(values: Any) -> tuple[str | None, str | None]:
    if not isinstance(values, list):
        return None, None
    categories = []
    procedures = []
    for item in values:
        if not isinstance(item, dict):
            continue
        cat = item.get("categoria")
        sub = item.get("subcategoria")
        concept = item.get("concepte")
        if cat:
            label = str(cat)
            if sub:
                label += f" / {sub}"
            if label not in categories:
                categories.append(label)
        if concept and str(concept) not in procedures:
            procedures.append(str(concept))
    return "; ".join(categories) or None, "; ".join(procedures) or None


def parse_tauler_page(payload: dict[str, Any], *, board_url: str = TAULER_LISTING) -> list[dict[str, Any]]:
    """Convert one public e-TAULER API page without filtering its notices."""
    entries = payload.get("edictes")
    if not isinstance(entries, list):
        raise ValueError("La resposta e-TAULER no conté la llista edictes")
    rows = []
    for item in entries:
        if not isinstance(item, dict) or not item.get("id_edicte") or not item.get("titol"):
            continue
        doc_id = str(item["id_edicte"])
        category, procedure = _classifications(item.get("classificacions"))
        detail_url = f"{TAULER_SOURCE}/detall?idEns={TAULER_ENS}&idEdicte={doc_id}"
        publication = _iso(item.get("data_publicacio"))
        end = _iso(item.get("data_retirada"))
        row = {
            "id": f"aoc-etau-2503340003-{doc_id}",
            "fuente": "aoc_etau",
            "sede": "tauler.seu-e.cat",
            "documento_id": doc_id,
            "url": detail_url,
            "source_url": board_url,
            "titulo": str(item["titol"]).strip(),
            "descripcion": item.get("descripcio"),
            "fecha_publicacion": publication,
            "fecha_fin": end,
            "categoria": category,
            "procedimiento": procedure,
            "clasificaciones": item.get("classificacions") or [],
            "estado": item.get("tags") or [],
        }
        rows.append({key: value for key, value in row.items() if value is not None})
    return rows


def _page_url(base: str, page: int, size: int) -> str:
    return f"{base.rstrip('/')}/api/edictes?{urlencode({'page': page, 'size': size, 'sort': 'dataPublicacioEfectiva,desc', 'ens': TAULER_ENS, 'locale': 'ca'})}"


class ArtesaDeLleidaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://artesadelleida.eadministracio.cat")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch_json: Callable[[str], dict[str, Any]] = _request_json,
        shared_reader: Callable[..., BoardResult] = read_board,
        sleep: Callable[[float], None] = time.sleep,
        evidence_dir: Path | None = None,
    ) -> BoardResult:
        """Return the deduplicated union of Gestiona and all e-TAULER pages."""
        shared = shared_reader(board_url, delay_s=float(self.config.get("request_delay_s", 0.1)))
        if evidence_dir is None and self.config.get("evidence_dir"):
            evidence_dir = Path(str(self.config["evidence_dir"]))
        base = str(self.config.get("tauler_base_url") or TAULER_SOURCE)
        ens = str(self.config.get("tauler_ens") or TAULER_ENS)
        if ens != TAULER_ENS:
            raise ValueError("El codi d'ens e-TAULER no correspon a Artesa de Lleida")
        rows: dict[str, dict[str, Any]] = {str(row["id"]): row for row in shared.anuncios}
        truncated = bool(shared.truncated)
        clicks = shared.clicks
        total: int | None = None
        page = 0
        visited: set[int] = set()
        evidence_pages: list[dict[str, Any]] = []
        list_items: dict[str, dict[str, Any]] = {}
        while page not in visited and page < MAX_PAGES:
            visited.add(page)
            try:
                payload = fetch_json(_page_url(base, page, PAGE_SIZE))
            except Exception:
                truncated = True
                break
            evidence_pages.append(payload)
            count = payload.get("totalEdictes")
            if isinstance(count, int):
                if total is None:
                    total = count
                elif total != count:
                    truncated = True
            else:
                truncated = True
                break
            parsed = parse_tauler_page(payload, board_url=f"{base}/inici?idEns={ens}")
            for item in payload.get("edictes", []):
                if isinstance(item, dict) and item.get("id_edicte"):
                    list_items[str(item["id_edicte"])] = item
            before = len(rows)
            for row in parsed:
                rows.setdefault(row["id"], row)
            if page > 0 and len(rows) == before and parsed:
                truncated = True
                break
            if page > 0:
                clicks += 1
            if (page + 1) * PAGE_SIZE >= total:
                break
            if not parsed:
                truncated = True
                break
            page += 1
            sleep(0)
        else:
            truncated = True
        if total is not None and len([key for key in rows if key.startswith("aoc-etau-")]) < total:
            truncated = True
        # Detail endpoints expose the source's attached documents and references.
        # Fetch the detail records to retain source references and document IDs.
        def detail_lookup(pair: tuple[str, dict[str, Any]]) -> tuple[str, dict[str, Any] | None]:
            doc_id, _item = pair
            try:
                return doc_id, fetch_json(f"{base}/api/edictes/{doc_id}?ens={ens}&locale=ca")
            except Exception:
                return doc_id, None

        detail_pairs = list(list_items.items())
        with ThreadPoolExecutor(max_workers=8) as pool:
            details = list(pool.map(detail_lookup, detail_pairs))
        document_pairs: list[tuple[str, str, dict[str, Any]]] = []
        for doc_id, detail in details:
            if detail is None:
                truncated = True
                continue
            row = rows.get(f"aoc-etau-{ens}-{doc_id}")
            if row is None:
                continue
            row["referencias"] = detail.get("referencies") or []
            for document in (detail.get("documents") or []) + (detail.get("adjunts") or []):
                if not isinstance(document, dict):
                    continue
                uuid = document.get("uuidEdicte") or document.get("uuid")
                if not uuid:
                    continue
                document_pairs.append((doc_id, str(uuid), document))

        def attachment_lookup(pair: tuple[str, str, dict[str, Any]]) -> tuple[str, str, dict[str, Any] | None]:
            doc_id, uuid, _document = pair
            try:
                return doc_id, uuid, fetch_json(f"{base}/api/documents/{uuid}/info?ens={ens}")
            except Exception:
                return doc_id, uuid, None

        with ThreadPoolExecutor(max_workers=8) as pool:
            attachment_infos = list(pool.map(attachment_lookup, document_pairs))
        for doc_id, uuid, info in attachment_infos:
            row = rows.get(f"aoc-etau-{ens}-{doc_id}")
            if row is None:
                continue
            info_url = f"{base}/api/documents/{uuid}/info?ens={ens}"
            # The UI's stable public document endpoint resolves a fresh
            # signed download URL on each request. Do not retain the
            # short-lived signed URL in municipal captures.
            attachment = {"id": uuid, "url": info_url}
            if info is None:
                truncated = True
            else:
                if info.get("type"):
                    attachment["tipo"] = info["type"]
                if info.get("size") is not None:
                    attachment["tamano"] = info["size"]
            row.setdefault("adjuntos", []).append(attachment)
        if evidence_dir is not None:
            evidence_dir.mkdir(parents=True, exist_ok=True)
            (evidence_dir / "tauler_pages.json").write_text(json.dumps(evidence_pages, ensure_ascii=False, indent=2), encoding="utf-8")
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No hi ha registre públic fiable verificat"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No hi ha feed fiable de planejament verificat"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
