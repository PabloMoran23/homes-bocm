"""Balaguer municipal publications and planning sources."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://balaguer.eadministracio.cat/board"
PLANNING_PAGES = (
    "https://www.balaguer.cat/portal/65/vigent_general.php",
    "https://www.balaguer.cat/portal/65/tramit_general.php",
    "https://www.balaguer.cat/portal/65/vigent_derivat.php",
    "https://www.balaguer.cat/portal/65/tramit_derivat.php",
)
USER_AGENT = "homes-municipio-balaguer/1.0"
AOC_ENS = "2504040003"
AOC_API = "https://tauler.seu-e.cat/api"
AOC_PAGE_SIZE = 10
AOC_MAX_PAGES = 250


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.href = None
        self.parts = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []

    def handle_data(self, data):
        if self.href is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href is not None:
            self.links.append((" ".join("".join(self.parts).split()), self.href))
            self.href = None


def _fetch(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        body = response.read(3_000_001)
        if len(body) > 3_000_000:
            raise ValueError(f"Balaguer source exceeds 3 MB: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def _json(url: str) -> dict:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=30) as response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"Balaguer e-TAULER response exceeds 2 MB: {url}")
        value = json.loads(body.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError(f"Unexpected Balaguer e-TAULER response: {url}")
        return value


def _iso_day(value):
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            from datetime import datetime
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _aoc_notice(item: dict) -> dict:
    ident = str(item.get("id_edicte") or "")
    if not ident.isdigit():
        raise ValueError("e-TAULER edict lacks numeric id_edicte")
    classifications = item.get("classificacions") or []
    subject = next((x for x in classifications if x.get("concepte") == "Matèries"), {})
    document_type = next((x for x in classifications if x.get("concepte") == "Tipus de documents"), {})
    document_ids = []
    for doc in item.get("documents") or []:
        for key in ("uuidEdicte", "uuidDiligencia"):
            if doc.get(key):
                document_ids.append(str(doc[key]))
    for attachment in item.get("adjunts") or []:
        if attachment.get("uuidDocument"):
            document_ids.append(str(attachment["uuidDocument"]))
    detail_url = f"https://tauler.seu-e.cat/detall?idEns={AOC_ENS}&idEdicte={ident}"
    return {
        "id": f"balaguer-etauler-{ident}",
        "fuente": "etauler_aoc", "sede": "tauler.seu-e.cat",
        "documento_id": ident, "url": detail_url, "source_url": detail_url,
        "titulo": item.get("titol") or "",
        "descripcion": item.get("descripcio") or "",
        "fecha_publicacion": _iso_day(item.get("data_publicacio")),
        "fecha_fin": _iso_day(item.get("data_retirada")),
        "categoria": subject.get("categoria"),
        "subcategoria": subject.get("subcategoria"),
        "tipo_documento": document_type.get("subcategoria") or document_type.get("categoria"),
        "tags": item.get("tags") or [],
        "documentos": [
            {"id": uuid, "url": f"{AOC_API}/documents/{uuid}/info?ens={AOC_ENS}"}
            for uuid in dict.fromkeys(document_ids)
        ],
    }


class BalaguerAyuntamientoAdapter(AyuntamientoAdapter):
    """Uses the shared Gestiona reader for the complete all-category board."""

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.balaguer.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # eAdministració is the live board. AOC e-TAULER is the authority's
        # dedicated official mirror and exposes the public historic archive.
        live = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        merged = {row["id"]: row for row in live.anuncios}
        title_dates = {
            (" ".join(str(row.get("titulo", "")).casefold().split()), row.get("fecha_publicacion"))
            for row in live.anuncios
        }
        list_url = f"{AOC_API}/edictes"
        query = urlencode({"ens": AOC_ENS, "locale": "ca", "page": 1})
        first = _json(f"{list_url}?{query}")
        total_pages = int(first.get("totalPages") or 0)
        if total_pages < 1 or total_pages > AOC_MAX_PAGES:
            raise ValueError(f"Unexpected e-TAULER archive page count: {total_pages}")
        truncated = live.truncated
        visited = 0
        seen_ids = set()
        for page in range(1, total_pages + 1):
            payload = first if page == 1 else _json(
                f"{list_url}?{urlencode({'ens': AOC_ENS, 'locale': 'ca', 'page': page})}"
            )
            visited += 1
            if payload.get("currentPage") != page:
                truncated = True
                break
            items = payload.get("edictes")
            if not isinstance(items, list):
                truncated = True
                break
            for item in items:
                row = _aoc_notice(item)
                if row["documento_id"] in seen_ids:
                    continue
                seen_ids.add(row["documento_id"])
                key = (" ".join(row["titulo"].casefold().split()), row["fecha_publicacion"])
                if key not in title_dates:
                    merged[row["id"]] = row
        if visited != total_pages:
            truncated = True
        return BoardResult(
            board_url=board_url, anuncios=list(merged.values()),
            clicks=live.clicks + max(0, visited - 1), truncated=truncated,
        )

    @staticmethod
    def parse_planning_pages(pages: dict[str, str]) -> list[dict]:
        """Capture named planning instruments and dossiers linked by official pages."""
        records = {}
        for page_url, source_html in pages.items():
            parsed = _Links()
            parsed.feed(source_html)
            for title, href in parsed.links:
                if not title:
                    continue
                url = urljoin(page_url, href)
                parts = urlparse(url)
                if parts.hostname != "www.balaguer.cat" or "/portal/65/" not in parts.path:
                    continue
                is_article = "ArticleID" in parts.query
                is_instrument = parts.path.endswith("normes_subsidiaries_del_planejament_de_Balaguer_2000.pdf")
                if not (is_article or is_instrument):
                    continue
                identity = parts.query if is_article else parts.path
                canonical = url.split("#", 1)[0]
                key = hashlib.sha256(identity.encode()).hexdigest()[:16]
                records.setdefault(key, {
                    "id": f"balaguer-proy-{key}",
                    "municipio": "Balaguer", "codigo_ine": "25040",
                    "titulo": title, "tipo": "planeamiento_urbanistico",
                    "fase": None, "fecha": None, "fecha_publicacion": None,
                    "url": page_url, "url_documento": canonical,
                    "source": "ayuntamiento", "origen": "planejament_municipal",
                    "lat": None, "lon": None, "geometry": None,
                    "publication_ready": False,
                    "geometry_status": "No se ha verificado geometría vinculada al instrumento",
                })
        if not records:
            raise ValueError("Balaguer planning pages no longer expose linked instruments")
        return list(records.values())

    def _planning(self):
        pages = {url: _fetch(url) for url in PLANNING_PAGES}
        relevant = re.compile(r"planejament|plans? especial|plans? parcials?|plans? de millora|estudis de detall|modificaci[oó] de normes", re.I)
        for parent_url, source_html in list(pages.items()):
            parsed = _Links()
            parsed.feed(source_html)
            for title, href in parsed.links:
                target = urljoin(parent_url, href)
                parts = urlparse(target)
                if (relevant.search(title) and parts.hostname == "www.balaguer.cat"
                        and re.fullmatch(r"/portal/65/\d+/?", parts.path)
                        and target.split("?", 1)[0] not in pages):
                    canonical = target.split("?", 1)[0]
                    pages[canonical] = _fetch(canonical)
        return self.parse_planning_pages(pages)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
