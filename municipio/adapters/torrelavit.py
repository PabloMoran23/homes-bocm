"""Torrelavit's official AOC e-Tauler and municipal project inventory."""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "828770005"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=828770005"
API_ROOT = "https://tauler.seu-e.cat/api"
PROJECTS_URL = "https://www.torrelavit.cat/tramits-i-gestions/projectes"
EMPLOYMENT_URL = "https://www.torrelavit.cat/ajuntament/convocatories-de-personal"
PAGE_SIZE = 25
USER_AGENT = "homes-municipio-torrelavit/1.0"


def _iso(value: object) -> str | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _classification(rows: object) -> tuple[list[dict], str | None]:
    if not isinstance(rows, list):
        return [], None
    kept = [dict(row) for row in rows if isinstance(row, dict)]
    labels = []
    for row in kept:
        parts = [str(row.get(k) or "").strip() for k in ("concepte", "categoria", "subcategoria")]
        label = " / ".join(p for p in parts if p)
        if label:
            labels.append(label)
    return kept, "; ".join(labels) or None


def parse_evidence(xml: str) -> dict[str, str]:
    """Extract the published file and expediente labels from signed e-Tauler evidence."""
    root = ElementTree.fromstring(xml)
    values = {}
    for node in root.iter():
        key = node.attrib.get("nom")
        if key in {"EXPEDIENT", "FITXER"} and (node.text or "").strip():
            values[key] = (node.text or "").strip()
    return {"expediente": values.get("EXPEDIENT", ""), "fichero": values.get("FITXER", "")}


