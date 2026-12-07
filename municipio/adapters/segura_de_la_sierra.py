"""Public planning inventory adapter for Segura de la Sierra.

The transparency portal exposes planning document groups, not geospatial
project records. Keep those groups as explicitly limited inventory entries.
Notices are read by the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

import json
import hashlib
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlparse
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = (
    "https://seguradelasierra.sedelectronica.es/transparency/"
    "36d632e6-9554-45e6-ac74-55c0d67d17c1/"
)
USER_AGENT = "homes-municipio-segura-de-la-sierra/1.0"
AVISOS_URL = "https://seguradelasierra.org/category/avisos-y-bandos/"
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _spanish_date(value: str) -> str | None:
    match = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", value, re.I)
    if not match:
        return None
    day, month, year = match.groups()
    month_num = _MONTHS.get(month.lower())
    if not month_num:
        return None
    try:
        from datetime import date
        return date(int(year), month_num, int(day)).isoformat()
    except ValueError:
        return None


def parse_notice_archive(page: str, page_url: str = AVISOS_URL) -> tuple[list[dict], str | None]:
    """Parse one municipal WordPress notice archive page, without subject filters."""
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for item in soup.select(".item.post"):
        link = item.select_one("h2 a[href]")
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        source_url = urljoin(page_url, link["href"])
        date_el = item.select_one(".post-date")
        published = _spanish_date(date_el.get_text(" ", strip=True)) if date_el else None
        teaser = item.select_one(".teaser")
        description = teaser.get_text(" ", strip=True) if teaser else ""
        description = re.sub(r"\s*Leer Más\s*→.*$", "", description).strip()
        identity = hashlib.sha256(source_url.encode("utf-8")).hexdigest()[:20]
        records.append({
            "id": f"segura-avisos-web-{identity}",
            "fuente": "web_municipal_avisos_y_bandos",
            "origen_fuente": "web_municipal_avisos_y_bandos",
            "sede": "seguradelasierra.org",
            "url": source_url,
            "titulo": title,
            "fecha_publicacion": published,
            "categoria": "Avisos y bandos",
            "descripcion": description,
            "archivo": None,
            "expediente": None,
            "procedimiento": None,
            "pagina_archivo": page_url,
        })
    next_link = next((a for a in soup.select("a[href]")
                      if a.get_text(" ", strip=True).lower() in {"siguientes", "siguiente"}), None)
    return records, urljoin(page_url, next_link["href"]) if next_link else None


def parse_planning_groups(page: str, source_url: str = PLANNING_URL) -> list[dict]:
    """Parse named official planning groups and their displayed document counts."""
    soup = BeautifulSoup(page, "html.parser")
    groups = []
    for link in soup.select("a.gIconLink.exp"):
        title = link.get_text(" ", strip=True)
        count_match = re.search(r"\(\s*(\d+)\s*\)\s*$", title)
        title = re.sub(r"\s*\(\s*\d+\s*\)\s*$", "", title).strip()
        if not title or not re.search(r"\b(DSU|POU|Planeamiento|N[uú]cleos Rurales|LOUA)\b", title, re.I):
            continue
        count = int(count_match.group(1)) if count_match else None
        key = f"segura-planeamiento-{re.sub('[^a-z0-9]+', '-', title.lower()).strip('-')}"
        groups.append({
            "id": key,
            "municipio": "Segura de la Sierra",
            "codigo_ine": "23081",
            "titulo": title,
            "tipo": "inventario de documentos de planeamiento",
            "documentos_en_fuente": count,
            "url": source_url,
            "source": "ayuntamiento",
            "origen": "portal_transparencia_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return groups


class SeguraDeLaSierraAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the full Gestiona board with the municipality's public notice archive."""
        board = read_board(board_url)
        combined = {row["id"]: {**row, "origen_fuente": "gestiona"} for row in board.anuncios}
        truncated = board.truncated
        visited: set[str] = set()
        current: str | None = AVISOS_URL
        archive_pages = 0
        session = requests.Session()
        while current:
            if current in visited or archive_pages >= 100:
                truncated = True
                break
            visited.add(current)
            try:
                response = session.get(current, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if urlparse(response.url).hostname != urlparse(AVISOS_URL).hostname:
                    raise ValueError("Unexpected notice archive redirect")
                page_rows, next_page = parse_notice_archive(response.text, response.url)
                if not page_rows:
                    truncated = True
                    break
                for row in page_rows:
                    duplicate = next((existing for existing in combined.values()
                                      if self._same_notice(existing, row)), None)
                    if duplicate:
                        duplicate.setdefault("fuentes_adicionales", []).append({
                            "fuente": row["origen_fuente"],
                            "url": row["url"],
                            "titulo": row["titulo"],
                        })
                    else:
                        combined.setdefault(row["id"], row)
                archive_pages += 1
                current = next_page
            except Exception:  # noqa: BLE001 - preserve accessible sources, mark partial union
                truncated = True
                break
        return BoardResult(
            board_url=board_url,
            anuncios=list(combined.values()),
            clicks=board.clicks + max(archive_pages - 1, 0),
            truncated=truncated,
        )

    @staticmethod
    def _same_notice(left: dict, right: dict) -> bool:
        if not left.get("fecha_publicacion") or left.get("fecha_publicacion") != right.get("fecha_publicacion"):
            return False
        ignored = {"bando", "anuncio", "aviso", "de", "la", "el", "en", "y", "los", "las", "del", "para"}

        def words(record: dict) -> set[str]:
            value = f"{record.get('titulo', '')} {record.get('descripcion', '')}"
            value = unicodedata.normalize("NFD", value.lower())
            value = "".join(char for char in value if unicodedata.category(char) != "Mn")
            return {word for word in re.findall(r"[a-z]{3,}", value) if word not in ignored}

        a, b = words(left), words(right)
        return bool(a and b and len(a & b) / min(len(a), len(b)) >= 0.6)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(
            PLANNING_URL, timeout=30,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(PLANNING_URL).hostname:
            raise ValueError("Unexpected planning inventory redirect")
        rows = parse_planning_groups(response.text, response.url)
        if not rows:
            raise ValueError("No named public planning groups found")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {
            "count": len(rows), "written": len(rows),
            "publication_ready": False,
            "coverage": "planning_document_group_inventory",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
