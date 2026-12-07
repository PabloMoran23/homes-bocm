"""Municipal planning archive and shared Gestiona announcement reader."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from typing import Any

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://www.sanlorenzodelaparrilla.es/ayuntamiento/normativa-urbanistica"
_PLANNING_PATH = "/wp-content/uploads/normativa_urbanistica/"
_MODIFICATION = re.compile(r"/3_Modificaciones_puntuales/(\d{4}-\d{2}-\d{2}_MP-\d+)(?:/|$)")
_USER_AGENT = "homes-municipio-san-lorenzo-de-la-parrilla/1.0"


def parse_planning_inventory(document: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Group the official document archive into the DSUO and its modifications."""
    soup = BeautifulSoup(document, "html.parser")
    base_documents: list[dict[str, str]] = []
    modifications: dict[str, list[dict[str, str]]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname != "www.sanlorenzodelaparrilla.es" or _PLANNING_PATH not in parsed.path:
            continue
        item = {"titulo": anchor.get_text(" ", strip=True) or parsed.path.rsplit("/", 1)[-1], "url": href}
        match = _MODIFICATION.search(parsed.path)
        if match:
            modifications.setdefault(match.group(1), []).append(item)
        else:
            base_documents.append(item)

    if not base_documents or not modifications:
        raise ValueError("La página municipal ya no expone el DSUO y sus modificaciones")
    records: list[dict[str, Any]] = []

    def record(title: str, key: str, documents: list[dict[str, str]], description: str) -> None:
        if not documents:
            return
        documents.sort(key=lambda item: (
            "/1_Normativa/" not in urlparse(item["url"]).path
            and not any(token in urlparse(item["url"]).path.upper() for token in ("MODIFICACION", "PLANEAMIENTO")),
            item["url"],
        ))
        stable_id = "san-lorenzo-parrilla-plan-" + hashlib.sha256(key.encode()).hexdigest()[:16]
        records.append({
            "id": stable_id,
            "municipio": "San Lorenzo de la Parrilla",
            "codigo_ine": "16191",
            "titulo": title,
            "tipo": "planeamiento urbanístico",
            "url": page_url,
            "url_documento": documents[0]["url"],
            "documentos": documents,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "descripcion": description,
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_aprob": None,
            "fecha_en_ruta": None,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El inventario documental no publica geometría de expediente",
        })

    record("Delimitación de Suelo Urbano de San Lorenzo de la Parrilla (DSUO)", "dsuo", base_documents,
           "Documento normativo y planos del planeamiento municipal vigente, según el archivo oficial municipal.")
    for key, docs in sorted(modifications.items()):
        number = key.rsplit("MP-", 1)[-1]
        record(f"Modificación puntual {number} del DSUO de San Lorenzo de la Parrilla", key, docs,
               f"Documentación publicada por el Ayuntamiento en el archivo de modificaciones puntuales ({key}).")
        records[-1]["fecha_en_ruta"] = key[:10]
    return records


class SanLorenzoDeLaParrillaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sanlorenzodelaparrilla.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": _USER_AGENT})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != "www.sanlorenzodelaparrilla.es":
                raise ValueError("Redirección fuera del dominio municipal en inventario de planeamiento")
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("La página municipal de planeamiento supera el límite de lectura")
            document = raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
        rows = parse_planning_inventory(document, response.geturl())
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
