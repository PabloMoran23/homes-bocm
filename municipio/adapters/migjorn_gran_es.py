"""Read the public notice lists exposed by the Es Migjorn Gran council."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult
from municipio.http import fetch_text

BOARD_URL = "https://www.ajmigjorngran.org/es/Tablon_de_anuncios/3146"
PLANNING_URL = "https://muib.caib.es/mapurbibfront/normativa_triar_pla.jsp?municipi=es%20Migjorn%20Gran"
MIRROR_URL = "https://www.carpetaciutadana.org/esmigjorn/Tauler/EdictesX.aspx?IDIOMA=2"
EMPLOYMENT_PUBLIC_URL = "https://www.ajmigjorngran.org/ca/ocupacio/4328"
EMPLOYMENT_TEMPORARY_URL = "https://www.ajmigjorngran.org/ca/feina/4358"
_DATE = re.compile(r"(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?!\d)")
_ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
_NEXT = {"siguiente", "següent", "next", "més", "mes", "older", "anteriores"}


def _clean(value: str) -> str:
    return " ".join(value.split())


def _iso_dates(value: str) -> list[str]:
    found: list[str] = []
    for day, month, year in _DATE.findall(value):
        try:
            found.append(date(int(year), int(month), int(day)).isoformat())
        except ValueError:
            continue
    for year, month, day in _ISO_DATE.findall(value):
        try:
            found.append(date(int(year), int(month), int(day)).isoformat())
        except ValueError:
            continue
    return found


def _section_for(table: Any) -> str:
    """Return the closest official page heading for this list."""
    node = table
    for _ in range(12):
        node = node.find_previous(["h1", "h2", "h3", "h4", "strong", "b"])
        if node is None:
            break
        label = _clean(node.get_text(" ", strip=True))
        if label:
            return label.rstrip(":")
    return "Tauler d'anuncis"


def _is_notice_list(section: str, table: Any) -> bool:
    label = section.casefold()
    # The page also embeds a tax-payment calendar, which is not an announcement
    # list. Procurement requests are published on this official municipal
    # page, so retain them; the external state procurement profile is separate.
    if "períodes de pagament" in label or "periodos de pago" in label:
        return False
    headers = " ".join(_clean(c.get_text(" ", strip=True)).casefold() for c in table.find_all("th"))
    return bool(table.find_all("tr")) and ("ofert" in label or "informació" in label or "informacion" in label
                                             or "tauler" in label or "tablon" in label or "contract" in label or not headers)


def _table_records(page: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for table in soup.find_all("table"):
        section = _section_for(table)
        if not _is_notice_list(section, table):
            continue
        rows = table.find_all("tr")
        if not rows:
            continue
        headers = [_clean(cell.get_text(" ", strip=True)) for cell in rows[0].find_all(["th", "td"])]
        # Header-only tables are not notice lists.
        for row in rows[1:]:
            cells = row.find_all(["td", "th"], recursive=False)
            if not cells:
                continue
            title = _clean(cells[0].get_text(" ", strip=True))
            if not title:
                continue
            cell_values: dict[str, str] = {}
            attachments: list[dict[str, str]] = []
            for index, cell in enumerate(cells):
                key = headers[index] if index < len(headers) and headers[index] else f"columna_{index + 1}"
                val = _clean(cell.get_text(" ", strip=True))
                if val:
                    cell_values[key] = val
                for anchor in cell.find_all("a", href=True):
                    label = _clean(anchor.get_text(" ", strip=True)) or "Documento"
                    target = urljoin(page_url, anchor["href"])
                    if urlparse(target).scheme not in {"http", "https"}:
                        continue
                    attachments.append({
                        "titulo": label,
                        "url": quote(target, safe=":/?#[]@!$&'()*+,;=%"),
                    })
            text = " ".join(cell_values.values())
            dates = _iso_dates(text)
            date_publication = None
            date_end = None
            for header, value in cell_values.items():
                h = header.casefold()
                parsed = _iso_dates(value)
                if not parsed:
                    continue
                if any(term in h for term in ("termini", "plazo", "fi ", "final", "límit", "limit", "darrer")):
                    date_end = parsed[-1]
                elif any(term in h for term in ("public", "inicio", "date")):
                    date_publication = parsed[0]
            if date_publication is None and dates and "tauler" in section.casefold():
                # The first board table labels its publication date as the
                # gazette publication date; this is explicitly documented.
                date_publication = dates[0]
            urls = [attachment["url"] for attachment in attachments]
            identity = "|".join([urlparse(page_url).netloc, title, *urls, *dates])
            record: dict[str, Any] = {
                "id": "migjorn-gran-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
                "fuente": "ajmigjorngran.org",
                "sede": urlparse(page_url).netloc,
                "url": page_url,
                "titulo": title,
                "categoria": section,
                "adjuntos": attachments,
                "celdas": cell_values,
            }
            if date_publication:
                record["fecha_publicacion"] = date_publication
            if date_end:
                record["fecha_fin"] = date_end
            # Keep source terms exactly as exposed; no category inference.
            records.append(record)
    return records


def _next_page(page: str, page_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    for anchor in soup.find_all("a", href=True):
        rel = anchor.get("rel") or []
        label = _clean(anchor.get_text(" ", strip=True)).casefold()
        title = _clean(anchor.get("title", "")).casefold()
        if "next" in rel or label in _NEXT or title in _NEXT:
            candidate = urljoin(page_url, anchor["href"])
            if urlparse(candidate).netloc == urlparse(page_url).netloc and candidate != page_url:
                return candidate
    return None


def _planning_records(page: str) -> list[dict[str, Any]]:
    """Parse the Govern's MUIB inventory (the page defaults to current plans)."""
    soup = BeautifulSoup(page, "html.parser")
    form = soup.find("form", id="normativa_triar_pla")
    if form is None or "Planejaments del municipi" not in soup.get_text(" ", strip=True):
        raise ValueError("MUIB did not return the Es Migjorn Gran planning inventory")
    records: list[dict[str, Any]] = []
    for select in form.find_all("select"):
        label = select.find_previous("label")
        label_text = _clean(label.get_text(" ", strip=True)) if label else ""
        match = re.search(r"instruments de tipus:\s*(.+)", label_text, re.I)
        category = match.group(1).strip() if match else _clean(select.get("name", "").removeprefix("comboPla_"))
        for option in select.find_all("option"):
            title = _clean(option.get_text(" ", strip=True))
            if not title or "tria un dels instruments" in title.casefold():
                continue
            key = hashlib.sha256(f"{category}|{title}".encode("utf-8")).hexdigest()[:20]
            records.append({
                "id": f"migjorn-gran-proy-{key}",
                "municipio": "Es Migjorn Gran",
                "codigo_ine": "07902",
                "titulo": title,
                "tipo": category,
                "fase": None,
                "fecha": None,
                "fecha_publicacion": None,
                "url": PLANNING_URL,
                "source": "ayuntamiento",
                "origen": "MUIB_instruments_vigents",
                "geometry": None,
                "lat": None,
                "lon": None,
                "publication_ready": False,
                "geometry_status": "El inventario MUIB no vincula geometría a estos registros",
            })
    if not records:
        raise ValueError("MUIB returned no current planning instruments")
    return records


class MigjornGranAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal website reader; official Menorca mirror is attempted as a union."""

    MAX_PAGES = 60

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self._fetch: Callable[[urllib.request.Request], str] = self.config.get("fetch") or self._fetch_text

    @staticmethod
    def _fetch_text(request: urllib.request.Request) -> str:
        return fetch_text(request, timeout=30, attempts=1)

    def read_anuncios(self, board_url: str) -> BoardResult:
        start = board_url or BOARD_URL
        queue = [start, EMPLOYMENT_PUBLIC_URL, EMPLOYMENT_TEMPORARY_URL]
        visited: set[str] = set()
        successful_pages = 0
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        while queue and len(visited) < self.MAX_PAGES:
            url = queue.pop(0)
            if url in visited:
                truncated = True
                continue
            visited.add(url)
            try:
                page = self._fetch(urllib.request.Request(url, headers={"User-Agent": "homes-municipio-migjorn-gran/1.0"}))
            except Exception:
                truncated = True
                continue
            successful_pages += 1
            rows = _table_records(page, url)
            for row in rows:
                records.setdefault(row["id"], row)
            next_url = _next_page(page, url)
            if next_url:
                if next_url in visited or next_url in queue:
                    truncated = True
                else:
                    queue.append(next_url)

        if queue:
            truncated = True

        # The Consell Insular de Menorca Carpeta Ciutadana is a dedicated
        # official e-notice mirror. Its listing has been seen to redirect to
        # itself for anonymous HTTP clients, so do not hide that coverage gap.
        # Attempt it in every read; a successful response contributes its rows.
        try:
            visited.add(MIRROR_URL)
            mirror = self._fetch(urllib.request.Request(MIRROR_URL, headers={"User-Agent": "Mozilla/5.0"}))
            successful_pages += 1
            for row in _table_records(mirror, MIRROR_URL):
                row["fuente"] = "carpetaciutadana.org"
                row["sede"] = "carpetaciutadana.org"
                records.setdefault(row["id"], row)
            # Follow visible next-page links if present.
            next_url = _next_page(mirror, MIRROR_URL)
            mirror_pages = 1
            while next_url and mirror_pages < self.MAX_PAGES:
                if next_url in visited:
                    truncated = True
                    break
                visited.add(next_url)
                mirror = self._fetch(urllib.request.Request(next_url, headers={"User-Agent": "Mozilla/5.0"}))
                successful_pages += 1
                for row in _table_records(mirror, next_url):
                    row["fuente"] = "carpetaciutadana.org"
                    row["sede"] = "carpetaciutadana.org"
                    records.setdefault(row["id"], row)
                next_url = _next_page(mirror, next_url)
                mirror_pages += 1
            if next_url:
                truncated = True
        except Exception:
            truncated = True

        return BoardResult(board_url=start, anuncios=list(records.values()), clicks=max(0, successful_pages - 1), truncated=truncated)

    # This municipality has no validated planning-project feed. Keep the
    # standard adapter surface while the manifest disables projects/licences.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un inventario público de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un inventario público de licencias")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        page = self._fetch(urllib.request.Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-migjorn-gran/1.0"}))
        records = _planning_records(page)
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"status": "ok", "rows": len(records), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text(json.dumps({"source": PLANNING_URL, "rows": result["rows"]}, ensure_ascii=False, indent=2), encoding="utf-8")
        return result
