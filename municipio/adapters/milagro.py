"""Municipal notice boards and Navarra's official planning inventory for Milagro."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date, datetime
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://milagro.es/category/avisos-del-ayuntamiento/tablon-de-anuncios-del-ayuntamiento/"
BOARD_URL = "https://milagro.sedelectronica.es/board/"
SIUN_API = "https://administracionelectronica.navarra.es/SIUN_Consulta/api/"
USER_AGENT = "homes-municipio-milagro/1.0"
MAX_ARCHIVE_PAGES = 100

_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        match = re.search(r"(\d{1,2})\s+(?:de\s+)?(\w+)\s+(?:de\s+)?(\d{4})", value.lower())
        if not match or match.group(2) not in _MONTHS:
            return None
        try:
            return date(int(match.group(3)), _MONTHS[match.group(2)], int(match.group(1))).isoformat()
        except ValueError:
            return None


def _stable_id(source: str, identity: str) -> str:
    return f"milagro-{source}-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def _norm(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower().split())


def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official WordPress category page, without subject/date filters."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for article in soup.select("article.category-tablon-de-anuncios-del-ayuntamiento"):
        title_link = article.select_one("h2 a[href], h3 a[href], h4 a[href], a.post-title[href]")
        if not title_link:
            # Some theme cards use a link outside the heading; select the first
            # same-site post permalink from the category card.
            title_link = next((a for a in article.select("a[href]") if urlparse(a["href"]).hostname == "milagro.es"), None)
        if not title_link:
            continue
        url = urljoin(page_url, title_link["href"])
        if urlparse(url).hostname != "milagro.es":
            continue
        title = title_link.get_text(" ", strip=True)
        if not title:
            continue
        stamp = article.select_one("time[datetime]")
        if stamp is None:
            stamp = article.select_one("time, .posts-date")
        raw_date = (stamp.get("datetime") or stamp.get_text(" ", strip=True)) if stamp else ""
        date_value = _iso(raw_date)
        summary = article.select_one(".entry-summary, .post-excerpt, .entry-content, .excerpt")
        description = summary.get_text(" ", strip=True) if summary else ""
        wp_id = next((m.group(1) for cls in article.get("class", []) if (m := re.fullmatch(r"post-(\d+)", cls))), None)
        records.append({
            "id": _stable_id("wordpress", wp_id or url),
            "fuente_original": "Ayuntamiento de Milagro, archivo del tablón",
            "documento_id": wp_id,
            "titulo": title,
            "url": url,
            "url_fuente": page_url,
            "fecha_publicacion": date_value,
            "categoria": "TABLÓN DE ANUNCIOS DEL AYUNTAMIENTO",
            "descripcion": description,
            "adjuntos": [],
        })
    next_link = soup.select_one("nav.pagination a.next[href], .pagination a.next[href]")
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    return records, next_url


def enrich_notice(record: dict[str, Any], page: str) -> dict[str, Any]:
    """Add details and official attachments from a notice's own public page."""
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one("main") or soup.select_one(".site-main") or soup
    content = main.select_one(".entry-content, .post-content, article") or main
    description = content.get_text(" ", strip=True)
    if description:
        record["descripcion"] = description
    attachments: dict[str, dict[str, str]] = {}
    base_host = urlparse(record["url"]).hostname
    for link in content.select("a[href]"):
        target = urljoin(record["url"], unescape(link["href"]))
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != base_host:
            continue
        label = link.get_text(" ", strip=True)
        if parsed.path.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".zip")) or "/wp-content/uploads/" in parsed.path:
            attachments.setdefault(target, {"titulo": label or target.rsplit("/", 1)[-1], "url": target})
    record["adjuntos"] = list(attachments.values())
    return record


