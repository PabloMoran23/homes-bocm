"""Read Buñuel's official Sedipualba notice board and its public archive."""
from __future__ import annotations

import json
import re
import struct
import time
from datetime import date
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from zipfile import BadZipFile, ZipFile

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sedeelectronica.bunuel.es/tablondeanuncios/default.aspx"
ARCHIVE_URL = BOARD_URL + "?pub=false"
HOST = "sedeelectronica.bunuel.es"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4})")
NOTICE_ID = re.compile(r"(?:^|&)id=(\d+)(?:&|$)")
MAX_PAGES_PER_LIST = 200
PLANNING_DATASET_URL = "https://idena.navarra.es/descargas/INFOTU_Pol_PlanUrbMun.zip"


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def parse_list_page(page: str, page_url: str, *, archive: bool = False) -> list[dict[str, Any]]:
    """Parse all notice rows on one official board page, with no topic filter."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.gridview")
    if table is None:
        raise ValueError(f"Expected municipal notice list at {page_url}")
    records: list[dict[str, Any]] = []
    for row in table.select("tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        href = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(href)
        match = NOTICE_ID.search(parsed.query)
        if parsed.hostname != HOST or not match:
            continue
        cells = row.find_all("td")
        title = " ".join((cells[-1].get_text(" ", strip=True) if cells else "").split())
        date_text = " ".join((cells[-2].get_text(" ", strip=True) if len(cells) > 1 else "").split())
        dates = DATE_RANGE.search(date_text)
        start = end = None
        if dates:
            start = _iso(*dates.group(1, 2, 3))
            end = _iso(*dates.group(4, 5, 6))
        if not title:
            title = (link.get("title") or link.get("img", {}).get("alt", "")).strip()
        if not title:
            continue
        notice_id = match.group(1)
        records.append({
            "id": f"bunuel-sedipualba-{notice_id}",
            "fuente": "sedipualba",
            "documento_id": notice_id,
            "titulo": title,
            "url": href,
            "source_url": href,
            "fecha_exposicion_desde": start,
            "fecha_exposicion_hasta": end,
            "estado_tablero": "retirado" if archive else "publicado",
            "board_url": page_url,
        })
    return records


def _page_options(page: str) -> list[str]:
    soup = BeautifulSoup(page, "html.parser")
    control = soup.select_one(f'select[name="{PAGE_SELECT}"]')
    return [option.get("value", "") for option in control.select("option")] if control else []


def _post_page(session: requests.Session, url: str, page: str, page_value: str, timeout: float) -> str:
    soup = BeautifulSoup(page, "html.parser")
    form = soup.select_one('form#aspnetForm')
    if form is None:
        raise ValueError("Board page did not expose its public pagination form")
    data: dict[str, str] = {}
    for field in form.select("input[name]"):
        if field.get("type", "").lower() in {"submit", "image", "button"}:
            continue
        data[field["name"]] = field.get("value", "")
    for field in form.select("select[name]"):
        selected = field.select_one("option[selected]") or field.select_one("option")
        if selected:
            data[field["name"]] = selected.get("value", "")
    data[PAGE_SELECT] = page_value
    data["__EVENTTARGET"] = PAGE_SELECT
    data["__EVENTARGUMENT"] = ""
    response = session.post(
        url,
        data=data,
        headers={"Referer": url, "Origin": f"https://{HOST}"},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.text


def _save_evidence(directory: Path | None, name: str, body: str) -> None:
    if directory is None:
        return
    directory.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", name)
    (directory / safe_name).write_text(body, encoding="utf-8")


def _detail_fields(page: str, notice: dict[str, Any], page_url: str) -> None:
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one(".contenido-conmenu-derecha") or soup
    text = " ".join(main.get_text(" ", strip=True).split())
    date_match = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2})/(\d{1,2})/(\d{4})", text, re.I)
    if date_match and not notice.get("fecha_exposicion_desde"):
        notice["fecha_exposicion_desde"] = _iso(*date_match.groups())
    seal = re.search(r"Sello de tiempo\s+(\d{1,2})/(\d{1,2})/(\d{4})\s+(\d{1,2}:\d{2})", text, re.I)
    if seal:
        seal_date = _iso(*seal.group(1, 2, 3))
        notice["sello_tiempo"] = f"{seal_date}T{seal.group(4)}:00" if seal_date else None
    docs: list[dict[str, str]] = []
    seen: set[str] = set()
    for link in main.select('a[href*="documento.aspx"]'):
        target = urljoin(page_url, link.get("href", ""))
        if urlparse(target).hostname != HOST or target in seen:
            continue
        seen.add(target)
        label = " ".join(link.get_text(" ", strip=True).split())
        if not label:
            container = link.find_parent(class_=re.compile("adjunto"))
            label = " ".join(container.get_text(" ", strip=True).split()) if container else ""
        docs.append({"titulo": label or notice["titulo"], "url": target})
    if docs:
        notice["adjuntos"] = docs
    code = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    if code:
        notice["documento_id"] = code.group(1)


def parse_dbf(dbf: bytes) -> list[dict[str, str]]:
    """Read the character/numeric DBF fields needed from Navarra's inventory."""
    if len(dbf) < 33:
        raise ValueError("Planning DBF is truncated")
    count = struct.unpack("<I", dbf[4:8])[0]
    header_len = struct.unpack("<H", dbf[8:10])[0]
    record_len = struct.unpack("<H", dbf[10:12])[0]
    if header_len < 33 or record_len < 2 or header_len > len(dbf):
        raise ValueError("Planning DBF has invalid dimensions")
    fields: list[tuple[str, int]] = []
    offset = 32
    while offset < header_len and dbf[offset] != 0x0D:
        descriptor = dbf[offset:offset + 32]
        if len(descriptor) != 32:
            raise ValueError("Planning DBF field descriptor is truncated")
        name = descriptor[:11].split(b"\0", 1)[0].decode("ascii", errors="strict")
        fields.append((name, descriptor[16]))
        offset += 32
    if not fields or sum(length for _, length in fields) + 1 > record_len:
        raise ValueError("Planning DBF has no usable fields")
    rows: list[dict[str, str]] = []
    offset = header_len
    for _ in range(count):
        record = dbf[offset:offset + record_len]
        if len(record) != record_len:
            raise ValueError("Planning DBF record is truncated")
        offset += record_len
        if record[:1] == b"*":
            continue
        cursor = 1
        row: dict[str, str] = {}
        for name, length in fields:
            row[name] = record[cursor:cursor + length].decode("cp1252").strip()
            cursor += length
        rows.append(row)
    return rows


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return {"status": "ok", "rows": len(rows)}


class BunuelAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture active and retired notices from the same official municipal board."""

    def _read_list(self, session: requests.Session, url: str, *, archive: bool,
                   evidence_dir: Path | None, timeout: float) -> tuple[list[dict[str, Any]], int, bool, list[str]]:
        response = session.get(url, timeout=timeout)
        response.raise_for_status()
        page = response.text
        values = _page_options(page)
        pending = list(values) if values else [None]
        seen_pages: set[tuple[str, ...]] = set()
        rows: dict[str, dict[str, Any]] = {}
        visited: list[str] = []
        truncated = False
        for index, value in enumerate(pending[:MAX_PAGES_PER_LIST]):
            if index:
                try:
                    page = _post_page(session, url, page, str(value), timeout)
                except (requests.RequestException, ValueError):
                    truncated = True
                    break
            visited.append(url)
            _save_evidence(evidence_dir, f"{'retired' if archive else 'active'}_page_{index + 1:03}.html", page)
            parsed = parse_list_page(page, url, archive=archive)
            signature = tuple(record["id"] for record in parsed)
            if not parsed:
                text = " ".join(BeautifulSoup(page, "html.parser").get_text(" ", strip=True).lower().split())
                empty_confirmed = any(message in text for message in (
                    "no se han encontrado anuncios", "no se han encontrado elementos",
                    "no hay anuncios publicados", "no hay anuncios retirados",
                ))
                if empty_confirmed and index == 0 and len(pending) == 1:
                    break
                truncated = True
                break
            if signature in seen_pages:
                truncated = True
                break
            seen_pages.add(signature)
            for record in parsed:
                rows.setdefault(record["id"], record)
        if len(pending) > MAX_PAGES_PER_LIST:
            truncated = True
        # A missing table/empty response is not evidence that the official list is empty.
        return list(rows.values()), len(visited), truncated, visited

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST or not board_url.startswith("https://"):
            raise ValueError("Buñuel board URL must be the official HTTPS sede host")
        timeout = float(self.config.get("timeout_s", 35))
        delay = float(self.config.get("request_delay_s", 0.1))
        evidence_value = self.config.get("evidence_dir")
        evidence_dir = Path(str(evidence_value)) if evidence_value else None
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-bunuel/1.0 (public notice capture)"})
        records: dict[str, dict[str, Any]] = {}
        pages_visited: list[str] = []
        truncated = False
        page_count = 0
        for url, archive in ((board_url, False), (ARCHIVE_URL, True)):
            if delay:
                time.sleep(delay)
            found, count, failed, pages = self._read_list(
                session, url, archive=archive, evidence_dir=evidence_dir, timeout=timeout,
            )
            page_count += count
            pages_visited.extend(pages)
            truncated = truncated or failed
            for record in found:
                records.setdefault(record["id"], record)
        # Fetch each public detail page for its attachment links and the explicit
        # publication date, retaining list metadata if a detail page is unavailable.
        detail_failures: list[str] = []
        for index, record in enumerate(records.values()):
            if delay:
                time.sleep(delay)
            try:
                response = session.get(record["url"], timeout=timeout)
                response.raise_for_status()
                _detail_fields(response.text, record, record["url"])
                _save_evidence(evidence_dir, f"notice_{record['documento_id']}.html", response.text)
            except (requests.RequestException, ValueError):
                detail_failures.append(record["url"])
                truncated = True
        if evidence_dir:
            summary = {
                "board_url": board_url,
                "archive_url": ARCHIVE_URL,
                "pages_visited": pages_visited,
                "list_pages": page_count,
                "details_visited": len(records) - len(detail_failures),
                "detail_failures": detail_failures,
                "notices": len(records),
                "truncated": truncated,
            }
            _save_evidence(evidence_dir, "capture_summary.json", json.dumps(summary, ensure_ascii=False, indent=2))
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=page_count, truncated=truncated)

    # Buñuel has no verified public grant/licence feed.
    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "skipped", "rows": 0, "reason": "No verified automated planning or licence feed"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_DATASET_URL, timeout=float(self.config.get("timeout_s", 60)))
        response.raise_for_status()
        try:
            with ZipFile(BytesIO(response.content)) as archive:
                dbf_name = next((name for name in archive.namelist() if name.lower().endswith(".dbf")), None)
                if not dbf_name:
                    raise ValueError("IDENA planning archive has no DBF table")
                records = parse_dbf(archive.read(dbf_name))
        except BadZipFile as exc:
            raise ValueError("IDENA planning inventory is not a valid ZIP") from exc
        municipality = self.config.get("municipality_name", "Buñuel").strip().casefold()
        matches = [row for row in records if row.get("MUNICIPIO", "").strip().casefold() == municipality
                   and "plan" in row.get("INSTRUMENT", "").casefold()]
        if not matches:
            raise ValueError("IDENA inventory no longer exposes Buñuel's current planning instrument")
        rows = []
        for record in matches:
            feature = record.get("FEATURE", "").strip()
            siun_url = record.get("URLSIUN", "").strip()
            bon_url = record.get("URLBON", "").strip()
            if not feature or not siun_url.startswith("https://"):
                raise ValueError("IDENA planning record lacks its stable feature or SIUN URL")
            if bon_url and urlparse(bon_url).scheme not in {"http", "https"}:
                raise ValueError("IDENA planning record has an invalid BON URL")
            rows.append({
                "id": f"bunuel-plan-idena-{feature}",
                "municipio": "Buñuel",
                "codigo_ine": "31057",
                "titulo": "Plan Municipal vigente de Buñuel",
                "tipo": "planeamiento_vigente",
                "fecha": None,
                "fecha_publicacion": None,
                "url": siun_url,
                "url_fuente": PLANNING_DATASET_URL,
                "url_publicacion": bon_url or None,
                "source": "navarra_idena",
                "origen": "inventario_planeamiento_urbanistico_vigente",
                "instrumento": record.get("INSTRUMENT", "").strip(),
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El inventario cartográfico no vincula geometría de proyecto",
            })
        return {**_write_rows(out_jsonl, rows), "source_url": PLANNING_DATASET_URL,
                "coverage": "current_municipal_plan_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
