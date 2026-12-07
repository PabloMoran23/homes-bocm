"""Public e-TAULER and municipal planning sources for Santa Pau."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=1718480001"
BOARD_API = "https://tauler.seu-e.cat/api"
BOARD_ID = "1718480001"
BOARD_PAGE = "https://santapau.cat/seu-electronica/tauler-electronic-e-tauler/"
BOP_PAGE = "https://santapau.cat/seu-electronica/edictes/"
PLANNING_PAGE = "https://santapau.cat/ajuntament/pla-dordenacio-urbanistica/"
USER_AGENT = "homes-municipio-santa-pau/1.0"
MAX_PAGES = 1000
PAGE_SIZE = 25


def _request(url: str, *, data: bytes | None = None, timeout: int = 45) -> bytes:
    req = Request(url, data=data, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json,text/html,application/xhtml+xml,*/*",
        "Content-Type": "application/json" if data is not None else "text/plain",
    })
    with urlopen(req, timeout=timeout) as response:
        return response.read(4_000_001)


def _date(value: Any) -> str | None:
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


def parse_etauler_page(data: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    """Normalize one unfiltered e-TAULER API page."""
    if not isinstance(data, dict) or not isinstance(data.get("edictes"), list):
        raise ValueError("unexpected e-TAULER page")
    rows = []
    for item in data["edictes"]:
        raw_id = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not raw_id or not title:
            continue
        categories = item.get("classificacions") or []
        rows.append({
            "id": f"etauler-{BOARD_ID}-{raw_id}",
            "fuente": "etauler_santa_pau",
            "sede": "tauler.seu-e.cat",
            "documento_id": raw_id,
            "url": f"https://tauler.seu-e.cat/detall?idEns={BOARD_ID}&idEdicte={raw_id}",
            "titulo": title,
            "descripcion": item.get("descripcio"),
            "fecha_publicacion": _date(item.get("data_publicacio")),
            "fecha_fin": _date(item.get("data_retirada")),
            "categoria": "; ".join(str(c.get("categoria")) for c in categories if c.get("categoria")) or None,
            "procedimiento": "; ".join(str(c.get("subcategoria")) for c in categories if c.get("subcategoria")) or None,
            "clasificaciones_originales": categories,
            "estado_original": item.get("tags"),
        })
    return rows, int(data.get("totalPages") or 0), int(data.get("totalEdictes") or 0)


class _BopParser(HTMLParser):
    """Read the municipality's own BOPG mirror block (all exposed items)."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_item = False
        self.in_title = False
        self.in_desc = False
        self.href = ""
        self.title = ""
        self.description = ""
        self.items: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        classes = (attr.get("class") or "").split()
        if tag == "div" and "hungryfeed_item" in classes:
            self.in_item = True
            self.href, self.title, self.description = "", "", ""
        if self.in_item and tag == "div" and "hungryfeed_item_title" in classes:
            self.in_title = True
        if self.in_item and tag == "div" and "hungryfeed_item_description" in classes:
            self.in_desc = True
        if self.in_item and tag == "a" and attr.get("href"):
            self.href = str(attr["href"])

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data
        if self.in_desc:
            self.description += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "div" and self.in_title:
            self.in_title = False
        elif tag == "div" and self.in_desc:
            self.in_desc = False
        elif tag == "div" and self.in_item:
            if self.href and self.title.strip():
                self.items.append({"url": self.href, "title": " ".join(self.title.split()),
                                   "description": " ".join(self.description.split())})
            self.in_item = False


def parse_bop_page(page: str) -> list[dict[str, Any]]:
    parser = _BopParser()
    parser.feed(page)
    out = []
    for item in parser.items:
        match = re.search(r"Exercici:\s*(\d{4})\s+Bop:\s*([\d-]+)\s+Edicte:\s*(\d+)", item["description"], re.I)
        identity = item["url"]
        out.append({
            "id": "bopg-santa-pau-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "bopg_santa_pau",
            "sede": "ssl4.ddgi.cat",
            "documento_id": match.group(3) if match else None,
            "url": item["url"],
            "titulo": item["title"],
            "descripcion": item["description"],
            "expediente": None,
            "categoria": None,
            "procedimiento": None,
            "boletin_ejercicio": match.group(1) if match else None,
            "boletin_numero": match.group(2) if match else None,
            "fecha_publicacion": None,
            "fecha_fin": None,
        })
    return out


def _title_key(value: str) -> str:
    value = re.sub(r"^AJUNTAMENT DE SANTA PAU\s*[-–:]\s*", "", value.strip(), flags=re.I)
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


class _PlanningParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href: str | None = None
        self.text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = ""

    def handle_data(self, data: str) -> None:
        if self.href is not None:
            self.text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href is not None:
            self.links.append((" ".join(self.text.split()), self.href))
            self.href = None


