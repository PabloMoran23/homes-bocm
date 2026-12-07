"""Corbera d'Ebre official e-TAULER notices and municipal planning index."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_ID = "4304830008"
OFFICIAL_BOARD = "https://corbera.eadministracio.cat/board"
ETAULER_ARCHIVE = "https://tauler.seu.cat/inici.do?idens=4304830008"
API = "https://tauler.seu-e.cat/api"
PLANNING_INDEX = "https://www.corberaebre.cat/planejament-urbanistic/"
MUNICIPAL_POSTS = "https://www.corberaebre.cat/wp-json/wp/v2/posts"
MUNICIPAL_CATEGORIES = "https://www.corberaebre.cat/wp-json/wp/v2/categories"
RPUC_HOST = "dtes.gencat.cat"
PAGE_SIZE = 25
MAX_PAGES = 100
TIMEOUT = 30
USER_AGENT = "homes-municipio-corbera-d-ebre/1.0"


def _iso_date(value: Any) -> str | None:
    """Convert only date strings returned by e-TAULER; never use crawl time."""
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(value), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_notice_page(payload: dict[str, Any], board_id: str = BOARD_ID) -> list[dict[str, Any]]:
    """Parse one unfiltered e-TAULER API page into shared announcement rows."""
    rows = []
    for notice in payload.get("edictes", []):
        notice_id = str(notice.get("id_edicte") or "").strip()
        title = str(notice.get("titol") or "").strip()
        if not notice_id or not title:
            continue
        categories = notice.get("classificacions") or []
        source_url = f"https://tauler.seu-e.cat/detall?idEns={board_id}&idEdicte={notice_id}"
        rows.append({
            "id": f"etauler-{board_id}-{notice_id}",
            "fuente": "etauler_aoc",
            "sede": "tauler.seu-e.cat",
            "documento_id": notice_id,
            "url": source_url,
            "titulo": title,
            "descripcion": notice.get("descripcio") or None,
            "fecha_publicacion": _iso_date(notice.get("data_publicacio")),
            "fecha_fin": _iso_date(notice.get("data_retirada")),
            "categoria": "; ".join(str(c.get("categoria")) for c in categories if c.get("categoria")) or None,
            "clasificaciones_originales": categories,
            "tags_originales": notice.get("tags") or [],
        })
    return rows


def _attachments(detail: dict[str, Any], board_id: str) -> list[dict[str, str]]:
    attachments: list[dict[str, str]] = []
    for document in detail.get("documents") or []:
        for key, label in (("uuidEdicte", "edicte"), ("uuidDiligencia", "diligencia")):
            document_id = document.get(key)
            if document_id:
                attachments.append({
                    "titulo": label,
                    "url": f"{API}/documents/{document_id}/info?ens={board_id}",
                })
    for attachment in detail.get("adjunts") or []:
        url = attachment.get("url") or attachment.get("urlDocument")
        if url:
            attachments.append({"titulo": attachment.get("nom") or attachment.get("titol") or "adjunt", "url": url})
    return attachments


def _response_json(response: requests.Response) -> dict[str, Any]:
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("e-TAULER API returned a non-object response")
    return payload


def read_notices(
    board_url: str,
    *,
    get: Callable[..., requests.Response] = requests.get,
    board_reader: Callable[..., BoardResult] = read_board,
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Read the municipal board and its official archive mirrors, unfiltered."""
    parsed = urlparse(board_url)
    if parsed.scheme != "https" or parsed.hostname != "corbera.eadministracio.cat" or parsed.path.rstrip("/") != "/board":
        raise ValueError(f"Not Corbera d'Ebre's official notice board: {board_url}")
    try:
        primary = board_reader(board_url)
    except Exception:
        # Keep collecting the independently reachable official mirrors; the
        # result remains explicitly partial if the primary board cannot be read.
        primary = BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
    notices: dict[str, dict[str, Any]] = {}
    for row in primary.anuncios:
        document_id = row.get("documento_id")
        source_hash = hashlib.sha1(f"{row.get('sede')}|{document_id or row.get('url')}".encode("utf-8")).hexdigest()[:20]
        row["id"] = f"eadministracio-{source_hash}"
        row["fuente"] = "eadministracio"
        row["source_feed"] = "official_eadministracio_board"
        notices.setdefault(row["id"], row)
    truncated = primary.truncated
    primary_clicks = primary.clicks

    # AOC e-TAULER is separately named as the municipal electronic board on the
    # official eOffice. Its public API exposes historical as well as active rows.
    params_base = {"size": page_size, "sort": "dataPublicacioEfectiva,desc", "ens": BOARD_ID, "locale": "ca"}
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    total: int | None = None
    pages = 0
    archive_ids: set[str] = set()
    archive_truncated = False
    for page in range(max_pages):
        params = {**params_base, "page": page}
        try:
            payload = _response_json(get(f"{API}/edictes", params=params, headers=headers, timeout=TIMEOUT))
        except Exception:
            archive_truncated = True
            break
        pages += 1
        if total is None:
            try:
                total = int(payload["totalEdictes"])
            except (KeyError, TypeError, ValueError):
                archive_truncated = True
                break
        batch = parse_notice_page(payload)
        for row in batch:
            archive_ids.add(row["id"])
            row["source_feed"] = "aoc_etauler_archive"
            duplicate = next((existing for existing in notices.values()
                              if existing["titulo"].strip().casefold() == row["titulo"].strip().casefold()
                              and existing.get("fecha_publicacion") == row.get("fecha_publicacion")), None)
            if duplicate:
                duplicate.setdefault("urls_mirror", []).append(row["url"])
            else:
                notices.setdefault(row["id"], row)
        if len(archive_ids) >= total:
            break
        if not batch:
            # Empty before the API's declared total means a gap in accessible pages.
            archive_truncated = True
            break
    else:
        archive_truncated = True

    # Detail records carry official document/diligence links and further metadata.
    for row in notices.values():
        if row.get("source_feed") != "aoc_etauler_archive":
            continue
        detail_url = f"{API}/edictes/{row['documento_id']}"
        try:
            detail = _response_json(get(
                detail_url,
                params={"ens": BOARD_ID, "locale": "ca"},
                headers=headers,
                timeout=TIMEOUT,
            ))
            row["referencias"] = detail.get("referencies") or []
            row["esmena"] = detail.get("esmena") or {}
            row["esmenat"] = detail.get("esmenat") or {}
            row["adjuntos"] = _attachments(detail, BOARD_ID)
            if detail.get("classificacions"):
                row["clasificaciones_originales"] = detail["classificacions"]
                row["categoria"] = "; ".join(
                    str(c.get("categoria")) for c in detail["classificacions"] if c.get("categoria")
                ) or row.get("categoria")
        except Exception:
            archive_truncated = True
    if total is not None and len(notices) < total:
        # Count archive rows separately because the active municipal board may
        # overlap the e-TAULER archive.
        if len(archive_ids) < total:
            archive_truncated = True

    # The municipality also exposes its complete public post archive. Notice
    # postings (including employment, public consultation, grants and rules) are
    # mixed across its categories, so read every archive page without filtering.
    post_rows: dict[str, dict[str, Any]] = {}
    post_pages = 0
    post_total_pages: int | None = None
    try:
        category_response = get(MUNICIPAL_CATEGORIES, params={"per_page": 100}, headers=headers, timeout=TIMEOUT)
        category_payload = category_response.json()
        category_response.raise_for_status()
        category_names = {str(item["id"]): item.get("name") for item in category_payload if item.get("id") is not None}
    except Exception:
        category_names = {}
        truncated = True
    for page in range(1, max_pages + 1):
        try:
            response = get(
                MUNICIPAL_POSTS,
                params={"page": page, "per_page": 100, "_fields": "id,date,link,title,content,categories"},
                headers=headers,
                timeout=TIMEOUT,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception:
            # WordPress returns 400 for pages after its last page. The response
            # headers on the first successful page establish the exact limit.
            if post_total_pages is not None and page > post_total_pages:
                break
            truncated = True
            break
        if post_total_pages is None:
            raw_total_pages = response.headers.get("X-WP-TotalPages")
            try:
                post_total_pages = int(raw_total_pages)
            except (TypeError, ValueError):
                truncated = True
                break
        post_pages += 1
        for post in payload:
            post_id = str(post.get("id") or "").strip()
            title = str((post.get("title") or {}).get("rendered") or "").strip()
            source_url = str(post.get("link") or "").strip()
            if not post_id or not title or not source_url:
                continue
            if urlparse(source_url).hostname != "www.corberaebre.cat":
                truncated = True
                continue
            category_ids = post.get("categories") or []
            category_values = [category_names.get(str(value)) for value in category_ids]
            content = (post.get("content") or {}).get("rendered") or ""
            soup = BeautifulSoup(content, "html.parser")
            description = soup.get_text("\n", strip=True) or None
            attachments = []
            for anchor in soup.select("a[href]"):
                url = anchor.get("href", "").strip()
                if urlparse(url).scheme in {"http", "https"}:
                    attachments.append({"titulo": anchor.get_text(" ", strip=True) or "document", "url": url})
            row = {
                "id": f"corbera-d-ebre-web-{post_id}",
                "fuente": "web_municipal_archive",
                "sede": "www.corberaebre.cat",
                "documento_id": post_id,
                "url": source_url,
                "titulo": title,
                "descripcion": description,
                "fecha_publicacion": _iso_date(str(post.get("date") or "")[:10]),
                "fecha_fin": None,
                "categoria": "; ".join(value for value in category_values if value) or None,
                "categorias_originales": category_values,
                "adjuntos": attachments,
                "source_feed": "municipal_public_post_archive",
            }
            # Merge exact title/date duplicates across the official board and
            # municipal archive while retaining both canonical source links.
            duplicate = next((existing for existing in notices.values()
                              if existing["titulo"].strip().casefold() == title.casefold()
                              and existing.get("fecha_publicacion") == row.get("fecha_publicacion")), None)
            if duplicate:
                duplicate.setdefault("urls_mirror", []).append(source_url)
                duplicate.setdefault("adjuntos", []).extend(attachments)
            else:
                post_rows.setdefault(row["id"], row)
        if post_pages >= post_total_pages:
            break
    if post_total_pages is not None and post_pages < post_total_pages:
        truncated = True
    if post_total_pages is None:
        truncated = True
    truncated = truncated or archive_truncated
    combined = list(notices.values()) + list(post_rows.values())
    return BoardResult(
        board_url=board_url,
        anuncios=combined,
        clicks=primary_clicks + max(0, pages - 1) + max(0, post_pages - 1),
        truncated=truncated,
    )


def parse_planning_index(page_html: str) -> list[dict[str, Any]]:
    """Read named municipal planning instruments linked to the Catalan RPUC."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        url = anchor.get("href", "").strip()
        parsed = urlparse(url)
        if parsed.hostname != RPUC_HOST or "/rpucportal/#/consulta/detallExpedient/" not in url:
            continue
        expediente = url.rsplit("/", 1)[-1]
        title = anchor.get_text(" ", strip=True)
        if not title or not expediente.isdigit():
            continue
        identity = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
        rows.setdefault(expediente, {
            "id": f"corbera-d-ebre-plan-{identity}",
            "municipio": "Corbera d'Ebre",
            "codigo_ine": "43048",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING_INDEX,
            "url_documento": url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "rpuc_id": expediente,
            "publication_ready": False,
            "geometry_status": "No se publica geometría en el índice municipal",
        })
    if not rows:
        raise ValueError("Municipal planning index no longer links verified RPUC dossiers")
    return list(rows.values())


class CorberaDEbreAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.corberaebre.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_notices(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_INDEX, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_planning_index(response.text)
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_INDEX, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
