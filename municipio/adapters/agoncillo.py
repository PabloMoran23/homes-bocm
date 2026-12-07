"""Official Agoncillo notice board and current General Plan revision feed."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://agoncillo.org/index.php/ayuntamiento/revision-del-plan-general"
PLANNING_ARCHIVE_URL = (
    "https://agoncillo.org/index.php/ayuntamiento/revision-del-plan-general/"
    "category/23-documentos-segunda-informacion-publica"
)
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: list[tuple[str, str]] = []
        self._href: str | None = None
        self._anchor_text: list[str] = []
        self.text: list[str] = []
        self.description: list[str] = []
        self._skip = 0
        self._description_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in {"head", "script", "style"}:
            self._skip += 1
        if tag == "div":
            if "pd-cdesc" in (dict(attrs).get("class") or "").split():
                self._description_depth = 1
            elif self._description_depth:
                self._description_depth += 1
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._anchor_text = []

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.text.append(data)
            if self._description_depth:
                self.description.append(data)
        if self._href is not None:
            self._anchor_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"head", "script", "style"} and self._skip:
            self._skip -= 1
        if tag == "div" and self._description_depth:
            self._description_depth -= 1
        if tag == "a" and self._href is not None:
            label = " ".join(" ".join(self._anchor_text).split())
            self.anchors.append((label, self._href))
            self._href = None
            self._anchor_text = []


def _published_date(text: str) -> str | None:
    match = re.search(r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})\b", text, re.I)
    if not match:
        return None
    try:
        return date(int(match.group(3)), MONTHS[match.group(2).lower()], int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_planning_record(page_html: str, archive_html: str, *, planning_url: str = PLANNING_URL,
                          archive_url: str = PLANNING_ARCHIVE_URL) -> dict[str, Any]:
    page, archive = _Page(), _Page()
    page.feed(page_html)
    archive.feed(archive_html)
    text = " ".join(" ".join(page.text).split())
    description = " ".join(" ".join(page.description).split())
    if "revisión del plan general municipal de agoncillo" not in text.lower():
        raise ValueError("La página municipal ya no acredita la revisión del Plan General de Agoncillo")
    if not any("segunda información pública" in label.lower() for label, _ in page.anchors):
        raise ValueError("La página no enlaza el archivo de la segunda información pública")
    docs: dict[str, dict[str, str]] = {}
    for label, href in archive.anchors:
        if "download=" not in href.lower():
            continue
        url = urljoin(archive_url, href)
        if urlparse(url).hostname != "agoncillo.org":
            continue
        url = url.split("#", 1)[0]
        file_label = label.strip()
        if not file_label or file_label.lower() == "descarga":
            continue
        docs.setdefault(url, {"titulo": file_label, "url": url})
    if not docs:
        raise ValueError("El archivo municipal no expone documentos descargables")
    return {
        "id": "agoncillo-proy-" + hashlib.sha256(planning_url.encode()).hexdigest()[:16],
        "municipio": "Agoncillo",
        "codigo_ine": "26002",
        "titulo": "Revisión del Plan General Municipal de Agoncillo",
        "tipo": "planeamiento_urbanistico",
        "fase": "segunda información pública",
        "fecha": None,
        "fecha_acuerdo": _published_date(description),
        "fecha_publicacion": None,
        "url": planning_url,
        "url_documento": archive_url,
        "source": "ayuntamiento",
        "origen": "expediente_municipal_revision_plan_general",
        "descripcion": description,
        "documentos": list(docs.values()),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría asociada al expediente municipal.",
    }


class AgoncilloAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://agoncillo.sedelectronica.es")

    def _fetch(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-agoncillo/1.0")})
        with urlopen(request, timeout=30) as response:
            body = response.read(5_000_001)
            if len(body) > 5_000_000:
                raise ValueError("La página municipal supera el límite de lectura de 5 MB")
            return body.decode(response.headers.get_content_charset() or "utf-8", "replace")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        page_url = str(self.config.get("planning_url") or PLANNING_URL)
        archive_url = str(self.config.get("planning_archive_url") or PLANNING_ARCHIVE_URL)
        row = parse_planning_record(self._fetch(page_url), self._fetch(archive_url),
                                    planning_url=page_url, archive_url=archive_url)
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": page_url, "documents": len(row["documentos"]),
                "publication_ready": False}

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
