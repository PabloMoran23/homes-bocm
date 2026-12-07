"""Public Sedipualba notice board and published-notice archive for Grañén."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://granen.sedipualba.es/tablondeanuncios/"
ARCHIVE = "https://granen.sedipualba.es/tablondeanuncios/default.aspx?pub=false"
HOST = "granen.sedipualba.es"
MAX_ARCHIVE_PAGES = 30
MAX_NOTICES = 1000
HEADERS = {"User-Agent": "homes-municipio-anuncios/1.0"}
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")


def _iso(value: str | None) -> str | None:
    value = value or ""
    match = _DMY.search(value)
    try:
        if match:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        match = _DATE.search(value)
        if match:
            return date(int(match[1]), int(match[2]), int(match[3])).isoformat()
    except ValueError:
        return None
    return None


def _safe_source_url(url: str, base: str) -> str | None:
    target = urljoin(base, url)
    parsed = urlparse(target)
    if parsed.scheme != "https" or parsed.hostname != HOST:
        return None
    return target


def parse_listing(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str], int | None]:
    """Return every unfiltered notice row, page selector values and page count."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.tabla")
    if table is None:
        raise ValueError(f"Expected public notice table at {page_url}")
    rows = []
    for row in table.select("tbody tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        notice_url = _safe_source_url(link.get("href", ""), page_url)
        match = re.search(r"[?&]id=(\d+)", notice_url or "")
        cells = row.find_all("td", recursive=False)
        if not notice_url or not match or len(cells) < 3:
            continue
        title = " ".join(cells[-1].stripped_strings)
        period = " ".join(cells[-2].stripped_strings)
        dates = list(_DMY.finditer(period))
        published = _iso(dates[0].group(0)) if dates else None
        end = _iso(dates[1].group(0)) if len(dates) > 1 else None
        rows.append({
            "source_id": match.group(1), "url": notice_url, "titulo": title,
            "fecha_publicacion": published, "fecha_fin": end,
            "periodo_exposicion": period or None,
        })
    selector = soup.select_one("select[name$='$ddlPaginaAnuncios']")
    page_values = [opt.get("value", "") for opt in selector.select("option")] if selector else []
    page_count = len(page_values) or None
    return rows, page_values, page_count


def parse_detail(page: str, row: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one("#contenido")
    if content is None:
        raise ValueError(f"Missing notice detail for {row['url']}")
    text = " ".join(content.stripped_strings)
    if "Código de anuncio:" not in text:
        raise ValueError(f"Unrecognized notice detail for {row['url']}")
    code = re.search(r"Código de anuncio:\s*(\d+)", text)
    if not code or code.group(1) != row["source_id"]:
        raise ValueError(f"Notice detail identity mismatch for {row['url']}")
    dates_box = content.select_one(".fechas-exposicion")
    published = _iso(dates_box.get_text(" ", strip=True) if dates_box else "")
    attachments = []
    for item in content.select(".adjunto"):
        anchor = item.select_one('a[href*="documento.aspx"]')
        if not anchor:
            continue
        target = _safe_source_url(anchor.get("href", ""), row["url"])
        if target:
            label = " ".join(item.stripped_strings)
            attachments.append({"titulo": label or None, "url": target})
    seal = None
    for item in content.select(".boton"):
        label = " ".join(item.stripped_strings)
        match = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2})", label)
        if match:
            seal = f"{_iso(match.group(1))}T{match.group(2)}"
            break
    return {
        "fecha_publicacion": published or row.get("fecha_publicacion"),
        "sello_tiempo": seal,
        "codigo_anuncio": row["source_id"],
        "adjuntos": attachments,
        "descripcion": None,
        "categoria": None,
        "procedimiento": None,
        "expediente": None,
    }


