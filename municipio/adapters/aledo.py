"""Public notice and planning readers for Aledo."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.aledo.regiondemurcia.es/web/tablonEdictos.do?entidad=30006&idioma=1&opcion=0"
ARCHIVE_URL = "https://www.aledo.es/tablon_anuncios.php"
PLANNING_URL = "https://www.aledo.es/urbanismo.html"
USER_AGENT = "homes-municipio-aledo/1.0 (public notice capture)"
_ARRAY = re.compile(r"listaJS\[j\]\s*=\s*\[(.*?)\];", re.S)
_JS_STRING = re.compile(r"'((?:\\.|[^'\\])*)'", re.S)
_DOC_LINK = re.compile(r"onclick=\\?[\"']verDoc\((\d+)\);\\?[\"'][^>]*>(.*?)</a>", re.I | re.S)
_PAGE = re.compile(r"P[aá]gina\s+(\d+)\s+de\s+(\d+)", re.I)


def _js_string(value: str) -> str:
    return json.loads('"' + value.replace('"', '\\"') + '"')


def _date(value: str | None) -> str | None:
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value or "")
    if not match:
        return None
    try:
        return datetime(int(match[3]), int(match[2]), int(match[1])).date().isoformat()
    except ValueError:
        return None


def _clean(text: str) -> str:
    value = html.unescape(BeautifulSoup(text, "html.parser").get_text(" ", strip=True))
    value = re.sub(r"\\+u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), value).replace(r"\/", "/")
    return re.sub(r"\s+", " ", value).strip()


def parse_experta_board(page: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all rows in the board's unfiltered response, including attachments."""
    matches = list(_ARRAY.finditer(page))
    records: dict[str, dict[str, Any]] = {}
    for index, match in enumerate(matches):
        fields = [_js_string(x) for x in _JS_STRING.findall(match.group(1))]
        if len(fields) < 12 or not fields[0] or not fields[4].strip():
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(page)
        block = page[match.end():end]
        attachments = []
        for doc_match in _DOC_LINK.finditer(block):
            document_id = doc_match.group(1)
            title = _clean(doc_match.group(2)) or "Documento"
            query = urlencode({"entidad": "30006", "idioma": "1", "opcion": "6", "idDoc": document_id})
            attachments.append({"titulo": title, "url": f"https://sede.aledo.regiondemurcia.es/web/tablonEdictos.do?{query}", "documento_id": document_id})
        key = f"aledo-experta-{fields[0]}"
        published = _date(fields[6])
        records.setdefault(key, {
            "id": key, "fuente_origen": "sede_electronica_experta", "url": board_url,
            "titulo": fields[4].strip(), "fecha_publicacion": published, "fecha_fin": _date(fields[7]),
            "procedencia": fields[9].strip() or fields[8].strip() or None,
            "numero_boletin": fields[10].strip() or None,
            "expediente": fields[11].strip() or None,
            "referencia_origen": fields[1].strip() or None,
            "descripcion": fields[5].strip() or None,
            "adjuntos": attachments,
            "raw_campos": {str(i): value for i, value in enumerate(fields)},
        })
    return list(records.values())


def parse_municipal_archive(page: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, Any]], int]:
    """Parse one page of Aledo's separate public municipal notice archive."""
    soup = BeautifulSoup(page, "html.parser")
    container = soup.select_one(".container_detalle_lista")
    if container is None or not container.select_one("h2") or "tabl" not in container.select_one("h2").get_text(" ", strip=True).lower():
        raise ValueError("Aledo municipal notice archive structure not found")
    page_count = 1
    marker = _PAGE.search(container.get_text(" ", strip=True))
    if not marker:
        raise ValueError("Aledo notice archive no longer exposes its page count")
    page_count = max(1, int(marker.group(2)))
    rows = []
    for heading in container.select("p.negrita"):
        title = heading.get_text(" ", strip=True)
        section = heading.find_parent("div", class_="col-md-12")
        section = section.parent if section else None
        if not title or section is None:
            continue
        links = []
        for anchor in section.select("a[href]"):
            target = urljoin(page_url, anchor["href"])
            if urlparse(target).hostname not in {"aledo.es", "www.aledo.es", "sede.aledo.regiondemurcia.es"}:
                continue
            label = anchor.get_text(" ", strip=True)
            # Only downloadable notice material belongs to the archive item; the
            # municipal page's navigation and generic external links do not.
            if "/docs/" in urlparse(target).path or "/web/" in urlparse(target).path:
                links.append({"titulo": label or "Documento", "url": target})
        description = section.get_text(" ", strip=True)
        description = re.sub(r"\s+", " ", description)
        description = description.replace(title, "", 1).strip(" \t\r\n-*•") or None
        title_date = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\.?\s*", title)
        published = None
        if title_date:
            try:
                published = datetime(int(title_date[3]), int(title_date[2]), int(title_date[1])).date().isoformat()
            except ValueError:
                pass
        identity = links[0]["url"] if links else "|".join((title, published or ""))
        key = "aledo-web-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        rows.append({
            "id": key, "fuente_origen": "tablon_municipal_web", "url": page_url,
            "titulo": title, "fecha_publicacion": published,
            "descripcion": description, "adjuntos": links,
        })
    return rows, page_count


