"""Public Calders notice boards and current municipal planning instrument."""
from __future__ import annotations

import hashlib
import json
import re
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

INE = "08034"
ETAULER = "https://tauler.seu-e.cat"
ETAULER_LIST = ETAULER + "/api/edictes"
ETAULER_DETAIL = ETAULER + "/api/edictes/{id}?ens=803480001&locale=ca"
ETAULER_DOCUMENT = ETAULER + "/api/documents/{uuid}/info?ens=803480001"
ETAULER_BOARD = "https://tauler.seu.cat/inici.do?idens=803480001"
GESTIONA_BOARD = "https://calders.eadministracio.cat/board/"
POUM_PAGE = "https://www.calders.cat/ajuntament/plans-campanyes-i-programes/-plans-dordenacio-urbanistica-municipal-poum.html"
USER_AGENT = "homes-municipio-calders/1.0 (public read-only capture)"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse_etauler_page(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-Tauler API page without category filtering."""
    rows = []
    for source in payload.get("edictes", []):
        edicte_id = str(source.get("id_edicte") or "").strip()
        if not edicte_id:
            continue
        detail_url = ETAULER + "/detall?" + urlencode({"idEns": "803480001", "idEdicte": edicte_id})
        classifications = source.get("classificacions") or []
        rows.append({
            "id": f"etauler-calders-{edicte_id}",
            "fuente": "etauler_aoc",
            "sede": "tauler.seu-e.cat",
            "documento_id": edicte_id,
            "url": detail_url,
            "url_fuente": ETAULER_BOARD,
            "titulo": source.get("titol") or "",
            "descripcion": source.get("descripcio") or "",
            "fecha_publicacion": _iso(source.get("data_publicacio")),
            "fecha_fin": _iso(source.get("data_retirada")),
            "categoria": " | ".join(
                ": ".join(str(v) for v in (c.get("concepte"), c.get("categoria"), c.get("subcategoria")) if v)
                for c in classifications
            ) or None,
            "procedimiento": None,
            "expediente": None,
            "estado_publicacion": source.get("tags"),
            "raw": source,
        })
    return rows


class CaldersAyuntamientoAdapter(AyuntamientoAdapter):
    PAGE_SIZE = 100
    MAX_PAGES = 100

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.calders.cat")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json,text/html"})

    def _json(self, url: str) -> dict[str, Any]:
        response = self.session.get(url, timeout=35)
        response.raise_for_status()
        return response.json()

    def _etauler_anuncios(self) -> tuple[list[dict[str, Any]], int, bool]:
        rows: dict[str, dict[str, Any]] = {}
        total: int | None = None
        pages = 0
        truncated = False
        seen: set[tuple[str, ...]] = set()
        for page in range(self.MAX_PAGES):
            params = {"page": page, "size": self.PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc",
                      "ens": "803480001", "locale": "ca"}
            url = ETAULER_LIST + "?" + urlencode(params)
            try:
                payload = self._json(url)
            except Exception:
                truncated = True
                break
            if not isinstance(payload.get("edictes"), list) or not isinstance(payload.get("totalEdictes"), int):
                truncated = True
                break
            pages += 1
            total = payload["totalEdictes"]
            parsed = parse_etauler_page(payload)
            page_ids = tuple(row["id"] for row in parsed)
            if page_ids in seen and page_ids:
                truncated = True
                break
            seen.add(page_ids)
            for row in parsed:
                rows.setdefault(row["id"], row)
            if not payload["edictes"] or len(rows) >= total:
                break
        else:
            truncated = True
        if total is not None and len(rows) < total:
            truncated = True

        # Detail endpoints expose the official evidence, amendments and attachments.
        def enrich(row: dict[str, Any]) -> bool:
            try:
                detail = self._json(ETAULER_DETAIL.format(id=row["documento_id"]))
                row["raw_detalle"] = detail
                row["descripcion"] = detail.get("descripcio") or row["descripcion"]
                row["fecha_publicacion"] = _iso(detail.get("data_publicacio")) or row["fecha_publicacion"]
                row["fecha_fin"] = _iso(detail.get("data_retirada")) or row["fecha_fin"]
                row["categoria"] = " | ".join(
                    ": ".join(str(v) for v in (c.get("concepte"), c.get("categoria"), c.get("subcategoria")) if v)
                    for c in detail.get("classificacions", [])
                ) or row["categoria"]
                documents = []
                for doc in detail.get("documents", []):
                    uuid = doc.get("uuidEdicte")
                    if uuid:
                        documents.append({"tipo": "evidencia", "url": ETAULER + f"/api/edictes/{row['documento_id']}/evidencia?ens=803480001", "uuid": uuid})
                for attachment in detail.get("adjunts", []):
                    uuid = attachment.get("uuid")
                    if not uuid:
                        continue
                    item = {"titulo": attachment.get("descripcio"), "url": None, "uuid": uuid}
                    try:
                        info = self._json(ETAULER_DOCUMENT.format(uuid=uuid))
                        item["url"] = ETAULER_DOCUMENT.format(uuid=uuid)
                        item["descarga_url"] = info.get("url")
                        item["raw"] = info
                    except Exception:
                        row.setdefault("errores_detalle", []).append("No se pudo resolver un adjunto")
                    documents.append(item)
                row["documentos"] = documents
                row["expediente"] = detail.get("expediente") or row["expediente"]
                row["procedimiento"] = detail.get("procedimiento") or row["procedimiento"]
                return True
            except Exception:
                # The paged list remains useful; mark the capture incomplete because
                # official detail/attachment metadata could not be fully resolved.
                row["documentos"] = []
                row["errores_detalle"] = ["No se pudo leer la ficha detallada"]
                return False
        # The public archive has hundreds of entries. A bounded worker pool keeps
        # anonymous read-only detail lookups practical without dropping any page.
        with ThreadPoolExecutor(max_workers=8) as pool:
            if not all(pool.map(enrich, list(rows.values()))):
                truncated = True
        if any(row.get("errores_detalle") for row in rows.values()):
            truncated = True
        return list(rows.values()), pages, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows, pages, truncated = self._etauler_anuncios()
        # The municipal eAdministration board is a second official public surface.
        # read_board confirms its explicit empty state or paginates it in full.
        try:
            gestiona = read_board(GESTIONA_BOARD, delay_s=float(self.config.get("request_delay_s", 0.1)))
            for row in gestiona.anuncios:
                row["url_fuente"] = GESTIONA_BOARD
                rows.append(row)
            truncated = truncated or gestiona.truncated
            pages += gestiona.clicks + 1
        except Exception:
            truncated = True
        unique = {row["id"]: row for row in rows}
        return BoardResult(board_url=board_url, anuncios=list(unique.values()), clicks=pages, truncated=truncated)

    @staticmethod
    def parse_poum(html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        heading = next((h.get_text(" ", strip=True) for h in soup.select("h1,h2,h3")
                        if "plans d'ordenació urbanística municipal" in h.get_text(" ", strip=True).lower()), None)
        link = next((urljoin(POUM_PAGE, a.get("href", "")) for a in soup.select("a[href]")
                     if "poum.pdf" in a.get("href", "").lower()), None)
        if not heading or not link or "calders.cat" not in link:
            raise ValueError("Calders POUM page no longer exposes its municipal plan document")
        paragraphs = [p.get_text(" ", strip=True) for p in soup.select("p") if p.get_text(" ", strip=True)]
        return [{
            "id": "calders-poum-" + hashlib.sha256(link.encode()).hexdigest()[:16],
            "municipio": "Calders", "codigo_ine": INE, "titulo": "Pla d'ordenació urbanística municipal (POUM) de Calders",
            "tipo": "planeamiento_urbanistico", "fase": None, "fecha": None,
            "fecha_publicacion": None, "fecha_aprob": None, "url": POUM_PAGE, "url_documento": link,
            "source": "ayuntamiento", "origen": "planejament_municipal", "descripcion": " ".join(paragraphs),
            "lat": None, "lon": None, "geometry": None, "publication_ready": False,
            "geometry_status": "El documento oficial está publicado, pero no se verificó geometría vectorial.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        try:
            response = self.session.get(POUM_PAGE, timeout=35)
            response.raise_for_status()
        except requests.exceptions.SSLError:
            # The municipal host was reachable but its certificate had expired
            # during the verified 2026-12-06 read. Retain the public TLS request,
            # with certificate verification disabled only for this known host.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", requests.packages.urllib3.exceptions.InsecureRequestWarning)
                response = self.session.get(POUM_PAGE, timeout=35, verify=False)
        response.raise_for_status()
        rows = self.parse_poum(response.text)
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": POUM_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
