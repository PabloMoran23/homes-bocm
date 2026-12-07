"""Public AOC eTauler reader for Amer (including its public archive)."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1700780001"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API_URL = "https://tauler.seu-e.cat/api/edictes"
DETAIL_URL = "https://tauler.seu-e.cat/detall"
MAX_PAGES = 1000
PROJECTS_URL = "https://seu-e.cat/ca/web/amer/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/projectes-aprovats-definitivament-198"


def _read_json(url: str, *, fetch: Callable[[str], bytes] | None = None) -> dict[str, Any]:
    if fetch:
        raw = fetch(url)
    else:
        req = Request(url, headers={"User-Agent": "homes-municipio-amer/1.0", "Accept": "application/json"})
        with urlopen(req, timeout=45) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("eTauler response exceeds 2 MB")
    value = json.loads(raw.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Unexpected eTauler API response")
    return value


def parse_notice(item: dict[str, Any]) -> dict[str, Any]:
    source_id = str(item.get("id_edicte") or "")
    if not source_id:
        # Source identity fallback only for malformed items lacking the official key.
        source_id = hashlib.sha256(json.dumps(item, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    classifications = item.get("classificacions") or []
    cats = []
    procedures = []
    for c in classifications:
        category = c.get("categoria")
        subcategory = c.get("subcategoria")
        if category:
            cats.append(str(category) + (f" / {subcategory}" if subcategory else ""))
        if c.get("concepte") == "Procedència" and (category or subcategory):
            procedures.append(" / ".join(str(v) for v in (category, subcategory) if v))
    detail = DETAIL_URL + "?" + urlencode({"idEns": ENS_ID, "idEdicte": source_id})
    expediente = re.search(r"(?i)expedient\s*:\s*([^\s,;]+)", str(item.get("descripcio") or ""))
    rec: dict[str, Any] = {
        "id": "amer-etauler-" + source_id,
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": source_id,
        "url": detail,
        "titulo": item.get("titol") or "",
        "descripcion": item.get("descripcio") or "",
        "fecha_publicacion": item.get("data_publicacio") or None,
        "fecha_fin": item.get("data_retirada") or None,
        "categoria": " | ".join(dict.fromkeys(cats)) or None,
        "procedimiento": " | ".join(dict.fromkeys(procedures)) or None,
        "expediente": expediente.group(1) if expediente else None,
        "clasificaciones_originales": classifications,
        "estado_fuente": item.get("tags") or [],
        "adjuntos": [],
    }
    return rec


def parse_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    items = payload.get("edictes")
    if not isinstance(items, list):
        raise ValueError("eTauler response has no edictes list")
    return [parse_notice(x) for x in items if isinstance(x, dict)], int(payload.get("totalPages", 0)), int(payload.get("currentPage", 0))


class _ProjectList(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.current: dict[str, Any] | None = None
        self.rows: list[dict[str, Any]] = []
        self.in_anchor = False
        self.anchor_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "li":
            if self.current is None:
                self.current = {"text": [], "links": []}
            self.depth += 1
        elif tag == "a" and self.current is not None:
            self.in_anchor = True
            self.anchor_text = []
            href = attrs.get("href")
            if href:
                self.current["links"].append(href)

    def handle_data(self, data):
        if self.current is not None:
            self.current["text"].append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            self.in_anchor = False
        elif tag == "li" and self.current is not None:
            self.depth -= 1
            if self.depth == 0:
                self.rows.append(self.current)
                self.current = None


def parse_projects(html: str) -> list[dict[str, Any]]:
    """Extract project titles and official document links from the named AOC list."""
    parsed = _ProjectList()
    parsed.feed(html)
    out = []
    for row in parsed.rows:
        title = " ".join(" ".join(row["text"]).split())
        if not title or not re.search(r"(?i)project|estudi|plànol|planol|plec", title):
            continue
        links = [urljoin(PROJECTS_URL, x) for x in row["links"]]
        document_links = [link for link in links if "/documents/" in link]
        # Ignore navigation/heading links; listed records have actual official files.
        if not document_links:
            continue
        title = re.sub(r"\s*(?:Accés a través del següent\s*)?ENLLAÇ\s*$", "", title, flags=re.I).strip()
        if not title:
            continue
        identity = document_links[0]
        out.append({
            "id": "amer-proj-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Amer", "codigo_ine": "17007", "titulo": title,
            "tipo": "projecte municipal", "fase": "aprovació definitiva",
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": PROJECTS_URL, "url_documento": document_links[0],
            "documentos": document_links, "source": "ayuntamiento", "origen": "projectes_aprovats_definitivament",
            "descripcion": title, "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registre oficial no publica geometria vinculada al projecte",
        })
    return out


def read_board(board_url: str = BOARD_URL, *, fetch: Callable[[str], bytes] | None = None,
               evidence_dir: Path | None = None, max_pages: int = MAX_PAGES) -> BoardResult:
    """Fetch every page in AOC's official public edict list, with no filters."""
    rows: dict[str, dict[str, Any]] = {}
    visited: set[int] = set()
    truncated = False
    total_pages: int | None = None
    if evidence_dir:
        evidence_dir.mkdir(parents=True, exist_ok=True)
    for page in range(max_pages):
        query = urlencode({"ens": ENS_ID, "locale": "ca", "page": page, "size": 100})
        url = f"{API_URL}?{query}"
        try:
            raw = fetch(url) if fetch else None
            payload = _read_json(url, fetch=(lambda _url, raw=raw: raw) if raw is not None else None)
            notices, total_pages, current = parse_page(payload)
            if current != page or current in visited:
                truncated = True
                break
            visited.add(current)
            if evidence_dir:
                (evidence_dir / f"amer-etauler-page-{page:03d}.json").write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            for notice in notices:
                rows.setdefault(notice["id"], notice)
            if total_pages == 0:
                # The API's successful empty result confirms an empty list.
                break
            if page + 1 >= total_pages:
                break
            if page + 1 >= max_pages:
                truncated = True
        except Exception:
            truncated = True
            break
    else:
        truncated = True
    if total_pages is not None and len(visited) < total_pages:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, len(visited) - 1), truncated=truncated)


class AmerAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://amer.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        evidence = self.config.get("evidence_dir")
        return read_board(board_url, evidence_dir=Path(evidence) if evidence else None)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        req = Request(PROJECTS_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-amer/1.0")})
        with urlopen(req, timeout=45) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Amer projects page exceeds 2 MB")
        rows = parse_projects(raw.decode("utf-8", "replace"))
        if not rows:
            raise ValueError("Amer official approved-project list no longer exposes project records")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PROJECTS_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
