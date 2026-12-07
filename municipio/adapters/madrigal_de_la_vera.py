"""Official planning documents and public notices for Madrigal de la Vera."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


DEFAULT_URBANISMO_URL = "https://www.madrigaldelavera.es/%C3%A1reas-y-servicios/urbanismo/"
ALLOWED_HOST = "www.madrigaldelavera.es"


def parse_planning_documents(page: str, page_url: str = DEFAULT_URBANISMO_URL) -> list[dict]:
    """Return every linked planning document from the municipal urbanism index."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "").strip()
        label = anchor.get_text(" ", strip=True)
        target = urljoin(page_url, href)
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
            continue
        if "/app/download/" not in parsed.path:
            continue
        if not parsed.path.lower().endswith((".pdf", ".zip")):
            continue
        # The index heading describes the associated plan/modification and is
        # useful where the visible document filename is abbreviated.
        heading = anchor.find_previous(["h2", "h3", "h4"])
        section = heading.get_text(" ", strip=True) if heading else "Planeamiento urbanístico"
        title = label or Path(parsed.path).name
        identity = hashlib.sha256(target.encode("utf-8")).hexdigest()[:20]
        record_id = f"madrigal-plan-{identity}"
        records.setdefault(record_id, {
            "id": record_id,
            "municipio": "Madrigal de la Vera",
            "codigo_ine": "10111",
            "titulo": title,
            "tipo": "documento de planeamiento urbanístico",
            "descripcion": section,
            "url": target,
            "inventory_url": page_url,
            "documentos": [{"titulo": title, "url": target}],
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not records:
        raise ValueError(f"No planning documents found in official index {page_url}")
    return list(records.values())


class MadrigalDeLaVeraAyuntamientoAdapter(AyuntamientoAdapter):
    def _write(self, path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        url = str(self.config.get("urbanismo_url") or DEFAULT_URBANISMO_URL)
        response = requests.get(
            url, timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-madrigal-de-la-vera/1.0")},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != ALLOWED_HOST:
            raise ValueError(f"Unexpected planning index redirect: {response.url}")
        rows = parse_planning_documents(response.text, response.url)
        result = self._write(out_jsonl, rows)
        result["coverage"] = "official_municipal_urbanism_document_index"
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        result = self._write(out_jsonl, [])
        result.update({"disabled": True, "reason": "No verified public licence register"})
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
