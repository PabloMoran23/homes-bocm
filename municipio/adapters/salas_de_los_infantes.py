"""Municipal planning archive for Salas de los Infantes.

The official site exposes a six-page "Reglamentos y Ordenanzas" archive. This
adapter retains explicit planning instruments and their source PDF links. The
Gestiona notice board itself is read by the shared ``gestiona_board`` reader.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_URL = "https://www.salasdelosinfantes.net/ayuntamiento/reglamentos-y-ordenanzas"
SITE_HOST = "www.salasdelosinfantes.net"
MAX_PAGES = 20
PLANNING_TITLE = re.compile(
    r"(?:normas[_\s.-]*subsidiarias|plan(?:[_\s.-]*(?:parcial|general|eamiento|pol[ií]gono|jard[ií]n))?|"
    r"est(?:udio)?[._\s-]*detalle|modific|nn[._\s-]*ss|ordobras|"
    r"convenio.*parque lara)",
    re.I,
)


def parse_planning_page(source_html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Return planning-document entries and the official next-page URL."""
    soup = BeautifulSoup(source_html, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if not title or title.lower().startswith("ordenanza") or not PLANNING_TITLE.search(title):
            continue
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != SITE_HOST or "/sites/default/files/" not in parsed.path:
            continue
        key = "salas-infantes-plan-" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "municipio": "Salas de los Infantes",
            "codigo_ine": "09330",
            "titulo": title,
            "tipo": "documento de planeamiento urbanístico",
            "url": target,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "archivo_municipal_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    next_anchor = soup.select_one("a[rel=next]")
    if next_anchor is None:
        next_anchor = next((a for a in soup.select("a[href]")
                            if "siguiente" in " ".join(a.get_text(" ", strip=True).split()).lower()), None)
    next_url = urljoin(page_url, next_anchor["href"]) if next_anchor and next_anchor.get("href") else None
    if next_url and (urlparse(next_url).hostname != SITE_HOST or urlparse(next_url).path != urlparse(PLANNING_URL).path):
        raise ValueError(f"Unexpected planning archive pagination target: {next_url}")
    return list(records.values()), next_url


class SalasDeLosInfantesAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.salasdelosinfantes.net")

    def backfill_proyectos(self, out_jsonl: Path):
        source = str(self.config.get("planning_url") or PLANNING_URL)
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-salas-de-los-infantes/1.0")}
        rows: dict[str, dict] = {}
        seen_pages: set[str] = set()
        page_url: str | None = source
        session = requests.Session()
        for _ in range(MAX_PAGES):
            if not page_url or page_url in seen_pages:
                break
            if urlparse(page_url).hostname != SITE_HOST:
                raise ValueError(f"Unexpected planning archive host: {page_url}")
            seen_pages.add(page_url)
            response = session.get(page_url, headers=headers, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != SITE_HOST:
                raise ValueError(f"Unexpected planning archive redirect: {response.url}")
            found, next_url = parse_planning_page(response.text, response.url)
            for record in found:
                rows.setdefault(record["id"], record)
            if next_url in seen_pages:
                raise ValueError("Planning archive pagination loop detected")
            page_url = next_url
        else:
            if page_url:
                raise ValueError("Planning archive exceeds configured page cap")
        if not rows:
            raise ValueError("Official planning archive exposed no planning documents")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": source, "pages": len(seen_pages), "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path):
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
