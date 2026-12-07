"""Tivissa notice board and published municipal planning inventory."""
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

POUM_URL = "https://www.tivissa.cat/ajuntament/informacio/poum/"


class TivissaAyuntamientoAdapter(AyuntamientoAdapter):
    """The notices use the shared Gestiona reader; projects use the POUM list."""

    @staticmethod
    def parse_projects(page: str) -> list[dict]:
        soup = BeautifulSoup(page, "html.parser")
        rows = {}
        for tr in soup.select("tr"):
            cells = tr.find_all("td", recursive=False)
            if len(cells) < 3:
                continue
            link = cells[1].select_one("a[href]")
            if not link:
                continue
            href = link["href"]
            match = re.search(r"codintExp=(\d+)", href)
            if not match:
                continue
            source_url = "https://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=veure&codintExp=" + match.group(1) + "&fromPage=load"
            raw_date = cells[0].get_text(" ", strip=True)
            try:
                published = datetime.strptime(raw_date, "%d/%m/%Y").date().isoformat()
            except ValueError:
                published = None
            title = link.get_text(" ", strip=True)
            description = cells[2].get_text(" ", strip=True)
            rid = "tivissa-plan-" + hashlib.sha256(match.group(1).encode()).hexdigest()[:16]
            rows[rid] = {
                "id": rid, "municipio": "Tivissa", "codigo_ine": "43150",
                "titulo": title, "tipo": "planeamiento_urbanistico",
                "descripcion": description, "fecha_publicacion": published,
                "url": POUM_URL, "url_documento": source_url,
                "source": "ayuntamiento", "origen": "inventario_poum",
                "publication_ready": False, "geometry_status": "unavailable",
            }
        if not rows:
            raise ValueError("El inventario municipal del POUM no expone expedientes")
        return list(rows.values())

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(POUM_URL, timeout=30, headers={"User-Agent": "homes-municipio-tivissa/1.0"})
        response.raise_for_status()
        return self._write(out_jsonl, self.parse_projects(response.text))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "No se ha verificado un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

