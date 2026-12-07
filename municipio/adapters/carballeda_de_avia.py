"""Carballeda de Avia: official planning record and shared Gestiona notices."""
from __future__ import annotations

import json
import re
import time
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


PXOM_URL = (
    "https://xeocatalogo.xunta.gal/xeocatalogo/srv/api/records/"
    "GLG_SIOTUGA_PXOM_carballeda_de_avia_20030321"
)
PLANEAMIENTO_URL = "https://axenciaurbanistica.xunta.gal/gl/carballeda-de-avia"
WP_API = "https://carballedadeavia.com/wp-json/wp/v2"
SITE_HOST = "carballedadeavia.com"
MAX_ARCHIVE_PAGES = 60


def parse_wp_post(post: dict[str, Any]) -> dict[str, Any]:
    """Normalize one municipal Anuncios archive post and retain its attachments."""
    link = str(post.get("link") or "")
    if urlparse(link).hostname != SITE_HOST:
        raise ValueError(f"Unexpected municipal post URL: {link}")
    date = str(post.get("date") or "")[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        date = None
    content = BeautifulSoup((post.get("content") or {}).get("rendered", ""), "html.parser")
    attachments: dict[str, dict[str, str]] = {}
    for anchor in content.select("a[href]"):
        url = anchor["href"]
        if urlparse(url).scheme not in {"http", "https"}:
            continue
        attachments.setdefault(url, {"titulo": anchor.get_text(" ", strip=True), "url": url})
    title = BeautifulSoup((post.get("title") or {}).get("rendered", ""), "html.parser").get_text(" ", strip=True)
    return {
        "id": f"carballeda-de-avia-web-{post['id']}",
        "fuente_original": "web_municipal_anuncios",
        "documento_id": str(post["id"]),
        "url": link,
        "titulo": title,
        "fecha_publicacion": date,
        "categoria": "Anuncios",
        "descripcion": content.get_text(" ", strip=True) or None,
        "adjuntos": list(attachments.values()),
    }


class CarballedaDeAviaAdapter(AyuntamientoAdapter):
    """Exposes the verified PXOM separately from the municipal notice board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union of the unfiltered Gestiona board and all Anuncios archive pages."""
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
            for row in board.anuncios:
                row.setdefault("fuente_original", row.get("fuente"))
            rows.update({row["id"]: row for row in board.anuncios})
            truncated = board.truncated
            clicks = board.clicks
        except Exception:  # noqa: BLE001 - other source remains usable
            truncated = True
        pages_visited = 0
        headers = {"User-Agent": "homes-municipio-carballeda-de-avia/1.0"}
        try:
            category_response = requests.get(
                f"{WP_API}/categories", params={"slug": "anuncios", "per_page": 100},
                timeout=30, headers=headers,
            )
            category_response.raise_for_status()
            categories = category_response.json()
            category_id = next(
                (int(category["id"]) for category in categories if category.get("slug") == "anuncios"),
                None,
            )
            if category_id is None:
                return BoardResult(board_url, list(rows.values()), clicks, True)
            page = 1
            seen_pages: set[tuple[int, ...]] = set()
            expected_pages = 1
            while page <= min(expected_pages, MAX_ARCHIVE_PAGES):
                response = requests.get(
                    f"{WP_API}/posts",
                    params={"categories": category_id, "per_page": 100, "page": page},
                    timeout=30, headers=headers,
                )
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, list):
                    truncated = True
                    break
                pages_visited += 1
                expected_pages = int(response.headers.get("X-WP-TotalPages", expected_pages))
                page_key = tuple(int(item["id"]) for item in payload if "id" in item)
                if page_key in seen_pages:
                    truncated = True
                    break
                seen_pages.add(page_key)
                for post in payload:
                    row = parse_wp_post(post)
                    normalized_title = " ".join(
                        unicodedata.normalize("NFKD", str(row.get("titulo") or ""))
                        .encode("ascii", "ignore").decode("ascii").casefold().split()
                    )
                    post_date = row.get("fecha_publicacion")
                    duplicate = next((
                        current for current in rows.values()
                        if current.get("fuente_original") != "web_municipal_anuncios"
                        and normalized_title
                        == " ".join(unicodedata.normalize("NFKD", str(current.get("titulo") or ""))
                                    .encode("ascii", "ignore").decode("ascii").casefold().split())
                        and post_date == current.get("fecha_publicacion")
                    ), None)
                    if duplicate is None:
                        rows.setdefault(row["id"], row)
                    else:
                        duplicate.setdefault("fuentes_adicionales", []).append(
                            {"fuente": "web_municipal_anuncios", "url": row["url"]}
                        )
                        duplicate["adjuntos"] = list({
                            item["url"]: item for item in
                            [*(duplicate.get("adjuntos") or []), *(row.get("adjuntos") or [])]
                        }.values())
                if page < expected_pages and not payload:
                    truncated = True
                    break
                page += 1
                if page <= expected_pages:
                    time.sleep(float(self.config.get("request_delay_s") or 0.2))
            if expected_pages > MAX_ARCHIVE_PAGES:
                truncated = True
        except (requests.RequestException, ValueError, KeyError, TypeError):
            # Keep recovered records from both sources; signal incomplete source coverage.
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=clicks + pages_visited,
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        # SIOTUGA/Xeocatalogo identifies the approved municipal PXOM. This is
        # a stable planning inventory record, not a claim of a current revision.
        row = {
            "id": "carballeda-de-avia-pxom-20030321",
            "municipio": "Carballeda de Avia",
            "codigo_ine": "32018",
            "titulo": "PXOM de Carballeda de Avia aprobado definitivamente",
            "tipo": "planeamiento_urbanistico",
            "fecha": "2003-03-21",
            "fecha_aprob": "2003-03-21",
            "url": PXOM_URL,
            "inventory_url": PLANEAMIENTO_URL,
            "source": "xunta_siotuga",
            "origen": "registro_oficial_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"count": 1, "written": 1, "publication_ready": False,
                "coverage": "official_approved_plan_record"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True,
                "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
