"""Quintanilla de Onésimo's Gestiona notice board and official PLAU inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://quintanilladeonesimo.sedelectronica.es/board/"
PLAU_PROVINCE_URL = "https://servicios.jcyl.es/PlanPublica/lmuni_plau.do?provincia=47"
PLAU_URL = "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
PLAU_PARAMS = {
    "bInfoPublica": "N",
    "pager.sortname": "fPublicacion",
    "pager.sortindex": "-3",
    "provincia": "47",
    "municipio": "129",
    "filtroSelDoc": "TODOS",
    "bIncluirHist": "S",
}
INE = "47129"
USER_AGENT = "homes-municipio-quintanilla-de-onesimo/1.0"
DMY = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*$")
DOC_ID = re.compile(r"(?:cDocId=|doOpen\(['\"])(\d+)")


def _iso_date(value: str) -> str | None:
    match = DMY.match(value or "")
    if not match:
        return None
    try:
        return datetime(*(int(x) for x in reversed(match.groups()))).date().isoformat()
    except ValueError:
        return None


def parse_plau_records(page: str) -> list[dict[str, Any]]:
    """Parse all rows in the municipality's PLAU listing, including historic rows."""
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.find(string=re.compile(r"QUINTANILLA DE ON\s*[ÉE]SIMO", re.I))
    if not heading or INE not in soup.get_text(" ", strip=True):
        raise ValueError("PLAU response is not the Quintanilla de Onésimo record")
    records: dict[str, dict[str, Any]] = {}
    for row in soup.select("tr"):
        cells = row.select("td")
        if len(cells) < 5:
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        title = values[4]
        if not title:
            continue
        published = _iso_date(values[2])
        agreed = _iso_date(values[3])
        if not published and not agreed:
            continue
        doc_id = None
        for link in row.select("a[href], a[onclick]"):
            candidate = link.get("href", "") + " " + link.get("onclick", "")
            match = DOC_ID.search(candidate)
            if match:
                doc_id = match.group(1)
                break
        if not doc_id:
            continue
        file_url = f"https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId={doc_id}"
        identity = f"{INE}|{doc_id}"
        key = "plau-quintanilla-de-onesimo-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "municipio": "Quintanilla de Onésimo",
            "codigo_ine": INE,
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "categoria_original": values[0],
            "procedimiento_original": values[1],
            "fecha_publicacion": published,
            "fecha_acuerdo": agreed,
            "url": f"{PLAU_URL}?provincia=47&municipio=129&bIncluirHist=S",
            "url_documento": file_url,
            "documento_id": doc_id,
            "historico": any("históric" in (img.get("alt") or "").lower() for img in row.select("img[alt]")),
            "source": "Junta de Castilla y León PLAU",
            "origen": "planeamiento_municipal_oficial",
            "publication_ready": False,
            "geometry_status": "No se verificó geometría publicada para el registro.",
        })
    if not records:
        raise ValueError("PLAU did not expose any dated Quintanilla de Onésimo records")
    return list(records.values())


def parse_preview_attachments(page: str, preview_url: str) -> list[dict[str, str]]:
    """Extract public document links exposed by a Gestiona notice preview."""
    soup = BeautifulSoup(page, "html.parser")
    found: dict[str, dict[str, str]] = {}
    for node in soup.select("iframe[src], a[href]"):
        candidate = node.get("src") or node.get("href") or ""
        url = urljoin(preview_url, candidate)
        if "/preview/pdf/" not in url and not re.search(r"\.(?:pdf|docx?|xlsx?|odt)(?:$|\?)", url, re.I):
            continue
        name = node.get("title") or node.get_text(" ", strip=True) or "Documento adjunto"
        found.setdefault(url, {"titulo": name, "url": url})
    return list(found.values())


def fetch_plau_records(session: requests.Session | None = None) -> list[dict[str, Any]]:
    client = session or requests.Session()
    headers = {"User-Agent": USER_AGENT}
    province = client.get(PLAU_PROVINCE_URL, headers=headers, timeout=40)
    province.raise_for_status()
    soup = BeautifulSoup(province.text, "html.parser")
    form = soup.select_one("form#myForm")
    if not form or not any(o.get("value") == "129" and "Quintanilla de Onésimo" in o.get_text() for o in form.select("option")):
        raise ValueError("PLAU Valladolid no longer lists Quintanilla de Onésimo (129)")
    action = urljoin(province.url, form.get("action") or PLAU_URL)
    params = dict(PLAU_PARAMS)
    response = client.get(action, params=params, headers=headers, timeout=40)
    response.raise_for_status()
    return parse_plau_records(response.text)


class QuintanillaDeOnesimoAdapter(AyuntamientoAdapter):
    """Read the shared Gestiona board and retain the official planning inventory."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        result = read_board(board_url)
        session = requests.Session()
        headers = {"User-Agent": USER_AGENT}
        for notice in result.anuncios:
            try:
                response = session.get(notice["url"], headers=headers, timeout=30)
                response.raise_for_status()
                notice["adjuntos"] = parse_preview_attachments(response.text, response.url)
            except requests.RequestException:
                notice["adjuntos"] = []
                result.truncated = True
        return result

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, fetch_plau_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps({"source": "PLAU", "complete": True, **result}, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"disabled": True, "reason": "No se verificó un registro público fiable de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
