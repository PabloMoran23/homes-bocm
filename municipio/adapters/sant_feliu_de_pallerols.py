"""Capture of Sant Feliu de Pallerols' public e-TAULER and dedicated BOP mirror."""
from __future__ import annotations

import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
import re
import unicodedata
from pathlib import Path
from xml.etree import ElementTree
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE = "17161"
ENS_ID = "1716160009"
ETAULER = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API = "https://tauler.seu-e.cat/api"
BOP_BOARD = "https://santfeliudepallerols.cat/seu-electronica/edictes/"
NOTICE_BOARD = "https://santfeliudepallerols.cat/seu-electronica/tauler-danuncis/"
SEU_TRANSPARENCIA_BOARD = (
    "https://seu-e.cat/ca/web/santfeliudepallerols/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
)
RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_APP = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/"
PLANNING_SOURCE = (
    "https://seu-e.cat/ca/web/santfeliudepallerols/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"
)
PAGE_SIZE = 100
MAX_PAGES = 100
TIMEOUT = 35


def _clean(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _key_title(value: str) -> str:
    text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"^ajuntament de sant feliu de pallerols\s*[-–:]\s*", "", text)
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _iso_date(value: Any) -> str | None:
    text = _clean(value)
    if not text:
        return None
    iso_match = re.match(r"(\d{4}-\d{2}-\d{2})", text)
    if iso_match:
        return iso_match.group(1)
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _classification_fields(classifications: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    category = None
    procedure = None
    for item in classifications:
        name = _clean(item.get("concepte")).casefold()
        value = _clean(item.get("categoria"))
        sub = _clean(item.get("subcategoria"))
        if name == "matèries":
            category = value + (f" / {sub}" if sub else "")
        elif name == "procedència":
            procedure = value + (f" / {sub}" if sub else "")
    return category, procedure


def parse_etauler_page(payload: dict[str, Any], status: str) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-TAULER API page."""
    results = []
    for item in payload.get("edictes", []):
        notice_id = _clean(item.get("id_edicte"))
        title = _clean(item.get("titol"))
        if not notice_id or not title:
            continue
        classifications = item.get("classificacions") or []
        category, procedure = _classification_fields(classifications)
        results.append({
            "id": f"sfp-etauler-{notice_id}",
            "fuente": "etauler_aoc",
            "sede": "tauler.seu-e.cat",
            "municipio": "Sant Feliu de Pallerols",
            "codigo_ine": INE,
            "documento_id": notice_id,
            "url": f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={notice_id}",
            "source_url": ETAULER,
            "titulo": title,
            "descripcion": _clean(item.get("descripcio")),
            "fecha_publicacion": _iso_date(item.get("data_publicacio")),
            "fecha_fin": _iso_date(item.get("data_retirada")),
            "fuente_origen": "etauler_aoc",
            "categoria": category,
            "procedimiento": procedure,
            "clasificaciones_originales": classifications,
            "estado_original": (item.get("tags") or [status])[0],
        })
    return results


def parse_etauler_evidence(document: str) -> dict[str, str]:
    root = ElementTree.fromstring(document)
    values = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] == "Parametre" and node.get("nom"):
            value = _clean(node.text)
            if value:
                values[node.get("nom", "")] = value
    result = {}
    expediente = values.get("EXPEDIENT") or values.get("EXPEDIENTE")
    if expediente:
        result["expediente"] = expediente
    if values.get("FITXER"):
        result["archivo_fuente"] = values["FITXER"]
    return result


def parse_bop_page(page: str, page_url: str = BOP_BOARD) -> list[dict[str, Any]]:
    """Parse all edict links rendered on the municipality's own BOP mirror page."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select("a[href]"):
        title = _clean(link.get_text(" ", strip=True))
        target = urljoin(page_url, link.get("href", ""))
        if not title or "ssl4.ddgi.cat" not in target or "/bopV1/pdf/" not in target:
            continue
        if not title.upper().startswith("AJUNTAMENT DE SANT FELIU DE PALLEROLS"):
            continue
        document_key = target.split("?", 1)[0].rsplit("/", 1)[-1].removesuffix(".pdf")
        identity = document_key or hashlib.sha256(target.encode()).hexdigest()[:20]
        parent = link.find_parent(class_="hungryfeed_item") or link.parent
        description = _clean(parent.get_text(" ", strip=True)) if parent else title
        bulletin = re.search(r"Exercici:\s*(\d{4})\s+Bop:\s*([\d-]+)\s+Edicte:\s*(\d+)", description, re.I)
        rows[identity] = {
            "id": f"sfp-ddgi-bop-{identity}",
            "fuente": "ddgi_bop_municipal_mirror",
            "fuente_origen": "ddgi_bop_municipal_mirror",
            "municipio": "Sant Feliu de Pallerols",
            "codigo_ine": INE,
            "documento_id": identity,
            "url": target,
            "source_url": page_url,
            "titulo": title,
            "descripcion": description,
            "categoria": None,
            "procedimiento": None,
            "referencia_bop": document_key,
            "exercici_bop": bulletin.group(1) if bulletin else None,
            "numero_bop": bulletin.group(2) if bulletin else None,
            "numero_edicio": bulletin.group(3) if bulletin else None,
        }
    return list(rows.values())


class SantFeliuDePallerolsAdapter(AyuntamientoAdapter):
    """Reader for the complete public board plus the dedicated municipal BOP list."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://santfeliudepallerols.cat")

    @staticmethod
    def _json(url: str, *, data: dict[str, Any] | None = None) -> dict[str, Any]:
        response = requests.post(url, json=data, timeout=TIMEOUT) if data is not None else requests.get(url, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()

    @classmethod
    def _etauler_notices(cls, status: str) -> tuple[list[dict[str, Any]], int, bool]:
        records: dict[str, dict[str, Any]] = {}
        pages_seen: set[int] = set()
        page = 0
        truncated = False
        expected_pages: int | None = None
        while page < MAX_PAGES:
            if page in pages_seen:
                truncated = True
                break
            pages_seen.add(page)
            query = f"page={page}&size={PAGE_SIZE}&sort=dataPublicacioEfectiva%2Cdesc&ens={ENS_ID}&locale=ca"
            payload = cls._json(
                f"{API}/edictes?{query}",
                data={"conceptes": [], "cerca": "", "destacat": None, "state": status},
            )
            if not isinstance(payload.get("edictes"), list) or not isinstance(payload.get("totalPages"), int):
                return list(records.values()), len(pages_seen), True
            expected_pages = payload["totalPages"]
            for row in parse_etauler_page(payload, status):
                records.setdefault(row["id"], row)
            if expected_pages == 0 or page + 1 >= expected_pages:
                break
            if not payload["edictes"]:
                truncated = True
                break
            page += 1
        else:
            truncated = expected_pages is None or len(pages_seen) < expected_pages
        if expected_pages is not None and len(pages_seen) < expected_pages:
            truncated = True
        return list(records.values()), len(pages_seen), truncated

    @classmethod
    def _detail(cls, row: dict[str, Any]) -> dict[str, Any]:
        notice_id = row["documento_id"]
        detail = cls._json(f"{API}/edictes/{notice_id}?ens={ENS_ID}&locale=ca")
        classifications = detail.get("classificacions") or row.get("clasificaciones_originales") or []
        category, procedure = _classification_fields(classifications)
        row.update({
            "descripcion": _clean(detail.get("descripcio") or row.get("descripcion")),
            "fecha_publicacion": _iso_date(detail.get("data_publicacio")) or row.get("fecha_publicacion"),
            "fecha_fin": _iso_date(detail.get("data_retirada")) or row.get("fecha_fin"),
            "categoria": category,
            "procedimiento": procedure,
            "clasificaciones_originales": classifications,
            "referencias": detail.get("referencias") or [],
            "adjuntos_referencia": detail.get("adjunts") or [],
        })
        evidence_url = f"{API}/edictes/{notice_id}/evidencia?ens={ENS_ID}"
        evidence_response = requests.get(evidence_url, timeout=TIMEOUT)
        evidence_response.raise_for_status()
        row["evidencia_url"] = evidence_url
        row.update(parse_etauler_evidence(evidence_response.text))
        folders = detail.get("documents") or []
        attachments = []
        for attachment in detail.get("adjunts") or []:
            uuid = _clean(attachment.get("uuid"))
            if uuid:
                attachments.append({
                    "titulo": _clean(attachment.get("descripcio")) or "Adjunt",
                    "url": f"{API}/documents/{uuid}/info?ens={ENS_ID}",
                    "uuid": uuid,
                })
        for document in folders:
            uuid = _clean(document.get("uuidEdicte"))
            if uuid:
                attachments.append({
                    "titulo": "Edicte PDF",
                    "url": f"{API}/documents/{uuid}/info?ens={ENS_ID}",
                    "uuid": uuid,
                })
            diligence = _clean(document.get("uuidDiligencia"))
            if diligence:
                attachments.append({
                    "titulo": "Diligència",
                    "url": f"{API}/documents/{diligence}/info?ens={ENS_ID}",
                    "uuid": diligence,
                })
        row["adjuntos"] = attachments
        return row

    def read_anuncios(self, board_url: str) -> BoardResult:
        combined: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        for state in ("1", "2"):
            rows, pages, state_truncated = self._etauler_notices(state)
            pages_visited += pages
            truncated = truncated or state_truncated
            def enrich(row: dict[str, Any]) -> tuple[dict[str, Any], bool]:
                try:
                    return self._detail(row), False
                except (requests.RequestException, ValueError, KeyError) as exc:
                    row["detalle_error"] = f"{type(exc).__name__}: {exc}"
                    return row, True

            with ThreadPoolExecutor(max_workers=8) as pool:
                for row, detail_failed in pool.map(enrich, rows):
                    truncated = truncated or detail_failed
                    combined[row["id"]] = row

        response = requests.get(BOP_BOARD, timeout=TIMEOUT, headers={"User-Agent": "homes-municipio-sant-feliu-de-pallerols/1.0"})
        response.raise_for_status()
        bop_rows = parse_bop_page(response.text, response.url)
        if not bop_rows:
            truncated = True
        by_title = {_key_title(row.get("titulo", "")): row for row in combined.values()}
        for row in bop_rows:
            key = _key_title(row["titulo"])
            prior = by_title.get(key)
            if prior:
                prior.setdefault("fuentes_adicionales", []).append({
                    "fuente": row["fuente"], "url": row["url"], "source_url": row["source_url"],
                    "titulo": row["titulo"], "referencia_bop": row["referencia_bop"],
                    "exercici_bop": row["exercici_bop"], "numero_bop": row["numero_bop"],
                    "numero_edicio": row["numero_edicio"],
                })
            else:
                combined[row["id"]] = row
        return BoardResult(board_url=board_url, anuncios=list(combined.values()), clicks=pages_visited, truncated=truncated)

    @staticmethod
    def _planning_records() -> list[dict[str, Any]]:
        records: dict[str, dict[str, Any]] = {}
        first = 0
        page_size = 100
        for _ in range(MAX_PAGES):
            url = (f"{RPUC_API}/basica?municipi={INE}&tema=&idioma=ca&"
                   f"firstRecord={first}&rpp={page_size}")
            response = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": "homes-municipio-sant-feliu-de-pallerols/1.0"})
            response.raise_for_status()
            payload = response.json()
            rows = payload.get("llistat")
            total = payload.get("totals")
            if not isinstance(rows, list) or not isinstance(total, int):
                raise ValueError("RPUC response has no planning list and total")
            for item in rows:
                if _clean(item.get("municipi")) != "Sant Feliu de Pallerols":
                    continue
                code = _clean(item.get("codintExp") or item.get("codi"))
                if not code:
                    continue
                records.setdefault(code, item)
            if first + len(rows) >= total:
                return list(records.values())
            if not rows:
                raise ValueError("RPUC pagination returned an empty intermediate page")
            first += len(rows)
        raise ValueError("RPUC planning list exceeds the page safety limit")

    @classmethod
    def parse_projects(cls, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        output = []
        for item in items:
            code = _clean(item.get("codintExp") or item.get("codi"))
            if not code or _clean(item.get("municipi")) != "Sant Feliu de Pallerols":
                continue
            detail_url = f"{RPUC_API}/detall?codiExpedient={code}&idioma=ca&cercaPublic=false"
            response = requests.get(detail_url, timeout=TIMEOUT, headers={"User-Agent": "homes-municipio-sant-feliu-de-pallerols/1.0"})
            response.raise_for_status()
            detail = response.json()
            documents = [
                {"titulo": _clean(doc.get("nomDocument")),
                 "url": f"{RPUC_API}/documents?documentId={doc.get('idDocument')}&downloadType=inline&idioma=ca"}
                for doc in detail.get("documents") or [] if doc.get("idDocument")
            ]
            publication = _iso_date(detail.get("dataPublicacio") or item.get("data"))
            approval = _iso_date(detail.get("dataAprovacio"))
            title = _clean(item.get("tema") or item.get("instrumentca"))
            output.append({
                "id": f"sant-feliu-de-pallerols-rpuc-{code}",
                "municipio": "Sant Feliu de Pallerols",
                "codigo_ine": INE,
                "titulo": title,
                "tipo": _clean(item.get("instrumentca")),
                "estado_vigencia": _clean(item.get("vigencia")),
                "expediente": _clean(detail.get("numComplet") or item.get("nomComplet")),
                "fecha_publicacion": publication,
                "fecha_aprob": approval,
                "url": f"{RPUC_APP}consulta/detallExpedient/{code}",
                "source": "RPUC Generalitat de Catalunya",
                "source_url": PLANNING_SOURCE,
                "documentos": documents,
                "publication_ready": False,
                "geometry_status": "No se publica geometría en el listado registral consultado.",
            })
        return output

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self.parse_projects(self._planning_records())
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_APP, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public license register."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
