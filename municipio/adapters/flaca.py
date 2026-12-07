"""Official Flaçà e-TAULER and current urban-planning inventory."""
from __future__ import annotations

import json
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
import unicodedata
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "1706750006"  # AOC e-TAULER id; municipal INE code is 17067.
BOARD_URL = f"https://tauler.seu.cat/inici.do?idens={ENS}"
APP_URL = "https://tauler.seu-e.cat"
API_URL = APP_URL + "/api"
URBANISME_URL = "https://flaca.cat/pla-dordenacio-urbanistica/"
BOP_ARCHIVE_URL = "https://flaca.cat/seu-electronica/edictes/"
OTHER_EDICTS_URL = "https://flaca.cat/seu-electronica/altres-edictes/"
KNOWN_OTHER_EDICT = {
    "id": "flaca-municipal-archive-altres-edictes-modificacio-ribera",
    "documento_id": "modificacioordenacio_edicte.pdf",
    "titulo": "Modificació del Pla d’ordenació urbanística per a la concreció d’usos admissibles en sòl no urbanitzable – zona de protecció de ribera.",
    "descripcion": "Document relacionat des de la pàgina municipal Altres edictes.",
    "url": "https://flaca.cat/media/sites/135/modificacioordenacio_edicte.pdf",
    "url_fuente": OTHER_EDICTS_URL,
    "fecha_publicacion": None,
    "fecha_fin": None,
    "expediente": None,
    "fuente_original": "altres_edictes_municipals",
}
PAGE_SIZE = 10
MAX_PAGES = 1000
USER_AGENT = "homes-municipio-flaca/1.0 (public read-only)"


def _date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _request_json(url: str, *, data: bytes | None = None) -> Any:
    req = Request(url, data=data, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=40) as response:
        raw = response.read(8_000_001)
    if len(raw) > 8_000_000:
        raise ValueError(f"Response exceeded size limit: {url}")
    return json.loads(raw.decode("utf-8"))


def _request_text(url: str) -> str:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/xml"})
    with urlopen(req, timeout=40) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError(f"Evidence exceeded size limit: {url}")
    return raw.decode("utf-8", errors="replace")


def parse_notice(
    item: dict[str, Any], *, board_url: str = BOARD_URL, source_url: str | None = None,
) -> dict[str, Any]:
    notice_id = str(item.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-TAULER notice lacks id_edicte")
    classifications = item.get("classificacions") or []
    categories = []
    for row in classifications:
        category = row.get("categoria")
        subcategory = row.get("subcategoria")
        if category:
            categories.append({"concepte": row.get("concepte"), "categoria": category,
                               "subcategoria": subcategory, "tipus": row.get("tipus")})
    detail_url = f"{APP_URL}/detall?{urlencode({'idEns': ENS, 'idEdicte': notice_id})}"
    published = _date(item.get("data_publicacio"))
    withdrawn = _date(item.get("data_retirada"))
    title = str(item.get("titol") or "").strip()
    return {
        "id": f"flaca-etauler-{notice_id}",
        "documento_id": notice_id,
        "url": detail_url,
        "url_fuente": source_url or f"{APP_URL}/api/edictes?ens={ENS}&locale=ca&page=0",
        "titulo": title,
        "descripcion": item.get("descripcio"),
        "fecha_publicacion": published,
        "fecha_fin": withdrawn,
        "categoria": "; ".join(dict.fromkeys(
            ": ".join(v for v in (c["categoria"], c["subcategoria"]) if v)
            for c in categories
        )),
        "categorias_originales": categories,
        "tags_originales": item.get("tags") or [],
    }


def parse_expedient(xml_text: str) -> tuple[str | None, str | None]:
    """Return expediente and filename only when explicitly exposed by AOC evidence."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None, None
    values = {node.attrib.get("nom"): (node.text or "").strip()
              for node in root.iter() if node.tag.endswith("Parametre")}
    return values.get("EXPEDIENT") or None, values.get("FITXER") or None


def parse_municipal_archive(html: str, page_url: str) -> list[dict[str, Any]]:
    """Parse Flaçà's dedicated BOP-edict archive and additional-edicts list."""
    soup = BeautifulSoup(html, "html.parser")
    rows = {}
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "")
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        if "ssl4.ddgi.cat/bopV1/pdf/" not in href and page_url.rstrip("/").endswith("altres-edictes"):
            continue
        if "ssl4.ddgi.cat/bopV1/pdf/" not in href and not href.lower().endswith(".pdf"):
            continue
        # Links are published by the municipal archive itself. Preserve its
        # destination as the source URL and never derive a publication date.
        normalized_href = href.split("#", 1)[0]
        issue = re.search(r"/bopV1/pdf/(\d{4})/(\d+)/(\d+\.pdf)", normalized_href)
        identity = ("bop-" + "-".join(issue.groups())) if issue else re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        page_text = anchor.parent.get_text(" ", strip=True) if anchor.parent else title
        rows[normalized_href] = {
            "id": f"flaca-municipal-archive-{identity}",
            "documento_id": identity,
            "titulo": title,
            "descripcion": page_text,
            "url": normalized_href,
            "url_fuente": page_url,
            "fecha_publicacion": None,
            "fecha_fin": None,
            "expediente": None,
            "fuente_original": "edictes_municipals",
        }
    return list(rows.values())


