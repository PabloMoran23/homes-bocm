"""Public municipal notice board and official planning inventory for Almáchar."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.malaga.es/almachar/tablon-de-anuncios/"
PLANNING = "https://static.malaga.es/municipios/subidas/archivos/5/3/arc_47235.pdf"
USER_AGENT = "homes-municipio-almachar/1.0 (public municipal data)"


def _iso(value: str) -> str | None:
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except (ValueError, AttributeError):
        return None


def parse_board_page(page: str, page_url: str = BOARD) -> tuple[list[dict], list[str], bool]:
    """Return rows, explicit pagination targets, and whether a board was recognized."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.grid.card-list-table")
    if table is None:
        return [], [], False
    rows = []
    for tr in table.select("tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        values = []
        for cell in cells[:4]:
            for label in cell.select(".mobile"):
                label.decompose()
            values.append(cell.get_text(" ", strip=True))
        date_text, title, unit, description = values
        form = tr.find("form")
        record_id = form.find("input", attrs={"name": "ID"}).get("value", "") if form and form.find("input", attrs={"name": "ID"}) else ""
        token_node = form.select_one("input[id^=ID_TKN]") if form else None
        record_token = token_node.get("value", "") if token_node else ""
        if not title:
            continue
        identity = record_id or "|".join((date_text, title, unit))
        rows.append({
            "id": "almachar-tablon-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "sede_malaga_almachar", "sede": urlparse(page_url).netloc,
            "documento_id": record_id or None, "url": page_url,
            "titulo": title, "fecha_publicacion": _iso(date_text),
            "procedimiento": unit or None, "descripcion": description or None,
            "categoria": None, "adjuntos": [], "_token": record_token,
        })
    next_urls = []
    for a in soup.select("a[href]"):
        label = " ".join((a.get_text(" ", strip=True), a.get("rel", [""])[0] if a.get("rel") else "")).lower()
        if "next" in label or "siguiente" in label or "siguiente" in a.get("title", "").lower():
            href = urljoin(page_url, a["href"])
            if urlparse(href).scheme in ("http", "https"):
                next_urls.append(href)
    # Numbered archive controls are also pagination, even if translated or icon-only.
    for a in soup.select(".pagination a[href], nav[aria-label*=pagin i] a[href]"):
        href = urljoin(page_url, a["href"])
        if href != page_url and urlparse(href).scheme in ("http", "https"):
            next_urls.append(href)
    return rows, list(dict.fromkeys(next_urls)), True


class AlmacharAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        pending, seen, by_id = [board_url], set(), {}
        truncated = False
        while pending:
            url = pending.pop(0)
            if url in seen:
                truncated = True
                continue
            seen.add(url)
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                rows, next_urls, recognized = parse_board_page(response.text, response.url)
                if not recognized:
                    truncated = True
                    continue
                for row in rows:
                    # The official "Ver" control exposes document metadata by a
                    # read-only POST scoped to the notice's signed public token.
                    if row.get("documento_id") and row.get("_token"):
                        try:
                            detail = session.post(
                                urljoin(response.url, "obtener_docs.php"),
                                data={"ID": row["documento_id"], "ID_TKN": row["_token"]}, timeout=30,
                            )
                            detail.raise_for_status()
                            docs = detail.json()
                            row["adjuntos"] = [{
                                "titulo": doc.get("NOM"), "archivo": doc.get("NOM_FCH"),
                                "documento_id": doc.get("DOC_NUM"),
                                "fecha_documento": _iso((doc.get("FEC") or "").split(" ", 1)[0]),
                                "url": urljoin(response.url, "process.php?p=getDocumentProcessFile_DOC&t=0000"),
                            } for doc in docs if isinstance(doc, dict) and doc.get("DOC_NUM")]
                        except (requests.RequestException, ValueError):
                            truncated = True
                    row.pop("_token", None)
                    by_id.setdefault(row["id"], row)
                pending.extend(target for target in next_urls if target not in seen)
            except (requests.RequestException, ValueError):
                truncated = True
                break
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, len(seen)-1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        # Official Diputación de Málaga copy of the municipal PGOU. This is a
        # verified planning document, not a feed of individual dated notices.
        row = {"id": "almachar-proy-" + hashlib.sha256(PLANNING.encode()).hexdigest()[:16],
               "municipio": "Almáchar", "codigo_ine": "29009", "titulo": "Plan General de Ordenación Urbanística de Almáchar",
               "tipo": "PGOU", "fecha": None, "fecha_publicacion": None, "url": PLANNING,
               "source": "Diputación de Málaga", "origen": "planeamiento_municipal", "publication_ready": False,
               "geometry_status": "El documento consultado no aporta geometría de parcelas/proyectos vinculable."}
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
