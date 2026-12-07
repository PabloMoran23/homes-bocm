"""Official municipal notices and GEVAMUR planning records for Ribamontán al Monte."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

GEVAMUR = "https://aplicacionesweb.cantabria.es/gevamur"
GEVAMUR_LIST = GEVAMUR + "/publico/expedientes/datatable"
GEVAMUR_DETAIL = GEVAMUR + "/publico/documentos/ver/"
MUNICIPAL_CODE = "62"  # GEVAMUR's municipal id for Ribamontán al Monte.
USER_AGENT = "homes-municipio-ribamontan-al-monte/1.0"


class RibamontanAlMonteAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read the complete active municipal board using the shared Wicket reader."""
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    @staticmethod
    def _write(out_jsonl: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    @staticmethod
    def _get(url: str) -> bytes:
        request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/html"})
        with urlopen(request, timeout=30) as response:
            data = response.read(3_000_001)
            if len(data) > 3_000_000:
                raise ValueError(f"GEVAMUR response exceeds 3 MB: {url}")
            return data

    @classmethod
    def _list_expedientes(cls, solo_crotu: str | None) -> list[dict[str, Any]]:
        rows: dict[str, dict[str, Any]] = {}
        start = 0
        length = 100
        while True:
            params = {
                "draw": "1", "start": str(start), "length": str(length),
                "tbRMunicipiosExpedientes.codMunic": MUNICIPAL_CODE,
            }
            if solo_crotu is not None:
                params["soloCrotu"] = solo_crotu
            data = json.loads(cls._get(GEVAMUR_LIST + "?" + urlencode(params)).decode("utf-8"))
            records = data.get("data")
            total = data.get("recordsFiltered")
            if not isinstance(records, list) or not isinstance(total, int):
                raise ValueError("GEVAMUR returned an invalid expediente page")
            for record in records:
                number = str(record.get("numeroexpediente") or "").strip()
                if not number or str(record.get("descMunic") or "").casefold() != "ribamontán al monte":
                    raise ValueError("GEVAMUR returned a record without the expected municipality or expediente")
                rows[number] = record
            if start + len(records) >= total:
                return list(rows.values())
            if not records or start >= 10_000:
                raise ValueError("GEVAMUR expediente pagination did not reach the advertised end")
            start += len(records)

    @classmethod
    def _project(cls, record: dict[str, Any]) -> dict[str, Any]:
        number = str(record["numeroexpediente"])
        detail_url = GEVAMUR_DETAIL + number
        soup = BeautifulSoup(cls._get(detail_url), "html.parser")
        headings = soup.select("h3")
        tipo = None
        for heading in headings:
            spans = heading.find_all("span")
            if len(spans) >= 2 and spans[0].get_text(" ", strip=True).rstrip(":") == "Tipología":
                tipo = spans[1].get_text(" ", strip=True)
                break
        attachments = []
        for row in soup.select("#tablaDocumentosPublicos tbody tr"):
            cells = row.find_all("td")
            link = row.select_one("a[href]")
            if cells and link:
                from urllib.parse import urljoin
                attachments.append({"titulo": cells[0].get_text(" ", strip=True), "url": urljoin(GEVAMUR + "/", link["href"])})
        bulletins = []
        for row in soup.select("#tablaBocs tbody tr"):
            cells = row.find_all("td")
            link = row.select_one("a[href]")
            if len(cells) >= 2 and link:
                bulletins.append({
                    "fecha_publicacion": cells[0].get_text(" ", strip=True) or None,
                    "url": link["href"],
                })
        title = str(record.get("denominacion") or number).strip()
        return {
            "id": "gevamur-ribamontan-al-monte-" + hashlib.sha256(number.encode()).hexdigest()[:20],
            "municipio": "Ribamontán al Monte", "codigo_ine": "39062",
            "titulo": title, "tipo": tipo,
            "fase": str(record.get("numeroFaseActual") or ""),
            "estado": record.get("estadoExpediente"),
            "fecha_publicacion": next((item["fecha_publicacion"] for item in bulletins if item["fecha_publicacion"]), None),
            "url": detail_url, "url_fuente": GEVAMUR + "/publico/expedientes/consultar",
            "expediente": number, "documentos": attachments, "boletines": bulletins,
            "source": "Gobierno de Cantabria GEVAMUR", "origen": "expedientes_urbanismo_publicos",
            "publication_ready": False, "geometry_status": "No se expone geometría en el registro público",
            "raw": {key: record.get(key) for key in (
                "fhFase1Inicio", "fhFase1Fin", "fase1Retraso", "fhFase2Inicio", "fhFase2Fin",
                "fhFase3Inicio", "fhFase3Fin", "fhFase5Inicio", "fhFase5Fin", "fhFase6Fin",
                "tecnico", "dePromotor", "estadoExpediente", "numeroFaseActual",
            )},
        }

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # GEVAMUR separates CROTU public cases and other public urbanism cases.
        records: dict[str, dict[str, Any]] = {}
        for filter_value in (None, "false"):
            for record in self._list_expedientes(filter_value):
                records[str(record["numeroexpediente"])] = record
        rows = [self._project(record) for record in records.values()]
        return {**self._write(out_jsonl, rows), "source": GEVAMUR_LIST, "coverage": "municipal_public_urbanism_expedientes"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])
