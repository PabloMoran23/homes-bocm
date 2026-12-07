"""Alp municipal AOC e-TAULER and dedicated BOP mirror readers."""
from __future__ import annotations

import hashlib
import json
import re
from difflib import SequenceMatcher
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1700620002"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API_ROOT = "https://tauler.seu-e.cat/api"
EDICTES_URL = "https://alp2500.cat/seu-electronica/edictes/"
PLANEJAMENT_URL = "https://alp2500.cat/lajuntament/urbanisme/planejament/"
POUM_URL = "https://seu-e.cat/ca/web/alp/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/aprovacio-inicial-poum-197"
USER_AGENT = "homes-municipio-alp/1.0"
PAGE_SIZE = 100


def _stable_id(source: str, identity: str) -> str:
    return "alp-" + source + "-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def _detail_url(edicte_id: str) -> str:
    return f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={edicte_id}"


def _norm_title(value: str) -> str:
    value = re.sub(r"^\s*ajuntament\s+d['’]alp\s*[-:–]?\s*", "", value, flags=re.I)
    value = re.sub(r"^\s*anunci\s+(?:d['’]aprovaci[oó] de|de)\s+", "", value, flags=re.I)
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _parse_bop_page(page: str, page_url: str = EDICTES_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(href)
        match = re.search(r"/bopV1/pdf/(\d{4})/(\d+)/(\d{10,})\.pdf$", parsed.path)
        if parsed.hostname != "ssl4.ddgi.cat" or not match:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        year, issue, notice_number = match.groups()
        key = f"{year}/{issue}/{notice_number}"
        rows.setdefault(key, {
            "id": _stable_id("bop-alp", key),
            "fuente": "alp_bop_mirror",
            "fuente_original": "alp_bop_mirror",
            "url": href,
            "source_url": page_url,
            "titulo": title,
            "expediente": None,
            "fecha_publicacion": None,
            "fecha_fin": None,
            "categoria": None,
            "procedimiento": None,
            "descripcion": None,
            "documentos": [{"titulo": title, "url": href}],
            "raw": {"bop_year": year, "bop_issue": issue, "bop_notice_number": notice_number},
        })
        continue
    # The same municipal Edictes page also exposes an older municipality-hosted
    # PDF outside its BOP feed block. Keep those official archive documents too.
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(href)
        title = anchor.get_text(" ", strip=True)
        if (parsed.hostname == "alp2500.cat" and parsed.path.lower().endswith(".pdf")
                and re.search(r"/media/", parsed.path, re.I) and re.match(r"EDICTE\b", title, re.I)):
            key = parsed.path
            rows.setdefault(key, {
                "id": _stable_id("municipal-edictes", key),
                "fuente": "alp_municipal_edictes_archive",
                "fuente_original": "alp_municipal_edictes_archive",
                "url": href,
                "source_url": page_url,
                "titulo": title,
                "expediente": None,
                "fecha_publicacion": None,
                "fecha_fin": None,
                "categoria": None,
                "procedimiento": None,
                "descripcion": None,
                "documentos": [{"titulo": title, "url": href}],
                "raw": {"archive_path": parsed.path},
            })
    return list(rows.values())


def _detail_metadata(detail: dict[str, Any], edicte_id: str) -> dict[str, Any]:
    classes = detail.get("classificacions") or []
    category_parts = []
    procedure_parts = []
    for item in classes:
        category = item.get("categoria")
        subcategory = item.get("subcategoria")
        if category and category not in category_parts:
            category_parts.append(str(category))
        if subcategory and subcategory not in procedure_parts:
            procedure_parts.append(str(subcategory))
    links: dict[str, dict[str, Any]] = {}
    for field in ("documents", "adjunts", "referencies"):
        for item in detail.get(field) or []:
            label = str(item.get("descripcio") or item.get("nom") or item.get("titol") or field)
            url = item.get("url")
            if url:
                links.setdefault(str(url), {"titulo": label, "url": str(url)})
            elif item.get("uuidEdicte"):
                # The document info endpoint is resolved by the reader.
                links.setdefault("uuid:" + str(item["uuidEdicte"]), {
                    "titulo": label, "uuid": str(item["uuidEdicte"]), "tipo": field,
                })
    return {
        "categoria": "; ".join(category_parts) or None,
        "procedimiento": "; ".join(procedure_parts) or None,
        "documentos": list(links.values()),
        "raw_detail": detail,
        "documento_id": edicte_id,
    }


class AlpAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads active and archived e-TAULER notices plus Alp's BOP mirror."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://alp2500.cat")
        self.user_agent = str(self.config.get("user_agent") or USER_AGENT)

    @staticmethod
    def _json(response: requests.Response) -> dict[str, Any]:
        response.raise_for_status()
        value = response.json()
        if not isinstance(value, dict):
            raise ValueError("AOC API response is not a JSON object")
        return value

    def _read_etauler(self, board_url: str, session: requests.Session) -> tuple[list[dict[str, Any]], int, bool]:
        headers = {"User-Agent": self.user_agent, "Accept": "application/json"}
        landing = session.get(board_url, headers=headers, timeout=30)
        landing.raise_for_status()
        if urlparse(landing.url).hostname not in {"tauler.seu-e.cat", "tauler.seu.cat"}:
            raise ValueError("Unexpected redirect from official AOC e-TAULER")

        rows: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        page = 0
        total_pages: int | None = None
        while total_pages is None or page < total_pages:
            query = {
                "page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc",
                "ens": ENS_ID, "locale": "ca",
            }
            response = session.post(
                f"{API_ROOT}/edictes", params=query, json={
                    "conceptes": [], "cerca": "", "destacat": None, "state": "0",
                }, headers=headers, timeout=45,
            )
            data = self._json(response)
            items = data.get("edictes")
            if not isinstance(items, list):
                raise ValueError("AOC e-TAULER response lacks edictes list")
            total_pages = int(data.get("totalPages", 0))
            if page == 0 and not total_pages and int(data.get("totalEdictes", 0)):
                raise ValueError("AOC e-TAULER reports notices but no pages")
            for item in items:
                edicte_id = str(item.get("id_edicte") or "")
                title = str(item.get("titol") or "").strip()
                if not edicte_id or not title:
                    truncated = True
                    continue
                tags = item.get("tags") or []
                rows.setdefault(edicte_id, {
                    "id": _stable_id("etauler", edicte_id),
                    "fuente": "aoc_etauler_alp",
                    "fuente_original": "aoc_etauler_alp",
                    "sede": "tauler.seu-e.cat",
                    "documento_id": edicte_id,
                    "url": _detail_url(edicte_id),
                    "source_url": board_url,
                    "titulo": title,
                    "descripcion": item.get("descripcio") or None,
                    "fecha_publicacion": item.get("data_publicacio") or None,
                    "fecha_fin": item.get("data_retirada") or None,
                    "categoria": None,
                    "procedimiento": None,
                    "expediente": None,
                    "documentos": [],
                    "estado": "; ".join(str(tag) for tag in tags) or None,
                    "raw_list": item,
                })
            clicks += 1
            if not items and page + 1 < total_pages:
                truncated = True
                break
            page += 1
        if total_pages is None:
            truncated = True

        # Detail endpoints expose the original classifications and attachments.
        # Failures retain the list row and mark the union incomplete.
        def enrich(pair: tuple[str, dict[str, Any]]) -> bool:
            edicte_id, row = pair
            try:
                detail_response = session.get(
                    f"{API_ROOT}/edictes/{edicte_id}",
                    params={"ens": ENS_ID, "locale": "ca"}, headers=headers, timeout=30,
                )
                detail = self._json(detail_response)
                row.update(_detail_metadata(detail, edicte_id))
                evidence_response = session.get(
                    f"{API_ROOT}/edictes/{edicte_id}/evidencia", params={"ens": ENS_ID},
                    headers=headers, timeout=30,
                )
                evidence_response.raise_for_status()
                root = ElementTree.fromstring(evidence_response.content)
                evidence = {node.get("nom"): (node.text or "").strip()
                            for node in root.iter() if node.tag.endswith("Parametre")}
                row["expediente"] = evidence.get("EXPEDIENT") or None
                row["archivo"] = evidence.get("FITXER") or None
                for doc in row.get("documentos", []):
                    uuid = doc.get("uuid")
                    if not uuid:
                        continue
                    info = session.get(
                        f"{API_ROOT}/documents/{uuid}/info", params={"ens": ENS_ID},
                        headers=headers, timeout=30,
                    )
                    info_data = self._json(info)
                    if info_data.get("url"):
                        doc["url"] = info_data["url"]
            except Exception:  # retain list data, report partial detail coverage
                row["detalle_inaccesible"] = True
                return False
            return True

        # AOC exposes one read-only detail endpoint per notice. Bounded workers
        # keep historic-board enrichment practical while retaining row order.
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(enrich, rows.items()))
        if not all(outcomes):
            truncated = True
        return list(rows.values()), clicks, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        etauler, clicks, truncated = self._read_etauler(board_url, session)
        try:
            response = session.get(EDICTES_URL, headers={"User-Agent": self.user_agent}, timeout=45)
            response.raise_for_status()
            mirror_rows = _parse_bop_page(response.text, response.url)
        except Exception:
            mirror_rows = []
            truncated = True

        # BOP records repeated in e-TAULER are represented once. Match exact
        # normalized titles; the source-specific ID remains stable otherwise.
        title_index = {_norm_title(row["titulo"]): row for row in etauler}
        for mirror in mirror_rows:
            normalized = _norm_title(mirror["titulo"])
            duplicate = title_index.get(normalized)
            if duplicate is None:
                # Alp's board often abbreviates BOP titles. Fuzzy matching is
                # limited to highly similar long titles and rejects conflicting
                # numeric expediente/phase/year markers.
                mirror_numbers = re.findall(r"\d+", normalized)
                candidates = []
                for existing in etauler:
                    existing_title = _norm_title(existing["titulo"])
                    existing_numbers = re.findall(r"\d+", existing_title)
                    ratio = SequenceMatcher(None, normalized, existing_title).ratio()
                    if (ratio >= 0.85 and len(normalized) >= 35 and
                            (not mirror_numbers or not existing_numbers or mirror_numbers == existing_numbers)):
                        candidates.append((ratio, existing))
                if candidates:
                    candidates.sort(key=lambda pair: pair[0], reverse=True)
                    if len(candidates) == 1 or candidates[0][0] > candidates[1][0]:
                        duplicate = candidates[0][1]
            if duplicate:
                duplicate.setdefault("fuentes_adicionales", []).append({
                    "url": mirror["url"], "source_url": EDICTES_URL,
                })
            else:
                etauler.append(mirror)
                title_index[normalized] = mirror
        return BoardResult(board_url=board_url, anuncios=etauler, clicks=clicks, truncated=truncated)

    def _planning_records(self) -> list[dict[str, Any]]:
        response = requests.get(PLANEJAMENT_URL, headers={"User-Agent": self.user_agent}, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        links = []
        for anchor in soup.select("a[href]"):
            href = urljoin(response.url, anchor["href"])
            host = urlparse(href).hostname or ""
            if host.endswith("gencat.cat") and "rpuc" in href.lower():
                links.append({"titulo": anchor.get_text(" ", strip=True) or "RPUC", "url": href})
            elif "seu-e.cat" in host and "poum" in href.lower():
                links.append({"titulo": anchor.get_text(" ", strip=True) or "Aprovació inicial del POUM", "url": href})
        if not any("rpuc" in doc["url"].lower() for doc in links):
            raise ValueError("The municipal planning page no longer links an official RPUC record")
        return [{
            "id": _stable_id("proyecto", "17006|Pla Intermunicipal de la Cerdanya|POUM"),
            "municipio": "Alp", "codigo_ine": "17006",
            "titulo": "Planejament urbanístic d’Alp: Pla Intermunicipal de la Cerdanya i POUM",
            "tipo": "planeamiento_urbanistico", "fase": "POUM en aprobación inicial",
            "fecha": None, "fecha_publicacion": None,
            "descripcion": "La página municipal enlaza el plan vigente en el RPUC y la aprobación inicial del POUM.",
            "url": PLANEJAMENT_URL, "documentos": links,
            "source": "ayuntamiento", "origen": "inventario_municipal_planeamiento",
            "publication_ready": False, "geometry_status": "No se verificó geometría asociada a estos enlaces.",
        }]

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_jsonl(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_jsonl(out_jsonl, []) | {"disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
