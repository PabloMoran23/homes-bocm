"""Public edict board reader for Los Molares (Sevilla)."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.losmolares.es/tablon-1.0/do/entradaPublica?ine=41063"
_DATE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})(?:\s+(\d{2}):(\d{2})(?::(\d{2}))?)?$")
_TOTAL = re.compile(r"Registros\s*:\s*(\d+)", re.I)
_MAX_PAGES = 100


def _date(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    day, month, year, *_ = match.groups()
    try:
        return datetime(int(year), int(month), int(day)).date().isoformat()
    except ValueError:
        return None


def parse_page(document: str, page_url: str) -> tuple[list[dict], str | None, int | None]:
    """Parse one official board page and return its explicit next-page URL."""
    soup = BeautifulSoup(document, "html.parser")
    total_match = _TOTAL.search(soup.get_text(" ", strip=True))
    total = int(total_match.group(1)) if total_match else None
    table = soup.select_one("table#row")
    if table is None:
        if total == 0:
            return [], None, total
        raise ValueError(f"No se encontró la tabla oficial de edictos en {page_url}")
    rows = []
    for tr in table.select("tbody tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 12:
            continue
        entity, reference, description, attachment, _state = [c.get_text(" ", strip=True) for c in cells[:5]]
        title = cells[5].get_text(" ", strip=True)
        origin = cells[6].get_text(" ", strip=True)
        pub_raw = cells[7].get_text(" ", strip=True)
        permanent = cells[9].get_text(" ", strip=True)
        expiry_raw = cells[10].get_text(" ", strip=True)
        if entity != "41063" or not reference or not title:
            continue
        attachment_url = urljoin(page_url, attachment)
        row = {
            "id": f"los-molares-edict-{entity}-{reference}",
            "fuente": "los_molares_tablon",
            "documento_id": reference,
            "titulo": title,
            "descripcion": description or None,
            "categoria": origin or None,
            "fecha_publicacion": _date(pub_raw),
            "fecha_fin": _date(expiry_raw),
            "fecha_publicacion_texto": pub_raw or None,
            "fecha_fin_texto": expiry_raw or None,
            "expediente": None,
            "procedimiento": origin or None,
            "url": attachment_url,
            "url_tablon": page_url,
            "url_permanente": urljoin(page_url, "/tablon-1.0/servlet/obtenerDocumentoUrlPermanente?pid=" + permanent) if permanent else None,
            "adjuntos": [{"titulo": title, "url": attachment_url}] if attachment else [],
        }
        rows.append(row)

    next_url = None
    # Displaytag pagination links are ordinary links when the listing exceeds
    # one page; accept only explicit next controls and stay on this board host.
    for link in soup.select("a[href]"):
        label = link.get_text(" ", strip=True).lower()
        rel = " ".join(link.get("rel", [])).lower()
        if label in {">", "siguiente", "next", "›"} or "next" in rel:
            candidate = urljoin(page_url, link["href"])
            if urlparse(candidate).hostname == urlparse(BOARD).hostname and candidate != page_url:
                next_url = candidate
                break
    return rows, next_url, total


class LosMolaresAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://sede.losmolares.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-los-molares/1.0")})
        url = board_url
        visited: set[str] = set()
        by_id: dict[str, dict] = {}
        pages = 0
        truncated = False
        expected = None
        while url and pages < _MAX_PAGES:
            if url in visited:
                truncated = True
                break
            visited.add(url)
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != urlparse(BOARD).hostname:
                    raise ValueError("El tablón redirigió fuera de la sede oficial")
                document = response.content.decode(response.encoding or "ISO-8859-1", errors="replace")
                rows, next_url, total = parse_page(document, response.url)
            except (requests.exceptions.RequestException, ValueError):
                if not by_id:
                    raise
                truncated = True
                break
            if expected is None:
                expected = total
            for row in rows:
                by_id.setdefault(row["id"], row)
            pages += 1
            url = next_url
        if url or (expected is not None and len(by_id) != expected):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled" if not rows else "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
