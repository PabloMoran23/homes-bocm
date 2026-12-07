"""Municipal adapter for Magallón's official planning and notice sources.

Notice capture uses the shared Gestiona reader configured in the manifest.
The municipal planning page exposes its PGOU and Plan Parcial document sets.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from html.parser import HTMLParser
import hashlib
import json
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://magallon.es/areas/urbanismo/"
DOCS = {
    "705-PGOU.pdf": ("Plan General de Ordenación Urbana de Magallón", "PGOU"),
    "706-PGOU.pdf": ("Plan General de Ordenación Urbana de Magallón", "PGOU"),
    "707-PGOU.pdf": ("Plan General de Ordenación Urbana de Magallón", "PGOU"),
    "708-PGOU.pdf": ("Plan General de Ordenación Urbana de Magallón", "PGOU"),
    "709-PGOU.pdf": ("Plan General de Ordenación Urbana de Magallón", "PGOU"),
    "710-MONTECILLO.pdf": ("Plan Parcial Polígono Montecillo", "Plan Parcial"),
    "711-MONTECILLO.pdf": ("Plan Parcial Polígono Montecillo", "Plan Parcial"),
}


class _PlanningLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href = ""
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href") or ""
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((self.href, " ".join("".join(self.text).split())))
            self.href = ""


class MagallonAdapter(AyuntamientoAdapter):
    """Adapter shell; notices are read by ``municipio.gestiona_board``."""

    @staticmethod
    def parse_projects(page: str) -> list[dict[str, Any]]:
        parser = _PlanningLinks()
        parser.feed(page)
        found: dict[str, dict[str, Any]] = {}
        for href, label in parser.links:
            filename = href.rsplit("/", 1)[-1]
            details = DOCS.get(filename)
            if not details:
                continue
            title, kind = details
            url = href if href.startswith("https://") else "https://magallon.es" + href
            if not url.startswith("https://magallon.es/wp-content/uploads/"):
                raise ValueError("Unexpected official planning document URL")
            key = kind
            rec = found.setdefault(key, {
                "id": "magallon-proy-" + hashlib.sha256(key.encode()).hexdigest()[:14],
                "municipio": "Magallón", "codigo_ine": "50153", "titulo": title,
                "tipo": kind, "fase": None, "fecha": None,
                "fecha_publicacion": None, "fecha_aprob": None,
                "url": PLANNING_URL, "source": "ayuntamiento",
                "origen": "planeamiento_municipal", "documentos": [],
                "descripcion": None, "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
                "geometry_status": "El índice municipal no publica geometría ni fechas de aprobación.",
            })
            if url not in {doc["url"] for doc in rec["documentos"]}:
                rec["documentos"].append({"titulo": label or filename, "url": url})
        if not found:
            raise ValueError("Magallón urbanismo page no longer exposes verified planning documents")
        return list(found.values())

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-magallon/1.0"})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Magallón urbanismo page exceeds response limit")
            charset = response.headers.get_content_charset() or "utf-8"
        return self._write(out_jsonl, self.parse_projects(body.decode(charset, "replace")))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

