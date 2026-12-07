"""Public Besalú notices and municipal planning references."""
from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu.cat/inici?idEns=1701950006"
API_ROOT = "https://tauler.seu-e.cat/api"
ENTITY_ID = "1701950006"
ARCHIVE_URL = "https://besalu.cat/seu-electronica-2/tauler-danuncis/edictes/"
PLANNING_URL = "https://besalu.cat/informacio-urbanistica-2/"
USER_AGENT = "homes-municipio-besalu/1.0"
PAGE_SIZE = 10
MAX_PAGES = 100


def _stable_id(prefix: str, value: str) -> str:
    return f"besalu-{prefix}-" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:20]


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return date.fromisoformat(text).isoformat()
        match = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})", text)
        if match:
            year = int(match[3])
            if year < 100:
                year += 2000 if year < 70 else 1900
            return date(year, int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None
    return None


def parse_notice_page(payload: dict[str, Any], page: int) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-tauler page without dropping its taxonomy."""
    notices = payload.get("edictes")
    if not isinstance(notices, list):
        raise ValueError("e-tauler response has no edictes list")
    rows = []
    for item in notices:
        if not isinstance(item, dict) or not item.get("id_edicte") or not item.get("titol"):
            raise ValueError("Malformed e-tauler notice")
        record_id = str(item["id_edicte"])
        detail_url = f"{API_ROOT}/edictes/{record_id}?ens={ENTITY_ID}&locale=ca"
        classifications = item.get("classificacions") or []
        rows.append({
            "id": _stable_id("tauler", record_id),
            "fuente_original": "e-tauler Besalú",
            "fuente_url": f"{API_ROOT}/edictes?ens={ENTITY_ID}&locale=ca&page={page}",
            "documento_id": record_id,
            "url": detail_url,
            "titulo": str(item["titol"]).strip(),
            "descripcion": str(item.get("descripcio") or "").strip() or None,
            "fecha_publicacion": _iso_date(item.get("data_publicacio")),
            "fecha_fin": _iso_date(item.get("data_retirada")),
            "categoria": "; ".join(dict.fromkeys(str(c.get("categoria")) for c in classifications if c.get("categoria"))) or None,
            "clasificaciones_originales": classifications,
            "procedimiento": None,
            "tags_originales": item.get("tags") or [],
            "pagina": page,
            "adjuntos": [],
        })
    return rows


class _ArchiveParser(HTMLParser):
    """Extract the linked entries from Besalú's explicitly retained legacy board."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_content = False
        self.content_depth = 0
        self.anchor_href: str | None = None
        self.anchor_text: list[str] = []
        self.strong_depth = 0
        self.strong_text: list[str] = []
        self.paragraph_text: list[str] = []
        self.paragraph_has_link = False
        self.entries: list[tuple[str, str, str | None]] = []
        self.text_entries: list[tuple[str, str | None]] = []
        self.current_date: str | None = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div" and "entry-content" in attrs.get("class", "").split():
            self.in_content = True
            self.content_depth = 1
        elif self.in_content and tag == "div":
            self.content_depth += 1
        if not self.in_content:
            return
        if tag == "p":
            self.paragraph_text = []
            self.paragraph_has_link = False
        if tag == "a":
            if self.paragraph_text is not None:
                self.paragraph_has_link = True
            self.anchor_href = attrs.get("href")
            self.anchor_text = []
        if tag == "strong":
            self.strong_depth += 1
            self.strong_text = []

    def handle_data(self, data):
        if self.anchor_href is not None:
            self.anchor_text.append(data)
        if self.paragraph_text is not None:
            self.paragraph_text.append(data)
        if self.strong_depth:
            self.strong_text.append(data)

    def handle_endtag(self, tag):
        if not self.in_content:
            return
        if tag == "p":
            text = " ".join("".join(self.paragraph_text).split())
            paragraph_date = _iso_date(text)
            if paragraph_date:
                self.current_date = paragraph_date
            if text and not self.paragraph_has_link and not paragraph_date:
                if not text.lower().startswith("per documentació licitació obres consultar"):
                    self.text_entries.append((text, self.current_date))
            self.paragraph_text = []
            self.paragraph_has_link = False
        if tag == "a" and self.anchor_href is not None:
            title = " ".join("".join(self.anchor_text).split())
            href = self.anchor_href
            if title and href and href != "#" and "tauler.seu.cat" not in href:
                self.entries.append((title, href, self.current_date))
            self.anchor_href = None
            self.anchor_text = []
        if tag == "strong" and self.strong_depth:
            self.strong_depth -= 1
            if not self.strong_depth:
                value = " ".join("".join(self.strong_text).split())
                parsed = _iso_date(value)
                if parsed:
                    self.current_date = parsed
        if tag == "div":
            self.content_depth -= 1
            if self.content_depth <= 0:
                self.in_content = False


def parse_archive(html: str, archive_url: str = ARCHIVE_URL) -> list[dict[str, Any]]:
    parser = _ArchiveParser()
    parser.feed(html)
    rows: dict[str, dict[str, Any]] = {}
    for title, href, pub_date in parser.entries:
        target = urljoin(archive_url, href)
        # Skip links which are navigation to the historical board itself.
        if urlparse(target).hostname == "tauler.seu.cat":
            continue
        canonical = target
        row_id = _stable_id("archive", canonical)
        rows.setdefault(row_id, {
            "id": row_id,
            "fuente_original": "archivo municipal de edictes",
            "fuente_url": archive_url,
            "documento_id": None,
            "url": canonical,
            "titulo": title,
            "descripcion": None,
            "fecha_publicacion": pub_date,
            "fecha_fin": None,
            "categoria": None,
            "procedimiento": None,
            "adjuntos": [{"titulo": title, "url": canonical}],
        })
    for text, pub_date in parser.text_entries:
        row_id = _stable_id("archive-text", f"{pub_date or ''}|{text}")
        rows.setdefault(row_id, {
            "id": row_id,
            "fuente_original": "archivo municipal de edictes",
            "fuente_url": archive_url,
            "documento_id": None,
            "url": archive_url,
            "titulo": text,
            "descripcion": text,
            "fecha_publicacion": pub_date,
            "fecha_fin": None,
            "categoria": None,
            "procedimiento": None,
            "adjuntos": [],
        })
    return list(rows.values())


def parse_planning_page(html: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return the explicitly named, linked planning materials on the municipal page."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one("main") or soup
    rows: dict[str, dict[str, Any]] = {}
    accordions = content.select("li.item-accordion")
    for accordion in accordions:
        heading = accordion.select_one(".item-accordion-title")
        section_name = heading.get_text(" ", strip=True) if heading else ""
        normalized = section_name.lower().replace("’", "'")
        if "pla d'ordenació urbanística" not in normalized and "modificacions del pla" not in normalized:
            continue
        for element in accordion.select(".item-accordion-content a[href]"):
            title = element.get_text(" ", strip=True)
            href = element.get("href", "")
            target = urljoin(source_url, href)
            if not title or href == "#" or urlparse(target).scheme not in {"http", "https"}:
                continue
            # CIDO and generic navigation links are discovery aids, not a
            # municipal document feed. Retain direct source documents.
            if urlparse(target).hostname == "cido.diba.cat":
                continue
            if urlparse(target).hostname in {"besalu.cat", "www.besalu.cat"} and "/media/" not in urlparse(target).path:
                continue
            row_id = _stable_id("project", target)
            rows.setdefault(row_id, {
                "id": row_id, "municipio": "Besalú", "codigo_ine": "17019",
                "titulo": title, "tipo": "planeamiento_urbanistico",
                "fase": None, "fecha": None, "fecha_publicacion": None,
                "url": source_url, "url_documento": target,
                "source": "ayuntamiento", "origen": "inventario_municipal_planeamiento",
                "publication_ready": False, "geometry_status": "No se publica geometría en esta fuente",
            })
    if not rows:
        raise ValueError("No linked municipal planning materials found")
    return list(rows.values())


def _get_bytes(url: str, timeout: float = 30) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json,text/html,*/*"})
    with urlopen(request, timeout=timeout) as response:
        final_host = urlparse(response.url).hostname
        if urlparse(url).hostname == "tauler.seu-e.cat" and final_host not in {"tauler.seu-e.cat"}:
            raise ValueError("Unexpected e-tauler API redirect")
        data = response.read(4_000_001)
        if len(data) > 4_000_000:
            raise ValueError("Source response exceeds 4 MB")
        return data


class BesaluAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://besalu.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read every e-tauler page and the municipal pre-migration archive."""
        parsed = urlparse(board_url)
        if parsed.hostname not in {"tauler.seu.cat", "tauler.seu-e.cat"}:
            raise ValueError(f"Unexpected Besalú notice-board URL: {board_url}")
        query = parse_qs(parsed.query)
        if query.get("idEns", query.get("idens", [ENTITY_ID]))[0] != ENTITY_ID:
            raise ValueError("e-tauler URL does not identify Besalú")
        api_base = f"{API_ROOT}/edictes"
        all_rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        expected_total: int | None = None
        seen_page_ids: set[tuple[str, ...]] = set()
        evidence_dir = self.config.get("evidence_dir")
        evidence_path = Path(evidence_dir) / "besalu_source_pages.jsonl" if evidence_dir else None
        if evidence_path:
            evidence_path.parent.mkdir(parents=True, exist_ok=True)
            evidence_path.write_text("", encoding="utf-8")

        def preserve(obj: dict[str, Any]):
            if evidence_path:
                with evidence_path.open("a", encoding="utf-8") as out:
                    out.write(json.dumps(obj, ensure_ascii=False) + "\n")

        # API pages are zero-based even though the UI/RSS URLs expose page=1.
        for page in range(0, MAX_PAGES):
            url = f"{api_base}?ens={ENTITY_ID}&locale=ca&page={page}"
            try:
                payload = json.loads(_get_bytes(url).decode("utf-8"))
                pages += 1
                preserve({"kind": "e-tauler-list", "url": url, "payload": payload})
                if expected_total is None:
                    expected_total = int(payload.get("totalEdictes", 0))
                rows = parse_notice_page(payload, page)
                keys = tuple(row["documento_id"] for row in rows)
                if keys in seen_page_ids and rows:
                    truncated = True
                    break
                seen_page_ids.add(keys)
                for row in rows:
                    all_rows.setdefault(row["id"], row)
                if len(all_rows) >= expected_total:
                    break
                if not rows:
                    if len(all_rows) < expected_total:
                        truncated = True
                    break
                time.sleep(float(self.config.get("request_delay_s", 0.05)))
            except Exception:
                truncated = True
                break
        else:
            truncated = True
        if expected_total is None or len([r for r in all_rows.values() if r.get("fuente_original") == "e-tauler Besalú"]) != expected_total:
            truncated = True

        # Preserve stable direct detail and attachment links, along with fields
        # present on notice detail pages. A detail failure is a real coverage gap.
        api_ids = [r for r in all_rows.values() if r.get("fuente_original") == "e-tauler Besalú"]
        def fetch_detail(row):
            try:
                return row, json.loads(_get_bytes(row["url"]).decode("utf-8"))
            except Exception as exc:
                return row, {"_capture_error": f"{type(exc).__name__}: {exc}"}

        # The public API requires one detail request per record for attachment
        # identifiers. Bounded concurrency keeps a full archive read practical.
        with ThreadPoolExecutor(max_workers=12) as pool:
            futures = [pool.submit(fetch_detail, row) for row in api_ids]
            detail_results: dict[str, dict[str, Any]] = {}
            for future in as_completed(futures):
                row, detail = future.result()
                detail_results[row["documento_id"]] = detail
            for row in api_ids:
                detail = detail_results[row["documento_id"]]
                if "_capture_error" in detail:
                    preserve({"kind": "e-tauler-detail-error", "url": row["url"], "error": detail["_capture_error"]})
                    truncated = True
                    continue
                preserve({"kind": "e-tauler-detail", "url": row["url"], "payload": detail})
                row["descripcion"] = str(detail.get("descripcio") or row.get("descripcion") or "").strip() or None
                row["clasificaciones_originales"] = detail.get("classificacions") or row.get("clasificaciones_originales") or []
                row["categoria"] = "; ".join(dict.fromkeys(str(c.get("categoria")) for c in row["clasificaciones_originales"] if c.get("categoria"))) or None
                for group in ("documents", "adjunts"):
                    for document in detail.get(group) or []:
                        uuid = document.get("uuidEdicte") or document.get("uuid")
                        if not uuid:
                            continue
                        row["adjuntos"].append({
                            "titulo": document.get("nom") or document.get("titol") or "Documento adjunto",
                            "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENTITY_ID}",
                            "uuid": uuid,
                        })

        # The municipality retains a linked archive from before the e-tauler migration.
        try:
            archive_html = _get_bytes(ARCHIVE_URL).decode("utf-8", "replace")
            preserve({"kind": "municipal-archive", "url": ARCHIVE_URL, "html": archive_html})
            for row in parse_archive(archive_html):
                all_rows.setdefault(row["id"], row)
        except Exception:
            truncated = True

        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=pages, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        html = _get_bytes(PLANNING_URL).decode("utf-8", "replace")
        rows = parse_planning_page(html)
        result = self._write(out_jsonl, rows)
        return {**result, "source": PLANNING_URL, "coverage": "municipal_planning_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No public register of granted building or activity licences verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
