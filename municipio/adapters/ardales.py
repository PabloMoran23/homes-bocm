"""Reader for the public notice board in Ardales' official electronic sede."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.malaga.es/ardales/tablon-de-anuncios/"
USER_AGENT = "homes-municipio-ardales/1.0"


def _iso(value: str) -> str | None:
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_page(document: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(document, "html.parser")
    rows = []
    for tr in soup.select("table tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 4:
            continue
        values = [" ".join(c.stripped_strings) for c in cells]
        labels = [" ".join(re.sub(r"\s+", " ", x).split()) for x in values]
        # The published list uses four columns: date, title, processing unit, description.
        date = re.sub(r"^FECHA:\s*", "", labels[0], flags=re.I)
        title = re.sub(r"^TÍTULO:\s*", "", labels[1], flags=re.I)
        unit = re.sub(r"^UNIDAD TRAMITADORA:\s*", "", labels[2], flags=re.I)
        description = re.sub(r"^DESCRIPCIÓN:\s*", "", labels[3], flags=re.I)
        if not title or title.lower() in {"título", "titulo"} or not re.match(r"\d{1,2}/\d{1,2}/\d{4}", date):
            continue
        form = tr.find("form", id=True)
        notice_id = ""
        if form:
            inp = form.find("input", attrs={"name": "ID"})
            notice_id = inp.get("value", "") if inp else form.get("id", "")
        url = f"{page_url}#anuncio-{notice_id}" if notice_id else page_url
        identity = notice_id or "|".join((title, date, unit))
        stable_id = "ardales-sede-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
        token = None
        if form:
            token_input = form.find("input", id=re.compile(r"^ID_TKN"))
            token = token_input.get("value") if token_input else None
        rows.append({
            "id": stable_id, "fuente": "sede_malaga_ardales", "sede": urlparse(page_url).netloc,
            "documento_id": notice_id or None, "url": url, "titulo": title,
            "fecha_publicacion": _iso(date), "fecha_fin": None,
            "expediente": None, "categoria": None, "descripcion": description or None,
            "procedimiento": unit or None,
            "adjuntos": [],
            "documentos_url": urljoin(page_url, "obtener_docs.php"),
            "_doc_token": token,
        })
    return rows


def _next_page(document: str, current: str) -> str | None:
    soup = BeautifulSoup(document, "html.parser")
    for a in soup.select("a[rel~=next], a.next, a.siguiente"):
        href = a.get("href")
        if href:
            return urljoin(current, href)
    for a in soup.find_all("a", href=True):
        if "siguiente" in " ".join(a.stripped_strings).lower():
            return urljoin(current, a["href"])
    return None


class ArdalesAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        current = board_url or BOARD_URL
        visited: set[str] = set()
        notices: dict[str, dict] = {}
        clicks = 0
        truncated = False
        while current:
            if current in visited or clicks >= 100:
                truncated = True
                break
            target = urlparse(current)
            if target.hostname != urlparse(BOARD_URL).hostname or "/ardales/" not in target.path:
                truncated = True
                break
            visited.add(current)
            try:
                response = session.get(current, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            if urlparse(response.url).hostname != urlparse(BOARD_URL).hostname or "/ardales/" not in urlparse(response.url).path:
                truncated = True
                break
            page_rows = parse_page(response.text, response.url)
            if not page_rows:
                # The official board must clearly expose its list; do not mistake an error page for an empty board.
                if "tablón de anuncios" not in response.text.lower() and "tablon de anuncios" not in response.text.lower():
                    raise ValueError(f"La respuesta no parece el tablón oficial: {response.url}")
            for record in page_rows:
                token = record.pop("_doc_token", None)
                if token and record.get("documento_id"):
                    try:
                        docs = session.post(
                            record["documentos_url"],
                            data={"ID": record["documento_id"], "ID_TKN": token}, timeout=30,
                        )
                        docs.raise_for_status()
                        payload = docs.json()
                        if isinstance(payload, list):
                            record["adjuntos"] = [
                                {"nombre": d.get("NOM"), "documento_id": d.get("DOC_NUM"),
                                 "url": record["documentos_url"]}
                                for d in payload if d.get("DOC_NUM")
                            ]
                    except (requests.RequestException, ValueError):
                        truncated = True
                notices.setdefault(record["id"], record)
            nxt = _next_page(response.text, response.url)
            if not nxt:
                break
            current = nxt
            clicks += 1
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un inventario municipal fiable de proyectos de planeamiento."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
