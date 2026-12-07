"""Official planning documents and non-sensitive municipal outputs for Villanueva de la Jara."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


DEFAULT_PLANNING_URL = (
    "https://villanuevadelajara.sedelectronica.es/transparency/"
    "f24bfb9b-1c1f-401c-9da3-4afe26444051/"
)
BOARD_URL = "https://villanuevadelajara.sedelectronica.es/board/"
_UUID = re.compile(r"/preview-document/([0-9a-f-]{36})(?:[/?#]|$)", re.I)


def parse_planning_documents(page: str, page_url: str = DEFAULT_PLANNING_URL) -> list[dict]:
    """Return the official linked files on the POM transparency page."""
    soup = BeautifulSoup(page, "html.parser")
    docs: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        match = _UUID.search(urlparse(href).path)
        if not match or urlparse(href).hostname != "villanuevadelajara.sedelectronica.es":
            continue
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if not title:
            continue
        doc_id = match.group(1).lower()
        docs.setdefault(doc_id, {"id": doc_id, "titulo": title, "url": href})
    return list(docs.values())


class VillanuevaDeLaJaraAdapter(AyuntamientoAdapter):
    """Capture the official POM documentation page as municipal planning output."""

    def _planning(self) -> list[dict]:
        url = str(self.config.get("planning_url") or DEFAULT_PLANNING_URL)
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-villanueva-de-la-jara/1.0")},
        )
        response.raise_for_status()
        docs = parse_planning_documents(response.text, url)
        if not docs:
            raise ValueError(f"El feed oficial POM no contiene documentos: {url}")
        return [{
            "id": "villanueva-de-la-jara-pom",
            "municipio": "Villanueva de la Jara",
            "titulo": "Plan de Ordenación Municipal (POM)",
            "tipo": "planeamiento_urbanistico",
            "url": url,
            "source": "ayuntamiento",
            "origen": "portal_municipal_transparencia",
            "documentos": docs,
        }]

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        temp.replace(path)
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