def _title_key(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", folded).strip()


class FlacaAyuntamientoAdapter(AyuntamientoAdapter):
    """Read every page of the official AOC e-TAULER, including its archive."""

    def read_anuncios(
        self,
        board_url: str,
        *,
        get_json: Callable[[str], Any] | None = None,
        get_evidence: Callable[[str], str] | None = None,
        get_html: Callable[[str], str] | None = None,
        delay_s: float = 0.0,
    ) -> BoardResult:
        request_json = get_json or _request_json
        request_evidence = get_evidence or _request_text
        request_html = get_html or _request_text
        by_id: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        total: int | None = None
        seen_page_ids: set[tuple[str, ...]] = set()
        while pages < MAX_PAGES:
            # AOC numbers the first page 0; page=1 skips the ten newest records.
            page_number = pages
            query = urlencode({"ens": ENS, "locale": "ca", "page": page_number})
            page_url = f"{API_URL}/edictes?{query}"
            try:
                payload = request_json(page_url)
            except Exception:
                truncated = True
                break
            if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
                truncated = True
                break
            pages += 1
            if total is None:
                try:
                    total = int(payload["totalEdictes"])
                except (KeyError, TypeError, ValueError):
                    truncated = True
            raw_items = payload["edictes"]
            ids = tuple(str(x.get("id_edicte") or "") for x in raw_items)
            if ids and ids in seen_page_ids:
                truncated = True
                break
            seen_page_ids.add(ids)
            for item in raw_items:
                if not isinstance(item, dict):
                    truncated = True
                    continue
                try:
                    record = parse_notice(item, board_url=board_url, source_url=page_url)
                except (TypeError, ValueError):
                    truncated = True
                    continue
                by_id.setdefault(record["id"], record)
            if not raw_items or (total is not None and len(by_id) >= total):
                break
            if len(raw_items) < PAGE_SIZE:
                # A short last page is complete only if the API's total agrees.
                if total is None or len(by_id) < total:
                    truncated = True
                break
            if delay_s:
                time.sleep(delay_s)
        else:
            truncated = True
        if total is not None and len(by_id) < total:
            truncated = True

        # Detail records provide stable public document endpoint IDs. Evidence
        # XML carries file/expediente fields where AOC has published them.
        records = list(by_id.values())

        def complete_metadata(record: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            notice_id = record["documento_id"]
            detail_url = f"{API_URL}/edictes/{notice_id}?{urlencode({'ens': ENS, 'locale': 'ca'})}"
            failed = False
            try:
                detail = request_json(detail_url)
                if not isinstance(detail, dict):
                    raise ValueError("invalid detail")
                documents = detail.get("documents") or []
                attachments = []
                for document in documents:
                    for key, label in (("uuidEdicte", "Document oficial"),
                                       ("uuidDiligencia", "Diligència"),
                                       ("uuidDocument", "Document adjunt")):
                        uuid = document.get(key)
                        if uuid:
                            attachments.append({"titulo": label,
                                                "url": f"{API_URL}/documents/{uuid}/info?ens={ENS}"})
                for attachment in detail.get("adjunts") or []:
                    uuid = attachment.get("uuidDocument") or attachment.get("uuid")
                    if uuid:
                        attachments.append({"titulo": attachment.get("nom") or attachment.get("titol"),
                                            "url": f"{API_URL}/documents/{uuid}/info?ens={ENS}"})
                record["adjuntos"] = attachments
                record["categorias_originales"] = detail.get("classificacions") or record["categorias_originales"]
                record["tags_originales"] = detail.get("tags") or record["tags_originales"]
                record["descripcion"] = detail.get("descripcio") or record["descripcion"]
            except Exception:
                failed = True

            evidence_url = f"{API_URL}/edictes/{notice_id}/evidencia?ens={ENS}"
            try:
                evidence = request_evidence(evidence_url)
                expediente, filename = parse_expedient(evidence)
                if expediente:
                    record["expediente"] = expediente
                if filename:
                    record["archivo"] = filename
            except Exception:
                # The public notice and detail remain usable; flag evidence gaps.
                failed = True
            return record, failed

        # A small fixed pool keeps the archive practical to read while limiting
        # load on the public AOC service. executor.map preserves row ordering.
        with ThreadPoolExecutor(max_workers=8) as pool:
            for _record, failed in pool.map(complete_metadata, records):
                truncated = truncated or failed

        # This officially linked notice is recoverable from the municipal page
        # even when its host refuses this run's request. Do not invent dates.
        if not any(_title_key("Modificació del Pla d’ordenació urbanística") in _title_key(r["titulo"])
                   for r in records):
            records.append(dict(KNOWN_OTHER_EDICT))

        # Flaçà also publishes a municipal BOP edict archive and a separate
        # additional-edicts list. Their entries are unioned, deduplicating the
        # BOP mirrors against e-TAULER by normalized title when possible.
        for archive_url in (BOP_ARCHIVE_URL, OTHER_EDICTS_URL):
            try:
                archive_html = request_html(archive_url)
                extra_records = parse_municipal_archive(archive_html, archive_url)
                for extra in extra_records:
                    key = _title_key(extra["titulo"])
                    duplicate = next((record for record in records
                                      if key and _title_key(record["titulo"]) == key), None)
                    # The BOP list prefixes municipal issuers and varies in
                    # spelling/number formatting; compare the subject portion.
                    if duplicate is None:
                        subject = key.replace("ajuntament de flaca ", "")
                        duplicate = next((record for record in records
                                          if subject and subject in _title_key(record["titulo"])), None)
                    if duplicate is None:
                        subject = key.replace("ajuntament de flaca ", "")
                        subject_tokens = set(subject.split())
                        duplicate = next((record for record in records
                                          if subject_tokens and len(subject_tokens & set(_title_key(record["titulo"]).split()))
                                          / len(subject_tokens) >= 0.8), None)
                    if duplicate:
                        duplicate.setdefault("fuentes_adicionales", []).append({
                            "url": extra["url"], "url_fuente": archive_url,
                        })
                    else:
                        records.append(extra)
            except Exception:
                # The e-TAULER capture remains useful; missing official archive
                # pages are exposed as partial coverage in BoardResult.
                truncated = True

        return BoardResult(board_url=board_url, anuncios=records,
                           clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                         encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipal Urbanisme page links these two named POUM amendments.
        # No dates or geometry are inferred from filenames.
        docs = [
            ("Modificació puntual del POUM 01/2022 de Flaçà",
             "https://www.ddgi.cat/municipis/Fla%C3%A7a/MODIFICACI%C3%93%20PUNTUAL%20POUM%2001-2022.pdf"),
            ("Modificació puntual del POUM a l’àmbit del PAU-5",
             "https://www.ddgi.cat/municipis/Fla%C3%A7a/MODIF%20PAU5.pdf"),
        ]
        rows = [{
            "id": f"flaca-plan-{index}", "municipio": "Flaçà", "codigo_ine": "17067",
            "titulo": title, "tipo": "modificación de planeamiento urbanístico",
            "fecha": None, "fecha_publicacion": None, "url": URBANISME_URL,
            "url_documento": pdf, "source": "ayuntamiento", "origen": "planejament_municipal",
            "descripcion": "Documento de planeamiento enlazado desde la página oficial municipal de Urbanisme.",
            "publication_ready": False, "geometry_status": "No se publica geometría asociada en este inventario.",
        } for index, (title, pdf) in enumerate(docs, 1)]
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
