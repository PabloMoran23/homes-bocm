"""Reader for the AOC e-TAULER board maintained for Ajuntament de Riudoms."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any
import warnings
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup
from urllib3.exceptions import InsecureRequestWarning

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=4312990004"
API = "https://tauler.seu-e.cat/api"
ENS = "4312990004"
USER_AGENT = "homes-municipio-riudoms/1.0 (public municipal notice capture)"
PLANNING_SOURCES = (
    ("https://www.riudoms.cat/planejament-urbanistic-general", "planeamiento_urbanistico_general"),
    ("https://www.riudoms.cat/planejament-urbanistic-derivat", "planeamiento_urbanistico_derivado"),
)


def _iso(value: Any) -> str | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(value), fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _classifications(detail: dict[str, Any]) -> tuple[str | None, str | None]:
    category = procedure = None
    for item in detail.get("classificacions", []):
        label = str(item.get("concepte") or "").strip().casefold()
        if label == "matèries":
            category = item.get("categoria")
            procedure = item.get("subcategoria")
    return category, procedure


class RiudomsAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.riudoms.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Fetch every page from the AOC board, which includes active and historic notices."""
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        session.verify = self.config.get("insecure_ssl") is not True
        if not session.verify:
            warnings.simplefilter("ignore", InsecureRequestWarning)
        timeout = float(self.config.get("timeout", 40))
        max_pages = int(self.config.get("max_pages", 200))
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        expected_pages = None
        pages = 0
        for page in range(max_pages):
            response = session.get(f"{API}/edictes", params={"page": page, "ens": ENS, "locale": "ca"}, timeout=timeout)
            response.raise_for_status()
            payload = response.json()
            records = payload.get("edictes")
            if not isinstance(records, list):
                raise ValueError(f"AOC e-TAULER page {page} has no edictes list")
            if expected_pages is None:
                expected_pages = int(payload.get("totalPages", 1))
            pages += 1
            for record in records:
                doc_id = str(record.get("id_edicte") or "").strip()
                if not doc_id:
                    truncated = True
                    continue
                category, procedure = _classifications(record)
                rows.setdefault(doc_id, {
                    "id": f"aoc-etauler-{ENS}-{doc_id}",
                    "fuente": "aoc_etauler",
                    "sede": ENS,
                    "documento_id": doc_id,
                    "url": f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={doc_id}",
                    "url_evidencia": f"{API}/edictes/{doc_id}/evidencia?ens={ENS}",
                    "titulo": record.get("titol"),
                    "descripcion": record.get("descripcio"),
                    "fecha_publicacion": _iso(record.get("data_publicacio")),
                    "fecha_fin": _iso(record.get("data_retirada")),
                    "categoria": category,
                    "procedimiento": procedure,
                    "estado": record.get("tags", []),
                    "clasificaciones_originales": record.get("classificacions", []),
                })
            if not records:
                if page < expected_pages:
                    truncated = True
                break
            if page + 1 >= expected_pages:
                break
        if expected_pages is not None and pages < expected_pages:
            truncated = True

        # Fetch detail for each row to retain the official subject classification
        # and links to the notice's signed documents and attachments.
        def enrich(item: tuple[str, dict[str, Any]]) -> tuple[str, dict[str, Any], bool]:
            doc_id, row = item
            try:
                response = session.get(f"{API}/edictes/{doc_id}", params={"ens": ENS, "locale": "ca"}, timeout=timeout)
                response.raise_for_status()
                detail = response.json()
                category, procedure = _classifications(detail)
                row["categoria"] = category or row.get("categoria")
                row["procedimiento"] = procedure or row.get("procedimiento")
                row["descripcion"] = detail.get("descripcio") or row.get("descripcion")
                row["adjuntos"] = []
                for kind in ("documents", "adjunts"):
                    for document in detail.get(kind, []):
                        uuid = document.get("uuidEdicte") or document.get("uuidDocument") or document.get("uuid")
                        if not uuid:
                            continue
                        info = session.get(f"{API}/documents/{uuid}/info", params={"ens": ENS}, timeout=timeout)
                        info.raise_for_status()
                        doc_info = info.json()
                        if doc_info.get("url"):
                            row["adjuntos"].append({"titulo": document.get("descripcio") or "Documento", "url": doc_info["url"]})
                # The signed AOC evidence publishes the expediente and original
                # filename. Keep these fields where the evidence explicitly has them.
                evidence = session.get(f"{API}/edictes/{doc_id}/evidencia", params={"ens": ENS}, timeout=timeout)
                evidence.raise_for_status()
                if "xml" in evidence.headers.get("Content-Type", "").lower() or evidence.text.lstrip().startswith("<?xml"):
                    root = ET.fromstring(evidence.text)
                    fields = {node.get("nom"): (node.text or "").strip() for node in root.iter() if node.tag.endswith("Parametre")}
                    if fields.get("EXPEDIENT"):
                        row["expediente"] = fields["EXPEDIENT"]
                    if fields.get("FITXER"):
                        row["archivo"] = fields["FITXER"]
                return doc_id, row, False
            except (requests.RequestException, ValueError, KeyError, TypeError, ET.ParseError):
                return doc_id, row, True
        with ThreadPoolExecutor(max_workers=int(self.config.get("workers", 12))) as executor:
            futures = [executor.submit(enrich, item) for item in rows.items()]
            for future in as_completed(futures):
                _, row, failed = future.result()
                rows[row["documento_id"]] = row
                truncated = truncated or failed
        return BoardResult(board_url=BOARD_URL, anuncios=list(rows.values()), clicks=pages, truncated=truncated)

    @staticmethod
    def parse_planning(html: str, source_url: str, tipo: str) -> list[dict[str, Any]]:
        """Parse the municipality's explicit general and derived planning inventories."""
        soup = BeautifulSoup(html, "html.parser")
        heading = soup.find("h1", string=lambda text: bool(text and text.strip().lower().startswith("planejament urbanístic")))
        if heading is None:
            raise ValueError(f"Riudoms planning page heading missing: {source_url}")
        tables = heading.find_parent("div").select(".field-name-body table")
        records = []
        for table in tables:
            rows = table.find_all("tr", recursive=True)
            if not rows:
                continue
            title_cell = rows[0].find("td")
            title = title_cell.get_text(" ", strip=True) if title_cell else ""
            if not title:
                continue
            documents = []
            for row in rows[1:]:
                link = row.find("a", href=True)
                if link:
                    from urllib.parse import urljoin
                    documents.append({"titulo": link.get_text(" ", strip=True), "url": urljoin(source_url, link["href"])})
            iso_date = None
            date_match = re.search(r"Publicaci[oó] al DOGC n[uú]m\.\s*\d+\s+de\s+(\d{1,2})\.(\d{1,2})\.(\d{2,4})", title_cell.get_text(" ", strip=True), re.I) if title_cell else None
            # Some dates are in a linked publication row, not in the title cell.
            full_text = table.get_text(" ", strip=True)
            date_match = date_match or re.search(r"Publicaci[oó] al DOGC n[uú]m\.\s*\d+\s+de\s+(\d{1,2})\.(\d{1,2})\.(\d{2,4})", full_text, re.I)
            if date_match:
                day, month, year = (int(value) for value in date_match.groups())
                if year < 100:
                    year += 2000
                try:
                    iso_date = datetime(year, month, day).date().isoformat()
                except ValueError:
                    iso_date = None
            record_id = hashlib.sha256(f"{source_url}|{title}".encode("utf-8")).hexdigest()[:16]
            records.append({
                "id": f"riudoms-proy-{record_id}", "municipio": "Riudoms", "codigo_ine": "43129",
                "titulo": title, "tipo": tipo, "fase": "publicación definitiva" if iso_date else None,
                "fecha": iso_date, "fecha_publicacion": iso_date, "url": source_url,
                "url_documento": documents[0]["url"] if documents else None, "documentos": documents,
                "source": "ayuntamiento", "origen": "planeamiento_municipal",
                "lat": None, "lon": None, "geometry": None, "publication_ready": False,
                "geometry_status": "No project geometry was published in the planning inventory.",
            })
        if not records:
            raise ValueError(f"Riudoms planning inventory contains no projects: {source_url}")
        return records

    @staticmethod
    def _write_projects(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        session.verify = self.config.get("insecure_ssl") is not True
        if not session.verify:
            warnings.simplefilter("ignore", InsecureRequestWarning)
        rows = []
        for source_url, tipo in PLANNING_SOURCES:
            response = session.get(source_url, timeout=float(self.config.get("timeout", 40)))
            response.raise_for_status()
            rows.extend(self.parse_planning(response.text, source_url, tipo))
        result = self._write_projects(out_jsonl, rows)
        result["sources"] = [source for source, _ in PLANNING_SOURCES]
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
