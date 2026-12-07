"""Adaptador de Valdestillas: inventario oficial de planeamiento de Castilla y León."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3"
    "&provincia=47&municipio=182"
)
PLANNING_SOURCE = "https://servicios.jcyl.es/PlanPublica/"
PAGE_SIZE = 15
MAX_PAGES = 100


def _iso(value: str) -> str | None:
    value = " ".join((value or "").split())
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_planning_page(page: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Parse one Junta planning results page without deriving undocumented fields."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.cuadroAplicacion")
    if table is None:
        raise ValueError("Junta planning response lacks its results table")
    rows = []
    for tr in table.select("tr"):
        cells = tr.select("td")
        if len(cells) < 5:
            continue
        book_node = cells[0].select_one("span")
        instrument_node = cells[1].select_one("span")
        title = cells[4].get_text(" ", strip=True)
        if not title:
            continue
        publication_link = cells[2].select_one("a[onclick]")
        onclick = publication_link.get("onclick", "") if publication_link else ""
        identity = re.search(r"doGoBoletin\(['\"]([^'\"]+)['\"],\s*['\"]([^'\"]+)", onclick)
        if identity:
            document_id, source_key = identity.groups()
        else:
            document_id = source_key = hashlib.sha256(
                f"{cells[0].get_text(' ', strip=True)}|{title}|{cells[2].get_text(' ', strip=True)}".encode()
            ).hexdigest()[:20]
        raw_doc_link = next(
            (a["href"] for a in tr.select("a[href]") if "ldoc_files.do" in a.get("href", "")),
            None,
        )
        doc_link = None
        if raw_doc_link:
            parsed_link = urlsplit(urljoin(PLANNING_SOURCE, raw_doc_link))
            # The archive inserts a session token into links. Strip this volatile
            # path segment while keeping the document ID query parameter.
            stable_path = re.sub(r";jsessionid=[^/?;]+", "", parsed_link.path, flags=re.I)
            doc_link = urlunsplit((parsed_link.scheme, parsed_link.netloc, stable_path, parsed_link.query, ""))
        book = book_node.get("title", "") if book_node else cells[0].get_text(" ", strip=True)
        instrument = instrument_node.get("title", "") if instrument_node else cells[1].get_text(" ", strip=True)
        rows.append({
            "id": f"jcyl-valdestillas-plan-{document_id}",
            "municipio": "Valdestillas",
            "codigo_ine": "47182",
            "titulo": title,
            "tipo": instrument or "planeamiento urbanístico",
            "categoria_original": book,
            "instrumento_original": instrument,
            "fecha_publicacion": _iso(cells[2].get_text(" ", strip=True)),
            "fecha_acuerdo": _iso(cells[3].get_text(" ", strip=True)),
            "url": page_url,
            "url_documento": doc_link,
            "source": "ayuntamiento",
            "origen": "archivo_planeamiento_junta_castilla_y_leon",
            "source_key": source_key,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El feed no proporciona geometría del expediente.",
        })
    return rows


def _page_url(offset: int) -> str:
    parts = urlsplit(PLANNING_URL)
    query = parse_qs(parts.query, keep_blank_values=True)
    query.update({
        "pager.size": [str(PAGE_SIZE)],
        "pager.reload": ["no"],
        "urlResults": ["searchVPubDocMuniPlau.do"],
        "pager.offset": [str(offset)],
        "bIncluirHist": ["S"],
    })
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), ""))


class ValdestillasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://valdestillas.sedelectronica.es")

    def _planning_records(self) -> list[dict]:
        records: dict[str, dict] = {}
        for page_number in range(MAX_PAGES):
            page_url = _page_url(page_number * PAGE_SIZE)
            request = Request(page_url, headers={
                "User-Agent": self.config.get("user_agent", "homes-municipio-valdestillas/1.0")
            })
            with urlopen(request, timeout=30) as response:
                body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise ValueError("Junta planning response exceeds size limit")
                page = body.decode(response.headers.get_content_charset() or "utf-8")
                rows = parse_planning_page(page, page_url)
            if not rows:
                break
            for row in rows:
                records.setdefault(row["id"], row)
            if len(rows) < PAGE_SIZE:
                break
        else:
            raise ValueError("Junta planning feed exceeded page limit")
        if not records:
            raise ValueError("Junta planning feed returned no municipal records")
        return list(records.values())

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
