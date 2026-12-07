"""Public municipal notice board for Valdegovía / Gaubea."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://valdegovia.eus/es/anuncios"
ALLOWED_HOSTS = {"valdegovia.eus", "www.valdegovia.eus"}
_DATE = re.compile(r"^(\d{1,2})-(\d{1,2})-(\d{4})$")


def _iso_date(value: str) -> str | None:
    match = _DATE.fullmatch(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        from datetime import date

        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_page(document: str, page_url: str) -> tuple[list[dict], str | None]:
    """Return every table notice and the official next-page URL, if present."""
    soup = BeautifulSoup(document, "html.parser")
    rows: list[dict] = []
    for row in soup.select("table tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 2:
            continue
        date_text = cells[0].get_text(" ", strip=True)
        title = cells[1].get_text(" ", strip=True)
        if not title:
            continue
        date = _iso_date(date_text)
        attachments = []
        for anchor in row.select("td:nth-of-type(n+3) a[href]"):
            href = anchor.get("href", "").strip()
            if not href or href == "#":
                continue
            target = urljoin(page_url, href)
            if urlparse(target).scheme in {"http", "https"} and urlparse(target).path not in {"", "/"}:
                attachments.append({"titulo": anchor.get_text(" ", strip=True) or "Documento adjunto", "url": target})
        attachments = list({item["url"]: item for item in attachments}.values())
        identity = attachments[0]["url"] if attachments else f"{date_text}|{title}"
        stable = hashlib.sha256(f"valdegovia|{identity}|{title}".encode("utf-8")).hexdigest()[:24]
        record = {
            "id": f"valdegovia-{stable}",
            "fuente": "ayuntamiento_valdegovia",
            "url": page_url,
            "titulo": title,
            "descripcion": title,
            "adjuntos": attachments,
        }
        if date:
            record["fecha_publicacion"] = date
        if attachments:
            record["archivo"] = urlparse(attachments[0]["url"]).path.rsplit("/", 1)[-1]
        rows.append(record)

    next_url = None
    for anchor in soup.select("a[href]"):
        if anchor.get_text(" ", strip=True).casefold() != "siguiente":
            continue
        href = anchor.get("href", "").strip()
        if href and href != "#":
            candidate = urljoin(page_url, href)
            parsed = urlparse(candidate)
            if parsed.scheme in {"http", "https"} and parsed.hostname in ALLOWED_HOSTS and parsed.path.rstrip("/") == "/es/anuncios":
                next_url = candidate
            break
    return rows, next_url


class ValdegoviaAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the complete public Joomla notice board, including pagination."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = board_url
        seen_pages: set[str] = set()
        records: dict[str, dict] = {}
        pages = 0
        truncated = False
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-anuncios/1.0"}
        while current:
            normalized = current.split("#", 1)[0]
            if normalized in seen_pages:
                truncated = True
                break
            seen_pages.add(normalized)
            try:
                response = session.get(normalized, timeout=30, headers=headers)
                response.raise_for_status()
                if urlparse(response.url).hostname not in ALLOWED_HOSTS:
                    truncated = True
                    break
                page_records, next_url = parse_page(response.text, response.url)
            except (requests.RequestException, ValueError):
                truncated = True
                break
            pages += 1
            if not page_records:
                # Empty board pages are complete only when the municipal page
                # explicitly says that there are no notices.
                soup_text = BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True).casefold()
                confirms_empty = any(phrase in soup_text for phrase in (
                    "no hay anuncios", "no existen anuncios", "no hay avisos",
                    "no se han encontrado anuncios", "no se encontraron anuncios",
                ))
                if not confirms_empty or next_url:
                    truncated = True
                current = next_url
                if truncated or not current:
                    break
                continue
            for record in page_records:
                records.setdefault(record["id"], record)
            if next_url and next_url in seen_pages:
                truncated = True
                break
            current = next_url
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
