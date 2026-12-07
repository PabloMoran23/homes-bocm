"""Public Sedipualba notice board reader for Pozo Cañada."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://pozocanada.sedipualba.es/tablondeanuncios/default.aspx"
_PAGE_CONTROL = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
_PAGE_ID = "ctl00_ctl00_cphM_cph_ddlPaginaAnuncios"
_NOTICE_ID = re.compile(r"[?&]id=(\d+)")
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_page(html: str, page_url: str = BOARD_URL) -> tuple[list[dict], int]:
    """Return every row and the number of pages advertised by the board."""
    soup = BeautifulSoup(html, "html.parser")
    selector = soup.find(id=_PAGE_ID)
    pages = []
    if selector:
        for option in selector.find_all("option"):
            match = re.search(r"Página\s+(\d+)\s+de\s+(\d+)", option.get_text(" ", strip=True), re.I)
            if match:
                pages.append(int(match.group(2)))
    rows = []
    table = soup.select_one("table.gridview")
    if table is None:
        raise ValueError("La respuesta no contiene el listado público de anuncios")
    for tr in table.select("tr.clickable"):
        link = tr.select_one('a[href*="anuncio.aspx?id="]')
        cells = tr.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        match = _NOTICE_ID.search(link["href"])
        title = cells[-1].get_text(" ", strip=True)
        date_text = cells[-2].get_text(" ", strip=True)
        if not match or not title:
            continue
        dates = _DMY.findall(date_text)
        rows.append({
            "id": f"sedipualba-pozo-canada-anuncio-{match.group(1)}",
            "fuente": "sedipualba-pozo-canada",
            "documento_id": match.group(1),
            "url": urljoin(page_url, link["href"]),
            "titulo": title,
            "fecha_publicacion": _iso(dates[0][0] + "/" + dates[0][1] + "/" + dates[0][2]) if dates else None,
            "fecha_fin": _iso(dates[1][0] + "/" + dates[1][1] + "/" + dates[1][2]) if len(dates) > 1 else None,
            "fecha_exposicion_texto": date_text,
        })
    return rows, max(pages, default=0)


def parse_detail(html: str, notice_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    code = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    title_node = soup.find(string=re.compile(r"Expuesto actualmente desde el día", re.I))
    title = None
    if title_node:
        title = title_node.parent.get_text(" ", strip=True)
        title = re.sub(r"^.*?día\s+\d{1,2}/\d{1,2}/\d{4}\s*", "", title, flags=re.I).strip()
    timestamp = re.search(r"Sello de tiempo\s*(\d{1,2}/\d{1,2}/\d{4}(?:\s+\d{1,2}:\d{2})?)", text, re.I)
    attachments = []
    for anchor in soup.select('a[href*="documento.aspx"]'):
        target = urljoin(notice_url, anchor["href"])
        if urlparse(target).hostname != urlparse(BOARD_URL).hostname:
            continue
        label = anchor.get("title") or anchor.get_text(" ", strip=True) or "Documento adjunto"
        container = anchor.find_parent(class_="adjunto")
        if container is None:
            container = anchor.find_parent("tr")
        if container:
            label = container.get_text(" ", strip=True) or label
        attachments.append({"titulo": label, "url": target})
    docs_start = text.find("Documentos del anuncio")
    docs_end = text.find("Orden de publicación", docs_start) if docs_start >= 0 else -1
    documents_text = text[docs_start:docs_end] if docs_start >= 0 and docs_end > docs_start else ""
    expediente = re.search(r"(?:Expediente|Expte\.?|Código de expediente)\s*:\s*([\w./-]+)", text, re.I)
    return {
        "documento_id": code.group(1) if code else None,
        "detalle_titulo": title,
        "fecha_sello_publicacion": _iso(timestamp.group(1)) if timestamp else None,
        "sello_tiempo": timestamp.group(1) if timestamp else None,
        "expediente": expediente.group(1) if expediente else None,
        "descripcion": documents_text or None,
        "adjuntos": attachments,
    }


class PozoCanadaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's own Sedipualba board."""

    def _session(self):
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-pozo-canada/1.0")})
        return session

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != urlparse(BOARD_URL).hostname or not board_url.startswith("https://"):
            raise ValueError("Unexpected Pozo Cañada board host")
        session = self._session()
        response = session.get(board_url, timeout=30)
        response.raise_for_status()
        html = response.text
        page_rows, page_count = parse_page(html, board_url)
        if not page_count:
            raise ValueError("El tablón no anuncia páginas de archivo verificables")
        all_rows = {}
        visited_pages = 0
        truncated = False
        evidence = Path(self.config.get("evidence_dir", "")) if self.config.get("evidence_dir") else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)
        for page_index in range(page_count):
            if page_index:
                soup = BeautifulSoup(html, "html.parser")
                form = soup.find("form", id="aspnetForm")
                if form is None:
                    truncated = True
                    break
                data = {
                    item.get("name"): item.get("value", "")
                    for item in form.select('input[type="hidden"][name]')
                }
                data.update({"__EVENTTARGET": _PAGE_CONTROL, "__EVENTARGUMENT": "", _PAGE_CONTROL: str(page_index)})
                response = session.post(board_url, data=data, timeout=30)
                response.raise_for_status()
                html = response.text
            visited_pages += 1
            if evidence:
                (evidence / f"board-page-{page_index + 1:02d}.html").write_text(html, encoding="utf-8")
            rows, found_pages = parse_page(html, board_url)
            if found_pages != page_count:
                truncated = True
            if page_index and not rows:
                truncated = True
            for row in rows:
                all_rows.setdefault(row["id"], row)
        delay = float(self.config.get("request_delay_s", 0.1))
        for index, row in enumerate(all_rows.values(), start=1):
            try:
                detail_response = session.get(row["url"], timeout=30)
                detail_response.raise_for_status()
                detail_html = detail_response.text
                if evidence:
                    (evidence / f"notice-{row['documento_id']}.html").write_text(detail_html, encoding="utf-8")
                row.update(parse_detail(detail_html, row["url"]))
                if row.get("detalle_titulo"):
                    row["titulo"] = row["detalle_titulo"]
                row.pop("detalle_titulo", None)
            except (requests.RequestException, ValueError):
                truncated = True
            if delay and index < len(all_rows):
                time.sleep(delay)
        if evidence:
            (evidence / "capture.json").write_text(json.dumps({
                "board_url": board_url, "pages_visited": visited_pages,
                "pages_advertised": page_count, "notices": len(all_rows),
                "truncated": truncated,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=max(0, visited_pages - 1), truncated=truncated)

    # This municipality's configured output is notice-only; these abstract
    # project/licence methods remain inert and keep the standard adapter shape.
    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
