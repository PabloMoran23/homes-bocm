"""Guillena official notices archive and planning document reader."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


SITE = "https://guillena.org"
BOARD = "https://guillena.sedelectronica.es/board/"
WP_API = SITE + "/wp-json/wp/v2"
NOTICE_CATEGORY = 12  # public category "Tablon", linked by the municipal notice page
PLANNING_CATEGORY = 106  # "DOCUMENTACION PGOM"
UA = "homes-municipio-guillena/1.0 (public municipal archive reader)"


def _plain(fragment: str) -> str:
    return " ".join(BeautifulSoup(fragment or "", "html.parser").get_text(" ", strip=True).split())


def _date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def _attachments(content: str) -> list[str]:
    soup = BeautifulSoup(content or "", "html.parser")
    found = []
    for node in soup.select("a[href], object[data], embed[src], iframe[src]"):
        value = node.get("href") or node.get("data") or node.get("src")
        if value and urlparse(value).scheme in {"http", "https"} and value not in found:
            found.append(value)
    return found


def parse_wordpress_posts(posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert the official public category API response into notice records."""
    rows = []
    for post in posts:
        title = _plain((post.get("title") or {}).get("rendered", ""))
        url = post.get("link")
        if not title or not url or urlparse(url).scheme not in {"http", "https"}:
            continue
        content = (post.get("content") or {}).get("rendered", "")
        post_id = str(post.get("id", ""))
        if not post_id:
            continue
        rows.append({
            "id": f"guillena-wp-{post_id}", "fuente": "web_municipal",
            "fuente_origen": "web_municipal_tablon_tablon",
            "fuente_id": f"wordpress-post-{post_id}", "url": url,
            "titulo": title, "fecha_publicacion": _date(post.get("date")),
            "categoria": "Tablon", "descripcion": _plain(content),
            "adjuntos": _attachments(content), "fuentes_url": [url],
        })
    return rows


def _dedupe(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Union source records by normalized title and documented publication date."""
    result: dict[str, dict[str, Any]] = {}
    for rec in records:
        title = unicodedata.normalize("NFKD", rec.get("titulo", "")).encode("ascii", "ignore").decode().casefold()
        title = re.sub(r"\W+", " ", title).strip()
        key = title + "|" + str(rec.get("fecha_publicacion") or "")
        prior = result.get(key)
        if prior is None:
            result[key] = dict(rec)
            continue
        prior.setdefault("fuentes_url", [prior.get("url")] if prior.get("url") else [])
        if rec.get("url") and rec["url"] not in prior["fuentes_url"]:
            prior["fuentes_url"].append(rec["url"])
        prior["fuentes_url"].extend(x for x in rec.get("fuentes_url", []) if x not in prior["fuentes_url"])
        prior["adjuntos"] = list(dict.fromkeys(prior.get("adjuntos", []) + rec.get("adjuntos", [])))
        for field in ("expediente", "procedimiento", "categoria", "descripcion", "fecha_fin"):
            if not prior.get(field) and rec.get(field):
                prior[field] = rec[field]
        prior["fuentes"] = list(dict.fromkeys(prior.get("fuentes", [prior.get("fuente")]) + [rec.get("fuente")]))
    return list(result.values())


class GuillenaAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads the electronic board and all public municipal notice archive pages."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = SITE):
        super().__init__(slug=slug, config=config or {}, base_url=base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": UA})

    def _category_posts(self, category: int) -> tuple[list[dict[str, Any]], int, bool]:
        rows: list[dict[str, Any]] = []
        page = 1
        expected_pages: int | None = None
        while True:
            url = f"{WP_API}/posts"
            response = self.session.get(url, params={"categories": category, "per_page": 100, "page": page,
                                                     "_fields": "id,date,link,title,content,categories"}, timeout=45)
            response.raise_for_status()
            batch = response.json()
            if not isinstance(batch, list):
                raise ValueError("WordPress category response is not a list")
            if expected_pages is None:
                expected_pages = int(response.headers.get("X-WP-TotalPages", "1"))
            rows.extend(batch)
            if page >= expected_pages:
                return rows, page, False
            if not batch:
                return rows, page, True
            page += 1

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: list[dict[str, Any]] = []
        failures = []
        clicks = 0
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)),
                               insecure_ssl=self.config.get("insecure_ssl") is True)
            records.extend({**rec, "fuente_origen": "sede_gestiona_board"} for rec in board.anuncios)
            clicks += board.clicks
            if board.truncated:
                failures.append("sede board pagination capped or incomplete")
        except Exception as exc:  # retain accessible official alternative and mark partial
            failures.append(f"sede board: {type(exc).__name__}: {exc}")
        try:
            posts, pages, incomplete = self._category_posts(NOTICE_CATEGORY)
            records.extend(parse_wordpress_posts(posts))
            clicks += pages
            if incomplete:
                failures.append("municipal WordPress archive pagination incomplete")
        except Exception as exc:  # capture the other source but never imply complete coverage
            failures.append(f"municipal archive: {type(exc).__name__}: {exc}")
        return BoardResult(board_url=board_url, anuncios=_dedupe(records), clicks=clicks, truncated=bool(failures))

    def _write(self, output: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path):
        posts, _, incomplete = self._category_posts(PLANNING_CATEGORY)
        rows = []
        for post in posts:
            content = (post.get("content") or {}).get("rendered", "")
            title = _plain((post.get("title") or {}).get("rendered", ""))
            for url in _attachments(content):
                if not title:
                    continue
                key = "guillena-pgom-" + hashlib.sha256(url.encode()).hexdigest()[:20]
                rows.append({"id": key, "municipio": "Guillena", "codigo_ine": "41049", "titulo": title,
                             "tipo": "documentación oficial del PGOM", "url": url,
                             "inventory_url": post.get("link"), "source": "ayuntamiento",
                             "origen": "documentacion_pgom", "fecha_publicacion": _date(post.get("date")),
                             "publication_ready": False, "geometry_status": "unavailable"})
        if incomplete:
            raise ValueError("PGOM category pagination incomplete")
        if not rows:
            raise ValueError("Official PGOM category has no linked planning documents")
        return self._write(Path(out_jsonl), rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
