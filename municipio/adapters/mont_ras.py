"""Official Mont-ras e-Tauler and current municipal POUM sources."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE = "17110"
ENS = "1711000000"
BOARD = "https://tauler.seu.cat/inici.do?idens=1711000000"
CANONICAL_BOARD = "https://tauler.seu-e.cat/inici?idEns=1711000000"
API = "https://tauler.seu-e.cat/api"
POUM = "https://mont-ras.cat/pla-dordenacio-urbana-municipal-poum-mont-ras/"
URBANISME = "https://mont-ras.cat/seu-electronica/urbanisme/"
BOP_MIRROR = "https://mont-ras.cat/seu-electronica/acces-directe-a-la-seu-electronica/edictes/"
SEUE_ARCHIVE = "https://seu-e.cat/ca/web/mont-ras/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
PAGE_SIZE = 100
MAX_PAGES = 1000
USER_AGENT = "homes-municipio-mont-ras/1.0"


def _request(url: str, *, data: bytes | None = None, timeout: float = 35) -> bytes:
    req = urllib.request.Request(
        url,
        data=data,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/html, application/xml"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        body = response.read(5_000_001)
        if len(body) > 5_000_000:
            raise ValueError(f"respuesta excede 5 MB: {url}")
        return body


def _json(url: str, fetch: Callable[..., bytes] = _request) -> dict[str, Any]:
    value = json.loads(fetch(url).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"respuesta JSON no es un objeto: {url}")
    return value


def _classification(detail: dict[str, Any], concept: str) -> list[str]:
    values = []
    for item in detail.get("classificacions", []):
        if item.get("concepte") == concept:
            value = " / ".join(str(item[k]).strip() for k in ("categoria", "subcategoria") if item.get(k))
            if value:
                values.append(value)
    return values


def _document_link(document: dict[str, Any]) -> dict[str, str]:
    uuid = document.get("uuidEdicte") or document.get("uuidDocument") or document.get("uuid")
    kind = "document"
    if not uuid:
        uuid = document.get("uuidDiligencia")
        kind = "diligencia"
    if not uuid:
        return {}
    query = urllib.parse.urlencode({"ens": ENS})
    return {"id": str(uuid), "url": f"{API}/documents/{urllib.parse.quote(str(uuid), safe='')}/info?{query}", "tipo": kind}


def _evidence_fields(xml_data: bytes) -> dict[str, str]:
    """Extract signed public evidence values without trusting arbitrary XML tags."""
    root = ET.fromstring(xml_data)
    fields: dict[str, str] = {}
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1] == "Parametre":
            name, value = element.get("nom"), (element.text or "").strip()
            if name in {"EXPEDIENT", "FITXER", "DATA-PUBLICACIO"} and value:
                fields[name] = value
    return fields


def _record(summary: dict[str, Any], detail: dict[str, Any] | None, evidence: dict[str, str] | None) -> dict[str, Any]:
    detail = detail or summary
    edict_id = str(summary.get("id_edicte") or detail.get("id_edicte") or "")
    if not edict_id.startswith(ENS + "_"):
        raise ValueError(f"id d'edicta inesperat: {edict_id!r}")
    title = str(detail.get("titol") or summary.get("titol") or "").strip()
    if not title:
        raise ValueError(f"edicta sense títol: {edict_id}")
    url = f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={urllib.parse.quote(edict_id, safe='')}"
    categories = _classification(detail, "Matèries") or _classification(summary, "Matèries")
    procedures = _classification(detail, "Tipus de Document") or _classification(summary, "Tipus de Document")
    documents = [_document_link(x) for x in (detail.get("documents") or [])]
    attachments = [_document_link(x) for x in (detail.get("adjunts") or [])]
    documents = [x for x in documents if x]
    attachments = [x for x in attachments if x]
    evidence_url = f"{API}/edictes/{urllib.parse.quote(edict_id, safe='')}/evidencia?ens={ENS}"
    rec: dict[str, Any] = {
        "id": "aoc-mont-ras-" + hashlib.sha256(edict_id.encode()).hexdigest()[:24],
        "fuente": "aoc_e-tauler", "fuente_original": "aoc_e-tauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": edict_id,
        "url": url,
        "url_fuente": CANONICAL_BOARD,
        "titulo": title,
        "descripcion": str(detail.get("descripcio") or summary.get("descripcio") or ""),
        "fecha_publicacion": _date(detail.get("data_publicacio") or summary.get("data_publicacio")),
        "fecha_fin": _date(detail.get("data_retirada") or summary.get("data_retirada")),
        "categoria": categories[0] if categories else None,
        "categorias_originales": categories,
        "procedimiento": procedures[0] if procedures else None,
        "procedimientos_originales": procedures,
        "clasificaciones_originales": detail.get("classificacions") or summary.get("classificacions") or [],
        "estado_publicacion": (detail.get("tags") or summary.get("tags") or [None])[0],
        "expediente": (evidence or {}).get("EXPEDIENT"),
        "archivo": (evidence or {}).get("FITXER"),
        "url_evidencia": evidence_url,
        "documentos": documents,
        "adjuntos": attachments,
    }
    return rec


def _date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            return date.fromisoformat(raw).isoformat()
        if re.fullmatch(r"\d{2}/\d{2}/\d{4}", raw):
            return date(int(raw[6:]), int(raw[3:5]), int(raw[:2])).isoformat()
        if re.fullmatch(r"\d{2}-\d{2}-\d{4}", raw):
            return date(int(raw[6:]), int(raw[3:5]), int(raw[:2])).isoformat()
    except ValueError:
        return None
    return None


def parse_notice_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    """Return page rows, reported total and total pages; retains every category."""
    rows = payload.get("edictes")
    total = payload.get("totalEdictes")
    pages = payload.get("totalPages")
    if not isinstance(rows, list) or not isinstance(total, int) or total < 0:
        raise ValueError("forma de resposta de l'e-Tauler inesperada")
    if not isinstance(pages, int):
        pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    if rows and any(not isinstance(row, dict) for row in rows):
        raise ValueError("registre d'anunci invàlid")
    return rows, total, pages


def _detail_and_evidence(edict_id: str) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    escaped = urllib.parse.quote(edict_id, safe="")
    detail_url = f"{API}/edictes/{escaped}?ens={ENS}&locale=ca"
    evidence_url = f"{API}/edictes/{escaped}/evidencia?ens={ENS}"
    detail: dict[str, Any] | None = None
    evidence: dict[str, str] | None = None
    try:
        detail = _json(detail_url)
    except Exception:
        pass
    try:
        evidence = _evidence_fields(_request(evidence_url))
    except Exception:
        pass
    return detail, evidence


def read_board(
    board_url: str,
    *,
    fetch: Callable[..., bytes] = _request,
    enrich: bool = True,
    max_pages: int = MAX_PAGES,
    workers: int = 6,
    include_archive: bool = True,
) -> BoardResult:
    """Read all active and historic pages and enrich each notice from official details."""
    board_parts = urllib.parse.urlparse(board_url)
    board_query = urllib.parse.parse_qs(board_parts.query)
    board_id = (board_query.get("idens") or board_query.get("idEns") or [None])[0]
    if board_parts.hostname not in {"tauler.seu.cat", "tauler.seu-e.cat"} or board_id != ENS:
        raise ValueError("URL de tauler no correspon a Mont-ras")
    summaries: dict[str, dict[str, Any]] = {}
    totals: set[int] = set()
    expected_pages: set[int] = set()
    seen_signatures: set[tuple[str, ...]] = set()
    truncated = False
    pages_visited = 0
    for page in range(max_pages):
        query = urllib.parse.urlencode({"page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc", "ens": ENS, "locale": "ca"})
        payload = _json(f"{API}/edictes?{query}", fetch)
        rows, total, total_pages = parse_notice_page(payload)
        pages_visited += 1
        totals.add(total)
        expected_pages.add(total_pages)
        signature = tuple(str(row.get("id_edicte") or "") for row in rows)
        if signature in seen_signatures and signature:
            truncated = True
            break
        seen_signatures.add(signature)
        for row in rows:
            edict_id = str(row.get("id_edicte") or "")
            if not edict_id:
                truncated = True
                continue
            summaries.setdefault(edict_id, row)
        if page + 1 >= total_pages:
            break
        if not rows:
            truncated = True
            break
    else:
        truncated = True
    if len(totals) != 1 or len(expected_pages) != 1:
        truncated = True
    expected_total = next(iter(totals), 0)
    if len(summaries) != expected_total:
        truncated = True

    details: dict[str, tuple[dict[str, Any] | None, dict[str, str] | None]] = {}
    if enrich:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(_detail_and_evidence, edict_id): edict_id for edict_id in summaries}
            for future in as_completed(futures):
                edict_id = futures[future]
                try:
                    result = future.result()
                except Exception:
                    truncated = True
                    continue
                details[edict_id] = result
                if result[0] is None or result[1] is None:
                    truncated = True

    records: list[dict[str, Any]] = []
    for edict_id, summary in summaries.items():
        detail, evidence = details.get(edict_id, (None, None))
        try:
            records.append(_record(summary, detail, evidence))
        except (ValueError, TypeError):
            truncated = True
    clicks = max(0, pages_visited - 1)
    if include_archive:
        archived: list[dict[str, Any]] = []
        try:
            archive_html = fetch(SEUE_ARCHIVE).decode("utf-8", "replace")
            archived = parse_seue_archive(archive_html)
        except Exception:
            truncated = True
        try:
            mirror_html = fetch(BOP_MIRROR).decode("utf-8", "replace")
            mirrored = parse_municipal_bop_mirror(mirror_html)
        except Exception:
            mirrored = []
            truncated = True
        _merge_mirror_records(records, archived, mirrored)
    records.sort(key=lambda r: (r.get("fecha_publicacion") or "", r["id"]), reverse=True)
    return BoardResult(board_url=board_url, anuncios=records, clicks=clicks, truncated=truncated)


def _norm_title(value: str) -> str:
    import unicodedata
    value = unicodedata.normalize("NFD", value.lower())
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    value = re.sub(r"^ajuntament de mont-ras\s*[-–:]\s*", "", value)
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _merge_mirror_records(records: list[dict[str, Any]], archived: list[dict[str, Any]], mirrored: list[dict[str, Any]]) -> None:
    """Union municipal lists, attach links for exact same publication/title."""
    known_titles: dict[str, dict[str, Any]] = {_norm_title(str(row.get("titulo") or "")): row for row in records}
    for row in [*archived, *mirrored]:
        key = _norm_title(str(row.get("titulo") or ""))
        existing = known_titles.get(key)
        if existing is None and key:
            candidates = []
            for old_key, old in known_titles.items():
                left, right = set(key.split()), set(old_key.split())
                common = left & right
                meaningful = common - {"aprovacio", "inicial", "definitiva", "provisional", "expedient", "de", "del", "la", "les", "els", "per", "i", "a", "amb", "de", "any", "exercici"}
                jaccard = len(left & right) / max(1, len(left | right))
                ratio = SequenceMatcher(None, key, old_key).ratio()
                # Require strong title overlap and a distinctive shared object;
                # generic matches like several budget changes stay separate.
                if ratio >= 0.84 and jaccard >= 0.78 and len(meaningful) >= 2:
                    candidates.append((ratio + jaccard, old))
            if len(candidates) == 1:
                existing = candidates[0][1]
        if key and existing:
            existing.setdefault("fuentes_mirror", []).append({"fuente": row["fuente"], "url": row["url"], "titulo": row["titulo"]})
            existing.setdefault("adjuntos", []).extend(row.get("adjuntos") or [])
            if row.get("numero_bop"):
                existing["numero_bop"] = row["numero_bop"]
            if row.get("bop_edict_id"):
                existing["bop_edict_id"] = row["bop_edict_id"]
            continue
        records.append(row)
        if key:
            known_titles[key] = row


def parse_seue_archive(source_html: str) -> list[dict[str, Any]]:
    """Parse the municipality's own historic edict table mirrored on Seu-e.cat."""
    soup = BeautifulSoup(source_html, "html.parser")
    selected = None
    for table in soup.select("table"):
        headers = [th.get_text(" ", strip=True).lower() for th in table.select("thead th")]
        if headers and any("data publicació efectiva" in header for header in headers):
            selected = table
            break
    if selected is None:
        raise ValueError("El llistat històric municipal no exposa la taula d'edictes")
    rows = []
    for tr in selected.select("tbody tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 10:
            continue
        published = _date(cells[0].get_text(" ", strip=True))
        title = cells[1].get_text(" ", strip=True)
        if not title:
            continue
        file_links = []
        for a in cells[2].select("a[href]"):
            href = urllib.parse.urljoin("https://seu-e.cat", a["href"])
            if urllib.parse.urlparse(href).scheme in {"http", "https"} and urllib.parse.urlparse(href).hostname == "seu-e.cat":
                file_links.append({"titulo": a.get_text(" ", strip=True), "url": href})
        expiry = _date(cells[5].get_text(" ", strip=True))
        expedition = cells[6].get_text(" ", strip=True) or None
        target = file_links[0]["url"] if file_links else ""
        identity = target or f"{published or ''}|{title}"
        rows.append({
            "id": "seue-mont-ras-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "seu-e_cat_tauler_historic", "fuente_original": "seu-e_cat_tauler_historic", "sede": "seu-e.cat",
            "documento_id": None, "url": target or "https://seu-e.cat/ca/web/mont-ras/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis",
            "url_fuente": SEUE_ARCHIVE,
            "titulo": title, "descripcion": cells[2].get_text(" ", strip=True),
            "fecha_publicacion": published, "fecha_fin": expiry,
            "categoria": None, "categorias_originales": [], "procedimiento": None,
            "procedimientos_originales": [], "expediente": expedition,
            "archivo": None, "url_evidencia": None, "documentos": [], "adjuntos": file_links,
        })
    return rows


def parse_municipal_bop_mirror(source_html: str) -> list[dict[str, Any]]:
    """Parse all items in the municipality's dedicated DDGI BOP mirror page."""
    soup = BeautifulSoup(source_html, "html.parser")
    container = soup.select_one(".hungryfeed_items")
    if container is None:
        raise ValueError("El mirall municipal de BOP ja no exposa la llista d'edictes")
    rows = []
    for item in container.select(".hungryfeed_item"):
        link = item.select_one(".hungryfeed_item_title a[href]")
        if link is None:
            continue
        url = urllib.parse.urljoin(BOP_MIRROR, link["href"])
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "ssl4.ddgi.cat":
            continue
        title = link.get_text(" ", strip=True)
        description_node = item.select_one(".hungryfeed_item_description")
        description = description_node.get_text(" ", strip=True) if description_node else ""
        bop = re.search(r"\bBop:\s*(\d+-\d+)\b", description, re.I)
        edict = re.search(r"\bEdicte:\s*(\d+)\b", description, re.I)
        issue_year = re.search(r"\bExercici:\s*(\d{4})\b", description, re.I)
        identity = edict.group(1) if edict else url
        rows.append({
            "id": "ddgi-mont-ras-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "ddgi_bop_municipal_mirror", "fuente_original": "ddgi_bop_municipal_mirror", "sede": "ssl4.ddgi.cat",
            "documento_id": identity, "url": url, "url_fuente": BOP_MIRROR,
            "titulo": title, "descripcion": description,
            "fecha_publicacion": None, "fecha_fin": None,
            "categoria": None, "categorias_originales": [], "procedimiento": None,
            "procedimientos_originales": [], "expediente": None, "archivo": None,
            "numero_bop": f"{issue_year.group(1)}-{bop.group(1)}" if bop and issue_year else (bop.group(1) if bop else None),
            "bop_edict_id": edict.group(1) if edict else None,
            "url_evidencia": None, "documentos": [], "adjuntos": [{"titulo": title, "url": url}],
        })
    if not rows:
        raise ValueError("El mirall municipal del BOP no té cap edicte parsejable")
    return rows


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.active: tuple[str, list[str]] | None = None
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            href = dict(attrs).get("href") or ""
            self.active = (href, [])

    def handle_data(self, data: str) -> None:
        if self.active:
            self.active[1].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self.active:
            href, text = self.active
            self.links.append((" ".join(" ".join(text).split()), href))
            self.active = None


def parse_poum_page(source_html: str) -> list[dict[str, Any]]:
    parser = _Links()
    parser.feed(source_html)
    documents: dict[str, dict[str, str]] = {}
    for title, href in parser.links:
        low = title.lower()
        if not title or not href.lower().split("?", 1)[0].endswith(".pdf") or not any(term in low for term in ("poum", "planejament", "plànol", "memòria", "programa de participació", "document inicial", "certificat", "comissió")):
            continue
        url = urllib.parse.urljoin(POUM, href)
        if not url.startswith("https://mont-ras.cat/"):
            continue
        documents.setdefault(url, {"titulo": title, "url": url})
    if not documents:
        raise ValueError("El espacio municipal del POUM ya no expone documentos verificables")
    key = "mont-ras-poum-" + hashlib.sha256(POUM.encode()).hexdigest()[:16]
    return [{
        "id": key, "municipio": "Mont-ras", "codigo_ine": INE,
        "titulo": "Pla d'Ordenació Urbana Municipal (POUM) de Mont-ras",
        "tipo": "planeamiento urbanístico", "fase": "redacción (documentación de avance publicada)",
        "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
        "url": POUM, "url_documento": None, "documentos": list(documents.values()),
        "source": "ayuntamiento", "origen": "planejament_municipal",
        "publication_ready": False,
        "geometry_status": "El feed municipal no proporciona geometría verificable",
        "lat": None, "lon": None, "geometry": None,
    }]


class MontRasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://mont-ras.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        body = _request(POUM).decode("utf-8", "replace")
        rows = parse_poum_page(body)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": POUM, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
