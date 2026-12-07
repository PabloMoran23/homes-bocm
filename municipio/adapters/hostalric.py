"""Public Hostalric AOC e-TAULER and planning inventory reader."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "1708340003"
BOARD = f"https://tauler.seu-e.cat/inici?idEns={ENS}"
API = "https://tauler.seu-e.cat/api"
SEU_BOARD = "https://seu-e.cat/ca/web/hostalric/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
PLANNING_PAGE = "https://seu-e.cat/ca/web/hostalric/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"
PAGE_SIZE = 100


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return date.strptime(raw, fmt).isoformat()  # type: ignore[attr-defined]
        except (ValueError, AttributeError):
            pass
    # date.strptime is not available on all supported Python versions.
    from datetime import datetime
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_page(payload: dict[str, Any], ens: str = ENS) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-TAULER API page."""
    rows = []
    for item in payload.get("edictes", []):
        eid = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not eid or not title:
            continue
        detail_url = f"https://tauler.seu-e.cat/detall?idEns={ens}&idEdicte={urllib.parse.quote(eid)}"
        classifications = item.get("classificacions") or []
        categories = []
        for cls in classifications:
            if cls.get("concepte") not in (None, "Matèries", "Materias"):
                continue
            cat = " / ".join(str(cls.get(key)).strip() for key in ("categoria", "subcategoria") if cls.get(key))
            if cat and cat not in categories:
                categories.append(cat)
        rows.append({
            "id": f"aoc-hostalric-{eid}",
            "fuente": "aoc_e-tauler",
            "documento_id": eid,
            "url": detail_url,
            "titulo": title,
            "descripcion": item.get("descripcio") or None,
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": " | ".join(categories) or None,
            "categorias_originales": categories,
            "clasificaciones_originales": classifications,
            "estado_original": item.get("tags") or [],
            "procedimiento": None,
            "adjuntos": [],
        })
    return rows


class HostalricAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads active and historical notices from the municipality's AOC board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.hostalric.cat")

    @staticmethod
    def _fetch_json(url: str, *, data: bytes | None = None, fetch: Callable | None = None) -> dict[str, Any]:
        headers = {"User-Agent": "homes-municipio-hostalric/1.0", "Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers)
        if fetch:
            result = fetch(req)
            return json.loads(result.decode("utf-8") if isinstance(result, bytes) else result)
        with urllib.request.urlopen(req, timeout=45) as response:
            return json.loads(response.read().decode("utf-8"))

    @classmethod
    def _list_page(cls, ens: str, state: str, page: int, size: int, fetch: Callable | None = None) -> dict[str, Any]:
        query = urllib.parse.urlencode({"page": page, "size": size, "sort": "dataPublicacioEfectiva,desc", "ens": ens, "locale": "ca"})
        body = json.dumps({"conceptes": [], "cerca": "", "destacat": None, "state": state}).encode("utf-8")
        return cls._fetch_json(f"{API}/edictes?{query}", data=body, fetch=fetch)

    @classmethod
    def _detail(cls, ens: str, record: dict[str, Any]) -> dict[str, Any]:
        document_id = record["documento_id"]
        query = urllib.parse.urlencode({"ens": ens, "locale": "ca"})
        detail = cls._fetch_json(f"{API}/edictes/{urllib.parse.quote(document_id)}?{query}")
        refs = []
        for document in (detail.get("documents") or []) + (detail.get("adjunts") or []):
            uid = document.get("uuidDocument") or document.get("uuidEdicte") or document.get("uuidDiligencia")
            if uid:
                refs.append({"documento_id": uid,
                             "url": f"{API}/documents/{urllib.parse.quote(str(uid))}/info?ens={urllib.parse.quote(ens)}"})
        record["adjuntos"] = refs
        record["referencias"] = detail.get("referencies") or []
        evidence_url = f"{API}/edictes/{urllib.parse.quote(document_id)}/evidencia?ens={urllib.parse.quote(ens)}"
        record["url_evidencia"] = evidence_url
        req = urllib.request.Request(evidence_url, headers={"User-Agent": "homes-municipio-hostalric/1.0"})
        with urllib.request.urlopen(req, timeout=45) as response:
            evidence_xml = ET.fromstring(response.read())
        evidence = {}
        for node in evidence_xml.iter():
            if node.tag.rsplit("}", 1)[-1] == "Parametre":
                key = node.attrib.get("nom")
                if key in {"EXPEDIENTE", "FITXER", "DATA-PUBLICACIO"} and node.text:
                    evidence[key.lower().replace("-", "_")] = node.text.strip()
        record["evidencia"] = evidence
        record["expediente"] = evidence.get("expediente")
        record["archivo_nombre"] = evidence.get("fitxer")
        if detail.get("classificacions"):
            categories = []
            procedures = []
            provenance = []
            for cls in detail["classificacions"]:
                category = " / ".join(str(cls.get(key)).strip() for key in ("categoria", "subcategoria") if cls.get(key))
                concept = cls.get("concepte")
                if category and concept in ("Matèries", "Materias") and category not in categories:
                    categories.append(category)
                elif category and concept in ("Tipus de Document", "Tipo de Documento") and category not in procedures:
                    procedures.append(category)
                elif category and concept in ("Procedència", "Procedencia") and category not in provenance:
                    provenance.append(category)
            record["categorias_originales"] = categories
            record["categoria"] = " | ".join(categories) or record.get("categoria")
            record["clasificaciones_originales"] = detail["classificacions"]
            record["tipo_documento_original"] = " | ".join(procedures) or None
            record["procedencia_original"] = " | ".join(provenance) or None
        record["procedimiento"] = detail.get("procediment") or detail.get("procedimiento") or None
        return record

    @classmethod
    def read_board(cls, board_url: str, *, fetch: Callable | None = None, sleep: Callable[[float], None] = time.sleep,
                   delay_s: float = 0.05) -> BoardResult:
        """Read all active and finalized (archive) pages, without subject filters."""
        parsed_url = urllib.parse.urlparse(board_url)
        query = urllib.parse.parse_qs(parsed_url.query)
        ens = (query.get("idEns") or query.get("idens") or [ENS])[0]
        rows: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        for state in ("1", "2"):
            try:
                first = cls._list_page(ens, state, 0, PAGE_SIZE, fetch)
            except Exception:
                return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages_visited - 1), truncated=True)
            pages_visited += 1
            total_pages = int(first.get("totalPages") or 0)
            if total_pages < 1 and int(first.get("totalEdictes") or 0) > 0:
                truncated = True
                continue
            if total_pages > 10000:
                truncated = True
                continue
            for record in parse_page(first, ens):
                rows.setdefault(record["id"], record)
            for page in range(1, total_pages):
                if delay_s:
                    sleep(delay_s)
                try:
                    payload = cls._list_page(ens, state, page, PAGE_SIZE, fetch)
                except Exception:
                    truncated = True
                    break
                pages_visited += 1
                if int(payload.get("currentPage", page)) != page:
                    truncated = True
                    break
                page_rows = parse_page(payload, ens)
                if not page_rows and int(payload.get("totalEdictes") or 0):
                    truncated = True
                    break
                for record in page_rows:
                    rows.setdefault(record["id"], record)
        # Detail endpoints expose published document references, amendments and
        # evidence (including expediente and filename). Fetch those read-only
        # endpoints concurrently, keeping the listing usable if one detail fails.
        if fetch is None:
            with ThreadPoolExecutor(max_workers=8) as pool:
                pending = {pool.submit(cls._detail, ens, row): key for key, row in rows.items()}
                for future in as_completed(pending):
                    try:
                        future.result()
                    except Exception:
                        truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages_visited - 2), truncated=truncated)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return self.read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.05)))

    @staticmethod
    def parse_projects(html: str) -> list[dict[str, Any]]:
        # The municipal transparency page is the authority's published index of
        # the current plan; the RPUC and MUC are linked there as official mirrors.
        from html.parser import HTMLParser
        class Anchors(HTMLParser):
            def __init__(self):
                super().__init__(); self.href = None; self.parts = []; self.links = []
            def handle_starttag(self, tag, attrs):
                if tag == "a": self.href = dict(attrs).get("href"); self.parts = []
            def handle_data(self, data):
                if self.href is not None: self.parts.append(data)
            def handle_endtag(self, tag):
                if tag == "a" and self.href is not None:
                    self.links.append((" ".join("".join(self.parts).split()), self.href)); self.href = None
        parsed = Anchors(); parsed.feed(html)
        title = next((name for name, _ in parsed.links if "Pla Especial Urbanístic de transformació" in name), None)
        if not title:
            raise ValueError("Hostalric planning index no longer exposes its municipal special plan")
        plan = next((href for name, href in parsed.links if name == title), None)
        return [{"id": "hostalric-proy-" + hashlib.sha256((title + str(plan)).encode()).hexdigest()[:16],
                 "municipio": "Hostalric", "codigo_ine": "17083", "titulo": title,
                 "tipo": "planeamiento_urbanistico", "fase": "aprobación definitiva", "fecha": None,
                 "fecha_publicacion": "2023-03-24", "url": PLANNING_PAGE,
                 "url_documento": urllib.parse.urljoin(PLANNING_PAGE, plan or ""),
                 "source": "ayuntamiento", "origen": "planejament_municipal", "lat": None, "lon": None,
                 "geometry": None, "publication_ready": False,
                 "descripcion": "La página municipal ofrece también enlaces al RPUC y al MUC de la Generalitat."}]

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        from urllib.request import Request, urlopen
        with urlopen(Request(PLANNING_PAGE, headers={"User-Agent": "homes-municipio-hostalric/1.0"}), timeout=30) as response:
            html = response.read(2_000_001).decode(response.headers.get_content_charset() or "utf-8", "replace")
        if len(html) >= 2_000_000: raise ValueError("Hostalric planning page exceeded response limit")
        return self._write(out_jsonl, self.parse_projects(html))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
