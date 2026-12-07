"""Public AOC e-Tauler reader for Santa Eugènia de Berga."""
from __future__ import annotations

import json
import hashlib
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "824600000"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=824600000"
API_URL = "https://tauler.seu-e.cat/api/edictes"
DETAIL_URL = "https://tauler.seu-e.cat/detall"
PAGE_SIZE = 100
MAX_PAGES = 100
PLANNING_URL = "https://www.santaeugenia.cat/ajuntament/normativa/urbanisme/?lang=ca"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    from datetime import datetime
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


class _PlanningLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.href: str | None = None
        self.text: list[str] = []
        self.records: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            title = " ".join("".join(self.text).split())
            absolute = urllib.parse.urljoin(PLANNING_URL, self.href)
            parsed = urllib.parse.urlparse(absolute)
            if (parsed.hostname == "www.santaeugenia.cat"
                    and parsed.path.startswith("/ajuntament/normativa/urbanisme/")
                    and parsed.path.endswith(".html") and title):
                self.records.append((title, absolute.split("?", 1)[0]))
            self.href = None
            self.text = []


def parse_planning_index(page: str) -> list[dict[str, Any]]:
    parser = _PlanningLinks()
    parser.feed(page)
    records: dict[str, dict[str, Any]] = {}
    for title, url in parser.records:
        records.setdefault(url, {
            "id": "santa-eugenia-proy-" + hashlib.sha256(url.encode()).hexdigest()[:16],
            "municipio": "Santa Eugènia de Berga",
            "codigo_ine": "08246",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": None,
            "fecha": None,
            "fecha_publicacion": None,
            "url": url,
            "url_fuente": PLANNING_URL,
            "source": "ayuntamiento",
            "origen": "indice_urbanismo_municipal",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
        })
    if not records:
        raise ValueError("Municipal planning index no longer exposes planning entries")
    return list(records.values())


def parse_notice(item: dict[str, Any]) -> dict[str, Any]:
    """Normalize one unfiltered e-Tauler list item while retaining source fields."""
    notice_id = str(item.get("id_edicte") or "").strip()
    title = str(item.get("titol") or "").strip()
    if not notice_id or not title:
        raise ValueError("e-Tauler record lacks id_edicte or titol")
    url = f"{DETAIL_URL}?idEns={ENS_ID}&idEdicte={urllib.parse.quote(notice_id)}"
    categories = item.get("classificacions") or []
    return {
        "id": f"aoc-etauler-{ENS_ID}-{notice_id}",
        "fuente": "aoc_e-tauler",
        "ens_id": ENS_ID,
        "documento_id": notice_id,
        "url": url,
        "url_detalle": url,
        "titulo": title,
        "descripcion": item.get("descripcio") or None,
        "fecha_publicacion": _iso(item.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada")),
        "categoria": categories,
        "estado_publicacion": list(item.get("tags") or []),
    }


def read_board(
    board_url: str = BOARD_URL,
    *,
    fetch: Callable[[str], bytes] | None = None,
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES,
    delay_s: float = 0.0,
    sleep: Callable[[float], None] = time.sleep,
) -> BoardResult:
    """Read every page of the official board, including its public archive."""
    if fetch is None:
        def fetch(url: str) -> bytes:
            req = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
            with urllib.request.urlopen(req, timeout=40) as response:
                return response.read(4_000_001)

    base = API_URL
    if not board_url.startswith("https://tauler.seu-e.cat/"):
        raise ValueError(f"Unexpected e-Tauler board URL: {board_url}")
    found: dict[str, dict[str, Any]] = {}
    expected_pages: int | None = None
    pages = 0
    truncated = False
    seen_pages: set[tuple[str, ...]] = set()
    for page in range(max_pages):
        query = urllib.parse.urlencode({
            "ens": ENS_ID, "locale": "ca", "page": page,
            "size": page_size, "sort": "dataPublicacioEfectiva,desc",
        })
        if delay_s:
            sleep(delay_s)
        try:
            payload = json.loads(fetch(f"{base}?{query}").decode("utf-8"))
            notices = payload.get("edictes")
            if not isinstance(notices, list):
                raise ValueError("e-Tauler response has no edictes list")
            pages += 1
            remote_pages = payload.get("totalPages")
            if isinstance(remote_pages, int):
                expected_pages = remote_pages
            fingerprint = tuple(str(item.get("id_edicte") or "") for item in notices)
            if page and fingerprint and fingerprint in seen_pages:
                truncated = True
                break
            if fingerprint:
                seen_pages.add(fingerprint)
            for item in notices:
                row = parse_notice(item)
                found.setdefault(row["id"], row)
            if expected_pages is None:
                raise ValueError("e-Tauler response has no totalPages")
            if page + 1 >= expected_pages:
                break
            if not notices:
                truncated = True
                break
        except Exception:
            if pages == 0:
                raise
            truncated = True
            break
    else:
        truncated = True
    if expected_pages is not None and pages < expected_pages:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(found.values()), clicks=max(0, pages - 1), truncated=truncated)


class SantaEugeniaDeBergaAyuntamientoAdapter(AyuntamientoAdapter):
    """Anuncios via AOC e-Tauler; project feeds are not claimed here."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = urllib.request.Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-santa-eugenia/1.0"})
        with urllib.request.urlopen(request, timeout=40) as response:
            page = response.read(2_000_001)
        if len(page) > 2_000_000:
            raise ValueError("Municipal planning index exceeds bounded response size")
        rows = parse_planning_index(page.decode("utf-8", "replace"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
