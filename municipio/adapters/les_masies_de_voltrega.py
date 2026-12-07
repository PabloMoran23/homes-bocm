"""Official e-Tauler capture and verified RPUC planning entry for Les Masies de Voltregà."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu.cat/inici.do?idens=811730008"
TAULER_BASE = "https://tauler.seu-e.cat"
ENS_ID = "811730008"
POUM_PAGE = "https://www.lesmasiesdevoltrega.cat/ajuntament/normativa/urbanisme/145-pla-dordenacio-urbanistica-municipal-poum"
RPUC_RECORD = "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/250946"
RPUC_DOCUMENTS = "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/250946/documents"
AVISOS_URL = "https://www.lesmasiesdevoltrega.cat/actualitat/avisos"
BUTLLETI_URL = "https://www.lesmasiesdevoltrega.cat/actualitat/butlleti-municipal"
AVISOS_RSS_URL = "https://www.lesmasiesdevoltrega.cat/rss/13"
PUBLICACIONS_RSS_URL = "https://www.lesmasiesdevoltrega.cat/rss/14?page=1"
PAGE_SIZE = 100
MAX_PAGES = 100
MAX_NOTICES = 10_000
DATE_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
CATALAN_MONTHS = {"gener": 1, "febrer": 2, "març": 3, "abril": 4, "maig": 5,
                  "juny": 6, "juliol": 7, "agost": 8, "setembre": 9,
                  "octubre": 10, "novembre": 11, "desembre": 12}


def _iso(value: Any) -> str | None:
    if not value:
        return None
    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10]).isoformat()
        except ValueError:
            match = DATE_DMY.fullmatch(value.strip())
            if match:
                try:
                    day, month, year = (int(part) for part in match.groups())
                    return date(year, month, day).isoformat()
                except ValueError:
                    return None
    return None


def _categories(classifications: list[dict[str, Any]]) -> list[str]:
    return list(dict.fromkeys(
        str(item.get("categoria")).strip()
        for item in classifications
        if item.get("categoria")
    ))


def parse_municipal_archive_page(html: str, archive_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Return every item in the municipal site's archive list and its next pages."""
    soup = BeautifulSoup(html, "html.parser")
    listing_path = urlparse(archive_url).path.rstrip("/")
    records: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("ul.articlelist a[href]"):
        url = urljoin(archive_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "www.lesmasiesdevoltrega.cat":
            continue
        if not parsed.path.startswith(listing_path + "/") or not parsed.path.endswith(".html"):
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        container = anchor.find_parent("li") or anchor.parent
        date_text = container.get_text(" ", strip=True) if container else ""
        found = re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", date_text)
        published = None
        if found:
            try:
                published = date(int(found.group(3)), int(found.group(2)), int(found.group(1))).isoformat()
            except ValueError:
                pass
        records.setdefault(url, {"url": url, "titulo": title, "fecha_publicacion": published})
    next_pages = []
    for anchor in soup.select("a[href]"):
        href = urljoin(archive_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname != "www.lesmasiesdevoltrega.cat":
            continue
        query = parse_qs(parsed.query)
        if "pag" in query:
            canonical = urlunparse((parsed.scheme, parsed.netloc, parsed.path, "",
                                    urlencode({"pag": query["pag"][0]}), ""))
            if canonical not in next_pages:
                next_pages.append(canonical)
    return list(records.values()), next_pages


def parse_municipal_rss_page(xml: str, feed_url: str, kind: str) -> tuple[list[dict[str, Any]], int | None]:
    """Parse one official RSS page; return all entries and its declared last page."""
    root = ElementTree.fromstring(xml)
    channel = root.find("channel")
    if channel is None:
        raise ValueError(f"RSS feed has no channel: {feed_url}")
    records = []
    for item in channel.findall("item"):
        title, link = item.findtext("title"), item.findtext("link")
        if not title or not link:
            continue
        link = urljoin(feed_url, link.strip())
        if urlparse(link).hostname != "www.lesmasiesdevoltrega.cat":
            continue
        published = None
        raw_date = item.findtext("pubDate")
        if raw_date:
            try:
                published = parsedate_to_datetime(raw_date).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                pass
        records.append({"url": link, "titulo": title.strip(), "fecha_publicacion": published})
    last_page = None
    atom_ns = "{http://www.w3.org/2005/Atom}link"
    for link in channel.findall(atom_ns):
        if link.get("rel") == "last":
            query = parse_qs(urlparse(link.get("href", "")).query)
            if query.get("page", [""])[0].isdigit():
                last_page = int(query["page"][0])
            break
    return records, last_page


def _article_record(url: str, html: str, archive_url: str, kind: str,
                    listed: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".content") or soup
    title_node = content.find(["h1", "h2"])
    title = title_node.get_text(" ", strip=True) if title_node else listed["titulo"]
    attachments = []
    for anchor in content.select("a[href]"):
        target = urljoin(url, anchor["href"])
        if urlparse(target).hostname != "www.lesmasiesdevoltrega.cat":
            continue
        if "/media/" in urlparse(target).path:
            attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": target})
    text = content.get_text(" ", strip=True)
    published = listed.get("fecha_publicacion")
    if not published and kind == "aviso":
        # Aviso detail pages document their publication date as a Catalan long date.
        match = re.search(r"(?:Dilluns|Dimarts|Dimecres|Dijous|Divendres|Dissabte|Diumenge),?\s+(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", text, re.I)
        if match and match.group(2).casefold() in CATALAN_MONTHS:
            try:
                published = date(int(match.group(3)), CATALAN_MONTHS[match.group(2).casefold()],
                                 int(match.group(1))).isoformat()
            except ValueError:
                pass
    slug = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
    return {
        "id": f"municipal-{kind}-{slug}", "fuente": "municipal_" + kind,
        "sede": "https://www.lesmasiesdevoltrega.cat", "documento_id": slug,
        "url": url, "source_url": archive_url, "titulo": title,
        "descripcion": text, "fecha_publicacion": published, "fecha_fin": None,
        "categoria": ["Avisos"] if kind == "aviso" else ["Butlletí municipal"],
        "procedimiento": None, "documentos": attachments,
    }


def parse_notice(summary: dict[str, Any], detail: dict[str, Any] | None = None,
                 attachments: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Normalize a public e-Tauler summary and its optional detail response."""
    detail = detail or {}
    classifications = detail.get("classificacions") or summary.get("classificacions") or []
    eid = str(summary.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not eid:
        raise ValueError("e-Tauler record has no id_edicte")
    title = detail.get("titol") or summary.get("titol") or ""
    description = detail.get("descripcio") or summary.get("descripcio")
    docs = []
    for kind in ("documents", "adjunts"):
        for item in detail.get(kind) or []:
            uuid = item.get("uuidEdicte") or item.get("uuidDiligencia") or item.get("uuid")
            if uuid:
                docs.append({"id": str(uuid), "type": kind})
    # Keep stable metadata-endpoint URLs too: resolved object-storage URLs are signed
    # and expire, while this official endpoint provides a fresh public download URL.
    for item in attachments or []:
        doc_id = item.get("id")
        if doc_id:
            docs.append({"id": doc_id, "type": item.get("type", "document"),
                         "url": item.get("url"), "metadata_url": item.get("metadata_url")})
    deduped_docs = {doc["id"]: doc for doc in docs}
    published = _iso(summary.get("data_publicacio")) or _iso(detail.get("data_publicacio"))
    removed = _iso(summary.get("data_retirada")) or _iso(detail.get("data_retirada"))
    return {
        "id": f"etauler-{ENS_ID}-{eid}",
        "fuente": "etauler_aoc",
        "sede": f"{TAULER_BASE}/inici?idEns={ENS_ID}",
        "documento_id": eid,
        "url": f"{TAULER_BASE}/detall?idEns={ENS_ID}&idEdicte={eid}",
        "source_url": BOARD_URL,
        "titulo": title,
        "descripcion": description,
        "fecha_publicacion": published,
        "fecha_fin": removed,
        "categoria": _categories(classifications),
        "procedimiento": next((item.get("categoria") for item in classifications
                                if str(item.get("concepte", "")).casefold() == "procedència"), None),
        "clasificaciones": classifications,
        "tags": summary.get("tags") or detail.get("tags") or [],
        "expediente": detail.get("expediente") or summary.get("expediente"),
        "referencias": detail.get("referencias") or [],
        "documentos": list(deduped_docs.values()),
        "esmena": detail.get("esmena"),
        "esmenat": detail.get("esmenat"),
        "descripcion_esmena": detail.get("descipcio_esmena"),
    }


class LesMasiesDeVoltregaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.lesmasiesdevoltrega.cat")

    @staticmethod
    def _json(response: requests.Response) -> Any:
        response.raise_for_status()
        return response.json()

    def _request_headers(self) -> dict[str, str]:
        return {"User-Agent": self.config.get("user_agent", "homes-municipio-les-masies-de-voltrega/1.0"),
                "Accept": "application/json"}

    def _detail(self, notice_id: str) -> dict[str, Any]:
        url = f"{TAULER_BASE}/api/edictes/{notice_id}"
        return self._json(requests.get(url, params={"ens": ENS_ID, "locale": "ca"},
                                       headers=self._request_headers(), timeout=30))

    def _attachment(self, document_id: str) -> dict[str, Any]:
        endpoint = f"{TAULER_BASE}/api/documents/{document_id}/info"
        data = self._json(requests.get(endpoint, params={"ens": ENS_ID},
                                       headers=self._request_headers(), timeout=30))
        return {"id": document_id, "url": data.get("url"), "type": data.get("type"),
                "size": data.get("size"), "metadata_url": f"{endpoint}?ens={ENS_ID}"}

    def _save_evidence(self, pages: list[dict[str, Any]], details: dict[str, Any],
                       attachments: dict[str, Any], state: dict[str, Any],
                       municipal_pages: list[dict[str, str]], municipal_articles: list[dict[str, str]],
                       rss_pages: list[dict[str, str]]) -> None:
        evidence_dir = self.config.get("evidence_dir")
        if not evidence_dir:
            return
        out = Path(evidence_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "les-masies-e-tauler-list-pages.json").write_text(
            json.dumps(pages, ensure_ascii=False, indent=2), encoding="utf-8")
        (out / "les-masies-e-tauler-details.json").write_text(
            json.dumps(details, ensure_ascii=False, indent=2), encoding="utf-8")
        (out / "les-masies-e-tauler-attachments.json").write_text(
            json.dumps(attachments, ensure_ascii=False, indent=2), encoding="utf-8")
        (out / "les-masies-e-tauler-capture.json").write_text(
            json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        (out / "les-masies-municipal-publications.json").write_text(
            json.dumps({"listing_pages": municipal_pages, "rss_pages": rss_pages,
                        "article_pages": municipal_articles},
                       ensure_ascii=False, indent=2), encoding="utf-8")

    def _read_municipal_archives(self) -> tuple[list[dict[str, Any]], list[dict[str, str]],
                                                list[dict[str, str]], list[dict[str, str]], list[str], int]:
        records: dict[str, tuple[str, dict[str, Any], str]] = {}
        listing_evidence: list[dict[str, str]] = []
        rss_evidence: list[dict[str, str]] = []
        article_evidence: list[dict[str, str]] = []
        failures: list[str] = []
        pagination_clicks = 0
        for archive_url, kind in ((AVISOS_URL, "aviso"), (BUTLLETI_URL, "butlleti")):
            queue = [archive_url]
            visited: set[str] = set()
            while queue and len(visited) < MAX_PAGES:
                current = queue.pop(0)
                if current in visited:
                    failures.append(f"Pagination loop at {current}")
                    continue
                visited.add(current)
                try:
                    response = requests.get(current, headers=self._request_headers(), timeout=30)
                    response.raise_for_status()
                    body = response.text
                    entries, next_pages = parse_municipal_archive_page(body, current)
                    listing_evidence.append({"url": current, "html": body})
                    if not entries:
                        failures.append(f"No archive records found at {current}")
                    for entry in entries:
                        records.setdefault(entry["url"], (kind, entry, archive_url))
                    for next_url in next_pages:
                        if next_url not in visited and next_url not in queue:
                            queue.append(next_url)
                            pagination_clicks += 1
                except Exception as exc:  # noqa: BLE001 - preserve partial union
                    failures.append(f"{current}: {type(exc).__name__}: {exc}")
                    break
            if queue:
                failures.append(f"Archive page cap reached for {archive_url}")

        # These feeds expose the same six Avisos and bulletin items as the HTML
        # archives, and document exact publication dates. Follow their own paging.
        for feed_url, kind in ((AVISOS_RSS_URL, "aviso"), (PUBLICACIONS_RSS_URL, "butlleti")):
            parsed_feed = urlparse(feed_url)
            parsed_query = parse_qs(parsed_feed.query)
            page_number = int(parsed_query.get("page", ["1"])[0])
            declared_last: int | None = None
            while page_number <= MAX_PAGES:
                current = urlunparse((parsed_feed.scheme, parsed_feed.netloc, parsed_feed.path, "",
                                      urlencode({"page": page_number}) if kind == "butlleti" else "", ""))
                try:
                    response = requests.get(current, headers=self._request_headers(), timeout=30)
                    response.raise_for_status()
                    body = response.text
                    entries, last_page = parse_municipal_rss_page(body, current, kind)
                    rss_evidence.append({"url": current, "xml": body})
                    if last_page is not None:
                        declared_last = last_page
                    for entry in entries:
                        existing = records.get(entry["url"])
                        if existing:
                            old_kind, old_entry, old_archive = existing
                            if not old_entry.get("fecha_publicacion") and entry.get("fecha_publicacion"):
                                old_entry["fecha_publicacion"] = entry["fecha_publicacion"]
                        else:
                            archive_url = AVISOS_URL if kind == "aviso" else BUTLLETI_URL
                            records[entry["url"]] = (kind, entry, archive_url)
                    if kind == "aviso":
                        break
                    if declared_last is not None and page_number >= declared_last:
                        break
                    if not entries:
                        break
                    page_number += 1
                except Exception as exc:  # noqa: BLE001 - preserve partial union
                    failures.append(f"{current}: {type(exc).__name__}: {exc}")
                    break
            else:
                failures.append(f"RSS page cap reached for {feed_url}")

        detail_html: dict[str, str] = {}
        detail_errors: list[str] = []
        def fetch_article(url: str) -> tuple[str, str]:
            response = requests.get(url, headers=self._request_headers(), timeout=30)
            response.raise_for_status()
            return url, response.text

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(fetch_article, url): url for url in records}
            for future in as_completed(futures):
                url = futures[future]
                try:
                    fetched_url, body = future.result()
                    detail_html[fetched_url] = body
                except Exception as exc:  # noqa: BLE001 - preserve other articles
                    detail_errors.append(f"{url}: {type(exc).__name__}: {exc}")
        failures.extend(detail_errors)
        rows = []
        for url, (kind, entry, archive_url) in records.items():
            body = detail_html.get(url)
            if body is None:
                continue
            rows.append(_article_record(url, body, archive_url, kind, entry))
            article_evidence.append({"url": url, "html": body})
        return rows, listing_evidence, rss_evidence, article_evidence, failures, pagination_clicks

    def read_anuncios(self, board_url: str) -> BoardResult:
        parsed_url = urlparse(board_url)
        query = parse_qs(parsed_url.query)
        ens_id = query.get("idens", query.get("idEns", [ENS_ID]))[0]
        if ens_id != ENS_ID:
            raise ValueError(f"Unexpected e-Tauler entity in board URL: {ens_id}")

        headers = self._request_headers()
        summaries: dict[str, dict[str, Any]] = {}
        pages: list[dict[str, Any]] = []
        total: int | None = None
        truncated = False
        page = 0
        while page < MAX_PAGES and len(summaries) < MAX_NOTICES:
            params = {"page": page, "size": PAGE_SIZE,
                      "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca"}
            # state=0 is the public all-status view (active and historic); no subject,
            # date, category, search, or highlighted-only filter is applied.
            filters = {"conceptes": [], "cerca": "", "destacat": False, "state": "0"}
            response = requests.post(f"{TAULER_BASE}/api/edictes", params=params, json=filters,
                                     headers=headers, timeout=30)
            data = self._json(response)
            records = data.get("edictes")
            if not isinstance(records, list) or not isinstance(data.get("totalEdictes"), int):
                raise ValueError(f"Unexpected e-Tauler listing response for page {page}")
            total = data["totalEdictes"]
            pages.append({"page": page, "total": total, "records": records})
            for record in records:
                eid = str(record.get("id_edicte") or "")
                if eid:
                    summaries.setdefault(eid, record)
            if not records or len(summaries) >= total:
                break
            if page and not records:
                break
            page += 1
        else:
            truncated = True
        if total is not None and (len(summaries) < total or len(summaries) >= MAX_NOTICES):
            truncated = True

        detail_results: dict[str, dict[str, Any]] = {}
        attachment_results: dict[str, list[dict[str, Any]]] = {}
        failures: list[str] = []
        # A bounded worker pool keeps a full archive capture practical. Results are
        # assembled by source ID, so output order is independent of request timing.
        def enrich(eid: str) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
            detail = self._detail(eid)
            document_ids = []
            for document in (detail.get("documents") or []) + (detail.get("adjunts") or []):
                for key in ("uuidEdicte", "uuidDiligencia", "uuid"):
                    value = document.get(key)
                    if value and str(value) not in document_ids:
                        document_ids.append(str(value))
            attachments = [self._attachment(doc_id) for doc_id in document_ids]
            return eid, detail, attachments

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(enrich, eid): eid for eid in summaries}
            for future in as_completed(futures):
                eid = futures[future]
                try:
                    result_id, detail, attachments = future.result()
                    detail_results[result_id] = detail
                    attachment_results[result_id] = attachments
                except Exception as exc:  # retain list record and expose gap as truncated
                    truncated = True
                    failures.append(f"{eid}: {type(exc).__name__}: {exc}")

        rows = [parse_notice(summary, detail_results.get(eid), attachment_results.get(eid, []))
                for eid, summary in summaries.items()]
        rows.sort(key=lambda row: (row.get("fecha_publicacion") or "", row["documento_id"]), reverse=True)
        state = {"board_url": board_url, "entity_id": ENS_ID, "pages_visited": len(pages),
                 "page_numbers": [p["page"] for p in pages], "listed": len(rows), "reported_total": total,
                 "detail_records": len(detail_results), "attachment_records": sum(map(len, attachment_results.values())),
                 "failed_details": failures, "truncated": truncated}
        municipal_rows, municipal_pages, rss_pages, municipal_articles, municipal_failures, municipal_clicks = \
            self._read_municipal_archives()
        failures.extend(municipal_failures)
        truncated = truncated or bool(municipal_failures)
        # Union all official municipal sources. Exact title/date matches are the same
        # publication; otherwise source-specific stable identities remain distinct.
        identities = {(str(row.get("titulo", "")).casefold().strip(), row.get("fecha_publicacion"))
                      for row in rows}
        for row in municipal_rows:
            identity = (str(row.get("titulo", "")).casefold().strip(), row.get("fecha_publicacion"))
            if identity not in identities:
                rows.append(row)
                identities.add(identity)
        state["municipal_archives"] = {
            "listing_pages_visited": len(municipal_pages),
            "rss_pages_visited": len(rss_pages),
            "article_pages_visited": len(municipal_articles),
            "records": len(municipal_rows), "failures": municipal_failures,
        }
        state["truncated"] = truncated
        self._save_evidence(pages, detail_results, attachment_results, state,
                            municipal_pages, municipal_articles, rss_pages)
        return BoardResult(board_url=board_url, anuncios=rows,
                           clicks=max(0, len(pages) - 1) + municipal_clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        row = {
            "id": "les-masies-de-voltrega-proy-rpuc-250946",
            "municipio": "Les Masies de Voltregà", "codigo_ine": "08117",
            "titulo": "Pla d'Ordenació Urbanística Municipal (POUM) de Les Masies de Voltregà",
            "tipo": "planeamiento_urbanistico", "fase": None,
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": POUM_PAGE, "url_documento": RPUC_RECORD,
            "documentos": [{"titulo": "Documentació del POUM al RPUC", "url": RPUC_DOCUMENTS}],
            "source": "ayuntamiento", "origen": "planejament_municipal",
            "rpuc_id": "250946", "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se ha verificado geometría específica del proyecto.",
        }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": RPUC_RECORD, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