def _fingerprint(row: dict[str, Any]) -> str:
    title = re.sub(r"\W+", " ", str(row.get("titulo") or "").casefold()).strip()
    return "|".join((title, str(row.get("fecha_publicacion") or ""), str(row.get("expediente") or "")))


def parse_planning_page(page: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text(" ", strip=True)
    if "APROBACIÓN PROVISIONAL DEL PLAN GENERAL DE ALEDO" not in text.upper() and "APROBACION PROVISIONAL DEL PLAN GENERAL DE ALEDO" not in text.upper():
        raise ValueError("Aledo planning page no longer identifies the provisional general plan")
    docs = []
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True)
        target = urljoin(source_url, anchor["href"])
        if "aledo.es" in (urlparse(target).hostname or "") and urlparse(target).path.lower().endswith(".pdf") and any(k in label.casefold() for k in ("ordenación pormenorizada", "ordenacion pormenorizada", "ordenación estructural", "ordenacion estructural")):
            docs.append({"titulo": label, "url": target})
    if len(docs) < 2:
        raise ValueError("Expected the two official Aledo provisional-plan maps")
    return [{
        "id": "aledo-proy-plan-general-provisional",
        "municipio": "Aledo", "codigo_ine": "30006",
        "titulo": "Aprobación provisional del Plan General Municipal de Ordenación de Aledo",
        "tipo": "planeamiento_urbanistico", "fecha": None, "fecha_aprob": None,
        "url": source_url, "documentos": docs,
        "source": "ayuntamiento", "origen": "planeamiento_municipal",
        "lat": None, "lon": None, "geometry": None,
        "publication_ready": False, "geometry_status": "Cartografía oficial disponible; geometría vectorial por expediente no verificada",
    }]


class AledoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or PLANNING_URL)
        self.timeout = float(self.config.get("timeout", 35))

    def _session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        return session

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = self._session()
        first = session.get(board_url, timeout=self.timeout)
        first.raise_for_status()
        first.encoding = first.apparent_encoding or "ISO-8859-15"
        if "TABLON DE EDICTOS" not in first.text.upper():
            raise ValueError("Aledo eXperta page is not the public notice board")
        # Submit the official board form with every optional filter empty. The
        # default browser form pre-fills a rolling 90-day range, so leaving it
        # untouched would silently omit the archive.
        payload = {"opcion": "5", "idDoc": "", "tip_pub": "", "procedencia": "", "fechaDesde": "", "fechaHasta": "", "desc": "", "referencia": ""}
        result = session.post(board_url.split("?", 1)[0], data=payload, timeout=self.timeout)
        result.raise_for_status()
        result.encoding = result.apparent_encoding or "ISO-8859-15"
        if "listaJS" not in result.text or "parent.jQuery(\"#listaTablon\")" not in result.text:
            raise ValueError("Aledo eXperta unfiltered response did not contain notice rows")
        records = parse_experta_board(result.text, board_url)
        truncated = False
        clicks = 1

        archive_url = self.config.get("archive_url", ARCHIVE_URL)
        seen_urls: set[str] = set()
        seen_page_rows: set[tuple[str, ...]] = set()
        page_number = 1
        page_count = 1
        while page_number <= page_count and page_number <= int(self.config.get("max_archive_pages", 100)):
            parsed = urlparse(archive_url)
            query = parse_qs(parsed.query)
            query["pagina"] = [str(page_number)]
            current_url = urlunparse(parsed._replace(query=urlencode(query, doseq=True)))
            if current_url in seen_urls:
                truncated = True
                break
            seen_urls.add(current_url)
            try:
                archive_response = session.get(current_url, timeout=self.timeout)
                archive_response.raise_for_status()
                archive_response.encoding = archive_response.apparent_encoding or "utf-8"
                page_rows, discovered_pages = parse_municipal_archive(archive_response.text, current_url)
                page_count = max(page_count, discovered_pages)
                signature = tuple(sorted(row["id"] for row in page_rows))
                if page_number > 1 and (not signature or signature in seen_page_rows):
                    truncated = True
                    break
                seen_page_rows.add(signature)
                records.extend(page_rows)
                clicks += 1
            except (requests.RequestException, ValueError):
                truncated = True
                break
            page_number += 1
        if page_number <= page_count:
            truncated = True

        unique: dict[str, dict[str, Any]] = {}
        fingerprints: set[str] = set()
        for row in records:
            fp = _fingerprint(row)
            if fp and fp in fingerprints:
                continue
            fingerprints.add(fp)
            unique.setdefault(row["id"], row)
        return BoardResult(board_url=board_url, anuncios=list(unique.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = self._session().get(self.config.get("planning_url", PLANNING_URL), timeout=self.timeout)
        response.raise_for_status()
        response.encoding = response.apparent_encoding or "utf-8"
        rows = parse_planning_page(response.text, self.config.get("planning_url", PLANNING_URL))
        return {**self._write_jsonl(out_jsonl, rows), "source": self.config.get("planning_url", PLANNING_URL), "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write_jsonl(out_jsonl, []), "disabled": True, "reason": "Aledo no ofrece un registro público fiable de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
