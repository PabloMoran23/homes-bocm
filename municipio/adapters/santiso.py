"""Official planning record linked from Santiso's municipal PXOM page."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_PAGE = "https://santiso.gal/xestion-administracion/pxom/"
SIOTUGA_INVENTORY = "https://siotuga.xunta.gal/siotuga/inventario"
PXOM_DOCUMENT = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/SANTISO/documents/27922no001.pdf"


def parse_planning_page(page_html: str, page_url: str = PLANNING_PAGE) -> list[dict]:
    """Return the documented PXOM record only when the municipal page links SIOTUGA."""
    soup = BeautifulSoup(page_html, "html.parser")
    links = {
        a.get("href", "").strip()
        for a in soup.select("a[href]")
        if "planeamentourbanistico.xunta.es/siotuga/inventario" in a.get("href", "")
        or "siotuga.xunta.gal/siotuga/inventario" in a.get("href", "")
    }
    if not links:
        raise ValueError("Municipal PXOM page no longer links the official SIOTUGA inventory")
    if urlparse(page_url).hostname != "santiso.gal":
        raise ValueError("Unexpected municipal PXOM page host")
    identifier = hashlib.sha256(PXOM_DOCUMENT.encode("utf-8")).hexdigest()[:16]
    return [{
        "id": f"santiso-proy-{identifier}",
        "municipio": "Santiso",
        "codigo_ine": "15079",
        "titulo": "Plan Xeral de Ordenación Municipal de Santiso (PXOM)",
        "tipo": "PXOM",
        "fecha": None,
        "fecha_aprob": "2014-11-21",
        "fecha_publicacion": "2014-12-09",
        "url": page_url,
        "url_inventario": SIOTUGA_INVENTORY,
        "url_documento": PXOM_DOCUMENT,
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal_vigente",
        "publication_ready": False,
        "geometry_status": "No se publica geometría de expediente en la fuente enlazada",
    }]


class SantisoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://santiso.gal")

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        url = str(self.config.get("planning_url") or PLANNING_PAGE)
        request = Request(url, headers={"User-Agent": "homes-municipio-santiso/1.0"})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != "santiso.gal":
                raise ValueError("Unexpected redirect from municipal PXOM page")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Municipal PXOM page exceeds response limit")
            rows = parse_planning_page(body.decode(response.headers.get_content_charset() or "utf-8"), response.geturl())
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
