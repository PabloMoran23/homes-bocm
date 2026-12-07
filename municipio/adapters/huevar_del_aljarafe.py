"""Public edict board for Huévar del Aljarafe (Diputación de Sevilla)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sedehuevardelaljarafe.dipusevilla.es/tablon-1.0/do/entradaPublica?ine=41051"
BASE_HOST = "sedehuevardelaljarafe.dipusevilla.es"


def _text(cell):
    return " ".join(cell.get_text(" ", strip=True).split())


def _date(value, with_time=False):
    value = (value or "").strip()
    if not value:
        return None
    fmt = "%d/%m/%Y %H:%M:%S" if with_time else "%d/%m/%Y"
    try:
        return datetime.strptime(value, fmt).date().isoformat()
    except ValueError:
        return None


def parse_board_page(page: str, page_url: str = BOARD):
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.tablaGrid")
    if table is None:
        raise ValueError("El tablón no contiene la tabla oficial de edictos")
    rows = []
    for tr in table.select("tbody tr"):
        cells = [_text(td) for td in tr.find_all("td", recursive=False)]
        if len(cells) < 12 or cells[0] != "41051":
            continue
        entity, reference, category, detail_path = cells[:4]
        title, origin, pub_raw = cells[5:8]
        permanent_key, expiry_raw, publication_type = cells[9:12]
        if not title or not reference:
            continue
        detail_url = urljoin(page_url, detail_path)
        if urlparse(detail_url).hostname != BASE_HOST:
            continue
        identity = f"{entity}|{reference}|{permanent_key or detail_path}"
        rows.append({
            "id": "huevar-tablon-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "tablon_electronico_dipusevilla", "sede": BASE_HOST,
            "documento_id": reference, "expediente": reference,
            "titulo": title, "categoria": category or None,
            "descripcion": origin or None, "fecha_publicacion": _date(pub_raw, True),
            "fecha_fin": _date(expiry_raw), "url": detail_url,
            "url_permanente_id": permanent_key or None,
            "tipo_publicacion": publication_type or None,
            "entidad": entity, "origen_pagina": page_url,
        })
    return rows


def _next_page(soup, current):
    # Displaytag builds links for each available page. Follow only same-board links.
    for a in soup.select("table.tablaGrid ~ * a[href], a[href]"):
        label = _text(a).lower()
        if label not in {">", "siguiente", "next"}:
            continue
        target = urljoin(current, a["href"])
        parsed = urlparse(target)
        if parsed.hostname == BASE_HOST and "/tablon-1.0/" in parsed.path:
            return target
    return None


class HuevarDelAljarafeAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-huevar-del-aljarafe/1.0"}
        current, visited, records = board_url, set(), {}
        truncated = False
        while current:
            if current in visited or len(visited) >= 100:
                truncated = True
                break
            visited.add(current)
            response = session.get(current, timeout=30, headers=headers)
            response.raise_for_status()
            if urlparse(response.url).hostname != BASE_HOST:
                raise ValueError("Redirección fuera del tablón oficial municipal")
            # The official servlet declares ISO-8859-1.
            response.encoding = response.apparent_encoding or "ISO-8859-1"
            soup = BeautifulSoup(response.text, "html.parser")
            for record in parse_board_page(response.text, response.url):
                records.setdefault(record["id"], record)
            nxt = _next_page(soup, response.url)
            if nxt in visited:
                truncated = True
                break
            current = nxt
        if not visited:
            raise ValueError("No se pudo leer el tablón oficial")
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=max(0, len(visited) - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write(path, rows):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl):
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