def parse_notice(item: dict, detail: dict | None = None, evidence: dict | None = None) -> dict:
    """Normalize one e-Tauler record without deriving undocumented dates."""
    detail = detail or {}
    evidence = evidence or {}
    notice_id = str(item.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-Tauler record has no id_edicte")
    title = str(item.get("titol") or detail.get("titol") or "").strip()
    source_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={notice_id}"
    api_url = f"{API_ROOT}/edictes/{notice_id}?ens={ENS_ID}&locale=ca"
    classes, category = _classification(detail.get("classificacions") or item.get("classificacions"))
    attachments = []
    for doc in detail.get("documents") or []:
        if not isinstance(doc, dict):
            continue
        for field, role in (("uuidEdicte", "edicte"), ("uuidDiligencia", "diligencia")):
            uuid = str(doc.get(field) or "").strip()
            if uuid:
                attachments.append({"tipo": role, "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}"})
    for doc in detail.get("adjunts") or []:
        if not isinstance(doc, dict):
            continue
        uuid = str(doc.get("uuid") or "").strip()
        if uuid:
            attachments.append({
                "tipo": "adjunto", "titulo": str(doc.get("descripcio") or "").strip() or None,
                "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
            })
    evidence_url = f"{API_ROOT}/edictes/{notice_id}/evidencia?ens={ENS_ID}"
    return {
        "id": f"etauler-{ENS_ID}-{notice_id}",
        "fuente": "etauler_aoc",
        "origen_fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": source_url,
        "fuente_url": api_url,
        "titulo": title,
        "descripcion": str(item.get("descripcio") or detail.get("descripcio") or "").strip() or None,
        "expediente": evidence.get("expediente") or None,
        "fichero": evidence.get("fichero") or None,
        "fecha_publicacion": _iso(item.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada") or detail.get("data_retirada")),
        "categoria": category,
        "clasificaciones_originales": classes,
        "estado_original": list(item.get("tags") or detail.get("tags") or []),
        "adjuntos": attachments,
        "evidencia_url": evidence_url,
        "referencias": detail.get("referencies") or [],
    }


def _page_data(data: object) -> tuple[list[dict], int, int]:
    if not isinstance(data, dict) or not isinstance(data.get("edictes"), list):
        raise ValueError("Unexpected e-Tauler page response")
    items = [row for row in data["edictes"] if isinstance(row, dict)]
    try:
        total_pages = int(data["totalPages"])
        current_page = int(data["currentPage"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("e-Tauler response omitted pagination metadata") from exc
    return items, total_pages, current_page


def parse_employment_list(html: str, page_url: str = EMPLOYMENT_URL) -> list[dict]:
    """Capture the official personnel-call index and its published documents."""
    soup = BeautifulSoup(html, "html.parser")
    article = soup.select_one("div.article .ddbbtext")
    if article is None:
        raise ValueError("Torrelavit personnel-call list structure was not found")
    rows = []
    for heading in article.find_all("h2", recursive=False):
        procedure = heading.get_text(" ", strip=True).lstrip("- ").strip()
        listing = heading.find_next_sibling("ul")
        if not procedure or listing is None:
            continue
        links = []
        for anchor in listing.select("a[href]"):
            url = urljoin(page_url, anchor["href"])
            if urlparse(url).hostname != "www.torrelavit.cat" or "/media/repository/" not in urlparse(url).path:
                continue
            label = anchor.get_text(" ", strip=True)
            if label:
                links.append({"titulo": label, "url": url})
        if not links:
            continue
        # The first link is the signed call. Following forms are annexes to it;
        # later linked resolutions are separate published documents in the same process.
        grouped = [
            (procedure, links[0], links[:3]),
            *((link["titulo"], link, [link]) for link in links[3:]),
        ]
        for title, primary, related in grouped:
            identity = hashlib.sha256(primary["url"].encode()).hexdigest()[:20]
            rows.append({
                "id": f"torrelavit-personal-{identity}",
                "fuente": "web_municipal_personal",
                "origen_fuente": "convocatorias_personal_municipal",
                "sede": "www.torrelavit.cat",
                "documento_id": identity,
                "url": primary["url"],
                "fuente_url": page_url,
                "titulo": title,
                "descripcion": title,
                "fecha_publicacion": None,
                "fecha_fin": None,
                "categoria": "Convocatòries de personal",
                "procedimiento": procedure,
                "adjuntos": related,
            })
    return rows


def _file_key(url: str) -> str:
    return unquote(urlparse(url).path.rsplit("/", 1)[-1]).casefold()


def _union_notices(board: list[dict], employment: list[dict]) -> list[dict]:
    by_file = {str(row.get("fichero") or "").casefold(): row for row in board if row.get("fichero")}
    output = list(board)
    for row in employment:
        matched = by_file.get(_file_key(row["url"]))
        if matched:
            known = {att.get("url") for att in matched.get("adjuntos", [])}
            matched.setdefault("adjuntos", []).extend(
                att for att in row.get("adjuntos", []) if att.get("url") not in known
            )
            matched.setdefault("fuentes_adicionales", []).append(row["fuente_url"])
        else:
            output.append(row)
    return output


def read_board(board_url: str, *, session=None, page_size: int = PAGE_SIZE) -> BoardResult:
    """Read every active and historic e-Tauler page and its available metadata."""
    parsed = urlparse(board_url)
    if parsed.scheme != "https" or parsed.netloc != "tauler.seu-e.cat":
        raise ValueError(f"Unexpected Torrelavit e-Tauler host: {board_url}")
    ens = ""
    from urllib.parse import parse_qs
    ens = (parse_qs(parsed.query).get("idEns") or [None])[0]
    if ens != ENS_ID:
        raise ValueError(f"Unexpected e-Tauler entity id: {ens}")

    client = session or requests.Session()
    headers = {
        "User-Agent": USER_AGENT,
        "Origin": "https://tauler.seu-e.cat",
        "Referer": BOARD_URL,
    }
    all_items: dict[str, dict] = {}
    total_pages = None
    truncated = False
    pages_visited = 0
    for page in range(1000):
        try:
            response = client.get(
                f"{API_ROOT}/edictes",
                params={"page": page, "size": page_size, "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca"},
                headers=headers, timeout=40,
            )
            response.raise_for_status()
            items, reported_pages, current_page = _page_data(response.json())
        except (requests.RequestException, ValueError):
            if page == 0:
                raise
            truncated = True
            break
        pages_visited += 1
        if current_page != page or (total_pages is not None and reported_pages != total_pages):
            truncated = True
            break
        total_pages = reported_pages
        for item in items:
            identity = str(item.get("id_edicte") or "").strip()
            if identity:
                all_items.setdefault(identity, item)
            else:
                truncated = True
        if not items and page < reported_pages:
            truncated = True
            break
        if page + 1 >= reported_pages:
            break
    else:
        truncated = True

    def fetch_detail(pair):
        notice_id, item = pair
        try:
            response = client.get(
                f"{API_ROOT}/edictes/{notice_id}", params={"ens": ENS_ID, "locale": "ca"},
                headers=headers, timeout=40,
            )
            response.raise_for_status()
            detail = response.json()
            if not isinstance(detail, dict):
                raise ValueError("Unexpected e-Tauler detail response")
            evidence_response = client.get(
                f"{API_ROOT}/edictes/{notice_id}/evidencia", params={"ens": ENS_ID},
                headers=headers, timeout=40,
            )
            evidence_response.raise_for_status()
            evidence = parse_evidence(evidence_response.text)
            return notice_id, parse_notice(item, detail, evidence), False
        except (requests.RequestException, ValueError):
            return notice_id, parse_notice(item), True

    # Keep output ordering deterministic while avoiding hundreds of serial HTTP round trips.
    with ThreadPoolExecutor(max_workers=12) as pool:
        detail_results = list(pool.map(fetch_detail, all_items.items()))
    notices = []
    for _, notice, failed in detail_results:
        truncated = truncated or failed
        notices.append(notice)
    try:
        employment_response = client.get(EMPLOYMENT_URL, headers={"User-Agent": USER_AGENT}, timeout=40)
        employment_response.raise_for_status()
        employment = parse_employment_list(employment_response.text, employment_response.url)
    except (requests.RequestException, ValueError):
        employment = []
        truncated = True
    return BoardResult(
        board_url=board_url, anuncios=_union_notices(notices, employment),
        clicks=pages_visited + 1, truncated=truncated,
    )


def parse_projects(html: str, page_url: str = PROJECTS_URL) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname != "www.torrelavit.cat" or not parsed.path.startswith("/tramits-i-gestions/projectes/"):
            continue
        title = anchor.get_text(" ", strip=True).removeprefix("- ").strip()
        if not title:
            continue
        record_id = "torrelavit-projecte-" + hashlib.sha256(target.encode()).hexdigest()[:20]
        records.setdefault(record_id, {
            "id": record_id, "municipio": "Torrelavit", "codigo_ine": "08287",
            "titulo": title, "tipo": "proyecto municipal publicado", "url": target,
            "inventory_url": page_url, "source": "ayuntamiento", "origen": "inventario_projectes",
            "publication_ready": False, "geometry_status": "unavailable",
        })
    return list(records.values())


class TorrelavitAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PROJECTS_URL, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.torrelavit.cat":
            raise ValueError(f"Unexpected project inventory redirect: {response.url}")
        rows = parse_projects(response.text, response.url)
        if not rows:
            raise ValueError("No project records found in Torrelavit's official project inventory")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "municipal_project_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
