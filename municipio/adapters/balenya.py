"""Public e-Tauler board and RPUC planning source for Balenyà."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=801740003"
API = "https://tauler.seu-e.cat/api"
ENS_ID = "801740003"
DETAIL_URL = "https://tauler.seu-e.cat/detall?idEns=801740003&idEdicte="
RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_SOURCE = "https://seu-e.cat/ca/web/balenya/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"
RPUC_DETAIL = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/"
RPUC_DOCUMENT = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents"
PAGE_SIZE = 100
MAX_PAGES = 100
USER_AGENT = "homes-municipio-balenya/1.0"


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
        if not match:
            return None
        try:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            return None


def _json_request(url: str, *, timeout: float = 30, user_agent: str = USER_AGENT) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read(5_000_001).decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return payload


class BalenyaAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures the AOC e-Tauler's active and historic public notices."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.balenya.cat")

    @staticmethod
    def _list_url(page: int, size: int = PAGE_SIZE) -> str:
        query = urllib.parse.urlencode({"page": page, "size": size, "ens": ENS_ID, "locale": "ca"})
        return f"{API}/edictes?{query}"

    @staticmethod
    def parse_listing(payload: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
        total = payload.get("totalEdictes")
        rows = payload.get("edictes")
        if not isinstance(total, int) or total < 0 or not isinstance(rows, list):
            raise ValueError("e-Tauler response lacks totalEdictes/edictes")
        valid = [row for row in rows if isinstance(row, dict) and row.get("id_edicte") and row.get("titol")]
        return total, valid

    @staticmethod
    def _detail_url(notice_id: str) -> str:
        return f"{API}/edictes/{urllib.parse.quote(notice_id, safe='')}?ens={ENS_ID}&locale=ca"

    @staticmethod
    def _attachment_url(doc_uuid: str) -> str:
        return f"{API}/documents/{urllib.parse.quote(doc_uuid, safe='')}/info?ens={ENS_ID}"

    @classmethod
    def parse_notice(cls, listing: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
        detail = detail or {}
        notice_id = str(listing["id_edicte"])
        classifications = detail.get("classificacions") or listing.get("classificacions") or []
        documents = detail.get("documents") or []
        attachments = detail.get("adjunts") or []
        links: list[dict[str, str]] = []
        for doc in documents:
            if not isinstance(doc, dict):
                continue
            for key, label in (("uuidEdicte", "Document publicat"), ("uuidDiligencia", "Diligència")):
                uuid = doc.get(key)
                if uuid:
                    links.append({"titulo": label, "url": cls._attachment_url(str(uuid)), "documento_id": str(uuid)})
        for attachment in attachments:
            if not isinstance(attachment, dict):
                continue
            uuid = attachment.get("uuid") or attachment.get("uuidAdjunt") or attachment.get("uuidDocument")
            url = attachment.get("url")
            if uuid:
                url = cls._attachment_url(str(uuid))
            if url:
                links.append({"titulo": str(attachment.get("nom") or attachment.get("titol") or "Adjunt"), "url": str(url)})
        # Preserve source order while collapsing duplicate links.
        seen_links: set[str] = set()
        unique_links = []
        for link in links:
            if link["url"] not in seen_links:
                seen_links.add(link["url"])
                unique_links.append(link)
        identity = hashlib.sha256(f"{ENS_ID}|{notice_id}".encode("utf-8")).hexdigest()[:24]
        return {
            "id": f"etauler-balenya-{identity}",
            "fuente": "etauler_aoc",
            "sede": "tauler.seu-e.cat",
            "documento_id": notice_id,
            "expediente": notice_id,
            "url": DETAIL_URL + urllib.parse.quote(notice_id, safe=""),
            "url_fuente": BOARD_URL,
            "titulo": str(listing["titol"]),
            "descripcion": str(detail.get("descripcio_esmena") or listing.get("descripcio") or detail.get("descripcio") or ""),
            "fecha_publicacion": _iso_date(listing.get("data_publicacio") or detail.get("data_publicacio")),
            "fecha_fin": _iso_date(listing.get("data_retirada") or detail.get("data_retirada")),
            "categoria": classifications,
            "procedimiento": [
                item for item in classifications
                if isinstance(item, dict) and str(item.get("concepte", "")).casefold() == "procedència"
            ],
            "clasificaciones_fuente": classifications,
            "estado_fuente": listing.get("tags") or detail.get("tags") or [],
            "adjuntos": unique_links,
        }

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch_json: Callable[[str], dict[str, Any]] = _json_request,
        page_size: int = PAGE_SIZE,
        detail_workers: int = 12,
        delay_s: float = 0.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> BoardResult:
        """Read every page (including history), then enrich notices with detail links."""
        if urllib.parse.urlparse(board_url).hostname != "tauler.seu-e.cat":
            raise ValueError(f"Unexpected e-Tauler host: {board_url}")
        if page_size < 1:
            raise ValueError("page_size must be positive")
        first = fetch_json(self._list_url(0, page_size))
        total, first_rows = self.parse_listing(first)
        by_id = {str(row["id_edicte"]): row for row in first_rows}
        pages = 1
        reported_pages = max(1, (total + page_size - 1) // page_size)
        page_limit = min(reported_pages, MAX_PAGES)
        truncated = reported_pages > MAX_PAGES
        for page in range(1, page_limit):
            if delay_s:
                sleep(delay_s)
            try:
                page_total, rows = self.parse_listing(fetch_json(self._list_url(page, page_size)))
            except Exception:
                truncated = True
                break
            pages += 1
            if page_total != total or not rows:
                truncated = True
                for row in rows:
                    by_id.setdefault(str(row["id_edicte"]), row)
                break
            for row in rows:
                by_id.setdefault(str(row["id_edicte"]), row)
        if len(by_id) < total:
            truncated = True

        def enrich(listing: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            try:
                if delay_s:
                    sleep(delay_s)
                detail = fetch_json(self._detail_url(str(listing["id_edicte"])))
                return self.parse_notice(listing, detail), False
            except Exception:
                return self.parse_notice(listing), True

        listings = list(by_id.values())
        with ThreadPoolExecutor(max_workers=max(1, detail_workers)) as pool:
            enriched = list(pool.map(enrich, listings))
        notices = [notice for notice, _ in enriched]
        truncated = truncated or any(failed for _, failed in enriched)
        return BoardResult(board_url=board_url, anuncios=notices, clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def parse_projects(rows: list[dict[str, Any]], details: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
        projects = []
        for listing in rows:
            if listing.get("municipi") != "Balenyà":
                continue
            code = str(listing.get("codi") or listing.get("codintExp") or "")
            if not code:
                continue
            detail = details[code]
            if detail.get("municipi") != "Balenyà":
                continue
            projects.append({
                "id": f"balenya-rpuc-{code}",
                "municipio": "Balenyà",
                "codigo_ine": "08017",
                "titulo": str(detail.get("tema") or listing.get("tema") or listing.get("instrumentca") or "Instrument de planejament"),
                "tipo": detail.get("tipologiaCA") or listing.get("instrumentca"),
                "fase": "vigent" if listing.get("vigencia") == "SI" else listing.get("vigencia"),
                "fecha": None,
                "fecha_publicacion": _iso_date(detail.get("dataPublicacio")),
                "fecha_aprob": _iso_date(detail.get("dataAprovacio")),
                "url": RPUC_DETAIL + urllib.parse.quote(code, safe=""),
                "url_documento": RPUC_DETAIL + urllib.parse.quote(code, safe=""),
                "source": "RPUC Generalitat de Catalunya",
                "origen": "planejament_urbanistic_vigent",
                "rpuc_id": code,
                "expediente": detail.get("numComplet") or listing.get("nomComplet"),
                "descripcion": str(detail.get("tema") or ""),
                "competencia": detail.get("competenciaCA"),
                "rang": detail.get("rang"),
                "assentaments": detail.get("assentaments") or [],
                "documentos": [
                    {
                        "titulo": document.get("nomDocument"),
                        "documento_id": document.get("idDocument"),
                        "url": RPUC_DOCUMENT + "?" + urllib.parse.urlencode({
                            "documentId": document.get("idDocument"), "downloadType": "0", "idioma": "ca",
                        }),
                    }
                    for document in (detail.get("documents") or []) if isinstance(document, dict)
                ],
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El registro RPUC no proporciona geometría en esta consulta",
            })
        return projects

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        params = urllib.parse.urlencode({
            "municipi": "08017", "idioma": "ca", "firstRecord": 0,
            "rpp": 100, "sortDirection": "desc",
        })
        result = _json_request(f"{RPUC_API}/basica?{params}")
        total = result.get("totals")
        rows = result.get("llistat")
        if not isinstance(total, int) or not isinstance(rows, list) or total > 100:
            raise ValueError("RPUC basic query response is incomplete or exceeds the reviewed page size")
        selected = [row for row in rows if isinstance(row, dict) and row.get("municipi") == "Balenyà"]
        details: dict[str, dict[str, Any]] = {}
        for row in selected:
            code = str(row.get("codi") or row.get("codintExp") or "")
            if not code:
                raise ValueError("RPUC planning entry has no stable identifier")
            query = urllib.parse.urlencode({"codiExpedient": code, "idioma": "ca", "cercaPublic": "true"})
            details[code] = _json_request(f"{RPUC_API}/detall?{query}")
        projects = self.parse_projects(selected, details)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in projects), encoding="utf-8")
        return {"status": "ok", "rows": len(projects), "source": RPUC_SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
