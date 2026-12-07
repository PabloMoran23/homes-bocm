"""Serinyà's public e-TAULER mirror and urban planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=1719030008"
API = "https://tauler.seu-e.cat/api"
ENS = "1719030008"
EMPLOYMENT_PAGE = (
    "https://seu-e.cat/ca/web/serinya/govern-obert-i-transparencia/"
    "informacio-institucional-i-organitzativa/empleats-publics/convocatories-de-personal"
)
CIDO_API = "https://dadesobertes.seu-e.cat/api/3/action/datastore_search"
CIDO_RESOURCE = "0e11c4f5-ce15-401f-b86f-f9d2604b94f6"
PLANNING_URL = (
    "https://seu-e.cat/ca/web/serinya/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/urbanisme/normativa-d-urbanisme"
)
MAX_PAGES = 100


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    if len(text) >= 10 and text[4:5] == "-" and text[7:8] == "-":
        text = text[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_notice_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    """Parse one unfiltered e-TAULER page. The API returns active and historic rows."""
    if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
        raise ValueError("e-TAULER response lacks edictes list")
    total = int(payload.get("totalPages", 0))
    page = int(payload.get("currentPage", 0))
    rows = []
    for item in payload["edictes"]:
        if not isinstance(item, dict) or not item.get("id_edicte") or not item.get("titol"):
            continue
        notice_id = str(item["id_edicte"])
        rows.append({
            "id": "serinya-etauler-" + hashlib.sha256(notice_id.encode("utf-8")).hexdigest()[:24],
            "documento_id": notice_id,
            "fuente": "etauler_serinya",
            "fuente_original": "etauler_serinya",
            "sede": "tauler.seu-e.cat",
            "url": f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={notice_id}",
            "titulo": str(item["titol"]).strip(),
            "descripcion": str(item.get("descripcio") or "").strip() or None,
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": [
                c for c in item.get("classificacions", [])
                if c.get("categoria")
            ],
            "estado_original": list(item.get("tags") or []),
        })
    return rows, total, page


def _evidence_metadata(xml_text: str) -> dict[str, str]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return {}
    values = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] == "Parametre":
            name, value = node.get("nom"), (node.text or "").strip()
            if name and value:
                values[name] = value
    return values


def parse_cido_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    result = payload.get("result") if isinstance(payload, dict) else None
    if not payload.get("success") or not isinstance(result, dict) or not isinstance(result.get("records"), list):
        raise ValueError("CIDO open-data response lacks records")
    rows = []
    for item in result["records"]:
        if str(item.get("CODI_ENS")) != ENS or not item.get("ENLLAÇ"):
            continue
        external_id = str(item.get("_id") or item["ENLLAÇ"])
        rows.append({
            "id": "serinya-cido-" + hashlib.sha256(external_id.encode("utf-8")).hexdigest()[:24],
            "documento_id": external_id,
            "fuente": "cido_serinya",
            "fuente_original": "cido_serinya",
            "sede": "cido.diba.cat",
            "url": str(item["ENLLAÇ"]),
            "url_fuente": EMPLOYMENT_PAGE,
            "titulo": str(item.get("RESUM") or "Convocatòria de personal").strip(),
            "descripcion": str(item.get("RESUM") or "").strip() or None,
            "categoria": "Convocatòries de personal",
            "fecha_publicacion": _iso(item.get("DATA_PUB")),
            "fecha_ultimo_anuncio": _iso(item.get("DATA_DARRER_ANUNCI")),
            "fecha_limite_presentacion": _iso(item.get("TERMINI_PRESENTACIO")),
            "expediente": None,
            "procedimiento": None,
        })
    return rows, int(result.get("total", 0))


def parse_cido_detail(html: str, page_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    def field(pattern: str) -> str | None:
        match = re.search(pattern, text, re.I)
        return match.group(1).strip(" :") if match else None
    docs = []
    for link in soup.select("a[href]"):
        href = urljoin(page_url, link["href"])
        if re.search(r"\.(?:pdf|docx?|odt)(?:$|\?)", href, re.I):
            docs.append({"titulo": link.get_text(" ", strip=True) or "Documento publicado", "url": href})
    return {
        "expediente": field(r"Expedient\s+([^\s]+)"),
        "procedimiento": field(r"Sistema de selecció\s*(.*?)\s*Tipus de personal"),
        "categoria_original": field(
            r"Matèries\s*(.*?)(?:Torn reservat|Observacions|Web de l'ens convocant|Data de publicació|$)"
        ),
        "adjuntos": docs,
    }


def parse_planning_inventory(html: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Read all rows in the municipality's dedicated urbanism inventory table."""
    soup = BeautifulSoup(html, "html.parser")
    table = next((t for t in soup.select("table") if "Normativa" in t.get_text(" ", strip=True)
                  and "Data de publicació" in t.get_text(" ", strip=True)), None)
    if table is None:
        raise ValueError("Serinyà urbanism inventory table not found")
    out = []
    for tr in table.select("tr"):
        cells = tr.find_all(["td", "th"], recursive=False)
        if len(cells) < 3 or cells[0].name == "th":
            continue
        title = cells[0].get_text(" ", strip=True)
        if not title:
            continue
        links = []
        for a in tr.select("a[href]"):
            href = urljoin(page_url, a["href"])
            links.append({"titulo": a.get_text(" ", strip=True) or title, "url": href})
        pub = cells[1].get_text(" ", strip=True)
        description = cells[-1].get_text(" ", strip=True)
        url_key = links[0]["url"] if links else title
        row_id = "serinya-plan-" + hashlib.sha256(url_key.encode("utf-8")).hexdigest()[:20]
        out.append({
            "id": row_id, "municipio": "Serinyà", "codigo_ine": "17190",
            "titulo": title, "tipo": "planeamiento_urbanistico",
            "fecha": _iso(pub), "fecha_publicacion": _iso(pub),
            "url": page_url, "documentos": links, "descripcion": description or None,
            "source": "ayuntamiento", "origen": "inventario_planeamiento_urbanistico",
            "publication_ready": False, "geometry_status": "No se publica geometría asociada en este inventario",
        })
    if not out:
        raise ValueError("Serinyà urbanism inventory contained no records")
    return out


class SerinyaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://seu-e.cat/ca/web/serinya")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-serinya/1.0", "Accept": "application/json"})
        first = session.get(f"{API}/edictes", params={"page": 0, "ens": ENS, "locale": "ca"}, timeout=45)
        first.raise_for_status()
        payload = first.json()
        records, total_pages, page = parse_notice_page(payload)
        by_id = {row["id"]: row for row in records}
        if total_pages < 1:
            raise ValueError("e-TAULER did not report a valid page count")
        expected_pages = min(total_pages, MAX_PAGES)
        truncated = total_pages > MAX_PAGES
        for page_no in range(1, expected_pages):
            response = session.get(
                f"{API}/edictes", params={"page": page_no, "ens": ENS, "locale": "ca"}, timeout=45
            )
            response.raise_for_status()
            page_rows, reported_pages, reported_page = parse_notice_page(response.json())
            if reported_page != page_no or reported_pages != total_pages or not page_rows:
                truncated = True
                break
            for row in page_rows:
                by_id.setdefault(row["id"], row)

        # The municipality's dedicated employment transparency page explicitly
        # sources its register from Diputació de Barcelona's CIDO open-data mirror.
        # Include every row for this municipality, including its archive.
        cido_params = {
            "resource_id": CIDO_RESOURCE,
            "filters": json.dumps({"CODI_ENS": ENS}),
            "limit": 100,
            "offset": 0,
        }
        try:
            response = session.get(CIDO_API, params=cido_params, timeout=45)
            response.raise_for_status()
            cido_rows, cido_total = parse_cido_page(response.json())
            for row in cido_rows:
                by_id.setdefault(row["id"], row)
            offset = len(cido_rows)
            while offset < cido_total:
                cido_params["offset"] = offset
                response = session.get(CIDO_API, params=cido_params, timeout=45)
                response.raise_for_status()
                cido_rows, reported_total = parse_cido_page(response.json())
                if reported_total != cido_total or not cido_rows:
                    truncated = True
                    break
                for row in cido_rows:
                    by_id.setdefault(row["id"], row)
                offset += len(cido_rows)
            if len([r for r in by_id.values() if r["fuente"] == "cido_serinya"]) < cido_total:
                truncated = True
        except (requests.RequestException, ValueError, KeyError) as exc:
            truncated = True
            # Keep the error visible in the capture state through a synthetic
            # metadata marker; the official board records remain usable.
            self.config["cido_error"] = f"{type(exc).__name__}: {exc}"[:300]

        # Enrich concurrently to keep archive captures practical. Each worker owns
        # its session; source failures preserve the list row and mark the snapshot partial.
        def enrich(row: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
            worker = requests.Session()
            worker.headers.update(session.headers)
            notice_id = row["documento_id"]
            try:
                detail_response = worker.get(
                    f"{API}/edictes/{notice_id}", params={"ens": ENS, "locale": "ca"}, timeout=45
                )
                detail_response.raise_for_status()
                detail = detail_response.json()
                row["descripcion"] = str(detail.get("descripcio") or row.get("descripcion") or "").strip() or None
                row["categoria"] = [c for c in detail.get("classificacions", []) if c.get("categoria")]
                refs = []
                for doc in detail.get("documents", []) + detail.get("adjunts", []):
                    uuid = doc.get("uuidEdicte") or doc.get("uuid") or doc.get("uuidDocument")
                    if not uuid:
                        continue
                    info = worker.get(f"{API}/documents/{uuid}/info", params={"ens": ENS}, timeout=45)
                    info.raise_for_status()
                    file_data = info.json()
                    if file_data.get("url"):
                        refs.append({"titulo": doc.get("nom") or doc.get("nombre") or "Documento publicado",
                                     "url": file_data["url"], "uuid": uuid})
                row["adjuntos"] = refs
                evidence = worker.get(
                    f"{API}/edictes/{notice_id}/evidencia", params={"ens": ENS}, timeout=45
                )
                evidence.raise_for_status()
                metadata = _evidence_metadata(evidence.text)
                if metadata.get("EXPEDIENT"):
                    row["expediente"] = metadata["EXPEDIENT"]
                if metadata.get("FITXER"):
                    row["archivo"] = metadata["FITXER"]
                row["procedimiento"] = next((c.get("subcategoria") for c in row["categoria"]
                                               if c.get("subcategoria")), None)
                row["evidencia_url"] = f"{API}/edictes/{notice_id}/evidencia?ens={ENS}"
                return row, None
            except (requests.RequestException, ValueError, KeyError) as exc:
                row["metadata_error"] = f"{type(exc).__name__}: {exc}"[:300]
                return row, "metadata incomplete"
            finally:
                worker.close()

        failures = False
        board_rows = [row for row in by_id.values() if row["fuente"] == "etauler_serinya"]
        with ThreadPoolExecutor(max_workers=12) as pool:
            futures = [pool.submit(enrich, row) for row in board_rows]
            for future in as_completed(futures):
                row, error = future.result()
                by_id[row["id"]] = row
                failures = failures or error is not None
        cido_rows = [row for row in by_id.values() if row["fuente"] == "cido_serinya"]
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(requests.get, row["url"], timeout=45,
                                   headers={"User-Agent": "homes-municipio-serinya/1.0"}): row
                       for row in cido_rows}
            for future in as_completed(futures):
                row = futures[future]
                try:
                    response = future.result()
                    response.raise_for_status()
                    row.update(parse_cido_detail(response.text, response.url))
                except (requests.RequestException, ValueError) as exc:
                    row["metadata_error"] = f"{type(exc).__name__}: {exc}"[:300]
                    failures = True
        truncated = truncated or failures
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=max(0, expected_pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=45, headers={"User-Agent": "homes-municipio-serinya/1.0"})
        response.raise_for_status()
        rows = parse_planning_inventory(response.text, response.url)
        return {**self._write(out_jsonl, rows), "source": PLANNING_URL,
                "coverage": "inventario municipal publicado de normativa y planeamiento urbanístico"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write(out_jsonl, [])
        return {**result, "status": "disabled", "reason": "No verified public register of granted licences"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
