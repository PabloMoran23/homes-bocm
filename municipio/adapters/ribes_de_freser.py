"""Public municipal notice and planning sources for Ribes de Freser."""
from __future__ import annotations

import hashlib
import html
import json
import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

RSS_URL = "https://tauler.seu-e.cat/api/rss?ens=1714500000&locale=ca"
ARCHIVE_URL = "https://tauler.seu-e.cat/api/edictes?ens=1714500000&locale=ca&size=100&page=0"
TAULER_API = "https://tauler.seu-e.cat/api"
BOP_URL = "https://ajribesdefreser.cat/seu-electronica/edictes/"
PLANNING_URL = (
    "https://seu-e.cat/ca/web/ribesdefreser/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"
)
RPUC_URL = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=17145"
MAX_PAGES = 100


def _fetch_url(url: str, *, timeout: float = 35) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-ribes-de-freser/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read(4_000_001)
        if len(raw) > 4_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        return raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value))).strip()


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%a, %d %b %Y %H:%M:%S %Z"):
        try:
            parsed = datetime.strptime(value, fmt)
            return parsed.date().isoformat()
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def _stable_id(source: str, document: str) -> str:
    return f"ribes-freser-{source}-" + hashlib.sha256(document.encode("utf-8")).hexdigest()[:20]


def _title_key(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.lower()).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"^ajuntament de ribes de freser\s*-\s*", "", value)
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def parse_rss(xml_text: str) -> tuple[list[dict[str, Any]], int | None]:
    root = ET.fromstring(xml_text)
    total_node = root.find(".//{http://a9.com/-/spec/opensearch/1.1/}totalResults")
    total = int(total_node.text) if total_node is not None and (total_node.text or "").isdigit() else None
    rows = []
    for item in root.findall(".//item"):
        title = _clean(item.findtext("title") or "")
        detail_url = _clean(item.findtext("link") or item.findtext("guid") or "")
        if not title or not detail_url:
            continue
        query = dict(part.split("=", 1) for part in urlparse(detail_url).query.split("&") if "=" in part)
        notice_id = query.get("idEdicte")
        if not notice_id:
            raise ValueError("e-TAULER RSS item without idEdicte")
        rows.append({
            "id": _stable_id("etauler", notice_id), "fuente": "etauler",
            "fuente_original": "etauler",
            "sede": "tauler.seu-e.cat", "documento_id": notice_id,
            "url": detail_url, "titulo": title,
            "descripcion": _clean(item.findtext("description") or "") or None,
            "fecha_publicacion": _iso(item.findtext("{http://purl.org/dc/elements/1.1/}date") or item.findtext("pubDate")),
        })
    return rows, total


def parse_archive_page(payload: str | dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    data = json.loads(payload) if isinstance(payload, str) else payload
    rows = []
    for item in data.get("edictes", []):
        notice_id = str(item.get("id_edicte") or "")
        title = _clean(str(item.get("titol") or ""))
        if not notice_id or not title:
            continue
        detail_url = f"https://tauler.seu-e.cat/detall?idEns=1714500000&idEdicte={notice_id}"
        classifications = item.get("classificacions", [])
        rows.append({
            "id": _stable_id("etauler", notice_id), "fuente": "etauler",
            "fuente_original": "etauler",
            "sede": "tauler.seu-e.cat", "documento_id": notice_id,
            "url": detail_url, "url_metadatos": f"{TAULER_API}/edictes/{notice_id}?ens=1714500000&locale=ca",
            "titulo": title, "descripcion": _clean(str(item.get("descripcio") or "")) or None,
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": "; ".join(
                " / ".join(str(c.get(k)) for k in ("concepte", "categoria", "subcategoria") if c.get(k))
                for c in classifications
            ) or None,
            "procedimiento": None,
            "adjuntos": [f"{TAULER_API}/edictes/{notice_id}/evidencia?ens=1714500000"],
            "raw": item,
        })
    total_pages = int(data.get("totalPages", 1))
    current_page = int(data.get("currentPage", 0))
    if total_pages < 1 or current_page < 0:
        raise ValueError("Invalid e-TAULER pagination metadata")
    return rows, total_pages, current_page


