"""Guadalupe's municipal planning record in the Extremadura SITEX registry."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

SITEX_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/37025"


def parse_plan(html: str) -> list[dict]:
    """Return the verified municipal PGM entry, retaining the registry source."""
    import re
    from html import unescape

    text = " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())
    if "Guadalupe" not in text or "Plan General Municipal" not in text:
        raise ValueError("SITEX response no longer identifies Guadalupe's Plan General Municipal")
    if "37025" not in SITEX_URL:
        raise ValueError("Unexpected SITEX record identifier")
    return [{
        "id": "guadalupe-sitex-37025",
        "municipio": "Guadalupe",
        "codigo_ine": "10087",
        "titulo": "Plan General Municipal de Guadalupe",
        "tipo": "planeamiento_urbanistico",
        "url": SITEX_URL,
        "source": "ayuntamiento",
        "origen": "registro_sitex_extremadura",
        "publication_ready": False,
        "geometry_status": "No se obtuvo geometría desde la ficha registral.",
    }]


class GuadalupeAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path):
        request = Request(SITEX_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-guadalupe/1.0")})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SITEX record exceeds bounded response size")
            rows = parse_plan(body.decode(response.headers.get_content_charset() or "utf-8"))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SITEX_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
