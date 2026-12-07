"""Villamañán's official Gestiona board, municipal archive and PLAU inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.aytovillamanan.es/ayuntamiento/tablon-de-anuncios/indexOld.html"
PLANNING_URL = "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=212&bIncluirHist=S"
INFORMATION_PUBLIC_URL = "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&provincia=24&municipio=212"
EMPLOYMENT_URL = "https://www.aytovillamanan.es/ayuntamiento/Empleo/"
_MONTHS = {name.lower(): i for i, name in enumerate(
    ("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split(), 1
)}


def _date(value: str) -> str | None:
    match = re.search(r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})\s+\d{2}:\d{2}:\d{2}\s+(?:CET|CEST)\s+(\d{4})", value)
    if not match:
        return None
    try:
        return date(int(match[3]), _MONTHS[match[1].lower()], int(match[2])).isoformat()
    except ValueError:
        return None


def parse_archive(html: str, page_url: str = ARCHIVE_URL) -> list[dict]:
    """Parse all linked notices and explicitly displayed dates from the old municipal archive."""
    soup = BeautifulSoup(html, "html.parser")
    rows = {}
    for link in soup.select('a[href*="/_contenidos/tablon-de-anuncios/"]'):
        title = link.get_text(" ", strip=True)
        url = urljoin(page_url, link["href"])
        if not title or urlparse(url).hostname != "www.aytovillamanan.es":
            continue
        parent = link.parent.parent if link.parent and link.parent.parent else link.parent
        card = parent.get_text(" ", strip=True) if parent else ""
        published = _date(card)
        key = "villamanan-web-" + hashlib.sha256(url.encode()).hexdigest()[:20]
        rows[key] = {
            "id": key, "fuente_original": "tablon_web_municipal_archivo",
            "titulo": title, "url": url, "url_tablero": page_url,
            "fecha_publicacion": published,
        }
    if not rows and "tablón de anuncios" not in soup.get_text(" ", strip=True).lower():
        raise ValueError("Municipal archive page no longer confirms the notice-board listing")
    return list(rows.values())


def parse_employment(html: str, page_url: str = EMPLOYMENT_URL) -> list[dict]:
    """Parse the municipality's separately exposed public employment list."""
    soup = BeautifulSoup(html, "html.parser")
    records = {}
    for heading in soup.select("h3"):
        title = heading.get_text(" ", strip=True)
        if not title or title.lower() == "documentos":
            continue
        block = heading.find_parent("div", class_="basico") or heading.parent
        description = " ".join(p.get_text(" ", strip=True) for p in block.find_all("p")) if block else ""
        container = heading.find_parent("div", id=re.compile(r"contenido")) or block
        attachments = []
        if container:
            for link in container.select("a[href]"):
                target = urljoin(page_url, link["href"])
                if urlparse(target).hostname == "www.aytovillamanan.es" and target != page_url:
                    attachments.append({"titulo": link.get_text(" ", strip=True), "url": target})
        key = "villamanan-empleo-" + hashlib.sha256((page_url + "|" + title).encode()).hexdigest()[:20]
        records[key] = {"id": key, "fuente_original": "empleo_publico_municipal", "titulo": title,
                        "url": page_url, "descripcion": description, "adjuntos": attachments}
    if not records and "empleo público" not in soup.get_text(" ", strip=True).lower():
        raise ValueError("Municipal employment page no longer confirms its public list")
    return list(records.values())


def parse_planning(html: str) -> list[dict]:
    """Read all municipality rows in the official Junta PLAU table."""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    if "Código INE: 24212" not in text or "Listado de Documentos" not in text:
        raise ValueError("PLAU response is not the Villamañán document listing")
    rows = {}
    for tr in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all(["td", "th"], recursive=False)]
        if len(cells) < 5 or not cells[4] or cells[4].lower() == "título":
            continue
        links = tr.select('a[href*="cDocId="]')
        doc_id = None
        for link in links:
            match = re.search(r"cDocId=(\d+)", link.get("href", ""))
            if match:
                doc_id = match.group(1)
                break
        # PLAU gives two document links (index and files) per table row. Require
        # one to keep stable identity tied to the actual catalogued document.
        if not doc_id:
            continue
        published = _iso_dmy(cells[2])
        agreement = _iso_dmy(cells[3])
        title = cells[4]
        canonical = f"https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId={doc_id}"
        key = f"villamanan-plau-{doc_id}"
        rows[key] = {
            "id": key, "municipio": "Villamañán", "codigo_ine": "24212",
            "titulo": title, "tipo": "planeamiento urbanístico", "instrumento": cells[1],
            "fecha_publicacion": published, "fecha_acuerdo": agreement,
            "url": PLANNING_URL, "url_documento": canonical,
            "documentos_url": f"https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId={doc_id}",
            "source": "Junta de Castilla y León PLAU", "origen": "archivo_planeamiento_municipal",
            "publication_ready": False, "geometry_status": "El catálogo no proporciona geometría en esta captura",
        }
    if not rows:
        raise ValueError("No Villamañán planning rows found in PLAU listing")
    return list(rows.values())


def _iso_dmy(value: str) -> str | None:
    match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", value.strip())
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


class VillamananAyuntamientoAdapter(AyuntamientoAdapter):
    ARCHIVE_URL = ARCHIVE_URL
    PLANNING_URL = PLANNING_URL

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.aytovillamanan.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The primary live list is read by the shared Gestiona reader. The town's
        # own site links to an additional archived list, which is merged here.
        current = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        truncated = current.truncated
        try:
            response = requests.get(ARCHIVE_URL, timeout=30, headers={"User-Agent": "homes-municipio-villamanan/1.0"})
            response.raise_for_status()
            archived = parse_archive(response.text)
        except Exception:
            archived, truncated = [], True
        try:
            response = requests.get(EMPLOYMENT_URL, timeout=30, headers={"User-Agent": "homes-municipio-villamanan/1.0"})
            response.raise_for_status()
            employment = parse_employment(response.text)
        except Exception:
            employment, truncated = [], True
        by_id = {row["id"]: row for row in current.anuncios}
        by_id.update({row["id"]: row for row in archived})
        by_id.update({row["id"]: row for row in employment})
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=current.clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": "homes-municipio-villamanan/1.0"})
        response.raise_for_status()
        rows = parse_planning(response.text)
        return {**self._write(out_jsonl, rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
