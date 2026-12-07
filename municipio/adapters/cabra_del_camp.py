"""Public municipal notices from Cabra del Camp's official e-TAULER."""
from __future__ import annotations

import json
import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "4303630008"
API = "https://tauler.seu-e.cat/api"
RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_SEARCH = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&municipiSel=43036"
BOARD = "https://tauler.seu-e.cat/inici?idEns=4303630008"
ARCHIVE_PAGES = (
    "https://cabra.altanet.org/ajuntament/informacio-publica",
    "https://cabra.altanet.org/ajuntament/informacio-publica-mp-nnss-pu",
)
PAGE_SIZE = 25
MAX_PAGES = 100
USER_AGENT = "homes-municipio-cabra-del-camp/1.0"
EXPEDIENTE = re.compile(r"(?:expedient|expediente)\s*[:nº.\-]*\s*([\w./-]+)", re.I)


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except (ValueError, TypeError):
            pass
    return None


def _classification(items: Any) -> tuple[str | None, str | None]:
    if not isinstance(items, list):
        return None, None
    categories, procedures = [], []
    for item in items:
        if not isinstance(item, dict):
            continue
        category = item.get("categoria")
        subcategory = item.get("subcategoria")
        if category and category not in categories:
            categories.append(str(category))
        if subcategory and subcategory not in procedures:
            procedures.append(str(subcategory))
    return "; ".join(categories) or None, "; ".join(procedures) or None


