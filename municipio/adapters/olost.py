"""Olost public e-TAULER archive and municipal notice page."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "814960009"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=814960009"
API_ROOT = "https://tauler.seu-e.cat/api"
MUNICIPAL_BOARD = "https://www.olost.cat/tauler_anuncis"
USER_AGENT = "homes-municipio-olost/1.0"
MAX_PAGES = 200


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href") or ""
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._text).split())))
            self._href = None


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _request(url: str, *, timeout: float = 30) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json, application/xml, text/html, */*"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(4_000_001)


def _legacy_rows(html: str) -> list[dict[str, Any]]:
    parser = _Links()
    parser.feed(html)
    rows = []
    for href, title in parser.links:
        if not title or "/gestio/arxius/" not in href:
            continue
        source_url = urllib.parse.quote(urljoin(MUNICIPAL_BOARD, href), safe=":/?&=%#")
        if not source_url.startswith("https://"):
            continue
        identity = hashlib.sha256(source_url.encode("utf-8")).hexdigest()[:24]
        rows.append({
            "id": f"olost-web-{identity}", "fuente": "web municipal", "url": source_url,
            "url_tablero": MUNICIPAL_BOARD, "titulo": title, "adjuntos": [source_url],
        })
    return rows


class OlostAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads every page and historical notice exposed by Olost's AOC board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.olost.cat")

    @staticmethod
    def _fetch(url: str) -> bytes:
        return _request(url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Treat the public archive as a paged API. Its zero-based page and
        # totalPages fields let us verify that no archive page was skipped.
        origin = urllib.parse.urlsplit(board_url)
        root = f"{origin.scheme}://{origin.netloc}" if origin.scheme and origin.netloc else "https://tauler.seu-e.cat"
        api = f"{root}/api"
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        pages_seen: set[int] = set()
        expected_pages: int | None = None
        expected_total: int | None = None
        page = 0
        while page < MAX_PAGES:
            if page in pages_seen:
                truncated = True
                break
            pages_seen.add(page)
            query = urllib.parse.urlencode({"ens": ENS, "locale": "ca", "page": page})
            try:
                payload = json.loads(self._fetch(f"{api}/edictes?{query}").decode("utf-8"))
            except Exception:
                truncated = True
                break
            items = payload.get("edictes")
            if not isinstance(items, list):
                truncated = True
                break
            try:
                expected_pages = int(payload.get("totalPages", 0))
                expected_total = int(payload.get("totalEdictes", 0))
            except (TypeError, ValueError):
                truncated = True
                break
            if expected_pages <= 0 and expected_total:
                truncated = True
                break
            for item in items:
                notice_id = str(item.get("id_edicte") or "").strip()
                title = str(item.get("titol") or "").strip()
                if not notice_id or not title:
                    truncated = True
                    continue
                url = f"{root}/detall?idEns={ENS}&idEdicte={urllib.parse.quote(notice_id)}"
                classifications = item.get("classificacions") or []
                categories = [
                    "/".join(str(c.get(k, "")).strip() for k in ("concepte", "categoria", "subcategoria") if c.get(k))
                    for c in classifications if isinstance(c, dict)
                ]
                record: dict[str, Any] = {
                    "id": f"aoc-etauler-{ENS}-{notice_id}", "fuente": "e-TAULER AOC",
                    "sede": root, "documento_id": notice_id, "url": url,
                    "url_tablero": board_url, "titulo": title,
                    "descripcion": item.get("descripcio") or None,
                    "fecha_publicacion": _iso(item.get("data_publicacio")),
                    "fecha_fin": _iso(item.get("data_retirada")),
                    "categoria": categories or None,
                    "categoria_original": categories or None,
                    "estado_original": item.get("tags"),
                    "procedimiento": None,
                    "url_detalle": url,
                    "url_evidencia": f"{api}/edictes/{urllib.parse.quote(notice_id)}/evidencia?ens={ENS}",
                    "adjuntos": [{"tipo": "evidencia de publicación", "url": f"{api}/edictes/{urllib.parse.quote(notice_id)}/evidencia?ens={ENS}"}],
                }
                records.setdefault(record["id"], record)
            if expected_pages is None or page + 1 >= expected_pages:
                break
            if not items:
                truncated = True
                break
            page += 1
        else:
            truncated = True
        if expected_pages is not None and len(pages_seen) != expected_pages:
            truncated = True
        if expected_total is not None and len(records) < expected_total:
            truncated = True

        # The municipality also maintains a directly hosted board page. It is
        # a distinct official publication surface and may expose legacy files.
        try:
            html = self._fetch(MUNICIPAL_BOARD).decode("utf-8", "replace")
            for record in _legacy_rows(html):
                records.setdefault(record["id"], record)
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(pages_seen) - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "RPUC is an official planning register, but no stable public project-feed endpoint was verified for extraction."}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
