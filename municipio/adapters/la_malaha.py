"""La Malahá Gestiona notices and the official municipal PGOU inventory."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PGOU_URL = "https://www.lamalaha.com/pgou/"


def parse_pgou(html: str) -> list[dict[str, Any]]:
    """Return the published PGOU inventory without inferring dates or geometry."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.find("main") or soup
    documents: dict[str, dict[str, str]] = {}
    for link in content.select("a[href]"):
        url = urljoin(PGOU_URL, link["href"])
        parsed = urlparse(url)
        if parsed.hostname != "www.lamalaha.com" or not parsed.path.lower().endswith(".pdf"):
            continue
        title = link.get_text(" ", strip=True) or PurePosixPath(parsed.path).name
        if not title:
            continue
        canonical = url.split("#", 1)[0]
        documents.setdefault(canonical, {"titulo": title, "url": canonical})
    if len(documents) != 4:
        raise ValueError(f"Expected four official PGOU PDFs; found {len(documents)}")
    identity = PGOU_URL
    return [{
        "id": "la-malaha-proyecto-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "municipio": "La Malahá",
        "codigo_ine": "18126",
        "titulo": "PGOU 2019 de La Malahá",
        "tipo": "PGOU",
        "fecha": None,
        "fecha_publicacion": None,
        "url": PGOU_URL,
        "documentos": list(documents.values()),
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_municipal",
        "publication_ready": False,
        "geometry_status": "No se publica geometría en esta página",
    }]


class LaMalahaAyuntamientoAdapter(AyuntamientoAdapter):
    """Portal adapter required by the municipal pipeline.

    Notices are read by ``municipio.gestiona_board`` as configured in the
    manifest. Project capture reads the official PGOU document inventory;
    licence capture remains disabled because no public licence register was
    verified.
    """

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PGOU_URL, timeout=30, headers={"User-Agent": "homes-municipio-la-malaha/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(PGOU_URL).hostname:
            raise ValueError("Unexpected redirect while reading the official PGOU page")
        rows = parse_pgou(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PGOU_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "Licence capture is disabled")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
