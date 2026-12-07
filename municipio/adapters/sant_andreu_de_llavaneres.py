"""Official municipal notices and planning sources for Sant Andreu de Llavaneres."""
from __future__ import annotations

import hashlib
import html
import json
import math
import os
import re
import unicodedata
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE = "08197"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=819760009"
API_BASE = "https://tauler.seu-e.cat/api"
ARCHIVE_URL = "https://ajllavaneres.cat/fitxes.php?format=fitxes&id=47"
POUM_URL = "https://ajllavaneres.cat/fitxa.php?id=5949"
RPUC_URL = "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/227982"
USER_AGENT = "homes-municipio-sant-andreu-de-llavaneres/1.0"
_PAGE_SIZE = 200
_MAX_PAGES = 100


def _get(url: str, *, data: bytes | None = None, timeout: int = 45) -> bytes:
    request = Request(
        url,
        data=data,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
                 **({"Content-Type": "application/json"} if data is not None else {})},
        method="POST" if data is not None else "GET",
    )
    with urlopen(request, timeout=timeout) as response:
        return response.read(10_000_001)


def _json(url: str) -> dict[str, Any]:
    raw = _get(url)
    if len(raw) > 10_000_000:
        raise ValueError(f"Oversized e-TAULER response at {url}")
    value = json.loads(raw.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Unexpected e-TAULER JSON at {url}")
    return value


def _clean(value: Any) -> str:
    return " ".join(html.unescape(str(value or "")).split())


def _norm(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower().split())


def _date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except (ValueError, AttributeError):
            pass
    return None


def _classification(item: dict[str, Any], concept: str) -> dict[str, Any] | None:
    return next((row for row in item.get("classificacions", [])
                 if isinstance(row, dict) and row.get("concepte") == concept), None)


def parse_board_payload(payload: dict[str, Any], *, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Convert one official API page without filtering notices or categories."""
    items = payload.get("edictes")
    if not isinstance(items, list):
        raise ValueError("e-TAULER page does not contain edictes")
    out: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict) or not item.get("id_edicte") or not _clean(item.get("titol")):
            continue
        source_id = str(item["id_edicte"])
        detail_url = "https://tauler.seu-e.cat/detall?" + urlencode({"idEns": "819760009", "idEdicte": source_id})
        subject = _classification(item, "Matèries") or {}
        doc_type = _classification(item, "Tipus de documents") or {}
        origin = _classification(item, "Procedència") or {}
        out.append({
            "id": f"aoc-08197-{source_id}", "fuente": "aoc-e-tauler",
            "sede": "tauler.seu-e.cat", "documento_id": source_id,
            "url": detail_url, "url_tablero": board_url,
            "titulo": _clean(item.get("titol")), "descripcion": _clean(item.get("descripcio")),
            "fecha_publicacion": _date(item.get("data_publicacio")),
            "fecha_retirada": _date(item.get("data_retirada")),
            "categoria": _clean(subject.get("categoria")),
            "procedimiento": _clean(subject.get("subcategoria")),
            "tipo_documento": _clean(doc_type.get("categoria")),
            "subtipo_documento": _clean(doc_type.get("subcategoria")),
            "procedencia": _clean(origin.get("categoria")),
            "area": _clean(origin.get("subcategoria")),
            "clasificaciones_originales": item.get("classificacions", []),
            "tags_originales": item.get("tags", []),
        })
    return out


class _ArchiveParser(HTMLParser):
    """Read every published item from the municipality's single-page archive."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_item = False
        self.in_title = False
        self.in_subtitle = False
        self.anchor_href = ""
        self.title_parts: list[str] = []
        self.subtitle_parts: list[str] = []
        self.items: list[tuple[str, str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if tag == "li" and "fitxes" in classes:
            self.in_item = True
            self.title_parts, self.subtitle_parts = [], []
            self.anchor_href = ""
        elif self.in_item and tag == "div" and "titol" in classes:
            self.in_title = True
        elif self.in_item and tag == "div" and "sotstitol" in classes:
            self.in_subtitle = True
        elif self.in_title and tag == "a":
            self.anchor_href = attrs.get("href") or ""

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        elif self.in_subtitle:
            self.subtitle_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "div":
            self.in_title = self.in_subtitle = False
        elif tag == "li" and self.in_item:
            title = _clean(" ".join(self.title_parts))
            if title and self.anchor_href:
                self.items.append((title, _clean(" ".join(self.subtitle_parts)), self.anchor_href))
            self.in_item = False


def parse_archive_page(source: str, *, archive_url: str = ARCHIVE_URL) -> list[dict[str, Any]]:
    parser = _ArchiveParser()
    parser.feed(source)
    if not parser.items:
        raise ValueError("Municipal official publications archive has no recognized records")
    rows = []
    for title, description, href in parser.items:
        url = urljoin(archive_url, html.unescape(href))
        match = re.search(r"[?&]id=(\d+)", url)
        identity = match.group(1) if match else hashlib.sha256(url.encode()).hexdigest()[:20]
        rows.append({
            "id": f"ajllavaneres-arxiu-08197-{identity}", "fuente": "ajllavaneres-publicacions-oficials",
            "sede": "ajllavaneres.cat", "documento_id": identity, "url": url,
            "url_tablero": archive_url, "titulo": title, "descripcion": description,
            # The archive listing does not expose publication dates; do not infer them from titles.
            "fecha_publicacion": None, "categoria": None, "procedimiento": None,
        })
    return rows


def _merge_sources(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate cross-postings while retaining distinct source document IDs."""
    unique: list[dict[str, Any]] = []
    seen_ids: set[tuple[str, str]] = set()
    for row in rows:
        source_key = (str(row.get("fuente") or ""), str(row.get("documento_id") or row.get("id") or ""))
        if source_key in seen_ids:
            continue
        seen_ids.add(source_key)
        unique.append(row)

    title_counts: dict[tuple[str, str], int] = {}
    for row in unique:
        key = (str(row.get("fuente") or ""), _norm(row.get("titulo", "")))
        title_counts[key] = title_counts.get(key, 0) + 1
    by_title: dict[str, list[dict[str, Any]]] = {}
    for row in unique:
        by_title.setdefault(_norm(row.get("titulo", "")), []).append(row)

    removed: set[int] = set()
    for matches in by_title.values():
        sources = {str(row.get("fuente") or "") for row in matches}
        if len(matches) != 2 or len(sources) != 2:
            continue
        if any(title_counts[(str(row.get("fuente") or ""), _norm(row.get("titulo", "")))] != 1 for row in matches):
            continue
        a, b = matches
        # These two known municipal sources are the only cross-post candidates.
        if {a.get("fuente"), b.get("fuente")} != {"aoc-e-tauler", "ajllavaneres-publicacions-oficials"}:
            continue
        primary, secondary = (a, b) if a.get("fuente") == "aoc-e-tauler" else (b, a)
        primary.setdefault("fuentes_adicionales", []).append({"fuente": secondary["fuente"], "url": secondary["url"]})
        if not primary.get("descripcion") and secondary.get("descripcion"):
            primary["descripcion"] = secondary["descripcion"]
        removed.add(id(secondary))
    return [row for row in unique if id(row) not in removed]



class SantAndreuDeLlavaneresAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ajllavaneres.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        size = int(self.config.get("page_size") or _PAGE_SIZE)
        max_pages = int(self.config.get("max_pages") or _MAX_PAGES)
        if size < 1 or max_pages < 1:
            raise ValueError("page_size and max_pages must be positive")
        evidence = Path(os.environ["MUNICIPIO_EVIDENCE_DIR"]) if os.environ.get("MUNICIPIO_EVIDENCE_DIR") else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)
        gathered: list[dict[str, Any]] = []
        seen: set[str] = set()
        total_pages: int | None = None
        pages = 0
        for page in range(max_pages):
            query = urlencode({"page": page, "size": size, "sort": "dataPublicacioEfectiva,desc",
                               "ens": "819760009", "locale": "ca"})
            api_url = f"{API_BASE}/edictes?{query}"
            payload = _json(api_url)
            if evidence:
                (evidence / f"tauler-page-{page + 1:03d}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            if not isinstance(payload.get("totalEdictes"), int):
                raise ValueError("e-TAULER response omitted totalEdictes")
            if total_pages is None:
                total_pages = math.ceil(payload["totalEdictes"] / size)
            rows = parse_board_payload(payload, board_url=board_url)
            new = [row for row in rows if row["documento_id"] not in seen]
            gathered.extend(new)
            seen.update(row["documento_id"] for row in new)
            pages += 1
            if page + 1 >= total_pages:
                break
            if not new:
                return BoardResult(board_url=board_url, anuncios=_merge_sources(gathered), clicks=pages - 1, truncated=True)
        truncated = total_pages is not None and pages < total_pages
        try:
            archive_bytes = _get(ARCHIVE_URL)
            if evidence:
                (evidence / "publicacions-oficials.html").write_bytes(archive_bytes)
            archive_html = archive_bytes.decode("iso-8859-1", "replace")
            gathered.extend(parse_archive_page(archive_html))
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=_merge_sources(gathered), clicks=pages - 1, truncated=truncated)

    @staticmethod
    def parse_board_pages(payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
        rows = []
        for payload in payloads:
            rows.extend(parse_board_payload(payload))
        return rows

    def _planning_records(self) -> list[dict[str, Any]]:
        # The municipal POUM record explicitly links the Generalitat RPUC registry.
        return [{
            "id": "sant-andreu-de-llavaneres-poum-rpuc-08197-227982",
            "municipio": "Sant Andreu de Llavaneres", "codigo_ine": INE,
            "titulo": "Pla d'Ordenació Urbanística Municipal (POUM) de Sant Andreu de Llavaneres",
            "tipo": "POUM", "fase": None, "fecha": None, "fecha_publicacion": None,
            "fecha_aprob": "2011-01-27", "url": POUM_URL, "url_documento": RPUC_URL,
            "source": "ayuntamiento", "origen": "planejament_municipal", "rpuc_id": "227982",
            "descripcion": "Fitxa municipal del POUM; l'Ajuntament enllaça el document i el Registre de planejament urbanístic de Catalunya.",
            "lat": None, "lon": None, "geometry": None, "publication_ready": False,
            "geometry_status": "No se verificó geometría asociada al registro textual del plan.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": POUM_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public consolidated register of granted licences."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
