"""Public e-Tauler capture and RPUC planning inventory for Batea."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://tauler.seu-e.cat/inici?idEns=4302280001"
BOARD_API = "https://tauler.seu-e.cat/api"
RPUC = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal"
RPUC_QUERY = RPUC + "/rest/consulta/basica"
INE = "43022"
_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:\s|$)")
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _json_request(url: str, *, timeout: float = 45) -> Any:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "homes-municipio-batea/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode(response.headers.get_content_charset() or "utf-8"))


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    match = _DATE.match(value)
    if match:
        try:
            return date(*map(int, match.groups())).isoformat()
        except ValueError:
            return None
    match = _DMY.match(value)
    if match:
        day, month, year = map(int, match.groups())
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    return None


def _details_url(edicte_id: str) -> str:
    return f"https://tauler.seu-e.cat/detall?idEns=4302280001&idEdicte={urllib.parse.quote(edicte_id)}"


def _record(summary: dict[str, Any], detail: dict[str, Any] | None) -> dict[str, Any]:
    merged = {**summary, **(detail or {})}
    edicte_id = str(merged.get("id_edicte") or "")
    if not edicte_id:
        raise ValueError("e-Tauler record has no id_edicte")
    classes = merged.get("classificacions") or []
    categories = []
    procedures = []
    for item in classes:
        concept = str(item.get("concepte") or "")
        category = str(item.get("categoria") or "")
        subcategory = str(item.get("subcategoria") or "")
        if category and concept == "Matèries":
            categories.append(category + (f" / {subcategory}" if subcategory else ""))
        if category and concept == "Procedència":
            procedures.append(category + (f" / {subcategory}" if subcategory else ""))
    document_links = []
    for document in merged.get("documents") or []:
        uuid = document.get("uuidEdicte") or document.get("uuidDiligencia")
        if uuid:
            document_links.append({
                "titulo": "Documento publicado",
                "url": f"{BOARD_API}/documents/{urllib.parse.quote(str(uuid))}/info?ens=4302280001",
                "uuid": str(uuid),
            })
    for attachment in merged.get("adjunts") or []:
        url = attachment.get("url")
        if url:
            document_links.append({
                "titulo": attachment.get("descripcio") or attachment.get("nom") or "Adjunto",
                "url": urllib.parse.urljoin("https://tauler.seu-e.cat/", str(url)),
            })
    references = []
    for reference in merged.get("referencies") or []:
        ref_id = reference.get("id_edicte") or reference.get("idEdicte")
        if ref_id:
            references.append({
                "titulo": reference.get("titol") or "Anuncio relacionado",
                "url": _details_url(str(ref_id)),
            })
    return {
        "id": f"etauler-batea-4302280001-{edicte_id}",
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": edicte_id,
        "url": _details_url(edicte_id),
        "titulo": merged.get("titol") or "",
        "descripcion": merged.get("descripcio") or "",
        "fecha_publicacion": _iso(merged.get("data_publicacio")),
        "fecha_fin": _iso(merged.get("data_retirada")),
        "categoria": "; ".join(dict.fromkeys(categories)) or None,
        "procedimiento": "; ".join(dict.fromkeys(procedures)) or None,
        "clasificaciones_originales": classes,
        "tags_originales": merged.get("tags") or [],
        "adjuntos": document_links,
        "referencias": references,
        "evidencia_fuente": merged,
    }


def read_batea_anuncios(
    board_url: str,
    *,
    get_json: Callable[[str], Any] = _json_request,
    page_size: int = 100,
    max_pages: int = 100,
) -> BoardResult:
    """Read every page of the public e-Tauler list and enrich each notice."""
    if page_size < 1 or max_pages < 1:
        raise ValueError("page_size and max_pages must be positive")
    by_id: dict[str, dict[str, Any]] = {}
    truncated = False
    clicks = 0
    expected_pages: int | None = None
    for page in range(max_pages):
        query = urllib.parse.urlencode({
            "page": page,
            "size": page_size,
            "sort": "dataPublicacioEfectiva,desc",
            "ens": "4302280001",
            "locale": "ca",
        })
        try:
            payload = get_json(f"{BOARD_API}/edictes?{query}")
            clicks += 1
            if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
                raise ValueError("unexpected e-Tauler page response")
            total_pages = int(payload.get("totalPages", 0))
            current_page = int(payload.get("currentPage", page))
            if page == 0:
                expected_pages = total_pages
            if current_page != page or total_pages < 1 or total_pages != expected_pages:
                truncated = True
                break
            summaries = payload["edictes"]
            if not summaries and page < total_pages - 1:
                truncated = True
                break
            unique_summaries = []
            for summary in summaries:
                edicte_id = str(summary.get("id_edicte") or "")
                if not edicte_id:
                    truncated = True
                    continue
                if edicte_id in by_id:
                    continue
                unique_summaries.append((edicte_id, summary))

            def fetch_detail(pair: tuple[str, dict[str, Any]]) -> tuple[str, dict[str, Any], dict[str, Any] | None]:
                edicte_id, summary = pair
                try:
                    detail = get_json(
                        f"{BOARD_API}/edictes/{urllib.parse.quote(edicte_id)}?"
                        + urllib.parse.urlencode({"ens": "4302280001", "locale": "ca"})
                    )
                    return edicte_id, summary, detail
                except (OSError, urllib.error.URLError, ValueError, json.JSONDecodeError):
                    return edicte_id, summary, None

            # Details are independent read-only GETs. Bound concurrency and use
            # executor.map to retain the source's ordering deterministically.
            with ThreadPoolExecutor(max_workers=8) as pool:
                for edicte_id, summary, detail in pool.map(fetch_detail, unique_summaries):
                    if detail is None:
                        truncated = True
                    by_id[edicte_id] = _record(summary, detail)
            if page + 1 >= total_pages:
                return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)
        except (OSError, urllib.error.URLError, ValueError, json.JSONDecodeError, TypeError):
            truncated = True
            break
    else:
        truncated = True
    if expected_pages is None:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)


def parse_planning(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse the RPUC public search results, retaining Batea-specific records."""
    if not isinstance(payload, dict) or not isinstance(payload.get("llistat"), list):
        raise ValueError("unexpected RPUC planning response")
    rows = []
    for item in payload["llistat"]:
        if str(item.get("municipi") or "").casefold() != "batea":
            continue
        code = str(item.get("codi") or item.get("codintExp") or "")
        if not code:
            continue
        ui_root = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html"
        url = f"{ui_root}#/consulta/detallExpedient/{urllib.parse.quote(code)}"
        ident = "rpuc-batea-" + hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
        rows.append({
            "id": ident,
            "municipio": "Batea",
            "codigo_ine": INE,
            "titulo": item.get("tema") or item.get("instrumentca") or "Planeamiento urbanístico",
            "tipo": item.get("instrumentca"),
            "fase": "vigente" if item.get("vigencia") == "SI" else item.get("vigencia"),
            "fecha": _iso(item.get("data")),
            "url": url,
            "url_inventario": ui_root + "#/consulta/cercaPublic?reqCode=cerca&municipiSel=43022",
            "source": "rpuc_generalitat",
            "origen": "planeamiento_urbanistico_vigente",
            "expediente": item.get("numComplet") or code,
            "publication_ready": False,
            "geometry_status": "No se captura geometría desde el inventario RPUC",
        })
    return rows


class BateaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://batea.altanet.org")
        self._get_json = (config or {}).get("get_json", _json_request)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_batea_anuncios(board_url, get_json=self._get_json)

    def _planning_records(self) -> list[dict[str, Any]]:
        params = urllib.parse.urlencode({
            "municipi": INE,
            "idioma": "ca",
            "firstRecord": 0,
            "rpp": 100,
            "sortDirection": -1,
        })
        payload = self._get_json(f"{RPUC_QUERY}?{params}")
        rows = parse_planning(payload)
        if int(payload.get("totals", 0)) > 100:
            raise ValueError("RPUC result exceeds configured page size")
        return rows

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        self._write_jsonl(Path(out_jsonl), rows)
        return {"status": "ok", "rows": len(rows), "source": RPUC_QUERY, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write_jsonl(Path(out_jsonl), [])
        return {"status": "disabled", "rows": 0, "reason": "No reliable public register of granted municipal licences was verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
