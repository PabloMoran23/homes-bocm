"""Alcuéscar's official Gestiona board and municipal notice mirror."""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

GESTIONA_BOARD = "https://alcuescar.sedelectronica.es/board/"
MUNICIPAL_ARCHIVE = "https://www.alcuescar.es/tablon-de-anuncios"
ARCHIVE_FORM = (
    "https://www.alcuescar.es/tablon-de-anuncios?"
    "p_p_id=as_asac_asset_search_AssetSearchPortlet_INSTANCE_9ejhRIG3mCZa"
    "&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view"
)
ARCHIVE_LIMIT = 100
ARCHIVE_REQUEST_LIMIT = 4096
# Bound the archive search to a range earlier than any dates present in the
# source; calendar years are queried separately so empty periods stay cheap.
ARCHIVE_START = date(1900, 1, 1)
_DMY = re.compile(r"(\d{1,2})\s+([a-záéíóúñ]+)\s+(\d{4})", re.I)
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso_date(text: str) -> str | None:
    match = _DMY.search(text)
    if not match:
        return None
    try:
        return date(int(match.group(3)), _MONTHS[match.group(2).lower()], int(match.group(1))).isoformat()
    except (ValueError, KeyError):
        return None


def _stable_id(title: str, publication: str | None, url: str) -> str:
    # The same notice is usually represented in both the active board and the
    # municipal archive. Title and publication date give the sources one ID.
    identity = "|".join((" ".join(title.split()).casefold(), publication or "", url))
    return "alcuescar-anuncio-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def parse_mirror_page(page: str) -> list[dict[str, Any]]:
    """Parse one result page from the municipality's own announcement archive."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for link in soup.select("a.card-title[href]"):
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        detail_url = urljoin(MUNICIPAL_ARCHIVE, unescape(link["href"]))
        if urlparse(detail_url).hostname != "www.alcuescar.es":
            continue
        card = link.find_parent(class_="card") or link.parent
        card_text = card.get_text(" ", strip=True) if card else ""
        publication = _iso_date(card_text)
        # A specific municipal content page is the source. It may expose a
        # dedicated official document link which the live reader adds below.
        record = {
            "id": _stable_id(title, publication, detail_url),
            "fuente_original": "tablon_web_municipal",
            "url": detail_url,
            "titulo": title,
            "fecha_publicacion": publication,
            "documentos": [],
        }
        records.setdefault(record["id"], record)
    return list(records.values())


def parse_mirror_detail(page: str, detail_url: str) -> dict[str, Any]:
    """Extract the published description and explicitly linked files, if any."""
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one(".portlet-asset-publisher .portlet-body") or soup
    description = " ".join(main.get_text(" ", strip=True).split())
    docs: dict[str, dict[str, str]] = {}
    for link in main.select("a[href]"):
        href = urljoin(detail_url, unescape(link["href"]))
        host = urlparse(href).hostname or ""
        label = link.get_text(" ", strip=True)
        if host in {"bop.dip-caceres.es", "www.alcuescar.es", "alcuescar.sedelectronica.es"} and href != detail_url:
            docs.setdefault(href, {"titulo": label, "url": href})
    # Strip site chrome and leave only text attached to the notice when it has
    # a known content block; otherwise retain the page's visible body text.
    title = soup.title.get_text(" ", strip=True).split(" - Ayuntamiento", 1)[0] if soup.title else ""
    return {"descripcion": description or None, "documentos": list(docs.values()), "titulo_pagina": title}


def _fetch(url: str, timeout: float = 30) -> str:
    request = Request(url, headers={"User-Agent": "homes-municipio-alcuescar/1.0"})
    with urlopen(request, timeout=timeout) as response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def _query_archive(start: date, end: date, fetch: Callable[[str], str]) -> list[dict[str, Any]]:
    params = {
        "formDate": str(int(time.time() * 1000)),
        "p_r_p_searchText": "",
        "p_r_p_startDate": start.strftime("%d/%m/%Y"),
        "p_r_p_endDate": end.strftime("%d/%m/%Y"),
    }
    page = fetch(ARCHIVE_FORM + "&" + urlencode(params))
    soup = BeautifulSoup(page, "html.parser")
    form = soup.select_one("#searchForm")
    values = {node.get("name"): node.get("value") for node in form.select("input[name]")} if form else {}
    if values.get("p_r_p_startDate") != params["p_r_p_startDate"] or values.get("p_r_p_endDate") != params["p_r_p_endDate"]:
        raise ValueError("El archivo municipal no confirmó los límites de fecha consultados")
    # The portal sometimes falls back to its unfiltered current page when a
    # requested date window has no matches. Keep only explicitly dated rows
    # inside the requested interval so that fallback pages cannot masquerade
    # as archive results or falsely trigger the 100-row cap.
    rows = parse_mirror_page(page)
    return [
        row for row in rows
        if row.get("fecha_publicacion")
        and start.isoformat() <= row["fecha_publicacion"] <= end.isoformat()
    ]


def read_municipal_archive(
    *,
    fetch: Callable[[str], str] = _fetch,
    today: date | None = None,
    start_date: date = ARCHIVE_START,
    max_requests: int = ARCHIVE_REQUEST_LIMIT,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read the exposed date-search archive, recursively splitting 100-row caps."""
    upper = today or date.today()
    pending = [
        (max(start_date, date(year, 1, 1)), min(upper, date(year, 12, 31)))
        for year in range(start_date.year, upper.year + 1)
    ]
    records: dict[str, dict[str, Any]] = {}
    requests = 0
    truncated = False
    while pending:
        if requests >= max_requests:
            truncated = True
            break
        start, end = pending.pop()
        requests += 1
        try:
            rows = _query_archive(start, end, fetch)
        except Exception:
            truncated = True
            continue
        if len(rows) >= ARCHIVE_LIMIT:
            if start >= end:
                truncated = True
                for row in rows:
                    records.setdefault(row["id"], row)
                continue
            midpoint = start + (end - start) // 2
            pending.extend(((midpoint + timedelta(days=1), end), (start, midpoint)))
            continue
        for row in rows:
            records.setdefault(row["id"], row)
    return list(records.values()), requests, truncated


class AlcuescarAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.alcuescar.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        evidence_dir = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        if evidence_dir:
            evidence_dir.mkdir(parents=True, exist_ok=True)

        evidence_lock = threading.Lock()
        evidence_records: dict[tuple[str, str], None] = {}

        def save(url: str, body: str, kind: str) -> None:
            if not evidence_dir:
                return
            digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
            filename = f"alcuescar-{kind}-{digest}.html"
            (evidence_dir / filename).write_text(body, encoding="utf-8")
            with evidence_lock:
                evidence_records[(url, filename)] = None

        def archive_fetch(url: str) -> str:
            body = _fetch(url)
            save(url, body, "archive")
            return body

        # Preserve a direct source snapshot as well as the shared reader's
        # parsed rows. Wicket pages are independently evidenced by their URLs.
        try:
            save(board_url, _fetch(board_url), "gestiona")
        except Exception:
            pass
        active = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        archived, archive_requests, archive_truncated = read_municipal_archive(fetch=archive_fetch)
        by_id: dict[str, dict[str, Any]] = {}
        # Fetch each specific notice page to retain available official files.
        def enrich(row: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            try:
                detail = _fetch(row["url"])
                save(row["url"], detail, "detail")
                row.update(parse_mirror_detail(detail, row["url"]))
                return row, True
            except Exception as exc:  # Keep the listing record, report partial coverage.
                row["detalle_error"] = f"{type(exc).__name__}: {exc}"[:300]
                return row, False

        detail_success = True
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(enrich, row): index for index, row in enumerate(archived)}
            enriched_by_index = {futures[future]: future.result() for future in as_completed(futures)}
        enriched = [enriched_by_index[index] for index in range(len(archived))]
        for row, success in enriched:
            detail_success = detail_success and success
            by_id.setdefault(row["id"], row)
        archive_truncated = archive_truncated or not detail_success
        if evidence_dir:
            (evidence_dir / "source_pages.jsonl").write_text(
                "".join(json.dumps({"url": url, "file": filename}, ensure_ascii=False) + "\n"
                        for url, filename in sorted(evidence_records)),
                encoding="utf-8",
            )
        # Mirror and Gestiona often show the same current notice. Merge fields,
        # keeping the published preview URL from Gestiona and official files
        # discovered from the municipal mirror.
        for row in active.anuncios:
            key = (" ".join(row.get("titulo", "").split()).casefold(), row.get("fecha_publicacion"))
            matches = [
                candidate for candidate in by_id.values()
                if (" ".join(candidate.get("titulo", "").split()).casefold(), candidate.get("fecha_publicacion")) == key
            ]
            previous = matches[0] if len(matches) == 1 else None
            if previous is None:
                row = {
                    **row,
                    "id": _stable_id(row.get("titulo", ""), row.get("fecha_publicacion"), row.get("url", board_url)),
                    "fuente_original": "gestiona",
                }
                by_id.setdefault(row["id"], row)
            else:
                row["id"] = previous["id"]
                row["fuente_original"] = "gestiona_y_tablon_web_municipal"
                row["documentos"] = previous.get("documentos", [])
                row["descripcion_archivo"] = previous.get("descripcion")
                previous.update(row)
        # A failed detail fetch does not lose its row, but completeness cannot
        # be claimed because an exposed part of a source failed.
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=active.clicks + archive_requests,
            truncated=active.truncated or archive_truncated,
        )

    # Alcuéscar has no verified, structured project feed. These methods satisfy
    # the shared adapter interface while making that coverage explicit.
    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Las páginas oficiales de PGOU y actuaciones urbanísticas no ofrecen un inventario verificable de proyectos"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
