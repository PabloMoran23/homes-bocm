"""Municipal adapter for Aldeanueva de la Vera.

The official announcement board is Gestiona and is read by the shared
``municipio.gestiona_board`` reader. No public project or licence feed has
been verified, so those captures intentionally remain disabled.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import re
import time
from datetime import date
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


MIRROR_LIST_URL = "https://www.aldeanuevadelavera.es/tablon-de-anuncios/"
MIRROR_HOST = "www.aldeanuevadelavera.es"
MIRROR_CARD_PATH = "/tablon-de-anuncios/-/asset_publisher/"
USER_AGENT = "homes-municipio-aldeanueva-de-la-vera/1.0"
_BOP_CODE = re.compile(r"\bBOP-(\d{4}-\d+)\b", re.I)
_CONTENT_ID = re.compile(r"/content/id/(\d+)")
_DATE = re.compile(r"\b(\d{1,2})\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(\d{4})\b", re.I)
_MONTHS = dict(zip("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), range(1, 13)))


def _article_links(html: str, page_url: str = MIRROR_LIST_URL) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    rows: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a.card-title[href]"):
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        content_id = _CONTENT_ID.search(parsed.path)
        if parsed.hostname != MIRROR_HOST or not parsed.path.startswith(MIRROR_CARD_PATH) or not content_id:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        rows.setdefault(content_id.group(1), {"id": content_id.group(1), "titulo": title, "url": url})
    return list(rows.values())


def _parse_article(html: str, item: dict[str, str]) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".asset-full-content")
    if content is None:
        raise ValueError(f"Municipal notice article has no content: {item['url']}")
    text = " ".join(content.get_text(" ", strip=True).split())
    match = _DATE.search(text.lower())
    published = None
    if match:
        try:
            published = date(int(match.group(3)), _MONTHS[match.group(2).lower()], int(match.group(1))).isoformat()
        except ValueError:
            pass
    bop_match = _BOP_CODE.search(item["titulo"])
    attachments: dict[str, dict[str, str]] = {}
    for anchor in content.select("a[href]"):
        url = urljoin(item["url"], anchor["href"])
        if urlparse(url).scheme not in {"http", "https"}:
            continue
        label = anchor.get_text(" ", strip=True) or url
        attachments.setdefault(url, {"titulo": label, "url": url})
    return {
        "id": "aldeanueva-tablon-web-" + item["id"],
        "fuente": "web_municipal_tablon",
        "origen_fuente": "web_municipal_tablon",
        "sede": MIRROR_HOST,
        "documento_id": item["id"],
        "url": item["url"],
        "titulo": item["titulo"],
        "fecha_publicacion": published,
        "expediente": bop_match.group(0).upper() if bop_match else None,
        "adjuntos": list(attachments.values()),
        "descripcion": None,
        "categoria": None,
        "procedimiento": None,
    }


class AldeanuevaDeLaVeraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://aldeanuevadelavera.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union del tablón Gestiona y el tablón histórico del portal municipal."""
        failures: list[str] = []
        try:
            managed = read_board(board_url, delay_s=0.4)
        except Exception as exc:  # Keep the second official source if one source fails.
            managed = BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
            failures.append(f"Gestiona {board_url}: {type(exc).__name__}: {exc}")
        headers = {"User-Agent": self.config.get("user_agent", USER_AGENT)}
        mirror_rows: list[dict[str, Any]] = []
        mirror_clicks = 0
        truncated = False
        try:
            response = requests.get(MIRROR_LIST_URL, headers=headers, timeout=30)
            response.raise_for_status()
            mirror_clicks = 1
            if urlparse(response.url).hostname != MIRROR_HOST:
                raise ValueError("Unexpected redirect from municipal notice archive")
            items = _article_links(response.text, response.url)
            if not items:
                truncated = True  # No explicit empty-list confirmation was found.
            session = requests.Session()
            session.headers.update(headers)
            for index, item in enumerate(items):
                if index:
                    time.sleep(0.1)
                try:
                    article = session.get(item["url"], timeout=30)
                    article.raise_for_status()
                    mirror_clicks += 1
                    if urlparse(article.url).hostname != MIRROR_HOST:
                        raise ValueError("Unexpected article redirect")
                    mirror_rows.append(_parse_article(article.text, item))
                except Exception as exc:  # Keep other articles when a page fails.
                    truncated = True
                    failures.append(f"{item['url']}: {type(exc).__name__}: {exc}")
            # This Liferay list exposes exactly 100 items and no next-page control.
            # A hard limit without a verifiable end marker may conceal older entries.
            if len(items) >= 100:
                truncated = True
        except Exception as exc:
            truncated = True
            failures.append(f"municipal mirror {MIRROR_LIST_URL}: {type(exc).__name__}: {exc}")

        if failures and not managed.anuncios and not mirror_rows:
            raise RuntimeError("; ".join(failures)[:1500])

        union: dict[str, dict[str, Any]] = {}
        rows = [*managed.anuncios, *mirror_rows]
        for row in rows:
            row.setdefault("origen_fuente", row.get("fuente", "gestiona"))
            attachments = row.get("adjuntos") or []
            detail = " ".join(str(row.get(key) or "") for key in ("titulo", "descripcion", "url"))
            bop_code = _BOP_CODE.search(detail)
            attachment_urls = tuple(sorted(a.get("url", "") for a in attachments if a.get("url")))
            key = bop_code.group(0).upper() if bop_code else row.get("url") or attachment_urls[0] or row.get("id")
            union.setdefault(str(key), row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=managed.clicks + mirror_clicks,
            truncated=managed.truncated or truncated,
        )

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public planning/project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public granted-licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
