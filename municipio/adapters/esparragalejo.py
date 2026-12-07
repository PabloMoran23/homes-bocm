"""Official notice readers for Esparragalejo's municipal archive and e-board."""

from __future__ import annotations

import hashlib
import html
import json
import re
import ssl
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


WP_API = "https://esparragalejo.es/wp-json/wp/v2/anuncios"
SEDE_PAGE = "https://sede.esparragalejo.es/portal/noEstatica.do?opc_id=268&pes_cod=-1&ent_id=19&idioma=1"
SEDE_POST = "https://sede.esparragalejo.es/sede/tablonElectronico.do?pes_cod=-1&ent_id=19&idioma=1"
MAX_PAGES = 200
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})")


@dataclass
class _Page:
    body: bytes
    headers: Any


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    match = _DMY.match(value)
    if match:
        try:
            return date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
        except ValueError:
            return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def _normalized_title(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def parse_wp_posts(payload: Any) -> list[dict[str, Any]]:
    """Convert a page from the municipality's public WordPress REST API."""
    if not isinstance(payload, list):
        raise ValueError("La respuesta REST municipal no es una lista")
    rows = []
    for post in payload:
        if not isinstance(post, dict) or post.get("status") not in (None, "publish"):
            continue
        title = html.unescape(str((post.get("title") or {}).get("rendered") or "")).strip()
        url = str(post.get("link") or "").strip()
        post_id = post.get("id")
        if not title or not url or post_id is None:
            continue
        links = post.get("_links") or {}
        attachment_endpoint = next(
            (str(item.get("href")) for item in links.get("wp:attachment", []) if item.get("href")),
            None,
        )
        published = _iso(post.get("date"))
        rows.append({
            "id": f"esparragalejo-wp-{post_id}",
            "fuente": "web_municipal_anuncios",
            "url": url,
            "titulo": title,
            "fecha_publicacion": published,
            "adjuntos_url": attachment_endpoint,
            "fuentes": [url],
        })
    return rows


def parse_sede_board(payload: Any, board_url: str = SEDE_PAGE) -> list[dict[str, Any]]:
    """Convert the public sede board response, keeping both expediente and document rows."""
    if not isinstance(payload, dict) or not all(
        isinstance(payload.get(key), list) for key in ("listaExpedientes", "listaDocumentos")
    ):
        raise ValueError("La respuesta de la sede no contiene los listados del tablón")
    rows: list[dict[str, Any]] = []
    for exp in payload["listaExpedientes"]:
        title = str(exp.get("nombre") or "").strip()
        exp_id = str(exp.get("idExp") or "").strip()
        if not title or not exp_id:
            continue
        code = "/".join(x for x in (str(exp.get("anno") or ""), str(exp.get("codigo") or "")) if x)
        rows.append({
            "id": "esparragalejo-sede-exp-" + exp_id,
            "fuente": "sede_municipal_tablon",
            "sede": "sede.esparragalejo.es",
            "documento_id": exp_id,
            "url": board_url,
            "titulo": title,
            "fecha_publicacion": _iso(exp.get("fechaPublicacion")),
            "fecha_creacion": _iso(exp.get("fechaCreacion")),
            "expediente": code or None,
            "procedimiento": exp.get("tipoDes") or None,
            "categoria": exp.get("tipoDes") or None,
            "estado": exp.get("estadoDes") or None,
            "fuentes": [board_url],
        })
    for doc in payload["listaDocumentos"]:
        title = str(doc.get("docNom") or "").strip()
        doc_id = str(doc.get("docId") or "").strip()
        if not title or not doc_id:
            continue
        verify_url = urljoin("https://sede.esparragalejo.es", html.unescape(str(doc.get("docUrl") or "")))
        if not doc.get("docUrl"):
            verify_url = board_url
        row: dict[str, Any] = {
            "id": "esparragalejo-sede-doc-" + doc_id,
            "fuente": "sede_municipal_tablon",
            "sede": "sede.esparragalejo.es",
            "documento_id": doc_id,
            "url": verify_url,
            "titulo": title,
            "fecha_publicacion": _iso(doc.get("docFpu")),
            "archivo": doc.get("docNom"),
            "adjuntos": [verify_url] if doc.get("docUrl") else [],
            "codigo_verificacion": doc.get("docCve") or None,
            "fuentes": [verify_url],
        }
        rows.append(row)
    return rows


def _merge_sources(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate the two official mirrors by exact normalized title and date."""
    merged: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        title = _normalized_title(str(row.get("titulo") or ""))
        published = str(row.get("fecha_publicacion") or "")
        key = (title, published)
        if not title or not published:
            key = (title, str(row.get("id")))
        existing = merged.get(key)
        if existing is None:
            merged[key] = dict(row)
            continue
        sources = list(dict.fromkeys([*(existing.get("fuentes") or [existing.get("url")]), *(row.get("fuentes") or [row.get("url")])]))
        # Prefer the stable WordPress post ID when both mirrors publish the same notice.
        if str(row.get("id", "")).startswith("esparragalejo-wp-"):
            primary, secondary = dict(row), existing
        else:
            primary, secondary = existing, row
        primary["fuentes"] = [url for url in sources if url]
        for field in ("categoria", "procedimiento", "expediente", "archivo", "adjuntos", "adjuntos_url"):
            if not primary.get(field) and secondary.get(field):
                primary[field] = secondary[field]
        merged[key] = primary
    return list(merged.values())


def read_wp_archive(fetch_page: Callable[[int], _Page], max_pages: int = MAX_PAGES) -> tuple[list[dict[str, Any]], int, bool]:
    """Fetch every page advertised by the API, flagging caps or broken pages."""
    rows: list[dict[str, Any]] = []
    total_pages: int | None = None
    clicks = 0
    truncated = False
    for page in range(1, max_pages + 1):
        try:
            response = fetch_page(page)
            clicks += 1
            parsed = parse_wp_posts(json.loads(response.body.decode("utf-8")))
            if page == 1:
                total_pages = int(response.headers.get("X-WP-TotalPages") or 0)
                if total_pages < 1 and parsed:
                    total_pages = 1
            if not parsed and page <= (total_pages or 1):
                raise ValueError(f"Página REST municipal vacía inesperada: {page}")
            rows.extend(parsed)
            if page >= (total_pages or 1):
                return rows, clicks, False
        except Exception:  # noqa: BLE001 - preserve recovered pages and report the gap
            return rows, clicks, True
    if total_pages and total_pages > max_pages:
        truncated = True
    return rows, clicks, truncated


class EsparragalejoAyuntamientoAdapter(AyuntamientoAdapter):
    """Read all published municipal notice archive entries and exposed sede notices."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "No se verificó un feed municipal de proyectos urbanísticos con registros extraíbles."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def read_anuncios(self, board_url: str) -> BoardResult:
        ssl_context = ssl._create_unverified_context()
        cookies = __import__("http.cookiejar", fromlist=["CookieJar"]).CookieJar()
        sede_opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(cookies),
            urllib.request.HTTPSHandler(context=ssl_context),
        )

        def request(
            url: str, data: bytes | None = None, referer: str | None = None, *, sede: bool = False
        ) -> _Page:
            headers = {"User-Agent": "homes-municipio-esparragalejo/1.0", "Accept": "application/json,text/html"}
            if data is not None:
                headers.update({"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"})
            if referer:
                headers["Referer"] = referer
            req = urllib.request.Request(url, data=data, headers=headers)
            opener = sede_opener if sede else urllib.request.urlopen
            with opener.open(req, timeout=40) if sede else opener(req, timeout=40) as response:
                return _Page(response.read(), response.headers)

        rows, wp_clicks, truncated = read_wp_archive(
            lambda page: request(f"{WP_API}?per_page=100&page={page}")
        )
        clicks = wp_clicks

        # The sede's public board is a JSON read-only POST guarded by a public CSRF token.
        try:
            html_page = request(SEDE_PAGE, sede=True)
            clicks += 1
            markup = html_page.body.decode("iso-8859-1", errors="replace")
            token_match = re.search(
                r"<input[^>]*name=['\"]CSRFToken['\"][^>]*value=['\"]([^'\"]+)", markup, re.I,
            ) or re.search(r"<input[^>]*value=['\"]([^'\"]+)['\"][^>]*name=['\"]CSRFToken", markup, re.I)
            if not token_match:
                raise ValueError("La sede no expone token CSRF público")
            form = urllib.parse.urlencode({
                "opcion": "consultar", "opc_id": "268", "ent_id": "19",
                "subseccion": "TABLONVIRTUAL", "CSRFToken": token_match.group(1),
            }).encode("utf-8")
            response = request(SEDE_POST, form, SEDE_PAGE, sede=True)
            clicks += 1
            payload = json.loads(response.body.decode("iso-8859-1"))
            rows.extend(parse_sede_board(payload, SEDE_PAGE))
        except Exception:  # noqa: BLE001 - the municipal website archive remains available if sede fails
            truncated = True

        if truncated and not rows:
            raise RuntimeError("No se pudo leer el archivo municipal ni se obtuvieron avisos")
        unique = _merge_sources(rows)
        return BoardResult(board_url=board_url, anuncios=unique, clicks=clicks, truncated=truncated)
