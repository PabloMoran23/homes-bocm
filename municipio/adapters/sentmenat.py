"""Sentmenat public notice boards and dedicated planning publication index."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from xml.etree import ElementTree
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

HOME_URL = "https://sentmenat.eadministracio.cat/"
ARCHIVE_URL = "https://tauler.seu-e.cat/inici?idEns=826710007"
ARCHIVE_API = "https://tauler.seu-e.cat/api"
ARCHIVE_ENS = "826710007"
PLANNING_URL = "https://cido.diba.cat/estatuts/7831908/planejament-urbanistic-ajuntament-de-sentmenat"
UA = "homes-municipio-sentmenat/1.0"
PAGE_SIZE = 25


def _iso_dmy(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _save_evidence(directory: Path | None, name: str, content: bytes | str) -> None:
    if directory is None:
        return
    directory.mkdir(parents=True, exist_ok=True)
    data = content.encode("utf-8") if isinstance(content, str) else content
    (directory / name).write_bytes(data)


def parse_archive_record(record: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one unfiltered AOC e-Tauler record, retaining its original classes."""
    eid = str(record.get("id_edicte") or "").strip()
    if not eid:
        raise ValueError("e-Tauler record has no id_edicte")
    detail = detail or {}
    classifications = detail.get("classificacions") or record.get("classificacions") or []
    categories = [
        {k: item.get(k) for k in ("concepte", "categoria", "subcategoria", "tipus") if item.get(k) is not None}
        for item in classifications if isinstance(item, dict)
    ]
    docs = []
    for group in (detail.get("documents") or [], detail.get("adjunts") or [], detail.get("referencies") or []):
        for item in group:
            if not isinstance(item, dict):
                continue
            doc_id = item.get("uuidEdicte") or item.get("uuid") or item.get("id")
            if doc_id:
                docs.append({"url": f"{ARCHIVE_API}/documents/{doc_id}/info?ens={ARCHIVE_ENS}",
                             "id": str(doc_id), "tipo": "documento"})
            diligencia = item.get("uuidDiligencia")
            if diligencia:
                docs.append({"url": f"{ARCHIVE_API}/documents/{diligencia}/info?ens={ARCHIVE_ENS}",
                             "id": str(diligencia), "tipo": "diligencia"})
            ref_url = item.get("url")
            if ref_url:
                docs.append({"url": str(ref_url), "titulo": item.get("descripcio") or item.get("descripcion")})
    unique_docs = {d["url"]: d for d in docs}
    return {
        "id": f"sentmenat-etauler-{eid}",
        "fuente_original": "aoc_etauler_archivo",
        "documento_id": eid,
        "url": f"https://tauler.seu-e.cat/detall?idEns={ARCHIVE_ENS}&idEdicte={eid}",
        "titulo": record.get("titol") or detail.get("titol") or "",
        "descripcion": record.get("descripcio") or detail.get("descripcio"),
        "fecha_publicacion": _iso_dmy(record.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso_dmy(record.get("data_retirada") or detail.get("data_retirada")),
        "categoria": categories,
        "procedimiento": None,
        "estado_original": record.get("tags") or detail.get("tags") or [],
        "adjuntos": list(unique_docs.values()),
        "raw": {"classificacions": classifications, "tags": record.get("tags") or detail.get("tags") or []},
    }


def fetch_archive_records(
    *,
    session: Any,
    evidence_dir: Path | None = None,
    page_size: int = PAGE_SIZE,
    detail_limit: int | None = None,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every page of the public, unfiltered AOC archive (state 0 = all)."""
    headers = {"User-Agent": UA, "Origin": "https://tauler.seu-e.cat",
               "Referer": ARCHIVE_URL, "Accept": "application/json"}
    all_records: list[dict[str, Any]] = []
    details: dict[str, dict[str, Any]] = {}
    page = 0
    total: int | None = None
    truncated = False
    while True:
        params = {"page": page, "size": page_size, "sort": "dataPublicacioEfectiva,desc",
                 "ens": ARCHIVE_ENS, "locale": "ca"}
        response = session.post(f"{ARCHIVE_API}/edictes?{urlencode(params)}",
                                json={"conceptes": [], "cerca": "", "destacat": None, "state": "0"},
                                headers=headers, timeout=45)
        response.raise_for_status()
        body = response.content
        _save_evidence(evidence_dir, f"etauler-page-{page:03d}.json", body)
        payload = response.json()
        records = payload.get("edictes")
        if not isinstance(records, list):
            truncated = True
            break
        try:
            total = int(payload.get("totalEdictes"))
        except (TypeError, ValueError):
            total = None
        if not records:
            if total is not None and len(all_records) < total:
                truncated = True
            break
        all_records.extend(records)
        if total is not None and len(all_records) >= total:
            break
        if len(records) < page_size:
            if total is None or len(all_records) < total:
                truncated = True
            break
        page += 1
        if page > 10000:
            truncated = True
            break

    if total is not None and len(all_records) != total:
        truncated = True
    if detail_limit is not None:
        records_for_details = all_records[:detail_limit]
        if len(records_for_details) < len(all_records):
            truncated = True
    else:
        records_for_details = all_records
    def get_detail(record: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
        eid = str(record.get("id_edicte") or "")
        if not eid:
            return eid, None
        try:
            response = session.get(f"{ARCHIVE_API}/edictes/{eid}?ens={ARCHIVE_ENS}&locale=ca",
                                   headers=headers, timeout=45)
            response.raise_for_status()
            _save_evidence(evidence_dir, f"etauler-detail-{eid}.json", response.content)
            return eid, response.json()
        except Exception:
            return eid, None

    with ThreadPoolExecutor(max_workers=8) as pool:
        detail_results = list(pool.map(get_detail, records_for_details))
    details = dict(detail_results)
    if any(not details.get(str(record.get("id_edicte") or "")) for record in records_for_details):
        truncated = True
    rows = [parse_archive_record(record, details.get(str(record.get("id_edicte") or "")))
            for record in records_for_details]
    # In the unlikely event detail fetching was intentionally bounded, retain list results.
    for record in all_records[len(records_for_details):]:
        rows.append(parse_archive_record(record))
    return rows, (page + 1 if all_records else 0), truncated


def _exposure_entries(html: str) -> list[tuple[str, str, str, int]]:
    soup = BeautifulSoup(html, "html.parser")
    found = []
    for anchor in soup.select("tr td.class_name a.gIconLink.exp[onclick]"):
        title = anchor.get_text(" ", strip=True)
        extra = anchor.select_one(".linkExtraInfo")
        attachment_count = 0
        if extra:
            extra_text = extra.get_text(" ", strip=True)
            title = title.replace(extra_text, "").strip()
            count = re.search(r"\(\s*(\d+)\s*\)", extra_text)
            attachment_count = int(count.group(1)) if count else 0
        match = re.search(r"Expedient\s+([^\s]+)", title, re.I)
        expediente = match.group(1).strip("-–") if match else ""
        click = re.search(r"wicketAjaxGet\(\s*['\"]([^'\"]+)", anchor.get("onclick", ""), re.I)
        if click and title:
            found.append((title, expediente, click.group(1), attachment_count))
    return found


def fetch_public_exposures(session: Any, evidence_dir: Path | None = None) -> tuple[list[dict[str, Any]], int, bool]:
    """Capture the separate public transparency list and every listed exposure page."""
    headers = {"User-Agent": UA}
    root = "https://sentmenat.eadministracio.cat/"
    home = session.get(urljoin(root, "transparency"), headers=headers, timeout=45)
    home.raise_for_status()
    _save_evidence(evidence_dir, "transparency-index.html", home.content)
    category = next((a for a in BeautifulSoup(home.text, "html.parser").select("a[onclick]")
                     if "expedients en exposició pública" in a.get_text(" ", strip=True).lower()), None)
    link = re.search(r"wicketAjaxGet\(\s*['\"]([^'\"]+)", category.get("onclick", ""), re.I) if category else None
    if not link:
        return [], 0, True

    def wicket(current_url: str, relative: str, base: str) -> Any:
        return session.get(urljoin(current_url, relative), headers={**headers, "Wicket-Ajax": "true",
                           "Wicket-Ajax-BaseURL": base, "Accept": "text/xml"}, timeout=45)

    category_click = wicket(home.url, link.group(1), "transparency")
    if category_click.status_code != 200 or not category_click.headers.get("Ajax-Location"):
        return [], 1, True
    list_url = urljoin(root, category_click.headers["Ajax-Location"])
    page_response = session.get(list_url, headers=headers, timeout=45)
    page_response.raise_for_status()
    page_html = page_response.text
    _save_evidence(evidence_dir, "transparency-list-000.html", page_response.content)
    all_entries: list[tuple[str, str, str]] = _exposure_entries(page_html)
    listed_files = sum(entry[3] for entry in all_entries)
    pages = 1
    seen_rows = {(title, expediente) for title, expediente, _, _ in all_entries}
    truncated = False
    while True:
        soup = BeautifulSoup(page_html, "html.parser")
        more = soup.select_one("div.more_results button[onclick]")
        click_match = re.search(r"wicketAjaxGet\(\s*['\"]([^'\"]+)", more.get("onclick", ""), re.I) if more else None
        if not click_match:
            break
        next_click = click_match.group(1)
        if pages >= 100:
            truncated = True
            break
        response = wicket(page_response.url, next_click, "transparency")
        if response.status_code != 200 or "<ajax-response" not in response.text:
            truncated = True
            break
        _save_evidence(evidence_dir, f"transparency-page-{pages:03d}.xml", response.content)
        try:
            xml = ElementTree.fromstring(response.text)
        except ElementTree.ParseError:
            truncated = True
            break
        components = [node.text for node in xml.findall("component") if node.text]
        row_html = [fragment for fragment in components if re.search(r"<tr\b", fragment, re.I)]
        pager_html = next((fragment for fragment in components if "more_results" in fragment), None)
        if not row_html:
            truncated = True
            break
        new_entries = [entry for fragment in row_html for entry in _exposure_entries(fragment)
                       if (entry[0], entry[1]) not in seen_rows]
        if not new_entries:
            truncated = True
            break
        all_entries.extend(new_entries)
        seen_rows.update((title, expediente) for title, expediente, _, _ in new_entries)
        listed_files += sum(entry[3] for entry in new_entries)
        page_html = "<html><body>" + "".join(row_html) + (pager_html or "") + "</body></html>"
        pages += 1

    # A row's Wicket click navigates to its public, stable transparency page.
    results: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for title, expediente, click, _ in all_entries:
        response = wicket(page_response.url, click, "transparency")
        target = response.headers.get("Ajax-Location")
        if response.status_code != 200 or not target:
            truncated = True
            continue
        detail_url = urljoin(root, target)
        key_match = re.search(r"/transparency/([0-9a-f-]{36})/?$", urlparse(detail_url).path, re.I)
        if not key_match:
            truncated = True
            continue
        identity = key_match.group(1).lower()
        if identity in seen_ids:
            continue
        seen_ids.add(identity)
        detail_page = session.get(detail_url, headers=headers, timeout=45)
        if detail_page.status_code != 200:
            truncated = True
            continue
        _save_evidence(evidence_dir, f"transparency-detail-{identity}.html", detail_page.content)
        detail_soup = BeautifulSoup(detail_page.text, "html.parser")
        attachments = [{"titulo": a.get_text(" ", strip=True), "url": urljoin(detail_page.url, a["href"])}
                       for a in detail_soup.select('a[href*="/preview-document/"]')]
        groups = []
        nested = [a for a in detail_soup.select("a.gIconLink.exp[onclick]")]
        for group_anchor in nested:
            group_title = group_anchor.get_text(" ", strip=True)
            group_click = re.search(r"wicketAjaxGet\(\s*['\"]([^'\"]+)", group_anchor.get("onclick", ""), re.I)
            if not group_click:
                truncated = True
                continue
            group_response = wicket(detail_page.url, group_click.group(1),
                                    "transparency/" + identity)
            group_target = group_response.headers.get("Ajax-Location")
            if group_response.status_code != 200 or not group_target:
                truncated = True
                continue
            group_url = urljoin(root, group_target)
            group_match = re.search(r"/transparency/([0-9a-f-]{36})/?$", urlparse(group_url).path, re.I)
            if not group_match:
                truncated = True
                continue
            group_id = group_match.group(1).lower()
            group_page = session.get(group_url, headers=headers, timeout=45)
            if group_page.status_code != 200:
                truncated = True
                continue
            _save_evidence(evidence_dir, f"transparency-group-{group_id}.html", group_page.content)
            group_soup = BeautifulSoup(group_page.text, "html.parser")
            groups.append({"titulo": group_title, "url": group_page.url})
            attachments.extend({"titulo": a.get_text(" ", strip=True), "url": urljoin(group_page.url, a["href"]),
                                "grupo": group_title}
                               for a in group_soup.select('a[href*="/preview-document/"]'))
        body_text = detail_soup.get_text(" ", strip=True)
        results.append({
            "id": f"sentmenat-exposicion-{identity}", "fuente_original": "transparencia_exposicion_publica",
            "documento_id": identity, "url": detail_page.url, "titulo": title,
            "descripcion": None, "fecha_publicacion": None, "fecha_fin": None,
            "expediente": expediente or None, "categoria": "Expedients en Exposició Pública",
            "procedimiento": None, "grupos": groups, "adjuntos": attachments,
            "raw": {"public_attachment_count": len(attachments), "detail_text": body_text[:4000]},
        })
    # The category counter is the source's advertised child-document count.
    count_match = re.search(r"Expedients en Exposició Pública\s*<span[^>]*>\s*\(\s*(\d+)\s*\)", home.text, re.I | re.S)
    if count_match and listed_files != int(count_match.group(1)):
        truncated = True
    return results, pages, truncated


def parse_planning_index(html: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table.adjunts")
    if table is None:
        raise ValueError("CIDO planning table not found")
    rows: dict[str, dict[str, Any]] = {}
    for tr in table.select("tr"):
        cells = tr.find_all(["td", "th"], recursive=False)
        if len(cells) < 4:
            continue
        date_text = cells[0].get_text(" ", strip=True)
        match = re.fullmatch(r"(\d{2}/\d{2}/\d{4})", date_text)
        if not match:
            continue
        proc = cells[3].get_text(" ", strip=True)
        title = cells[4].get_text(" ", strip=True) if len(cells) > 4 else ""
        links = [urljoin(source_url, a.get("href", "")) for a in tr.select("a[href]")]
        docs = [u for u in links if urlparse(u).scheme in ("http", "https")]
        if not title:
            title = proc
            proc = ""
        if not title:
            continue
        published = _iso_dmy(match.group(1))
        bulletin = cells[1].get_text(" ", strip=True)
        number = cells[2].get_text(" ", strip=True)
        identity = "|".join((published or "", bulletin, number, proc, title))
        key = "sentmenat-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16]
        rows.setdefault(key, {
            "id": key, "municipio": "Sentmenat", "codigo_ine": "08267", "titulo": title,
            "tipo": "planeamiento urbanístico", "fase": proc or None, "fecha": None,
            "fecha_publicacion": published, "url": source_url, "url_documento": docs[0] if docs else None,
            "documentos": docs, "boletin": bulletin or None, "numero_boletin": number or None,
            "source": "ayuntamiento", "origen": "archivo_planeamiento_cido",
            "publication_ready": False, "geometry_status": "No se acredita geometría en el índice de publicaciones",
        })
    if not rows:
        raise ValueError("CIDO planning index exposed no dated publications")
    return list(rows.values())


class SentmenatAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sentmenat.eadministracio.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        evidence = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        session = requests.Session()
        session.headers.update({"User-Agent": UA})
        homepage = session.get(HOME_URL, timeout=45)
        homepage.raise_for_status()
        _save_evidence(evidence, "sede-homepage.html", homepage.content)
        page_number = 0

        def capture_shared(request: Request) -> str:
            nonlocal page_number
            response = session.get(request.full_url, headers=dict(request.header_items()), timeout=45)
            response.raise_for_status()
            payload = response.text
            name = "gestiona-board.html" if page_number == 0 else f"gestiona-page-{page_number:03d}.xml"
            _save_evidence(evidence, name, payload)
            page_number += 1
            return payload

        # Always use the shared Gestiona Wicket reader for the live municipal board.
        live = read_board(board_url, delay_s=0, fetch=capture_shared, sleep=lambda _: None)
        archive, archive_pages, archive_truncated = fetch_archive_records(session=session, evidence_dir=evidence)
        exposures, exposure_pages, exposure_truncated = fetch_public_exposures(session, evidence_dir=evidence)
        records = {row["id"]: row for row in live.anuncios}
        for row in records.values():
            row["fuente_original"] = "gestiona"
        records.update({row["id"]: row for row in archive})
        records.update({row["id"]: row for row in exposures})
        return BoardResult(board_url=board_url, anuncios=list(records.values()),
                           clicks=live.clicks + max(archive_pages - 1, 0) + max(exposure_pages - 1, 0),
                           truncated=live.truncated or archive_truncated or exposure_truncated)

    def _disabled(self, out_jsonl: Path, reason: str) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register; applications are not licences")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=45, headers={"User-Agent": UA})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(PLANNING_URL).hostname:
            raise ValueError("Unexpected CIDO planning index redirect")
        rows = parse_planning_index(response.text, response.url)
        evidence = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        _save_evidence(evidence, "cido-planning-index.html", response.content)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
