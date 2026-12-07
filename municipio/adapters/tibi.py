"""Official Tibi planning inventory adapter; announcements use shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

URBANISMO_URL = "https://www.tibi.es/informacion/urbanismo/"
USER_AGENT = "homes-municipio-tibi/1.0"


def parse_planning_inventory(page: str, source_url: str = URBANISMO_URL) -> list[dict[str, Any]]:
    """Return linked, named municipal planning matters from the official inventory.

    This deliberately excludes application forms, generic notices and third-party
    surveys. The official page groups records under its urban-planning sections.
    """
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one(".entry-content") or soup.select_one("main")
    if main is None:
        raise ValueError("Tibi urbanism inventory content not found")
    records: dict[str, dict[str, Any]] = {}
    for anchor in main.select("a[href]"):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        target = urljoin(source_url, anchor.get("href", ""))
        lower = title.casefold()
        if not title or not any(token in lower for token in (
            "plan especial de protección", "plan especial de proteccion",
            "proyecto urbanización finca terol", "proyecto urbanizacion finca terol",
            "proyecto urbanización maig", "proyecto urbanizacion maig",
            "texto consolidado planeamiento vigente", "texto consolidado del planeamiento",
        )):
            continue
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname not in {"www.tibi.es", "tibi.planifica.org"}:
            continue
        key = "tibi-plan-" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "municipio": "Tibi",
            "codigo_ine": "03129",
            "titulo": title,
            "tipo": "planeamiento o proyecto urbanístico",
            "url": source_url,
            "url_documento": target,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "No se publica geometría verificable en el inventario",
        })
    if not records:
        raise ValueError("Tibi urbanism inventory exposes no linked planning records")
    return list(records.values())


class TibiAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.tibi.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        source = str(self.config.get("urbanismo_url") or URBANISMO_URL)
        request = Request(source, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != "www.tibi.es":
                raise ValueError("Unexpected redirect from Tibi planning inventory")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Tibi planning inventory exceeds bounded response size")
            charset = response.headers.get_content_charset() or "utf-8"
        rows = parse_planning_inventory(body.decode(charset), source)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": source, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
