"""Mansilla de las Mulas: official Castilla y León planning archive reader."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLAU_BASE = "https://servicios.jcyl.es/PlanPublica/"
MUNICIPIO_LIST_URL = urljoin(PLAU_BASE, "lmuni_plau.do?provincia=24")
INE_CODE = "24094"
USER_AGENT = "homes-municipio-mansilla-de-las-mulas/1.0"


def _iso_date(value: str) -> str | None:
    value = " ".join(value.split())
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def _only_official(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname == "servicios.jcyl.es"


def _stable_url(url: str) -> str:
    return re.sub(r";jsessionid=[^/?;]+", "", url, flags=re.I)


def parse_municipio_options(page: str) -> str:
    """Return the official archive municipality selector value for INE 24094."""
    soup = BeautifulSoup(page, "html.parser")
    form = soup.select_one("form[name='VPubDocMuniFormBean']")
    if not form:
        raise ValueError("PLAU municipality selector form not found")
    for option in form.select("select[name='municipio'] option"):
        if " ".join(option.get_text(" ", strip=True).split()).casefold() == "mansilla de las mulas":
            if option.get("value") != "094":
                raise ValueError("PLAU municipality selector did not match INE 24094")
            return option["value"]
    raise ValueError("Mansilla de las Mulas not present in the León PLAU selector")


def parse_planning_inventory(page: str, inventory_url: str = "") -> list[dict]:
    """Parse all currently listed planning documents and their official files."""
    soup = BeautifulSoup(page, "html.parser")
    title = soup.get_text(" ", strip=True)
    if "MANSILLA DE LAS MULAS" not in title.upper() or f"Código INE: {INE_CODE}" not in title:
        raise ValueError("PLAU response is not the Mansilla de las Mulas inventory")
    rows = {}
    for tr in soup.select("tr"):
        file_link = tr.select_one("a[href*='ldoc_files.do?cDocId=']")
        cells = tr.find_all("td", recursive=False)
        if not file_link or len(cells) < 5:
            continue
        match = re.search(r"[?&]cDocId=(\d+)", file_link.get("href", ""))
        if not match:
            continue
        document_id = match.group(1)
        kind = " ".join(cells[0].get_text(" ", strip=True).split())
        procedure = " ".join(cells[1].get_text(" ", strip=True).split())
        publication = _iso_date(cells[2].get_text(" ", strip=True))
        agreement = _iso_date(cells[3].get_text(" ", strip=True))
        name = " ".join(cells[4].get_text(" ", strip=True).split())
        if not name:
            continue
        listing = urljoin(PLAU_BASE, file_link["href"])
        row = {
            "id": f"plau-mansilla-{document_id}",
            "municipio": "Mansilla de las Mulas",
            "codigo_ine": INE_CODE,
            "titulo": name,
            "tipo": "planeamiento_urbanistico",
            "procedimiento": procedure or None,
            "instrumento": kind or None,
            "fecha_publicacion": publication,
            "fecha_acuerdo": agreement,
            "url": listing,
            "inventory_url": _stable_url(inventory_url),
            "source": "Junta de Castilla y León PLAU",
            "origen": "archivo_planeamiento_vigente",
            "documento_id": document_id,
            "publication_ready": True,
            "geometry_status": "unavailable",
        }
        rows[row["id"]] = row
    if not rows:
        raise ValueError("No planning documents found in the Mansilla PLAU inventory")
    return list(rows.values())


def attach_files(rows: list[dict], session: requests.Session, timeout: int = 30) -> None:
    for row in rows:
        response = session.get(row["url"], timeout=timeout)
        response.raise_for_status()
        if not _only_official(response.url):
            raise ValueError("PLAU file listing redirected outside servicios.jcyl.es")
        soup = BeautifulSoup(response.text, "html.parser")
        files = {}
        for link in soup.select("a[href*='openFichero.do?cFicheroId=']"):
            m = re.search(r"[?&]cFicheroId=(\d+)", link.get("href", ""))
            if not m:
                continue
            url = urljoin(response.url, link["href"])
            files.setdefault(m.group(1), {
                "titulo": " ".join(link.get_text(" ", strip=True).split()) or None,
                "url": url,
            })
        row["documentos"] = list(files.values())


class MansillaDeLasMulasAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        province_response = session.get(MUNICIPIO_LIST_URL, timeout=30)
        province_response.raise_for_status()
        if not _only_official(province_response.url):
            raise ValueError("PLAU province listing redirected outside servicios.jcyl.es")
        municipality = parse_municipio_options(province_response.text)
        soup = BeautifulSoup(province_response.text, "html.parser")
        form = soup.select_one("form[name='VPubDocMuniFormBean']")
        action = urljoin(province_response.url, form.get("action", ""))
        params = {item.get("name"): item.get("value", "") for item in form.select("input[name]")}
        # The PLAU archive exposes a public "Mostrar históricos" switch. Keep
        # those published records in the inventory as well as current entries.
        params.update({"provincia": "24", "municipio": municipality, "bIncluirHist": "S"})
        inventory_response = session.get(action, params=params, timeout=30)
        inventory_response.raise_for_status()
        if not _only_official(inventory_response.url):
            raise ValueError("PLAU inventory redirected outside servicios.jcyl.es")
        rows = parse_planning_inventory(inventory_response.text, inventory_response.url)
        attach_files(rows, session)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "source": _stable_url(inventory_response.url),
                "coverage": "current_municipal_planning_archive"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
