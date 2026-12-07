"""Jérica municipal planning records and public source documents."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLAN_URL = "https://www.jerica.es/index.php/vivienda-y-urbanismo/plan-general-de-jerica"
UE7_URL = "https://www.jerica.es/index.php/vivienda-y-urbanismo/redelimitacion-de-la-unidad-de-ejecucion-de-suelo-urbano-ue-7-del-plan-general-de-jerica"
ALLOWED_HOST = "www.jerica.es"


def _documents(container, page_url: str) -> list[dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for anchor in container.select("a[href]"):
        href = quote(urljoin(page_url, anchor["href"]), safe=":/?&=#%+;,@!$'()*[]")
        parsed = urlparse(href)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != ALLOWED_HOST:
            continue
        if "/repositorio/documentos/" not in parsed.path and "download=" not in parsed.query:
            continue
        title = anchor.get_text(" ", strip=True)
        out.setdefault(href, {"titulo": title or parsed.path.rsplit("/", 1)[-1], "url": href})
    return list(out.values())


def parse_projects(plan_html: str, ue7_html: str) -> list[dict]:
    """Parse the two official municipal planning pages without inferring dates."""
    plan_soup = BeautifulSoup(plan_html, "html.parser")
    plan_block = plan_soup.select_one(".pd-category")
    if not plan_block or "Plan General de Jérica" not in plan_block.get_text(" ", strip=True):
        raise ValueError("La página municipal ya no expone el Plan General de Jérica")
    plan_text = plan_block.get_text(" ", strip=True)
    approval = re.search(r"sesión de (\d{1,2}) de ([a-záéíóú]+) de (\d{4})", plan_text, re.I)
    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
              "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10,
              "noviembre": 11, "diciembre": 12}
    approval_date = None
    if approval and approval.group(2).lower() in months:
        approval_date = date(int(approval.group(3)), months[approval.group(2).lower()],
                             int(approval.group(1))).isoformat()
    plan_docs = _documents(plan_block, PLAN_URL)
    if not plan_docs:
        raise ValueError("La página municipal del Plan General no expone documentos oficiales")

    ue_soup = BeautifulSoup(ue7_html, "html.parser")
    ue_block = ue_soup.select_one(".item-page")
    ue_text = ue_block.get_text(" ", strip=True) if ue_block else ""
    if "Redelimitación" not in ue_text or "UE 7" not in ue_text:
        raise ValueError("La página municipal ya no expone la redelimitación de la UE 7")
    ue_docs = _documents(ue_block, UE7_URL)
    if not ue_docs:
        raise ValueError("La página de la UE 7 no expone documentos oficiales")
    published = "2021-05-17" if any("20210517" in doc["url"] for doc in ue_docs) else None

    return [
        {
            "id": "jerica-proy-plan-general",
            "municipio": "Jérica", "codigo_ine": "12071",
            "titulo": "Texto Refundido del Plan General de Jérica",
            "tipo": "planeamiento_urbanistico", "fase": "aprobación definitiva",
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": approval_date,
            "url": PLAN_URL, "source": "ayuntamiento", "origen": "planeamiento_municipal",
            "descripcion": plan_text, "documentos": plan_docs,
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "La fuente municipal no publica geometría del expediente.",
        },
        {
            "id": "jerica-proy-ue-7-redelimitacion",
            "municipio": "Jérica", "codigo_ine": "12071",
            "titulo": 'Redelimitación de la Unidad de Ejecución de suelo urbano "UE 7" del Plan General de Jérica',
            "tipo": "planeamiento_urbanistico", "fase": None,
            "fecha": None, "fecha_publicacion": published, "fecha_aprob": None,
            "url": UE7_URL, "source": "ayuntamiento", "origen": "planeamiento_municipal",
            "descripcion": ue_text, "documentos": ue_docs,
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "La fuente municipal no publica geometría del expediente.",
        },
    ]


class JericaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.jerica.es")

    def _fetch(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-jerica/1.0")})
        with urlopen(request, timeout=30) as response:
            payload = response.read(4_000_001)
            if len(payload) > 4_000_000:
                raise ValueError("La página de planeamiento supera el límite de lectura")
            return payload.decode(response.headers.get_content_charset() or "utf-8")

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLAN_URL}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows = parse_projects(self._fetch(PLAN_URL), self._fetch(UE7_URL))
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
