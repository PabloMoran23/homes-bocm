"""Public notice board reader for Riogordo's Diputación-hosted municipal office."""
from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.malaga.es/riogordo/tablon-de-anuncios/"
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_NEXT_LABELS = {"siguiente", "next", "siguiente »", "»", "›", ">"}


def _iso_date(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _notice_id(document_id: str | None, title: str, date: str | None, url: str) -> str:
    identity = document_id or "|".join((title.strip(), date or "", url))
    digest = hashlib.sha256(f"sede.malaga.es/riogordo|{identity}".encode()).hexdigest()[:24]
    return f"riogordo-notice-{digest}"


def _safe_page_url(url: str, current_url: str) -> bool:
    parsed, base = urlparse(url), urlparse(current_url)
    return (parsed.scheme == "https" and parsed.netloc == base.netloc
            and parsed.path.startswith("/riogordo/tablon-de-anuncios"))


def parse_page(page_html: str, page_url: str = BOARD_URL) -> tuple[list[dict], list[str]]:
    """Parse one official board page and any exposed pagination URLs."""
    soup = BeautifulSoup(page_html, "html.parser")
    table = soup.select_one("table.grid.card-list-table")
    if table is None:
        raise ValueError("La respuesta oficial no contiene la tabla del tablón")

    records: list[dict] = []
    for row in table.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        values = []
        for cell in cells[:4]:
            for mobile_label in cell.select(".mobile"):
                mobile_label.decompose()
            values.append(" ".join(cell.stripped_strings))
        date_text, title, unit, description = values
        title = " ".join(title.split())
        if not title:
            continue
        date = _iso_date(date_text)
        form = row.select_one("form input[name=ID]")
        document_id = form.get("value") if form else None
        rec = {
            "id": _notice_id(document_id, title, date, page_url),
            "fuente": "tablon_riogordo",
            "sede": "sede.malaga.es/riogordo",
            "documento_id": document_id,
            "url": BOARD_URL,
            "source_url": page_url,
            "titulo": title,
            "fecha_publicacion": date,
            "unidad_tramitadora": unit or None,
            "descripcion": description or None,
            "adjuntos": [],
        }
        records.append(rec)

    page_urls: list[str] = []
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        rel = {str(item).lower() for item in anchor.get("rel", [])}
        classes = " ".join(anchor.get("class", [])).lower()
        parent_classes = " ".join(anchor.parent.get("class", [] )).lower() if anchor.parent else ""
        pagination = ("pagination" in classes or "pagin" in classes
                      or "pagination" in parent_classes or "pagin" in parent_classes)
        if _safe_page_url(href, page_url) and (
            "next" in rel or label in _NEXT_LABELS or pagination
        ):
            if href not in page_urls:
                page_urls.append(href)
    return records, page_urls


class RiogordoAyuntamientoAdapter(AyuntamientoAdapter):
    """Read every notice page and its linked public files without filtering."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url != BOARD_URL:
            raise ValueError(f"URL de tablón Riogordo inesperada: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-riogordo/1.0")})
        queue = deque([board_url])
        visited: set[str] = set()
        records: dict[str, dict] = {}
        truncated = False
        max_pages = 100

        while queue:
            page_url = queue.popleft()
            if page_url in visited:
                continue
            if len(visited) >= max_pages:
                truncated = True
                break
            visited.add(page_url)
            try:
                response = session.get(page_url, timeout=30)
                response.raise_for_status()
                page_rows, next_urls = parse_page(response.text, response.url)
            except (requests.RequestException, ValueError):
                truncated = True
                continue
            for record in page_rows:
                records.setdefault(record["id"], record)
            for next_url in next_urls:
                if next_url in visited:
                    # A self-loop/looped pager is not evidence of full coverage.
                    truncated = True
                elif next_url not in queue:
                    queue.append(next_url)

            # The board's "Ver" action exposes public files through this
            # read-only endpoint; it does not require an authenticated account.
            row_soup = BeautifulSoup(response.text, "html.parser")
            for row in row_soup.select("table.grid.card-list-table tr"):
                form = row.select_one("form")
                id_input = form.select_one('input[name="ID"]') if form else None
                token_input = form.select_one('input[id^="ID_TKN"]') if form else None
                if not id_input or not token_input:
                    continue
                document_id = id_input.get("value", "")
                try:
                    files_response = session.post(
                        urljoin(response.url, "obtener_docs.php"),
                        data={"ID": document_id, "ID_TKN": token_input.get("value", "")},
                        headers={"Referer": response.url, "X-Requested-With": "XMLHttpRequest"},
                        timeout=30,
                    )
                    files_response.raise_for_status()
                    files = files_response.json()
                    if not isinstance(files, list):
                        raise ValueError("respuesta de adjuntos no es una lista")
                    notice = next((rec for rec in records.values()
                                   if rec.get("documento_id") == document_id), None)
                    if notice is None:
                        continue
                    for file in files:
                        token = file.get("DOC_TKN")
                        if not token:
                            continue
                        doc_url = "https://sede.malaga.es/process.php?" + urlencode(
                            {"p": "preview", "t": "0000", "hash": token}
                        )
                        notice["adjuntos"].append({
                            "nombre": file.get("NOM"),
                            "url": doc_url,
                            "documento_id": file.get("DOC_NUM"),
                        })
                except (requests.RequestException, ValueError, json.JSONDecodeError):
                    truncated = True

        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=len(visited),
            truncated=truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl, "No se verificó un registro público municipal de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl, "No se verificó un inventario municipal fiable de planeamiento")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str) -> dict:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}
