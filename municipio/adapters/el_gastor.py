"""El Gastor's official PBOM document inventory and disabled licence hooks."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = (
    "https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/"
    "planeamiento-urbanistico/ayuntamientos/el-gastor/pbom/"
)
PLANNING_HOST = "www.dipucadiz.es"
DOCUMENT_PATH = "/export/sites/default/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/el-gastor/documentos/"


class _DocumentLinks(HTMLParser):
    """Collect only the PDFs in El Gastor's PBOM documents directory."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            self._href = href
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            title = " ".join("".join(self._text).split())
            self.links.append((self._href, title))
            self._href = None
            self._text = []


def parse_planning_documents(page: str, page_url: str = PLANNING_URL) -> list[dict[str, str]]:
    parser = _DocumentLinks()
    parser.feed(page)
    records: dict[str, dict[str, str]] = {}
    for href, label in parser.links:
        absolute = urljoin(page_url, href)
        parsed = urlparse(absolute)
        if parsed.scheme != "https" or parsed.hostname != PLANNING_HOST:
            continue
        if not parsed.path.startswith(DOCUMENT_PATH) or not parsed.path.lower().endswith(".pdf"):
            continue
        filename = parsed.path.rsplit("/", 1)[-1]
        title = label or filename.rsplit(".", 1)[0].replace("_", " ")
        # Generic official link text is retained and disambiguated by filename.
        if title.lower() in {"documento completo", "documento"}:
            title = f"{title} — {filename.rsplit('.', 1)[0]}"
        record_id = "el-gastor-pbom-" + hashlib.sha256(absolute.encode("utf-8")).hexdigest()[:20]
        records.setdefault(record_id, {
            "id": record_id,
            "municipio": "El Gastor",
            "codigo_ine": "11018",
            "titulo": title,
            "tipo": "documentación del PBOM",
            "url": absolute,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "portal_pbom_diputacion_cadiz",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return list(records.values())


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


class ElGastorAyuntamientoAdapter(AyuntamientoAdapter):
    """Portal hooks used by the municipal runner; notice capture is shared Gestiona."""

    def _planning_records(self) -> list[dict[str, str]]:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-el-gastor/1.0")})
        with urlopen(request, timeout=40) as response:
            if urlparse(response.url).hostname != PLANNING_HOST:
                raise ValueError("El portal PBOM redirigió fuera de dipucadiz.es")
            page = response.read().decode("utf-8", "replace")
            final_url = response.url
        rows = parse_planning_documents(page, final_url)
        if not rows:
            raise ValueError("El portal PBOM no publicó documentos PDF reconocibles")
        return rows

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows = self._planning_records()
        _write_jsonl(out_jsonl, rows)
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "official_pbom_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text(json.dumps({"source": PLANNING_URL, "rows": result["count"]}, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        _write_jsonl(out_jsonl, [])
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