class _BopPage(HTMLParser):
    """Extract every linked item and its adjacent published metadata."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self.next_url: str | None = None
        self._anchor: dict[str, str] | None = None
        self._text: list[str] = []
        self._items: list[dict[str, str]] = []
        self._last_link: dict[str, str] | None = None
        self._capture = False
        self._item: dict[str, str] | None = None
        self._description = False
        self._description_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = a.get("class", "").split()
        if "hungryfeed_item" in classes:
            self._item = {}
        if tag in ("article", "li") and (a.get("class", "").find("bop") >= 0 or a.get("class", "").find("edict") >= 0):
            self._capture = True
        if "hungryfeed_item_description" in classes:
            self._description = True
            self._description_text = []
        if tag == "a":
            href = a.get("href") or ""
            if a.get("rel") == "next" or "next" in a.get("class", "").split():
                self.next_url = href
            if self._capture or "ssl4.ddgi.cat" in href or "ddgi.cat" in href:
                self._anchor = {"href": href, "class": a.get("class", "")}
                self._text = []

    def handle_data(self, data: str) -> None:
        if self._anchor is not None:
            self._text.append(data)
        if self._description:
            self._description_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None:
            self._anchor["title"] = _clean(" ".join(self._text))
            if self._item is not None:
                self._item["title"] = self._anchor.get("title", "")
                self._item["href"] = self._anchor["href"]
            else:
                self.links.append(self._anchor)
            self._last_link = self._anchor
            self._anchor = None
            self._text = []
        if tag == "div" and self._description:
            description = _clean(" ".join(self._description_text))
            if self._item is not None:
                self._item["description"] = description
                self.links.append({"href": self._item.get("href", ""), "title": self._item.get("title", ""), "description": description})
            self._description = False
            self._description_text = []
        if tag in ("article", "li"):
            self._capture = False


def parse_bop_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    parser = _BopPage()
    parser.feed(page)
    rows = []
    for link in parser.links:
        title = link.get("title", "")
        if not title:
            continue
        url = urljoin(page_url, html.unescape(link["href"]))
        issue_match = re.search(r"Exercici:\s*(\d{4})\s+Bop:\s*([\d-]+)\s+Edicte:\s*(\d+)", link.get("description", ""))
        rows.append({
            "id": _stable_id("bop", url), "fuente": "bop_municipal_mirror",
            "fuente_original": "bop_municipal_mirror",
            "sede": "ajribesdefreser.cat", "documento_id": url,
            "url": url, "url_tablero": page_url, "titulo": title,
            "expediente": None, "fecha_publicacion": None,
            "descripcion": link.get("description"),
            "anyo_bop": int(re.search(r"/(\d{4})/\d+/", url).group(1)) if re.search(r"/(\d{4})/\d+/", url) else None,
            "numero_bop": issue_match.group(2) if issue_match else None,
            "numero_edict": issue_match.group(3) if issue_match else None,
        })
    next_url = urljoin(page_url, html.unescape(parser.next_url)) if parser.next_url else None
    return rows, next_url


def parse_planning_page(page: str) -> list[dict[str, Any]]:
    class Links(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.anchor: dict[str, str] | None = None
            self.text: list[str] = []
            self.rows: list[tuple[str, str]] = []
        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag == "a":
                self.anchor = dict(attrs)
                self.text = []
        def handle_data(self, data: str) -> None:
            if self.anchor is not None:
                self.text.append(data)
        def handle_endtag(self, tag: str) -> None:
            if tag == "a" and self.anchor is not None:
                href = self.anchor.get("href", "")
                title = _clean(" ".join(self.text))
                if "seu-e.cat/documents/" in href and title:
                    self.rows.append((title, href))
                self.anchor = None
    parsed = Links()
    parsed.feed(page)
    if "Planejament urbanístic" not in page or "rpucportal" not in page.lower():
        raise ValueError("Municipal planning page no longer exposes the verified RPUC reference")
    records = []
    for title, document_url in parsed.rows:
        records.append({
            "id": _stable_id("projecte", document_url), "municipio": "Ribes de Freser",
            "codigo_ine": "17145", "titulo": title, "tipo": "planejamiento urbanístico",
            "fase": None, "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": PLANNING_URL, "url_documento": document_url,
            "source": "ayuntamiento", "origen": "planejament_municipal",
            "descripcion": "Instrument publicat a la pàgina municipal de planejament urbanístic.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "No se publica geometría vinculada al instrumento",
        })
    return records


class RibesDeFreserAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://ajribesdefreser.cat")

    def read_anuncios(self, board_url: str, *, fetch: Callable[[str], str] = _fetch_url) -> BoardResult:
        first_url = board_url or ARCHIVE_URL
        first_data = json.loads(fetch(first_url))
        total_pages = int(first_data.get("totalPages", 1))
        records: dict[str, dict[str, Any]] = {}
        archive_pages: set[int] = set()
        truncated = False
        for page_number in range(total_pages):
            if page_number >= MAX_PAGES or page_number in archive_pages:
                truncated = True
                break
            page_url = re.sub(r"([?&]page=)\d+", rf"\g<1>{page_number}", first_url)
            try:
                payload = first_data if page_number == int(first_data.get("currentPage", 0)) else json.loads(fetch(page_url))
                page_records, reported_pages, current_page = parse_archive_page(payload)
            except Exception:
                truncated = True
                break
            archive_pages.add(current_page)
            if reported_pages != total_pages or current_page != page_number:
                truncated = True
                break
            for record in page_records:
                records.setdefault(record["id"], record)
        if len(archive_pages) != total_pages:
            truncated = True

        # The paginated archive omits attachment UUIDs and the authority's
        # references/procedure fields. Resolve each public notice detail endpoint.
        def enrich(row: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            detail_url = str(row["url_metadatos"])
            try:
                metadata = json.loads(fetch(detail_url))
                row["descripcion"] = metadata.get("descripcio") or row.get("descripcion")
                row["fecha_publicacion"] = _iso(metadata.get("data_publicacio")) or row.get("fecha_publicacion")
                row["fecha_fin"] = _iso(metadata.get("data_retirada")) or row.get("fecha_fin")
                classifications = metadata.get("classificacions", [])
                row["categoria"] = "; ".join(
                    " / ".join(str(c.get(k)) for k in ("concepte", "categoria", "subcategoria") if c.get(k))
                    for c in classifications
                ) or row.get("categoria")
                references = metadata.get("referencies", [])
                row["procedimiento"] = "; ".join(
                    str(value) for value in references if value not in (None, "", {})
                ) or None
                if references:
                    row["expediente"] = row["expediente"] or "; ".join(str(value) for value in references)
                attachments = list(row.get("adjuntos") or [])
                for document in metadata.get("documents", []):
                    uuid = document.get("uuidEdicte") or document.get("uuidDiligencia")
                    if uuid:
                        attachments.append(f"{TAULER_API.replace('/api', '')}/api/documents/{uuid}/info?ens=1714500000")
                for attachment in metadata.get("adjunts", []):
                    if attachment.get("url"):
                        attachments.append(str(attachment["url"]))
                row["adjuntos"] = list(dict.fromkeys(attachments))
                row["raw"] = metadata
                return row, True
            except Exception:
                return row, False

        if records:
            with ThreadPoolExecutor(max_workers=8) as pool:
                futures = [pool.submit(enrich, row) for row in records.values()]
                for future in as_completed(futures):
                    row, success = future.result()
                    records[row["id"]] = row
                    if not success:
                        truncated = True

        # The municipal site maintains a dedicated BOP issue mirror. Follow any
        # explicit next-page link; a repeated URL or page cap is a coverage gap.
        url = BOP_URL
        visited: set[str] = set()
        bop_rows: dict[str, dict[str, Any]] = {}
        while url and len(visited) < MAX_PAGES:
            if url in visited:
                truncated = True
                break
            visited.add(url)
            try:
                page_rows, next_url = parse_bop_page(fetch(url), url)
            except Exception:
                truncated = True
                break
            for record in page_rows:
                bop_rows.setdefault(record["id"], record)
            url = next_url
        if url:
            truncated = True
        combined: dict[str, dict[str, Any]] = dict(records)
        existing_keys = {
            (_title_key(str(row.get("titulo", ""))), str(row.get("fecha_publicacion", ""))[:4]): row
            for row in records.values() if row.get("fecha_publicacion")
        }
        for bop in bop_rows.values():
            target = existing_keys.get((_title_key(str(bop.get("titulo", ""))), str(bop.get("anyo_bop") or "")))
            if target:
                target.setdefault("fuentes_adicionales", []).append(bop["url"])
                target.setdefault("adjuntos", []).append(bop["url"])
            else:
                combined[bop["id"]] = bop
        return BoardResult(board_url=board_url or ARCHIVE_URL, anuncios=list(combined.values()), clicks=len(archive_pages) + len(visited), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_planning_page(_fetch_url(PLANNING_URL))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
