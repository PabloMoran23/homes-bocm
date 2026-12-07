"""Ribadedeva notice union and official Asturias planning register reader."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.parse import urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_BOARD = "https://ribadedeva-ant.sede.e-ayuntamiento.es/informacionpublica/infopublica.action"
PLANNING_SEARCH = "https://www54.asturias.es/rpgur/action/publico/busquedaConsulta?method=listPublico"
PLANNING_BASE = "https://www54.asturias.es/rpgur"
MAX_PAGES = 30


def _date(value: str) -> str | None:
    value = " ".join((value or "").split())
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_legacy_page(content: bytes | str, page_url: str = LEGACY_BOARD) -> list[dict]:
    """Parse all municipal categories in the legacy archive's current result page."""
    soup = BeautifulSoup(content, "html.parser", from_encoding="iso-8859-15" if isinstance(content, bytes) else None)
    results = {}
    for table in soup.select("table[id^='tabla']"):
        # Category labels are the preceding section heading/anchor text.
        previous = table.find_previous(["h2", "h3", "h4", "a"])
        category = previous.get_text(" ", strip=True) if previous else ""
        for tr in table.select("tr"):
            cells = tr.find_all(["td", "th"], recursive=False)
            if len(cells) < 3 or cells[0].name == "th":
                continue
            title = cells[0].get_text(" ", strip=True)
            link = cells[0].select_one("a[href]") or tr.select_one("a[href*='infopublica_ver.action']")
            if not title or not link:
                continue
            detail_url = urljoin(page_url, link.get("href", ""))
            ident = re.search(r"[?&]id=(\d+)", detail_url)
            if not ident:
                continue
            pub = _date(cells[1].get_text(" ", strip=True))
            end = _date(cells[2].get_text(" ", strip=True))
            key = ident.group(1)
            results[key] = {
                "id": f"ribadedeva-legacy-{key}",
                "fuente": "ribadedeva_legacy_tablon",
                "sede": urlparse(page_url).netloc,
                "documento_id": key,
                "url": detail_url,
                "url_tablero": LEGACY_BOARD,
                "titulo": title,
                "fecha_publicacion": pub,
                "fecha_fin": end,
                "categoria": category or None,
            }
    return list(results.values())


def enrich_legacy(session: requests.Session, records: list[dict]) -> tuple[list[dict], bool]:
    """Fetch each exposed archive detail for its description and attachment links."""
    complete = True
    for row in records:
        try:
            response = session.get(row["url"], timeout=35)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(LEGACY_BOARD).hostname:
                raise ValueError("unexpected detail host")
            soup = BeautifulSoup(response.content, "html.parser", from_encoding="iso-8859-15")
            info = soup.select_one("table:not(#listaFicheros)")
            if info:
                row["descripcion"] = info.get_text(" ", strip=True)
            files = []
            table = soup.select_one("#listaFicheros")
            if table:
                for tr in table.select("tr"):
                    link = tr.select_one("a[href*='infopublica_descargar.action']")
                    if not link:
                        continue
                    cells = tr.find_all(["td", "th"], recursive=False)
                    label = cells[0].get_text(" ", strip=True) if cells else ""
                    href = urljoin(response.url, link["href"])
                    parsed = urlparse(href)
                    # Strip only the session token; the official document query remains.
                    path = re.sub(r";jsessionid=[^/?]+", "", parsed.path)
                    files.append({"titulo": label or link.get_text(" ", strip=True),
                                  "url": urlunparse(parsed._replace(path=path))})
            if files:
                row["adjuntos"] = files
        except Exception:
            complete = False
    return records, complete


def _rpgur_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.hostname == "www54.asturias.es" and parsed.path.startswith("/action/"):
        parsed = parsed._replace(path="/rpgur" + parsed.path)
    return urlunparse(parsed)


