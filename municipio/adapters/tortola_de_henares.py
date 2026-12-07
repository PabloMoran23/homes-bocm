"""Official planning record for Tórtola de Henares."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://tortoladehenares.es/areas/urbanismo/"
OFFICIAL_HOST = "tortoladehenares.es"


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.href: str | None = None
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.href is not None:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href is not None:
            self.links.append((" ".join("".join(self.text).split()), self.href))
            self.href = None


def parse_planning_page(page: str, page_url: str = PLANNING_URL) -> list[dict[str, object]]:
    """Extract the municipality's explicitly linked POM, rejecting changed pages."""
    parser = _Links()
    parser.feed(page)
    candidates: dict[str, str] = {}
    for label, href in parser.links:
        target = urljoin(page_url, href)
        parsed = urlparse(target)
        if (parsed.scheme != "https" or parsed.hostname != OFFICIAL_HOST
                or not parsed.path.lower().endswith(".pdf")
                or "plan-de-ordenacion-municipal-de-tortola-de-henares" not in parsed.path.lower()):
            continue
        candidates[target.split("#", 1)[0]] = label
    if not candidates:
        raise ValueError("Official Urbanismo page no longer links the Tórtola POM PDF")
    rows = []
    for url in sorted(candidates):
        ident = "tortola-de-henares-plan-" + hashlib.sha256(url.encode()).hexdigest()[:16]
        rows.append({
            "id": ident,
            "municipio": "Tórtola de Henares",
            "codigo_ine": "19286",
            "titulo": "Plan de Ordenación Municipal de Tórtola de Henares",
            "tipo": "Plan de Ordenación Municipal",
            "fase": None,
            "fecha": None,
            "url": PLANNING_URL,
            "url_documento": url,
            "documentos": [{"titulo": "Plan de Ordenación Municipal", "url": url}],
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal_vigente",
            "publication_ready": False,
            "geometry_status": "No geometry published on the verified municipal source page",
            "lat": None,
            "lon": None,
            "geometry": None,
        })
    return rows


class TortolaDeHenaresAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        request = Request(
            PLANNING_URL,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-tortola-de-henares/1.0")},
        )
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != OFFICIAL_HOST:
                raise ValueError("Unexpected redirect away from the municipal planning page")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Municipal planning page exceeds bounded response size")
            page = body.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
        rows = parse_planning_page(page, PLANNING_URL)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, object]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self._empty(out_jsonl)
