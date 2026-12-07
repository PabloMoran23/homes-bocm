"""Official Alcàsser planning inventory and shared Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter

URBANISM_URL = "https://www.alcasser.es/es/pagina/area-urbanismo"
PLAN_DOCUMENT = "https://www.alcasser.es/sites/www.alcasser.es/files/Normas_Urban%C3%ADsticas_actualizadas_28092026_conselleria_0.pdf"
ALLOWED_HOST = "www.alcasser.es"


def parse_projects(html: str, page_url: str = URBANISM_URL) -> list[dict]:
    """Keep the municipal general plan and its official document links."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(soup.stripped_strings)
    if "Plan general de ordenación urbana" not in text and "PLA GENERAL" not in text:
        raise ValueError("Alcàsser urbanism page no longer identifies its general plan")
    docs = {}
    for link in soup.select("a[href]"):
        title = link.get_text(" ", strip=True)
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != ALLOWED_HOST:
            continue
        if ".pdf" not in parsed.path.lower():
            continue
        if any(term in (title + " " + parsed.path).lower() for term in ("orden", "plan", "urban", "planta", "arqueolog")):
            docs.setdefault(target, {"titulo": title, "url": target})
    if not docs:
        raise ValueError("No linked official planning documents found")
    identity = "alcasser-pgou"
    return [{
        "id": identity + "-" + hashlib.sha256(URBANISM_URL.encode()).hexdigest()[:12],
        "municipio": "Alcàsser", "codigo_ine": "46015",
        "titulo": "Plan General de Ordenación Urbana de Alcàsser",
        "tipo": "planeamiento_urbanistico", "url": URBANISM_URL,
        "documentos": sorted(docs.values(), key=lambda item: item["url"]),
        "source": "ayuntamiento", "origen": "area_municipal_urbanismo",
        "publication_ready": False,
        "geometry_status": "No se publican geometrías verificadas en la ficha consultada",
    }]


class AlcasserAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path):
        request = Request(URBANISM_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-alcasser/1.0")})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != ALLOWED_HOST:
                raise ValueError("Unexpected Alcàsser planning redirect")
            body = response.read(3_000_001)
            if len(body) > 3_000_000:
                raise ValueError("Alcàsser planning page exceeds bounded response size")
            rows = parse_projects(body.decode(response.headers.get_content_charset() or "utf-8"), response.geturl())
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": URBANISM_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public register of granted licences verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