def deduplicate(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Union duplicates by normalized exact title and documented publication date."""
    out: list[dict[str, Any]] = []
    indexes: dict[tuple[str, str], list[int]] = {}
    for record in records:
        key = (_norm(str(record.get("titulo") or "")), str(record.get("fecha_publicacion") or ""))
        is_gest = "sede" in record
        duplicate_index = next((idx for idx in indexes.get(key, []) if ("sede" in out[idx]) != is_gest), None)
        if key[0] and duplicate_index is not None:
            prior = out[duplicate_index]
            for name in ("url_fuente", "url"):
                refs = prior.setdefault("fuentes_urls", [])
                value = record.get(name)
                if value and value not in refs:
                    refs.append(value)
            for att in record.get("adjuntos", []):
                if att not in prior.setdefault("adjuntos", []):
                    prior["adjuntos"].append(att)
            if record.get("descripcion") and len(record["descripcion"]) > len(prior.get("descripcion", "")):
                prior["descripcion"] = record["descripcion"]
            continue
        indexes.setdefault(key, []).append(len(out))
        record.setdefault("fuentes_urls", [record.get("url")])
        out.append(record)
    return out


class MilagroAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures active Gestiona notices plus the full municipal web archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://milagro.es")

    @staticmethod
    def _get(url: str, *, session: requests.Session | None = None) -> str:
        response = (session or requests).get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if len(response.content) > 5_000_000:
            raise ValueError(f"Oversized source response: {url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        notices: list[dict[str, Any]] = []
        clicks = 0
        truncated = False
        # Gestiona's Wicket reader preserves its session, follows all “Mostrar más”
        # calls and applies its documented safety cap.
        try:
            managed = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.1)))
            notices.extend(managed.anuncios)
            clicks += managed.clicks
            truncated = managed.truncated
        except Exception:
            truncated = True

        session = requests.Session()
        current: str | None = ARCHIVE_URL
        seen_pages: set[str] = set()
        page_count = 0
        while current and page_count < MAX_ARCHIVE_PAGES:
            canonical = current.split("#", 1)[0]
            if canonical in seen_pages:
                truncated = True
                break
            seen_pages.add(canonical)
            page_count += 1
            try:
                page = self._get(canonical, session=session)
                records, next_url = parse_archive_page(page, canonical)
                if page_count == 1 and not records:
                    raise ValueError("official archive page returned no recognizable notice entries")
                notices.extend(records)
                for record in records:
                    try:
                        detail = self._get(record["url"], session=session)
                        enrich_notice(record, detail)
                    except Exception:
                        truncated = True
                clicks += 1
                if next_url and urlparse(next_url).hostname != "milagro.es":
                    truncated = True
                    break
                current = next_url
            except Exception:
                truncated = True
                break
        if current and page_count >= MAX_ARCHIVE_PAGES:
            truncated = True
        result = deduplicate(notices)
        if not result:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=result, clicks=clicks, truncated=truncated)

    @staticmethod
    def _project_records(get: Callable[[str], requests.Response] | None = None) -> list[dict[str, Any]]:
        getter = get or (lambda url: requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT}))
        list_response = getter(SIUN_API + "Instrumentos/PG/municipio/false")
        list_response.raise_for_status()
        rows = list_response.json()
        matches = [r for r in rows if r.get("idMunicipio") == 169 and r.get("municipio", "").upper() == "MILAGRO" and not r.get("anulado") and not r.get("extinguido")]
        if not matches:
            raise ValueError("SIUN no longer lists an active general plan for Milagro")
        output = []
        for item in matches:
            detail_response = getter(SIUN_API + f"Instrumentos/{item['idInstrumento']}")
            detail_response.raise_for_status()
            detail = detail_response.json()
            docs = [{"titulo": d["denominacion"], "url": d["rutaFichero"]}
                    for d in detail.get("instrumentosDocumentos", []) if d.get("rutaFichero", "").startswith("https://")]
            output.append({
                "id": f"milagro-siun-{item['idInstrumento']}",
                "municipio": "Milagro", "codigo_ine": "31169",
                "titulo": detail.get("denominacion") or item.get("tipoInstrumento") or "Plan General Municipal",
                "tipo": item.get("tipoInstrumento"), "fase": "vigente" if detail.get("planGeneralVigente") else None,
                "fecha": None, "fecha_aprob": _iso(detail.get("fechaDefinitiva")),
                "url": "https://administracionelectronica.navarra.es/SIUN_Consulta/#/instrumento/16929",
                "source": "Gobierno de Navarra SIUN", "origen": "planeamiento_municipal_vigente",
                "documentos": docs, "publication_ready": False,
                "geometry_status": "El registro ofrece cartografía/documentos, no geometría de expediente normalizada.",
            })
        return output

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._project_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "No verified public municipal licence register."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
