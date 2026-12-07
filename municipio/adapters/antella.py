"""Public notice board reader for Antella's Sedipualb@ electronic office."""
from __future__ import annotations

import json
import re
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://antella.sede.dival.es/tablondeanuncios/default.aspx"
HOST = "antella.sede.dival.es"
USER_AGENT = "homes-municipio-antella/1.0 (public notice capture)"


def _iso(value: str | None) -> str | None:
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value or "")
    if not match:
        return None
    try:
        d, m, y = map(int, match.groups())
        return date(y, m, d).isoformat()
    except ValueError:
        return None


def parse_listing(source: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one official listing page and return records and an optional next page."""
    soup = BeautifulSoup(source, "html.parser")
    table = soup.select_one("table.gridview")
    if table is None:
        raise ValueError(f"No se encontró la lista oficial de anuncios: {page_url}")
    rows = []
    for tr in table.select("tr"):
        link = tr.select_one('a[href*="anuncio.aspx?id="]')
        cells = tr.find_all("td", recursive=False)
        if link is None or len(cells) < 2:
            continue
        title = cells[-1].get_text(" ", strip=True)
        if not title:
            image = link.select_one("img[alt]")
            title = image.get("alt", "") if image else ""
        href = urljoin(page_url, link["href"])
        parsed = urlparse(href)
        if parsed.hostname != HOST or not parsed.path.endswith("/anuncio.aspx"):
            continue
        date_text = cells[1].get_text(" ", strip=True) if len(cells) >= 3 else cells[0].get_text(" ", strip=True)
        date_matches = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", date_text)
        notice_id = re.search(r"[?&]id=(\d+)", href).group(1)
        key = f"antella-sedipualba-{notice_id}"
        rows.append({
            "id": key, "fuente": "sedipualba_antella", "documento_id": notice_id,
            "titulo": unescape(title).strip(), "url": href,
            "fecha_publicacion": _iso(date_matches[0] if date_matches else None),
            "fecha_fin": _iso(date_matches[1] if len(date_matches) > 1 else None),
            "fecha_texto_fuente": date_text,
        })
    next_url = None
    for a in soup.select("a[href]"):
        label = " ".join(a.get_text(" ", strip=True).lower().split())
        if label in {"siguiente", "next", "›", "»", "siguiente página", "página siguiente"}:
            target = urljoin(page_url, a["href"])
            if urlparse(target).hostname == HOST:
                next_url = target
                break
    return rows, next_url


def parse_detail(source: str, notice: dict, detail_url: str) -> dict:
    soup = BeautifulSoup(source, "html.parser")
    text = " ".join((soup.select_one("#ctl00_ctl00_cphM_cph") or soup.body or soup).stripped_strings)
    # Keep only the notice panel, excluding navigation and unrelated page chrome.
    start = text.find("Expuesto actualmente")
    end = text.find("Sello de tiempo", start) if start >= 0 else -1
    description = text[start:end].strip() if start >= 0 and end >= 0 else ""
    files = []
    for a in soup.select('a[href]'):
        href = urljoin(detail_url, a["href"])
        if urlparse(href).hostname == HOST and "/documento.aspx" in urlparse(href).path:
            files.append({"titulo": a.get_text(" ", strip=True) or "Documento publicado", "url": href})
    notice["descripcion"] = description or None
    notice["adjuntos"] = files
    notice["pagina_detalle"] = detail_url
    # Preserve the source's full metadata text where the interface does not label fields.
    notice["detalle_fuente"] = text
    return notice


class AntellaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://antella.sede.dival.es/")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        current = board_url
        visited: set[str] = set()
        records: dict[str, dict] = {}
        truncated = False
        clicks = 0
        while current:
            if current in visited:
                truncated = True
                break
            visited.add(current)
            try:
                response = session.get(current, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                if not records:
                    raise
                truncated = True
                break
            if urlparse(response.url).hostname != HOST:
                raise ValueError("La lista redirigió fuera de la sede oficial de Antella")
            page_rows, next_url = parse_listing(response.text, response.url)
            for record in page_rows:
                records.setdefault(record["id"], record)
            if next_url:
                clicks += 1
                current = next_url
            else:
                current = None
        # Detail pages carry the public document link and any explicit metadata.
        for record in records.values():
            try:
                detail = session.get(record["url"], timeout=30)
                detail.raise_for_status()
                if urlparse(detail.url).hostname != HOST:
                    raise ValueError("Redirección externa")
                parse_detail(detail.text, record, detail.url)
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
