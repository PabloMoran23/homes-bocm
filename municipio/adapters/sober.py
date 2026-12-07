"""Official planning register capture for Sober; notices use shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

REGISTER = (
    "https://territorioeurbanismo.xunta.gal/gl/territorio-e-urbanismo/"
    "rexistro-de-ordenacion-do-territorio-e-urbanismo/buscador"
)
REGISTER_QUERY = f"{REGISTER}?provincia=27&concello=756&order=data&sort=DESC"
USER_AGENT = "homes-municipio-sober/1.0"


def _iso(value: str) -> str | None:
    if not value or value.strip() in {"---", "-"}:
        return None
    try:
        day, month, year = (int(part) for part in value.strip().split("/"))
        return date(year, month, day).isoformat()
    except (ValueError, TypeError):
        return None


def parse_register(html: str, page_url: str = REGISTER_QUERY) -> tuple[list[dict], list[str]]:
    """Parse one ROTPG result page and its explicit pager links."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table#edit-table")
    if table is None:
        raise ValueError("ROTPG result table missing")
    rows = []
    for tr in table.select("tbody tr"):
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all("td", recursive=False)]
        if len(cells) < 12:
            raise ValueError("Unexpected ROTPG result row")
        instrument, original_type, title, registered, record_no, province, approval_authority, approved, doga, bop, notes, _ = cells[:12]
        link = tr.select_one("td a[href]")
        if not title or not record_no or not link:
            raise ValueError("Incomplete ROTPG planning record")
        document_url = urljoin(page_url, link["href"])
        if urlparse(document_url).scheme not in {"http", "https"}:
            raise ValueError("Invalid ROTPG document URL")
        stable = "sober-proy-" + hashlib.sha256(record_no.encode("utf-8")).hexdigest()[:16]
        rows.append({
            "id": stable,
            "municipio": "Sober",
            "codigo_ine": "27059",
            "titulo": title,
            "tipo": instrument,
            "procedimiento": original_type,
            "fecha": _iso(registered),
            "fecha_publicacion": _iso(doga) or _iso(bop),
            "fecha_aprob": _iso(approved),
            "url": page_url,
            "url_documento": document_url,
            "source": "ayuntamiento",
            "origen": "rotpg_xunta",
            "numero_registro": record_no,
            "provincia_fuente": province,
            "competencia_aprobacion": approval_authority,
            "observaciones": notes or None,
            "publication_ready": False,
            "geometry_status": "No se publica geometría en esta ficha del registro",
        })
    next_urls = []
    for link in soup.select("ul.pager a[href], nav[aria-label*=pagin] a[href], a[rel=next][href]"):
        target = urljoin(page_url, link["href"])
        if urlparse(target).hostname == urlparse(REGISTER).hostname:
            next_urls.append(target)
    return rows, list(dict.fromkeys(next_urls))


class SoberAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://concellodesober.sedelectronica.gal")

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        pending = [REGISTER_QUERY]
        visited: set[str] = set()
        records: dict[str, dict] = {}
        while pending:
            url = pending.pop(0)
            if url in visited:
                continue
            visited.add(url)
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(REGISTER).hostname:
                raise ValueError("Unexpected ROTPG redirect")
            rows, following = parse_register(response.text, response.url)
            for row in rows:
                records.setdefault(row["id"], row)
            pending.extend(target for target in following if target not in visited)
        if not visited or not records:
            raise ValueError("ROTPG no devolvió instrumentos para Sober")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(records), "pages": len(visited), "source": REGISTER_QUERY, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
