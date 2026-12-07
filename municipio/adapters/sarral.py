"""Public Sarral e-TAULER notices and Generalitat RPUC planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_API = "https://tauler.seu-e.cat/api"
BOARD_HOST = "tauler.seu-e.cat"
ENSE_ID = "4314230008"
BOARD_PAGE = "https://tauler.seu.cat/detall"
RPUC_BASE = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_PORTAL = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta"


def _iso(value: Any) -> str | None:
    """Normalize only dates explicitly supplied by the official source."""
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _classification_text(items: list[dict[str, Any]]) -> str | None:
    values = []
    for item in items:
        parts = [str(item.get(key)).strip() for key in ("concepte", "categoria", "subcategoria")
                 if item.get(key)]
        if parts:
            values.append(": ".join(parts[:2]) + (f" — {parts[2]}" if len(parts) > 2 else ""))
    return "; ".join(values) or None


class SarralAyuntamientoAdapter(AyuntamientoAdapter):
    """Read all current and historical e-TAULER notices and RPUC plans."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://seu-e.cat/ca/web/sarral")

    def _fetch_json(self, url: str) -> dict[str, Any]:
        request = Request(url, headers={"User-Agent": self.config.get(
            "user_agent", "homes-municipio-sarral/1.0"), "Accept": "application/json"})
        with urlopen(request, timeout=30) as response:
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError("Official response exceeds 4 MB")
            data = json.loads(body.decode(response.headers.get_content_charset() or "utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Unexpected official JSON response")
        return data

    def _fetch_text(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": self.config.get(
            "user_agent", "homes-municipio-sarral/1.0"), "Accept": "application/xml,text/xml,*/*"})
        with urlopen(request, timeout=30) as response:
            body = response.read(1_000_001)
            if len(body) > 1_000_000:
                raise ValueError("Official evidence exceeds 1 MB")
            return body.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

    @staticmethod
    def _api_url(path: str, **params: Any) -> str:
        return f"{BOARD_API}/{path}?{urlencode(params)}"

    @staticmethod
    def _detail_url(edicte_id: str) -> str:
        return f"{BOARD_PAGE}?idEns={ENSE_ID}&idEdicte={edicte_id}"

    def read_anuncios(self, board_url: str) -> BoardResult:
        parsed = urlparse(board_url)
        ens_values = parse_qs(parsed.query).get("idens") or parse_qs(parsed.query).get("idEns")
        if parsed.hostname not in {"tauler.seu.cat", BOARD_HOST} or not ens_values or ens_values[0] != ENSE_ID:
            raise ValueError(f"Not Sarral's official e-TAULER board: {board_url}")

        anuncios: dict[str, dict[str, Any]] = {}
        listed_items: list[dict[str, Any]] = []
        truncated = False
        pages_visited = 0
        seen_pages: set[tuple[str, ...]] = set()
        try:
            ens = self._fetch_json(f"{BOARD_API}/ens/{ENSE_ID}")
            if ens.get("codiEns") != ENSE_ID:
                raise ValueError("e-TAULER identity did not match Sarral")
            first = self._fetch_json(self._api_url("edictes", page=0, ens=ENSE_ID, locale="ca"))
            total_pages = int(first.get("totalPages", 0))
            if total_pages < 1:
                raise ValueError("e-TAULER response did not confirm a complete or empty board")
            if total_pages > 500:
                total_pages = 500
                truncated = True

            for page_no in range(total_pages):
                try:
                    page = first if page_no == 0 else self._fetch_json(
                        self._api_url("edictes", page=page_no, ens=ENSE_ID, locale="ca"))
                    pages_visited += 1
                    items = page.get("edictes")
                    if not isinstance(items, list):
                        raise ValueError(f"Malformed e-TAULER page {page_no}")
                    if page_no and int(page.get("totalPages", -1)) != int(first["totalPages"]):
                        truncated = True
                    if page.get("currentPage") is not None and int(page["currentPage"]) != page_no:
                        truncated = True
                        break
                    page_ids = tuple(str(item.get("id_edicte") or "") for item in items)
                    if page_ids in seen_pages:
                        truncated = True
                        break
                    seen_pages.add(page_ids)
                    if not items and page_no < total_pages - 1:
                        truncated = True
                        break
                    for listed in items:
                        edicte_id = str(listed.get("id_edicte") or "").strip()
                        title = str(listed.get("titol") or "").strip()
                        if not edicte_id or not title:
                            truncated = True
                            continue
                        listed_items.append(listed)
                except Exception:
                    truncated = True
                    break
        except Exception as exc:
            if not pages_visited:
                raise RuntimeError(f"e-TAULER read failed: {exc}") from exc
            truncated = True

        def enrich(listed: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            """Fetch detail and attachments; caller retains source list row on a gap."""
            incomplete = False
            edicte_id = str(listed["id_edicte"])
            detail: dict[str, Any] = {}
            evidence_text: str | None = None
            try:
                detail = self._fetch_json(self._api_url(
                    f"edictes/{edicte_id}", ens=ENSE_ID, locale="ca"))
            except Exception:
                incomplete = True
                # This official signed-evidence endpoint can remain public even
                # when the notice detail endpoint says the record is not visible.
                evidence_url = self._api_url(f"edictes/{edicte_id}/evidencia", ens=ENSE_ID)
                try:
                    evidence_text = self._fetch_text(evidence_url)
                except Exception:
                    evidence_url = None
            classes = detail.get("classificacions") or listed.get("classificacions") or []
            attachments: list[dict[str, Any]] = []
            for doc in detail.get("documents") or []:
                for field, label in (("uuidEdicte", "edicte"), ("uuidDiligencia", "diligència")):
                    uuid = doc.get(field)
                    if not uuid:
                        continue
                    try:
                        info = self._fetch_json(self._api_url(f"documents/{uuid}/info", ens=ENSE_ID))
                        if info.get("url"):
                            attachments.append({"titulo": label, "url": info["url"], "uuid": uuid,
                                                "tipo": info.get("type"), "tamano": info.get("size")})
                    except Exception:
                        incomplete = True
            for attached in detail.get("adjunts") or []:
                if isinstance(attached, dict) and attached.get("url"):
                    attachments.append(attached)
            references_out = [
                {"titulo": ref.get("descripcio"), "url": ref.get("url")}
                for ref in detail.get("referencies") or [] if ref.get("url")
            ]
            record = {
                "id": f"etauler-{ENSE_ID}-{edicte_id}", "fuente": "etauler_aoc", "sede": BOARD_HOST,
                "documento_id": edicte_id, "url": self._detail_url(edicte_id), "url_tablero": board_url,
                "titulo": listed["titol"],
                "descripcion": detail.get("descripcio") or listed.get("descripcio"),
                "fecha_publicacion": _iso(detail.get("data_publicacio") or listed.get("data_publicacio")),
                "fecha_fin": _iso(detail.get("data_retirada") or listed.get("data_retirada")),
                "categoria": _classification_text(classes), "categorias_originales": classes,
                "estado_original": detail.get("tags") or listed.get("tags") or [],
                "referencias": references_out, "adjuntos": attachments,
                "url_evidencia": evidence_url if evidence_text is not None else None,
                "procedimiento": None, "expediente": None,
                "raw": {"listado": listed, "detalle": detail, "evidencia_xml": evidence_text},
            }
            return record, incomplete

        # e-TAULER has hundreds of notices. A small bounded pool keeps the
        # detail/attachment enrichment complete without serializing every HTTP round trip.
        with ThreadPoolExecutor(max_workers=8) as pool:
            for record, incomplete in pool.map(enrich, listed_items):
                anuncios.setdefault(record["id"], record)
                truncated = truncated or incomplete
        return BoardResult(board_url=board_url, anuncios=list(anuncios.values()),
                           clicks=max(0, pages_visited - 1), truncated=truncated)

    def _read_rpuc(self, first_record: int = 0, rows_per_page: int = 50) -> dict[str, Any]:
        params = {"municipi": "43142", "idioma": "ca", "firstRecord": first_record,
                  "rpp": rows_per_page, "sortColumn": "data", "sortDirection": "desc"}
        request = Request(f"{RPUC_BASE}/basica?{urlencode(params)}",
                          headers={"User-Agent": self.config.get("user_agent", "homes-municipio-sarral/1.0"),
                                   "Accept": "application/json"})
        with urlopen(request, timeout=30) as response:
            data = json.loads(response.read(4_000_001).decode(response.headers.get_content_charset() or "utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("llistat"), list):
            raise ValueError("RPUC returned an unexpected planning inventory")
        return data

    @staticmethod
    def parse_projects(data: dict[str, Any]) -> list[dict[str, Any]]:
        records = []
        for item in data.get("llistat", []):
            code = str(item.get("codi") or "").strip()
            if not code:
                continue
            detail_url = f"{RPUC_PORTAL}/detallExpedient/{code}"
            records.append({
                "id": "sarral-rpuc-" + hashlib.sha256(code.encode()).hexdigest()[:16],
                "municipio": "Sarral", "codigo_ine": "43142",
                "titulo": " — ".join(str(item.get(k)).strip() for k in ("instrumentca", "tema") if item.get(k)),
                "tipo": item.get("instrumentca"), "fase": item.get("vigencia"),
                "fecha": _iso(item.get("data")), "fecha_publicacion": _iso(item.get("dataPublicacio")),
                "url": detail_url, "url_documento": detail_url,
                "source": "ayuntamiento", "origen": "RPUC",
                "expediente": item.get("nomComplet"), "rpuc_id": code,
                "descripcion": item.get("tema"), "lat": None, "lon": None,
                "geometry": None, "publication_ready": False,
                "geometry_status": "RPUC inventory record has no verified geometry",
            })
        return records

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        first = self._read_rpuc()
        total = int(first.get("totals", len(first["llistat"])))
        rows = list(first["llistat"])
        seen = {str(item.get("codi")) for item in rows if item.get("codi")}
        page_size = max(len(first["llistat"]), 1)
        offset = page_size
        while offset < total:
            page = self._read_rpuc(offset, page_size)
            new = [item for item in page["llistat"] if str(item.get("codi")) not in seen]
            if not new:
                raise ValueError("RPUC planning pagination repeated or ended early")
            rows.extend(new)
            seen.update(str(item.get("codi")) for item in new)
            offset += len(page["llistat"])
        return {**self._write(Path(out_jsonl), self.parse_projects({"llistat": rows})),
                "source": f"{RPUC_BASE}/basica?municipi=43142", "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