class GranenAyuntamientoAdapter(AyuntamientoAdapter):
    """All active notices plus all pages in Sedipualba's published archive."""

    evidence_dir = Path(__file__).resolve().parents[2] / "evidence" / "granen"

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un inventario municipal fiable de planeamiento publicado."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD.rstrip("/"):
            raise ValueError(f"Unexpected Grañén official board URL: {board_url}")
        session = requests.Session()
        evidence = Path(self.evidence_dir)
        evidence.mkdir(parents=True, exist_ok=True)
        pages_visited = 0
        pagination_clicks = 0
        truncated = False
        rows_by_id: dict[str, dict[str, Any]] = {}

        def fetch(url: str, *, data: dict[str, str] | None = None) -> str:
            response = session.post(url, data=data, headers=HEADERS, timeout=40) if data is not None else session.get(url, headers=HEADERS, timeout=40)
            response.raise_for_status()
            if urlparse(response.url).hostname != HOST:
                raise ValueError(f"Unexpected redirect from official notice board: {response.url}")
            return response.text

        def save(name: str, body: str) -> None:
            (evidence / name).write_text(body, encoding="utf-8")

        for source_name, first_url, archive in (("active", BOARD, False), ("archive", ARCHIVE, True)):
            body = fetch(first_url)
            pages_visited += 1
            save(f"{source_name}-page-1.html", body)
            page_rows, page_values, page_count = parse_listing(body, first_url)
            if not page_rows and not BeautifulSoup(body, "html.parser").select_one("table.tabla"):
                truncated = True
            for row in page_rows:
                rows_by_id.setdefault(row["source_id"], row)
            if not archive:
                continue
            if page_count is None and not page_rows:
                # The verified public archive table may be empty; unlike an error
                # page, its presence is enough to confirm an empty listing.
                continue
            if page_count is None:
                truncated = True
                continue
            if page_count > MAX_ARCHIVE_PAGES:
                truncated = True
                page_values = page_values[:MAX_ARCHIVE_PAGES]
            for index in range(1, len(page_values)):
                soup = BeautifulSoup(body, "html.parser")
                hidden = {el.get("name"): el.get("value", "") for el in soup.select("input[type=hidden][name]")}
                hidden.update({
                    "__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios",
                    "__EVENTARGUMENT": "",
                    "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": page_values[index],
                })
                body = fetch(first_url, data=hidden)
                pages_visited += 1
                pagination_clicks += 1
                save(f"archive-page-{index + 1}.html", body)
                page_rows, _, new_count = parse_listing(body, first_url)
                if new_count != page_count or not page_rows:
                    truncated = True
                    break
                for row in page_rows:
                    rows_by_id.setdefault(row["source_id"], row)
                if len(rows_by_id) >= MAX_NOTICES:
                    truncated = True
                    break

        for source_id, row in list(rows_by_id.items()):
            try:
                detail = fetch(row["url"])
                pages_visited += 1
                save(f"notice-{source_id}.html", detail)
                row.update(parse_detail(detail, row))
            except (requests.RequestException, ValueError, OSError):
                truncated = True
        notices = []
        for source_id, row in rows_by_id.items():
            identity = f"{HOST}|{source_id}"
            notices.append({
                "id": "sedipualba-granen-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
                "fuente": "sedipualba", "sede": HOST,
                "url": row["url"], "url_tablero": BOARD,
                "titulo": row.get("titulo"),
                "fecha_publicacion": row.get("fecha_publicacion"),
                "fecha_fin": row.get("fecha_fin"),
                "expediente": row.get("expediente"),
                "codigo_anuncio": source_id,
                "categoria": row.get("categoria"), "procedimiento": row.get("procedimiento"),
                "descripcion": row.get("descripcion"),
                "adjuntos": row.get("adjuntos", []),
                "periodo_exposicion": row.get("periodo_exposicion"),
                "sello_tiempo": row.get("sello_tiempo"),
            })
        return BoardResult(board_url=board_url, anuncios=notices, clicks=pagination_clicks, truncated=truncated)
