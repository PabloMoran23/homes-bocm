"""Jarandilla de la Vera: Gestiona announcements and SITEX planning record."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITEX_INDEX_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
SITEX_PLAN_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/40447"
SITEX_DOCUMENT_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/downloaddocumento/14273"
BOARD_URL = "https://jarandilladelavera.sedelectronica.es/board/"


def _date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


class JarandillaDeLaVeraAyuntamientoAdapter(AyuntamientoAdapter):
    """Public captures for the municipal notice board and verified SITEX plan."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            user_agent=str(self.config.get("user_agent", "homes-municipio-jarandilla-de-la-vera/1.0")),
        )

    @staticmethod
    def parse_project_index(html: str) -> list[dict]:
        soup = BeautifulSoup(html, "html.parser")
        rows = []
        seen: set[str] = set()
        for tr in soup.select('tr[id^="figura_"]'):
            cells = tr.find_all("td")
            if len(cells) < 6:
                continue
            deposit, reference, territory, status = (cell.get_text(" ", strip=True) for cell in cells[1:5])
            if "Jarandilla de la Vera" not in territory:
                continue
            figure_id = tr.get("id", "").removeprefix("figura_")
            anchor = cells[-1].find("a", href=True)
            if not figure_id.isdigit() or not reference or not anchor:
                raise ValueError("Fila SITEX de Jarandilla sin ID, referencia o enlace")
            if figure_id in seen:
                continue
            seen.add(figure_id)
            rows.append({
                "id": "jarandilla-sitex-" + figure_id,
                "municipio": "Jarandilla de la Vera",
                "codigo_ine": "10105",
                "titulo": "Planeamiento urbanístico " + reference,
                "tipo": "planeamiento_urbanistico" if territory == "Jarandilla de la Vera" else "planeamiento_territorial",
                "fase": status or None,
                "fecha": None,
                "fecha_deposito": _date(deposit),
                "url": urljoin(SITEX_INDEX_URL, anchor["href"]),
                "source": "ayuntamiento",
                "origen": "SITEX_registro_instrumentos_planeamiento",
                "expediente": reference,
                "descripcion": territory,
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El registro SITEX no proporciona geometría de expediente en la ficha pública.",
            })
        if not rows:
            raise ValueError("El registro SITEX ya no muestra instrumentos de planeamiento de Jarandilla")
        return rows

    @staticmethod
    def parse_plan(html: str) -> list[dict]:
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text(" ", strip=True)
        if "Jarandilla de la Vera" not in text or "NNSS.M-033" not in text or "INFORMACIÓN GENERAL" not in text:
            raise ValueError("SITEX no contiene la ficha esperada de Jarandilla NNSS.M-033")

        def table_values() -> dict[str, str]:
            values = {}
            for row in soup.select("tr"):
                heading = row.find("th")
                value = row.find("td")
                if heading and value:
                    values[heading.get_text(" ", strip=True)] = value.get_text(" ", strip=True)
            return values

        general = table_values()
        more = table_values()
        title = general.get("Figura urbanística")
        reference = more.get("Referencia")
        if not title or reference != "NNSS.M-033":
            raise ValueError("SITEX ficha sin título o referencia de expediente")
        dates = {}
        for row in soup.select("table"):
            headers = [x.get_text(" ", strip=True) for x in row.select("th")]
            if headers[:2] == ["Fecha del trámite", "Trámite"]:
                for tr in row.select("tr")[1:]:
                    cells = tr.find_all(["td", "th"])
                    if len(cells) >= 2:
                        dates[cells[1].get_text(" ", strip=True)] = _date(cells[0].get_text(" ", strip=True))
                break
        documents = []
        for anchor in soup.select("a[href]"):
            href = anchor.get("href", "")
            label = anchor.get_text(" ", strip=True)
            if "downloaddocumento/14273" in href:
                documents.append({"titulo": label or "Memoria justificativa", "url": urljoin(SITEX_PLAN_URL, href)})
            elif "bop.dip-caceres.es/bop/anuncio.html?csv=BOP-2024-3290" in href or "doe.juntaex.es/pdfs/doe/2024/1210o/24081012.pdf" in href:
                documents.append({"titulo": label, "url": href})
        return [{
            "id": "jarandilla-sitex-NNSS.M-033",
            "municipio": "Jarandilla de la Vera",
            "codigo_ine": "10105",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": more.get("Estado"),
            "fecha": None,
            "fecha_aprob": _date(more.get("Fecha AD")),
            "fecha_publicacion": dates.get("Publicación en DOE de la aprobación definitiva"),
            "url": SITEX_PLAN_URL,
            "url_documento": documents[0]["url"] if documents else SITEX_DOCUMENT_URL,
            "documentos": documents,
            "source": "ayuntamiento",
            "origen": "SITEX_planeamiento",
            "expediente": reference,
            "descripcion": title,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "SITEX publica una ficha de planeamiento sin geometría de expediente utilizable en esta captura.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(SITEX_INDEX_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-jarandilla-de-la-vera/1.0")})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Respuesta SITEX superior al límite revisado")
            rows = self.parse_project_index(body.decode(response.headers.get_content_charset() or "utf-8"))
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SITEX_INDEX_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Licencias no habilitadas; no se verificó un registro público fiable."}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
