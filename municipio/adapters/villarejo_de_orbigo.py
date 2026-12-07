"""Municipal planning inventory for Villarejo de Órbigo.

Public notices use the shared Gestiona reader configured in the manifest.
Planning records come from the municipality-filtered official Castilla y León
planning archive and are kept separate from notice capture.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&provincia=24&municipio=223"
)
PLANNING_HOST = "servicios.jcyl.es"
USER_AGENT = "homes-municipio-villarejo-de-orbigo/1.0"
LEGACY_BOARD_URL = "https://www.aytovillarejodeorbigo.es/ayuntamiento/tablon-de-anuncios/indexOld.html"


def _iso(value: str) -> str | None:
    value = value.strip()
    if not value:
        return None
    try:
        return date(*(int(x) for x in reversed(value.split("/")))).isoformat()
    except (ValueError, TypeError):
        return None


def parse_planning_inventory(source_html: str, source_url: str = PLANNING_URL) -> list[dict]:
    """Parse all municipal records in the official archive listing."""
    if urlparse(source_url).hostname != PLANNING_HOST or "municipio=223" not in source_url:
        raise ValueError("Unexpected planning inventory URL")
    soup = BeautifulSoup(source_html, "html.parser")
    text = soup.get_text(" ", strip=True)
    if "VILLAREJO DE ÓRBIGO" not in text.upper() or "24223" not in text:
        raise ValueError("Planning inventory does not identify Villarejo de Órbigo (INE 24223)")

    table = next((t for t in soup.select("table") if
                  {x.get_text(" ", strip=True).lower() for x in t.select("th")} >=
                  {"libro", "instrumento", "fecha de publicación", "fecha de acuerdo", "título"}), None)
    if table is None:
        raise ValueError("Official planning inventory table is missing")

    rows = {}
    for tr in table.select("tr"):
        cells = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"], recursive=False)]
        if len(cells) < 5 or cells[0].upper() == "LIBRO":
            continue
        libro, instrumento, publication_raw, agreement_raw, title = cells[:5]
        if not title:
            continue
        publication, agreement = _iso(publication_raw), _iso(agreement_raw)
        anchors = [a for a in tr.select("a[href]") if "cDocId=" in a["href"]]
        document_urls = []
        doc_id = None
        for anchor in anchors:
            href = urljoin(source_url, anchor["href"])
            if urlparse(href).hostname != PLANNING_HOST:
                continue
            m = re.search(r"[?&]cDocId=(\d+)", href)
            if m:
                doc_id = doc_id or m.group(1)
                clean = re.sub(r";jsessionid=[^?]+", "", href)
                if clean not in document_urls:
                    document_urls.append(clean)
        identity = doc_id or "|".join((instrumento, publication or "", agreement or "", title))
        key = "villarejo-plan-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key,
            "municipio": "Villarejo de Órbigo",
            "codigo_ine": "24223",
            "titulo": title,
            "tipo": instrumento,
            "libro": libro,
            "fecha_publicacion": publication,
            "fecha_acuerdo": agreement,
            "url": source_url,
            "documentos": document_urls,
            "source": "Junta de Castilla y León",
            "origen": "archivo_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("No planning records found in the official municipal inventory")
    return list(rows.values())


class VillarejoDeOrbigoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona reader and account for the linked legacy mirror.

        The municipal website still links its old web board, but the live page
        currently returns an empty shell with a 1970 placeholder and pager. That
        does not prove that the separate feed is empty, so the active board rows
        are kept while the result is marked incomplete.
        """
        board = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        response = requests.get(LEGACY_BOARD_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        legacy_soup = BeautifulSoup(response.text, "html.parser")
        legacy_rows = []
        for article in legacy_soup.select("main article, #contenido article, #content article, .anuncio, .noticia"):
            anchor = article.select_one("a[href]")
            if not anchor:
                continue
            target = urljoin(LEGACY_BOARD_URL, anchor["href"])
            if urlparse(target).hostname != "www.aytovillarejodeorbigo.es":
                continue
            title = anchor.get_text(" ", strip=True)
            if not title:
                continue
            body = article.get_text(" ", strip=True)
            date_match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", body)
            published = None
            if date_match:
                published = _iso("/".join(date_match.groups()))
            stable = "villarejo-web-" + hashlib.sha256(target.split("#", 1)[0].encode()).hexdigest()[:20]
            legacy_rows.append({
                "id": stable,
                "fuente": "web_municipal",
                "url": target,
                "titulo": title,
                "fecha_publicacion": published,
                "descripcion": body,
            })
        by_id = {row["id"]: row for row in board.anuncios}
        by_id.update({row["id"]: row for row in legacy_rows})
        # A shell with no records and pager links is not an authoritative empty
        # result. The legacy endpoint exposes no usable pages to follow today.
        legacy_unresolved = not legacy_rows
        if legacy_rows and legacy_soup.select_one("a[rel='next'], .pagination .next"):
            legacy_unresolved = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks,
            truncated=board.truncated or legacy_unresolved,
        )

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