def _json(request_url: str, *, data: dict | None = None, timeout: float = 30) -> Any:
    body = json.dumps(data).encode("utf-8") if data is not None else None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(request_url, data=body, headers=headers)
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _html(request_url: str, timeout: float = 30) -> str:
    request = Request(request_url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urlopen(request, timeout=timeout) as response:
        return response.read(8_000_001).decode(response.headers.get_content_charset() or "utf-8", errors="replace")


class _ArchiveLinks(HTMLParser):
    """Paragraph/link inventory for the legacy municipal publication archive."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.paragraphs: list[tuple[str, list[tuple[str, str]]]] = []
        self._p_text: list[str] | None = None
        self._p_links: list[tuple[str, str]] = []
        self._link_href: str | None = None
        self._link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "p":
            self._p_text, self._p_links = [], []
        elif tag == "a" and attrs_dict.get("href"):
            self._link_href, self._link_text = str(attrs_dict["href"]), []

    def handle_data(self, data: str) -> None:
        if self._p_text is not None:
            self._p_text.append(data)
        if self._link_href is not None:
            self._link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._link_href is not None:
            label = " ".join("".join(self._link_text).split())
            self._p_links.append((label, self._link_href))
            self._link_href, self._link_text = None, []
        elif tag == "p" and self._p_text is not None:
            text = " ".join("".join(self._p_text).split())
            self.paragraphs.append((text, self._p_links))
            self._p_text, self._p_links = None, []


class CabraDelCampAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads every listed public notice and its official document metadata."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://seu-e.cat/ca/web/cabradelcamp")

    def read_anuncios(
        self,
        board_url: str,
        *,
        json_get: Callable[[str], Any] = _json,
        html_get: Callable[[str], str] = _html,
    ) -> BoardResult:
        base_query = {"size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc", "ens": ENS, "locale": "ca"}
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        page = 0
        total_pages: int | None = None
        while page < MAX_PAGES:
            query = urlencode({**base_query, "page": page})
            try:
                payload = json_get(f"{API}/edictes?{query}")
            except (HTTPError, URLError, TimeoutError, OSError):
                if page == 0:
                    raise
                truncated = True
                break
            if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
                raise ValueError(f"e-TAULER returned an invalid list for page {page}")
            if total_pages is None:
                total_pages = int(payload.get("totalPages") or 0)
                if total_pages < 1 and payload.get("totalEdictes"):
                    raise ValueError("e-TAULER omitted pagination metadata")
            rows = payload["edictes"]
            if not rows:
                if page < total_pages:
                    truncated = True
                break
            def read_one(summary: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
                notice_id = str(summary.get("id_edicte") or "").strip()
                if not notice_id:
                    return None, None
                detail = json_get(
                    f"{API}/edictes/{notice_id}?{urlencode({'ens': ENS, 'locale': 'ca'})}"
                )
                return notice_id, self._record(notice_id, summary, detail, json_get)

            def read_one_safe(summary: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
                try:
                    return read_one(summary)
                except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, TypeError):
                    return None, None

            # The board can contain hundreds of historical notices. Bounded
            # concurrency keeps the public metadata lookup practical while
            # preserving deterministic output order via executor.map.
            with ThreadPoolExecutor(max_workers=8) as pool:
                for outcome in pool.map(read_one_safe, rows):
                    notice_id, record = outcome
                    if notice_id is None or record is None:
                        truncated = True
                        continue
                    if record.pop("adjuntos_incompletos", False):
                        truncated = True
                    records.setdefault(notice_id, record)
            page += 1
            if total_pages is not None and page >= total_pages:
                break
        if total_pages is not None and page < total_pages:
            truncated = True
        if page >= MAX_PAGES and total_pages and page < total_pages:
            truncated = True
        if not records and not truncated:
            # Empty is complete only if the official API explicitly confirms 0.
            first = json_get(f"{API}/edictes?{urlencode({**base_query, 'page': 0})}")
            if first.get("totalEdictes") != 0:
                truncated = True
        archive_rows, archive_pages, archive_truncated = self._read_legacy_archives(html_get)
        for row in archive_rows:
            records.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=page + archive_pages,
            truncated=truncated or archive_truncated,
        )

    @staticmethod
    def _read_legacy_archives(html_get: Callable[[str], str]) -> tuple[list[dict[str, Any]], int, bool]:
        records: list[dict[str, Any]] = []
        visited = 0
        truncated = False
        seen_urls: set[str] = set()
        item_urls: dict[str, dict[str, Any]] = {}
        file_urls_attached: set[str] = set()
        for archive_url in ARCHIVE_PAGES:
            try:
                page = html_get(archive_url)
                if len(page) > 8_000_000:
                    truncated = True
                    continue
                visited += 1
                parser = _ArchiveLinks()
                parser.feed(page)
            except (HTTPError, URLError, TimeoutError, OSError, ValueError):
                truncated = True
                continue
            previous_text = ""
            for text, links in parser.paragraphs:
                normalized = text.casefold()
                if text and normalized not in {"prem aquí", "prem aquí per descarregar l'edicte", "descarrega"}:
                    previous_text = text
                for label, href in links:
                    absolute = href if href.startswith(("https://", "http://")) else "https://cabra.altanet.org" + href
                    if absolute in seen_urls or not absolute.startswith("https://cabra.altanet.org/"):
                        continue
                    path = urlparse(absolute).path
                    is_file = bool(re.fullmatch(
                        r"/sites/cabradelcamp/files/[A-Za-z0-9_%./-]+\.(?:pdf|docx?|odt|xlsx?|zip|jpg|png)",
                        path,
                        re.I,
                    ))
                    is_item = bool(re.fullmatch(r"/[a-z0-9][a-z0-9-]+", path)) and path != "/ajuntament"
                    if not (is_file or is_item):
                        continue
                    seen_urls.add(absolute)
                    title = label.strip() or previous_text
                    if not title or title.casefold().startswith("prem aquí"):
                        title = path.rsplit("/", 1)[-1].replace("-", " ").replace("_", " ")
                    identity = hashlib.sha256(absolute.encode("utf-8")).hexdigest()[:20]
                    records.append({
                        "id": f"cabra-del-camp-altanet-{identity}",
                        "fuente": "archivo_municipal_altanet",
                        "sede": "cabra.altanet.org",
                        "documento_id": None,
                        "url": absolute,
                        "url_fuente": archive_url,
                        "titulo": title,
                        "fecha_publicacion": None,
                        "fecha_fin": None,
                        "expediente": None,
                        "categoria": None,
                        "categoria_original": None,
                        "procedimiento": None,
                        "descripcion": None,
                        "adjuntos": [absolute] if is_file else [],
                    })
                    if is_item:
                        item_urls[absolute] = records[-1]

        # Visit every linked public notice page as well: some expose attachments
        # absent from the archive index itself.
        for item_url, record in item_urls.items():
            try:
                detail_html = html_get(item_url)
                if len(detail_html) > 8_000_000:
                    truncated = True
                    continue
                visited += 1
                detail_parser = _ArchiveLinks()
                detail_parser.feed(detail_html)
                for _, links in detail_parser.paragraphs:
                    for _, href in links:
                        absolute = href if href.startswith(("https://", "http://")) else "https://cabra.altanet.org" + href
                        path = urlparse(absolute).path
                        if absolute.startswith("https://cabra.altanet.org/") and re.fullmatch(
                            r"/sites/cabradelcamp/files/[A-Za-z0-9_%./-]+\.(?:pdf|docx?|odt|xlsx?|zip|jpg|png)",
                            path,
                            re.I,
                        ):
                            record["adjuntos"].append(absolute)
                            file_urls_attached.add(absolute)
            except (HTTPError, URLError, TimeoutError, OSError, ValueError):
                truncated = True
        # A file linked from its notice page is part of that record, not another
        # independent notice. Keep direct files that have no matching notice.
        records = [
            record for record in records
            if not (record["url"] in file_urls_attached and record["url"] != record.get("url_fuente"))
        ]
        return records, visited, truncated

    @staticmethod
    def _record(notice_id: str, summary: dict[str, Any], detail: dict[str, Any], json_get: Callable[[str], Any]) -> dict[str, Any]:
        title = str(detail.get("titol") or summary.get("titol") or "").strip()
        description = str(detail.get("descripcio") or summary.get("descripcio") or "").strip() or None
        category, procedure = _classification(detail.get("classificacions") or summary.get("classificacions"))
        dates = [detail.get("data_publicacio") or summary.get("data_publicacio"), detail.get("data_retirada") or summary.get("data_retirada")]
        documents: list[str] = []
        attachments_incomplete = False
        for doc in detail.get("documents") or []:
            if not isinstance(doc, dict):
                continue
            for key in ("uuidEdicte", "uuidDiligencia"):
                uuid = doc.get(key)
                if not uuid:
                    continue
                info_url = f"{API}/documents/{uuid}/info?ens={ENS}"
                try:
                    info = json_get(info_url)
                    link = info.get("url") if isinstance(info, dict) else None
                    if link and str(link).startswith(("https://", "http://")):
                        documents.append(str(link))
                except (HTTPError, URLError, TimeoutError, ValueError, KeyError, TypeError):
                    # The notice is still useful; the list/detail failure policy is
                    # enforced at the page level. Missing temporary file URLs are
                    # represented by the stable official document endpoint below.
                    documents.append(info_url)
                    attachments_incomplete = True
        for attachment in detail.get("adjunts") or []:
            if isinstance(attachment, dict) and str(attachment.get("url", "")).startswith(("https://", "http://")):
                documents.append(attachment["url"])
        docs = list(dict.fromkeys(documents))
        expediente_match = EXPEDIENTE.search(description or "")
        category_original = category
        return {
            "id": f"cabra-del-camp-etauler-{notice_id}",
            "fuente": "etauler",
            "sede": "tauler.seu-e.cat",
            "documento_id": notice_id,
            "url": f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={notice_id}",
            "url_fuente": BOARD,
            "titulo": title,
            "fecha_publicacion": _iso(dates[0]),
            "fecha_fin": _iso(dates[1]),
            "expediente": expediente_match.group(1).rstrip(".,;") if expediente_match else None,
            "categoria": category_original,
            "categoria_original": category_original,
            "procedimiento": procedure,
            "descripcion": description,
            "adjuntos": docs,
            "referencias": detail.get("referencias") or [],
            "tags": summary.get("tags") or detail.get("tags") or [],
            "clasificaciones_originales": detail.get("classificacions") or summary.get("classificacions") or [],
            "adjuntos_incompletos": attachments_incomplete,
        }

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_rpuc_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self._write_rpuc_projects(out_jsonl)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({"source": RPUC_SEARCH, "rows": result["rows"]}, ensure_ascii=False, indent=2), encoding="utf-8")
        return result

    def _write_rpuc_projects(self, out_jsonl: Path) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        # RPUC's reported ``totals`` can exceed its paginated collection by one
        # on 25-row requests. A 100-row request returns the full municipal set.
        page_size = 100
        first_record = 0
        total: int | None = None
        while total is None or first_record < total:
            query = urlencode({"municipi": "43036", "idioma": "ca", "firstRecord": first_record, "rpp": page_size})
            payload = _json(f"{RPUC_API}/basica?{query}")
            if not isinstance(payload, dict) or not isinstance(payload.get("llistat"), list):
                raise ValueError("RPUC returned an invalid planning list")
            total = int(payload.get("totals") or 0)
            listing = payload["llistat"]
            if not listing and first_record < total:
                raise ValueError("RPUC planning pagination ended before its declared total")
            for item in listing:
                key = str(item.get("codintExp") or item.get("codi") or "").strip()
                if not key:
                    continue
                query = urlencode({"codiExpedient": key, "idioma": "ca", "cercaPublic": "true"})
                detail = _json(f"{RPUC_API}/detall?{query}")
                title = detail.get("tema") or item.get("tema") or item.get("nomComplet") or "Planejament urbanístic"
                documents = detail.get("documents") or []
                rows.append({
                    "id": f"cabra-del-camp-rpuc-{key}",
                    "municipio": "Cabra del Camp",
                    "codigo_ine": "43036",
                    "titulo": str(title),
                    "tipo": detail.get("tipologiaCA") or detail.get("rang") or item.get("instrumentca"),
                    "fase": None,
                    "fecha": None,
                    "fecha_publicacion": _iso(detail.get("dataPublicacio")),
                    "fecha_aprob": _iso(detail.get("dataAprovacio")),
                    "url": RPUC_SEARCH,
                    "url_documento": f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/detallExpedient/{key}",
                    "source": "ayuntamiento",
                    "origen": "RPUC",
                    "expediente": detail.get("numComplet") or item.get("nomComplet"),
                    "descripcion": detail.get("tema") or item.get("tema"),
                    "municipio_rpuc": detail.get("municipi") or item.get("municipi"),
                    "documents_rpuc": [
                        {"id": doc.get("idDocument"), "nombre": doc.get("nomDocument")} for doc in documents
                    ],
                    "lat": None,
                    "lon": None,
                    "geometry": None,
                    "publication_ready": False,
                    "geometry_status": "RPUC public record exposes no verified project geometry",
                })
            first_record += len(listing)
            if not listing:
                break
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_SEARCH, "publication_ready": False}

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
