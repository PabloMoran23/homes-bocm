"""Public Sedipualb@ notice board reader for Alcàntera de Xúquer."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://alcanteradexuquer.sede.dival.es/tablondeanuncios/default.aspx"
ARCHIVE_RSS = "https://alcanteradexuquer.sede.dival.es/tablondeanuncios/tablon_rss.aspx"
HOST = "alcanteradexuquer.sede.dival.es"


def _date(value: str) -> str | None:
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except (ValueError, TypeError):
        return None


def parse_list(html: str, page_url: str) -> tuple[list[dict], str | None, bool]:
    soup = BeautifulSoup(html, "html.parser")
    if not soup.select_one(".tabla.gridview") and "Anuncios publicados" not in soup.get_text(" ", strip=True):
        raise ValueError("La respuesta no parece el tablón oficial")
    rows = []
    for row in soup.select("table.tabla.gridview tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        href = urljoin(page_url, link.get("href", ""))
        if urlparse(href).hostname != HOST:
            continue
        ident = (re.search(r"[?&]id=(\d+)", href) or [None, ""])[1]
        cells = row.find_all("td")
        title = cells[-1].get_text(" ", strip=True) if cells else link.get("title", "")
        date_text = cells[1].get_text(" ", strip=True) if len(cells) > 2 else ""
        dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", date_text)
        rows.append({"id": f"sedipualba-alcantera-{ident}", "fuente": "sedipualba", "documento_id": ident,
                     "url": href, "titulo": title, "fecha_publicacion": _date(dates[0]) if dates else None,
                     "fecha_fin": _date(dates[1]) if len(dates) > 1 else None})
    next_link = None
    for a in soup.select("a[href]"):
        if a.get("rel") == ["next"] or a.get_text(" ", strip=True).lower() in {"siguiente", "next", "›", ">"}:
            candidate = urljoin(page_url, a["href"])
            if urlparse(candidate).hostname == HOST:
                next_link = candidate
                break
    empty = bool(re.search(r"no (?:hay|se han encontrado) anuncios|no hi ha anuncis", soup.get_text(" ", strip=True), re.I))
    return rows, next_link, empty


def enrich_detail(record: dict, html: str, page_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    for label, key in (("Código de anuncio:", "documento_id"), ("Expediente:", "expediente"),
                       ("Categoría:", "categoria"), ("Procedimiento:", "procedimiento"),
                       ("Descripción:", "descripcion")):
        m = re.search(re.escape(label) + r"\s*(.*?)(?=\s+(?:Código de anuncio:|Expediente:|Categoría:|Procedimiento:|Descripción:|Documentos del anuncio|Sello de tiempo)|$)", text, re.I)
        if m and m.group(1).strip():
            record[key] = m.group(1).strip()
    docs = []
    for a in soup.select('a[href]'):
        href = urljoin(page_url, a["href"])
        if urlparse(href).hostname == HOST and href != page_url and ("document" in href.lower() or re.search(r"\.(pdf|docx?|odt)(?:$|\?)", href, re.I)):
            docs.append({"titulo": a.get_text(" ", strip=True) or record["titulo"], "url": href})
    record["adjuntos"] = list({d["url"]: d for d in docs}.values())
    stamp = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if stamp and not record.get("fecha_publicacion"):
        record["fecha_publicacion"] = _date(stamp.group(1))
    return record


class AlcanteraDeXuquerAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session(); session.headers["User-Agent"] = "homes-municipio-alcantera/1.0"
        records, truncated, clicks = {}, False, 0
        sources = [(board_url, False), (urljoin(board_url, "?pub=false"), True)]
        for source_url, archive in sources:
          current, visited, pending_response = source_url, set(), None
          while current:
            if current in visited:
                truncated = True; break
            visited.add(current)
            if current.startswith("POST:"):
                response, pending_response = pending_response, None
            else:
                response = session.get(current, timeout=35)
            response.raise_for_status()
            if urlparse(response.url).hostname != HOST:
                truncated = True; break
            page_rows, next_url, empty = parse_list(response.text, response.url)
            if not page_rows and not empty:
                truncated = True; break
            for record in page_rows:
                if record["id"] not in records:
                    try:
                        detail = session.get(record["url"], timeout=35); detail.raise_for_status()
                        if urlparse(detail.url).hostname != HOST: raise ValueError("redirect fuera del dominio oficial")
                        records[record["id"]] = enrich_detail(record, detail.text, detail.url)
                    except Exception:
                        records[record["id"]] = record; truncated = True
            if archive:
                soup = BeautifulSoup(response.text, "html.parser")
                pager = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
                values = [o.get("value") for o in pager.select("option")] if pager else []
                selected = pager.select_one("option[selected]") if pager else None
                active = selected.get("value") if selected else (values[0] if values else None)
                try: idx = values.index(active)
                except ValueError: idx = -1
                if idx >= 0 and idx + 1 < len(values):
                    hidden = {x.get("name"): x.get("value", "") for x in soup.select('input[type="hidden"][name]')}
                    hidden["__EVENTTARGET"] = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
                    hidden["__EVENTARGUMENT"] = ""
                    hidden["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] = values[idx + 1]
                    response = session.post(response.url, data=hidden, timeout=35); response.raise_for_status()
                    current = response.url
                    # Preserve the returned HTML as a one-iteration page URL is not sufficient;
                    # handle the posted page on the next loop without issuing a GET.
                    pending_response = response
                    clicks += 1
                    if clicks >= 100: truncated = True; break
                    # Subsequent iteration consumes the posted response below.
                    current = "POST:" + str(idx + 1)
                    continue
            current = next_url
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8"); return {"count": 0, "disabled": True}
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self.backfill_proyectos(out_jsonl)
    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8"); return {"count": 0, "disabled": True}
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self.backfill_licencias(out_jsonl)