def parse_planning_page(page: str) -> list[dict[str, Any]]:
    parser = _PlanningParser()
    parser.feed(page)
    records: list[dict[str, Any]] = []
    for title, url in parser.links:
        if "/rpucportal/#/consulta/detallExpedient/" in url:
            match = re.search(r"/(\d+)/documents$", url)
            date_match = re.search(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", title.lower())
            date_value = None
            months = {"gener": 1, "febrer": 2, "març": 3, "abril": 4, "maig": 5, "juny": 6,
                      "juliol": 7, "agost": 8, "setembre": 9, "octubre": 10, "novembre": 11, "desembre": 12}
            if date_match and date_match.group(2) in months:
                try:
                    date_value = date(int(date_match.group(3)), months[date_match.group(2)], int(date_match.group(1))).isoformat()
                except ValueError:
                    pass
            expediente = match.group(1) if match else None
            records.append({
                "id": "santa-pau-plan-" + (expediente or hashlib.sha256(url.encode()).hexdigest()[:12]),
                "municipio": "Santa Pau", "codigo_ine": "17184",
                "titulo": title or "Instrument de planejament urbanístic de Santa Pau",
                "tipo": "planeamiento urbanístico", "fase": None, "fecha": None,
                "fecha_publicacion": None, "fecha_aprob": date_value,
                "url": PLANNING_PAGE, "url_documento": url,
                "source": "ayuntamiento", "origen": "planejament_municipal",
                "expediente": expediente, "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
            })
        elif "Projecte executiu" in title:
            records.append({
                "id": "santa-pau-plan-antenna", "municipio": "Santa Pau", "codigo_ine": "17184",
                "titulo": title, "tipo": "proyecto de infraestructura", "fase": None,
                "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
                "url": PLANNING_PAGE, "url_documento": url, "source": "ayuntamiento",
                "origen": "planejament_municipal", "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
            })
    return records


class SantaPauAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://santapau.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        fetch: Callable[..., bytes] = self.config.get("fetch", _request)
        rows_by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        total_pages = 1
        page = 0
        while page < total_pages and page < MAX_PAGES:
            query = urlencode({"page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc",
                              "ens": BOARD_ID, "locale": "ca"})
            url = f"{BOARD_API}/edictes?{query}"
            try:
                payload = json.loads(fetch(url).decode("utf-8"))
                rows, total_pages, _ = parse_etauler_page(payload)
            except Exception:
                truncated = True
                break
            if page == 0 and not rows and payload.get("totalEdictes"):
                truncated = True
                break
            if page >= int(payload.get("totalPages") or 0) and payload.get("totalEdictes"):
                truncated = True
                break
            new_count = 0
            for record in rows:
                if record["id"] not in rows_by_id:
                    rows_by_id[record["id"]] = record
                    new_count += 1
            if rows and new_count == 0:
                truncated = True
                break
            page += 1
        if page < total_pages:
            truncated = True

        # The detail and signed-evidence endpoints expose document UUIDs,
        # attachments, expediente and file names absent from the paged listing.
        # Keep a notice if an individual detail endpoint fails, and flag the
        # resulting evidence gap instead of silently treating the capture as whole.
        if not self.config.get("skip_detail_enrichment"):
            def enrich(record: dict[str, Any]) -> bool:
                raw_id = record.get("documento_id")
                try:
                    detail_url = f"{BOARD_API}/edictes/{raw_id}?ens={BOARD_ID}&locale=ca"
                    detail = json.loads(fetch(detail_url).decode("utf-8"))
                    refs = detail.get("referencies") or []
                    attachments = detail.get("adjunts") or []
                    documents = detail.get("documents") or []
                    links: list[dict[str, Any]] = []
                    for entry in [*refs, *attachments]:
                        if isinstance(entry, dict) and entry.get("url"):
                            links.append({"url": entry["url"], "titulo": entry.get("descripcio") or entry.get("titol")})
                    for document in documents:
                        uuid = document.get("uuidEdicte") if isinstance(document, dict) else None
                        if uuid:
                            links.append({"url": f"{BOARD_API}/documents/{uuid}/info?ens={BOARD_ID}",
                                          "documento_id": uuid, "titulo": "Documento publicado en e-TAULER"})
                    record["adjuntos"] = links or None
                    evidence_url = f"{BOARD_API}/edictes/{raw_id}/evidencia?ens={BOARD_ID}"
                    evidence = ElementTree.fromstring(fetch(evidence_url))
                    params = {node.get("nom"): (node.text or "").strip()
                              for node in evidence.iter() if node.tag.rsplit("}", 1)[-1] == "Parametre"}
                    record["expediente"] = params.get("EXPEDIENT") or None
                    record["fichero"] = params.get("FITXER") or None
                    record["evidencia_url"] = evidence_url
                    return True
                except Exception:
                    return False

            # A small bounded pool keeps a full archive capture practical while
            # remaining a public, read-only client with modest request volume.
            with ThreadPoolExecutor(max_workers=8) as pool:
                if not all(pool.map(enrich, list(rows_by_id.values()))):
                    truncated = True

        # Official municipal BOPG mirror: include every item exposed there.
        try:
            bop_html = fetch(BOP_PAGE).decode("utf-8", "replace")
            bop_records = parse_bop_page(bop_html)
            for record in bop_records:
                # The municipal BOP mirror republishes some entries already
                # listed in e-TAULER. Merge exact, unambiguous title matches;
                # keep its PDF URL and gazette identifiers as source evidence.
                matches = [row for row in rows_by_id.values()
                           if row.get("fuente") == "etauler_santa_pau"
                           and _title_key(str(row.get("titulo") or "")) == _title_key(record["titulo"])]
                if len(matches) == 1:
                    matches[0].setdefault("otras_fuentes", []).append({
                        "url": record["url"], "fuente": "BOPG Diputació de Girona",
                        "documento_id": record["documento_id"],
                        "descripcion": record["descripcion"],
                        "boletin_ejercicio": record["boletin_ejercicio"],
                        "boletin_numero": record["boletin_numero"],
                    })
                else:
                    rows_by_id.setdefault(record["id"], record)
            # The page exposes a ten-item recent list, without pagination or an
            # archive control. Preserve the records and report that finite feed.
            if len(bop_records) >= 10:
                truncated = True
        except Exception:
            truncated = True

        return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()), clicks=page, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        page = self.config.get("planning_html")
        if page is None:
            page = _request(PLANNING_PAGE).decode("utf-8", "replace")
        rows = parse_planning_page(str(page))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
