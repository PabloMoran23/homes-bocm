"""Public municipal board and SITEX planning record for Mirandilla."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen
import http.cookiejar

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&pes_cod=7&ent_id=1&idioma=1"
API_URL = "https://accede.dip-badajoz.es/sede/tablonElectronico.do"
SITEX_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37428"
USER_AGENT = "homes-municipio-mirandilla/1.0"
MAX_SECTIONS = 100


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _id(prefix: str, identity: str) -> str:
    return prefix + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def parse_board_payload(section: str, payload: dict[str, Any], board_url: str) -> list[dict[str, Any]]:
    """Convert all API rows in a section; client-side DataTables pages are not truncated."""
    if payload.get("error") or not isinstance(payload.get("listaDocumentos"), list) or not isinstance(payload.get("listaExpedientes"), list):
        raise ValueError(f"Invalid board payload for section {section}")
    parents = payload.get("listaSeccionesPadres") or []
    category = " / ".join(str(p.get("nombre", "")).strip() for p in parents if isinstance(p, dict) and p.get("nombre"))
    category = category or section
    rows: list[dict[str, Any]] = []
    for doc in payload["listaDocumentos"]:
        if not isinstance(doc, dict) or not doc.get("docId"):
            raise ValueError(f"Document without stable source ID in {section}")
        source_url = urljoin(board_url, str(doc.get("docUrl") or "" ).replace("&amp;", "&"))
        published = _iso(doc.get("docFpu"))
        expiry = _iso(doc.get("docFca"))
        row = {
            "id": _id("mirandilla-doc-", str(doc["docId"])),
            "fuente": "sede_dip_badajoz_mirandilla",
            "documento_id": str(doc["docId"]),
            "titulo": str(doc.get("docNom") or "").strip(),
            "url": source_url,
            "fecha_publicacion": published,
            "fecha_fin": expiry,
            "categoria": category,
            "procedimiento": None,
            "descripcion": None,
            "adjuntos": [{"url": source_url, "titulo": str(doc.get("docNom") or "").strip()}],
            "seccion": section,
            "raw": {k: v for k, v in doc.items() if k not in {"docUrl", "docNom", "docFpu", "docFca"}},
        }
        rows.append(row)
    for exp in payload["listaExpedientes"]:
        if not isinstance(exp, dict) or not exp.get("idExp"):
            raise ValueError(f"Expediente without stable source ID in {section}")
        identidad = str(exp.get("expedienteCodificado") or exp["idExp"])
        published = _iso(exp.get("fechaPublicacion"))
        expiry = _iso(exp.get("fechaCaducidad"))
        rows.append({
            "id": _id("mirandilla-exp-", identidad),
            "fuente": "sede_dip_badajoz_mirandilla",
            "documento_id": str(exp["idExp"]),
            "expediente": "/".join(x for x in (str(exp.get("anno") or ""), str(exp.get("codigo") or "")) if x),
            "titulo": str(exp.get("nombre") or "").strip(),
            "url": board_url,
            "fecha_publicacion": published,
            "fecha_fin": expiry,
            "fecha_creacion": _iso(exp.get("fechaCreacion")),
            "categoria": category,
            "procedimiento": exp.get("tipoDes"),
            "descripcion": exp.get("estadoDes") or None,
            "adjuntos": [],
            "seccion": section,
            "raw": {k: v for k, v in exp.items() if k not in {"nombre", "fechaPublicacion", "fechaCaducidad", "fechaCreacion", "tipoDes", "estadoDes"}},
        })
    return rows


class MirandillaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://mirandilla.es")

    @staticmethod
    def _open(opener, request: Request) -> bytes:
        with opener.open(request, timeout=40) as response:
            return response.read(5_000_001)

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        headers = {"User-Agent": USER_AGENT}
        page = self._open(opener, Request(board_url, headers=headers))
        if len(page) > 5_000_000:
            raise ValueError("Board page exceeded response limit")
        html = page.decode("iso-8859-1", "replace")
        token_match = re.search(r"value=['\"]([^'\"]+)['\"]\s+name=['\"]CSRFToken['\"]", html)
        root_match = re.search(r'var\s+codigoSeccionActual\s*=\s*["\']([^"\']+)', html)
        if not token_match or not root_match:
            raise ValueError(f"Official board shell or CSRF token unavailable: {board_url}")
        token = token_match.group(1)
        root = root_match.group(1)

        def post(section: str) -> dict[str, Any]:
            from urllib.parse import urlencode
            data = urlencode({"opcion": "consultar", "opc_id": "268", "ent_id": "1", "subseccion": section, "CSRFToken": token}).encode()
            req = Request(API_URL, data=data, headers={**headers, "Referer": board_url, "X-Requested-With": "XMLHttpRequest", "Accept": "application/json"})
            body = self._open(opener, req)
            if len(body) > 5_000_000:
                raise ValueError(f"Section response exceeded limit: {section}")
            return json.loads(body.decode("iso-8859-1"))

        first = post(root)
        sections = first.get("listaSubsecciones")
        if first.get("error") or not isinstance(sections, list):
            raise ValueError(f"Official board API rejected root section {root}")
        queue = [(str(item.get("cod")), str(item.get("nombre") or item.get("cod"))) for item in sections if isinstance(item, dict) and item.get("cod")]
        # This tab is explicitly for notices issued by unrelated authorities;
        # it is not part of the municipality's own publication surface.
        queue = [(code, name) for code, name in queue if code != "TAB_ADM"]
        seen: set[str] = set()
        rows: dict[str, dict[str, Any]] = {}
        for row in parse_board_payload(root, first, board_url):
            rows.setdefault(row["id"], row)
        truncated = False
        while queue:
            if len(seen) >= MAX_SECTIONS:
                truncated = True
                break
            section, _name = queue.pop(0)
            if section in seen:
                truncated = True
                continue
            seen.add(section)
            try:
                payload = post(section)
                children = payload.get("listaSubsecciones")
                if not isinstance(children, list):
                    raise ValueError("Missing subsections array")
                queue.extend((str(child.get("cod")), str(child.get("nombre") or child.get("cod"))) for child in children if isinstance(child, dict) and child.get("cod") and child.get("cod") not in seen)
                for row in parse_board_payload(section, payload, board_url):
                    rows.setdefault(row["id"], row)
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=len(seen), truncated=truncated)

    @staticmethod
    def parse_planning(html: str) -> list[dict[str, Any]]:
        clean = re.sub(r"<[^>]+>", " ", html)
        clean = re.sub(r"\s+", " ", clean)
        if "Mirandilla" not in clean or "Plan General Municipal" not in clean or "Vigente" not in clean:
            raise ValueError("SITEX page does not confirm the current Mirandilla Plan General")
        deposit = re.search(r"(\d{2}/\d{2}/\d{4})\s+Depósito en el Registro Administrativo de Instrumentos", clean)
        approval = re.search(r"Fecha AD\s*(\d{2}/\d{2}/\d{4})", clean)
        publication = re.search(r"Fecha de publicación AD\s*(\d{2}/\d{2}/\d{4})", clean)
        record_id = "37428"
        return [{
            "id": "mirandilla-sitex-pgm-37428", "municipio": "Mirandilla", "codigo_ine": "06084",
            "titulo": "Plan General Municipal de Mirandilla", "tipo": "Plan General Municipal",
            "fase": "vigente", "fecha": None,
            "fecha_aprob": _iso(approval.group(1)) if approval else None,
            "fecha_publicacion": _iso(publication.group(1)) if publication else None,
            "fecha_deposito": _iso(deposit.group(1)) if deposit else None,
            "url": SITEX_URL, "url_documento": SITEX_URL, "source": "SITEX Junta de Extremadura",
            "origen": "registro_autonomico_planeamiento", "sitex_id": record_id,
            "descripcion": "Instrumento vigente según el Seguimiento de Planeamiento Urbanístico de Extremadura.",
            "lat": None, "lon": None, "geometry": None, "publication_ready": False,
            "geometry_status": "El registro SITEX verificado no expone geometría en esta captura.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(SITEX_URL, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=40) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SITEX response exceeded limit")
            rows = self.parse_planning(body.decode(response.headers.get_content_charset() or "utf-8", "replace"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SITEX_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public granted-licence feed verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