def parse_planning_page(content: bytes | str, page_url: str) -> tuple[list[dict], list[str], bool]:
    """Return current/active planning instruments, page links and empty-state evidence."""
    soup = BeautifulSoup(content, "html.parser", from_encoding="iso-8859-1" if isinstance(content, bytes) else None)
    table = soup.select_one("table.its")
    if table is None:
        raise ValueError("RPGUR result table missing")
    rows = []
    for tr in table.select("tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 7:
            continue
        values = [c.get_text(" ", strip=True) for c in cells]
        access = tr.select_one("a[href*='gestionConsulta']")
        if not access:
            continue
        rows.append({
            "ambito": values[1], "concejo": values[2], "clasificacion": values[3],
            "titulo": values[4], "expediente": values[5], "estado": values[6],
            "url": _rpgur_url(urljoin(page_url, access["href"])),
        })
    pages = [urljoin(page_url, a["href"]) for a in soup.select("a[href]")
             if a.get_text(" ", strip=True).lower() in {"siguiente", "último"}]
    empty = "0 registros encontrados" in soup.get_text(" ", strip=True).lower()
    return rows, pages, empty


class RibadedevaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.ribadedeva.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The current board uses the shared Gestiona reader and its cookie-bound
        # Wicket pagination. The official archive predates the current sede.
        current = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        session = requests.Session()
        response = session.get(LEGACY_BOARD, timeout=40, headers={"User-Agent": "homes-municipio-ribadedeva/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(LEGACY_BOARD).hostname:
            raise ValueError("Legacy municipal archive redirected to an unexpected host")
        old = parse_legacy_page(response.content, response.url)
        # DataTables pagination is client-side: all six municipal category tables
        # are present in this response. Require the archive's explicit board marker.
        soup = BeautifulSoup(response.content, "html.parser", from_encoding="iso-8859-15")
        if "tablón de anuncios" not in soup.get_text(" ", strip=True).lower() or not soup.select("table[id^='tabla']"):
            raise ValueError("Legacy archive did not expose municipal announcement tables")
        old, archive_complete = enrich_legacy(session, old)
        for row in old:
            row["fuente_detalle"] = row.pop("fuente")
        by_id = {row["id"]: row for row in current.anuncios}
        by_id.update({row["id"]: row for row in old})
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=current.clicks, truncated=current.truncated or not archive_complete)

    def _planning_records(self) -> list[dict]:
        session = requests.Session()
        response = session.get(PLANNING_SEARCH, timeout=40)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser", from_encoding="iso-8859-1")
        form = soup.find("form")
        if form is None or not form.select_one("select[name='idConcejo']"):
            raise ValueError("RPGUR public search form changed")
        action = urljoin(response.url, form.get("action", ""))
        data = {field.get("name"): field.get("value", "") for field in form.select("input[name]")}
        data.update({field.get("name"): "" for field in form.select("select[name]")})
        data["idConcejo"] = "55"
        data["primeraVez"] = "true"
        data["Buscar"] = "Buscar"
        response = session.post(action, data=data, timeout=40)
        response.raise_for_status()
        records = {}
        seen_pages = set()
        page_count = 0
        while response.url not in seen_pages and page_count < MAX_PAGES:
            seen_pages.add(response.url)
            page_count += 1
            page_rows, links, empty = parse_planning_page(response.content, response.url)
            for row in page_rows:
                if row["concejo"].upper() != "RIBADEDEVA" or row["estado"].lower() not in {"vigente", "tramitación", "tramitacion"}:
                    continue
                if urlparse(row["url"]).hostname != "www54.asturias.es":
                    raise ValueError("Unexpected RPGUR detail host")
                key = re.search(r"idInstrumento=(\d+)", row["url"])
                if not key:
                    raise ValueError("RPGUR row lacks a stable instrument identifier")
                records[key.group(1)] = {
                    "id": f"ribadedeva-rpgur-{key.group(1)}", "municipio": "Ribadedeva",
                    "codigo_ine": "33055", "titulo": row["titulo"],
                    "tipo": row["clasificacion"], "expediente": row["expediente"],
                    "estado": row["estado"], "url": row["url"],
                    "inventory_url": PLANNING_SEARCH, "source": "Principado de Asturias",
                    "origen": "registro_planeamiento_gestion_urbanistica",
                    "publication_ready": False, "geometry_status": "El registro consultado no aporta geometría en el listado público",
                }
            next_link = next((link for link in links if "page" in link.lower() or "p=" in link.lower()), None)
            if not next_link or empty:
                break
            next_url = _rpgur_url(next_link)
            if next_url in seen_pages:
                break
            response = session.get(next_url, timeout=40)
            response.raise_for_status()
        else:
            raise ValueError("RPGUR pagination reached its safety limit or looped")
        if page_count >= MAX_PAGES:
            raise ValueError("RPGUR pagination safety limit reached")
        if not records:
            raise ValueError("RPGUR returned no current Ribadedeva planning instruments")
        return list(records.values())

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
