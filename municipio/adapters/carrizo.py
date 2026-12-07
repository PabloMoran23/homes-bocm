"""Inventario oficial de planeamiento publicado por el Ayuntamiento de Carrizo."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://aytocarrizo.es/normativa-urbanistica/"
MUNICIPAL_HOST = "aytocarrizo.es"


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((" ".join("".join(self._text).split()), self._href))
            self._href = None
            self._text = []


def parse_planning_inventory(document: str) -> list[dict[str, object]]:
    """Return the municipality's published NUM and specifically named amendment."""
    parser = _Links()
    parser.feed(document)
    records: dict[str, dict[str, object]] = {}
    for label, href in parser.links:
        title = re.sub(r"\s+", " ", label).strip()
        if not title:
            continue
        target = urljoin(PLANNING_URL, href)
        parsed = urlparse(target)
        if parsed.hostname not in {MUNICIPAL_HOST, "www.aytocarrizo.es", "www.jcyl.es", "bocyl.jcyl.es"}:
            continue
        lower = title.casefold()
        if "normas urbanísticas municipales" in lower and "modificación" not in lower:
            kind = "Normas Urbanísticas Municipales"
        elif "modificación puntual n.º 1" in lower or "modificación puntual nº 1" in lower:
            kind = "Modificación puntual n.º 1 de las Normas Urbanísticas Municipales"
        else:
            continue
        key = "carrizo-plan-" + hashlib.sha256((kind + "|" + target).encode()).hexdigest()[:16]
        records.setdefault(key, {
            "id": key,
            "municipio": "Carrizo",
            "codigo_ine": "24039",
            "titulo": title,
            "tipo": kind,
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING_URL,
            "url_documento": target,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "No se publica geometría vinculada en este inventario",
        })
    if not records:
        raise ValueError("El inventario municipal ya no expone NUM ni modificación puntual n.º 1")
    return list(records.values())


class CarrizoAyuntamientoAdapter(AyuntamientoAdapter):
    """Adaptador de planeamiento; los avisos usan el lector Gestiona compartido."""

    def _planning(self) -> list[dict[str, object]]:
        request = Request(PLANNING_URL, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-carrizo/1.0")
        })
        with urlopen(request, timeout=30) as response:
            if urlparse(response.url).hostname not in {MUNICIPAL_HOST, "www.aytocarrizo.es"}:
                raise ValueError("Redirección inesperada del inventario urbanístico")
            body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError("Inventario urbanístico supera el tamaño máximo")
        return parse_planning_inventory(body.decode("utf-8", "replace"))

    @staticmethod
    def _write(path: Path, rows: list[dict[str, object]]) -> dict[str, object]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._write(out_jsonl, self._planning())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)
