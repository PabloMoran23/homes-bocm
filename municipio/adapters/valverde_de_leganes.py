"""Notice capture and SITEX planning records for Valverde de Leganés."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.request
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_HOST = "valverdedeleganes.es"
WEB_LISTS = {
    "Anuncios": "https://valverdedeleganes.es/plantilla.php?enlace=Anuncios",
    "Bandos": "https://valverdedeleganes.es/plantilla.php?enlace=Bandos",
    "Convocatorias": "https://valverdedeleganes.es/plantilla.php?enlace=Convocatorias",
}
BOP_URL = "https://valverdedeleganes.es/bop.php"
PLANNING_IDS = (
    "32459", "34522", "34550", "34620", "38308", "38958", "39149",
    "39591", "39899", "40199", "40267",
)
PLANNING_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/{}"
USER_AGENT = "homes-municipio-valverde-de-leganes/1.0"
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_BOP_DATE = re.compile(r"(\d{1,2})-(\d{1,2})-(\d{2})")
_BOP_NO = re.compile(r"\[(\d+/\d{4})\]")


def _iso_dmy(text: str) -> str | None:
    match = _DMY.search(text)
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _stable(prefix: str, *parts: str) -> str:
    return prefix + hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:20]


def parse_municipal_archive(page: str, page_url: str, section: str) -> list[dict[str, Any]]:
    """Parse document cards on the official municipality's archive/list pages."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for anchor in soup.select('a[href*="documentos/"]'):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if not title:
            continue
        card = anchor.parent
        text = " ".join(card.get_text(" ", strip=True).split())
        href = urljoin(page_url, unescape(anchor.get("href", "")))
        if urlparse(href).hostname not in {MUNICIPAL_HOST, "www." + MUNICIPAL_HOST}:
            continue
        date_text = _iso_dmy(text)
        description_match = re.search(r"Descripción:\s*(.*?)(?:\s*Documento\s*\||$)", text, re.I)
        description = description_match.group(1).strip() if description_match else ""
        records.append({
            "id": _stable("valverde-web-", section, href),
            "fuente": "web_municipal",
            "sede": MUNICIPAL_HOST,
            "url": href,
            "url_fuente": page_url,
            "url_adjunto": href,
            "titulo": title,
            "fecha_publicacion": date_text,
            "categoria": section,
            "descripcion": description or None,
        })
    return records


def parse_bop_archive(page: str, page_url: str) -> list[dict[str, Any]]:
    """Parse the municipality-specific BOP index hosted by Diputación."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for anchor in soup.select('a[href*="/bop/ventana_anuncio.php"]'):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if not title:
            continue
        href = urljoin(page_url, unescape(anchor.get("href", "")))
        if urlparse(href).hostname != "www.dip-badajoz.es":
            continue
        parent_text = " ".join(anchor.parent.get_text(" ", strip=True).split())
        date_match = _BOP_DATE.search(parent_text)
        date_value = None
        if date_match:
            day, month, short_year = map(int, date_match.groups())
            try:
                date_value = date(2000 + short_year, month, day).isoformat()
            except ValueError:
                pass
        number = _BOP_NO.search(title)
        records.append({
            "id": _stable("valverde-bop-", number.group(1) if number else href),
            "fuente": "bop_municipal",
            "sede": "dip-badajoz.es",
            "url": href,
            "url_fuente": page_url,
            "titulo": title,
            "fecha_publicacion": date_value,
            "categoria": "BOP municipal",
            "expediente": number.group(1) if number else None,
        })
    return records


def parse_sitex_record(page: str, url: str, record_id: str) -> dict[str, Any] | None:
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())
    if "Valverde de Leganés" not in text:
        return None
    title_match = re.search(r"Valverde de Leganés\s+INFORMACIÓN GENERAL\s+Figura urbanística\s+(.+?)\s+Ámbito territorial", text, re.I)
    if not title_match:
        title_match = re.search(r"Figura urbanística\s+(.+?)\s+Ámbito territorial", text, re.I)
    title = title_match.group(1).strip(" |") if title_match else f"Instrumento urbanístico SITEX {record_id}"
    ref_match = re.search(r"Referencia\s+([A-Z0-9.\-/]+)", text)
    status_match = re.search(r"Estado\s+(Vigente|En trámite|Anulado)", text, re.I)
    approval_match = re.search(r"Fecha AD\s+(\d{2}/\d{2}/\d{4})", text)
    publication_match = re.search(r"Fecha de publicación AD\s+(\d{2}/\d{2}/\d{4})", text)
    return {
        "id": "valverde-plan-" + record_id,
        "municipio": "Valverde de Leganés",
        "codigo_ine": "06143",
        "titulo": title,
        "tipo": "instrumento de planeamiento urbanístico",
        "fase": status_match.group(1) if status_match else None,
        "fecha": None,
        "fecha_aprob": _iso_dmy(approval_match.group(1)) if approval_match else None,
        "fecha_publicacion": _iso_dmy(publication_match.group(1)) if publication_match else None,
        "url": url,
        "source": "SITEX Junta de Extremadura",
        "origen": "registro_planeamiento",
        "expediente": ref_match.group(1) if ref_match else None,
        "publication_ready": False,
        "geometry_status": "El registro consultado no vincula geometría del proyecto.",
    }


class ValverdeDeLeganesAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://valverdedeleganes.es")

    def _fetch_page(self, url: str) -> tuple[str, str]:
        last_error: Exception | None = None
        for attempt in range(3):
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            try:
                with urllib.request.urlopen(req, timeout=35) as response:
                    final_url = response.geturl()
                    raw = response.read(3_000_001)
                    if len(raw) > 3_000_000:
                        raise ValueError(f"respuesta excede 3 MB: {url}")
                    if urlparse(final_url).hostname not in {
                        MUNICIPAL_HOST, "www." + MUNICIPAL_HOST, "sitex.juntaex.es"
                    }:
                        raise ValueError(f"la fuente redirigió fuera del sitio municipal: {final_url}")
                    return raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace"), final_url
            except Exception as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(0.3)
        assert last_error is not None
        raise last_error

    def read_anuncios(self, board_url: str) -> BoardResult:
        notices: list[dict[str, Any]] = []
        failures: list[str] = []
        pages = 0
        clicks = 0
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            notices.extend(board.anuncios)
            clicks += board.clicks
            truncated = board.truncated
        except Exception as exc:  # Keep successful official mirrors when one source fails.
            failures.append(f"Gestiona {board_url}: {type(exc).__name__}: {exc}")
            truncated = True

        for section, source_url in WEB_LISTS.items():
            try:
                page, final_url = self._fetch_page(source_url)
                pages += 1
                records = parse_municipal_archive(page, final_url, section)
                if not records:
                    raise ValueError("la página no expone registros de documentos")
                notices.extend(records)
            except Exception as exc:
                truncated = True
                failures.append(f"{section} {source_url}: {type(exc).__name__}: {exc}")

        try:
            page, final_url = self._fetch_page(BOP_URL)
            pages += 1
            records = parse_bop_archive(page, final_url)
            if not records:
                raise ValueError("el índice municipal del BOP no expone anuncios")
            notices.extend(records)
        except Exception as exc:
            truncated = True
            failures.append(f"BOP municipal {BOP_URL}: {type(exc).__name__}: {exc}")

        for notice in notices:
            notice.setdefault("url_fuente", board_url if notice.get("fuente") == "gestiona" else None)
            notice["fuente_registro"] = notice.get("fuente") or "fuente_oficial_municipal"

        # Merge duplicates exposed on the seat, municipal document archive, and BOP.
        unique: dict[tuple[str, str | None], dict[str, Any]] = {}
        for notice in notices:
            title = re.sub(r"\W+", " ", str(notice.get("titulo", "")).casefold()).strip()
            date_value = notice.get("fecha_publicacion")
            key = (title, date_value)
            if key not in unique:
                unique[key] = notice
            else:
                existing = unique[key]
                links = list(existing.get("enlaces_adicionales", []))
                for field in ("url", "url_adjunto", "url_fuente"):
                    value = notice.get(field)
                    if value and value not in {existing.get("url"), *links}:
                        links.append(value)
                existing["enlaces_adicionales"] = links
                if not existing.get("descripcion") and notice.get("descripcion"):
                    existing["descripcion"] = notice["descripcion"]
        if failures:
            for record in unique.values():
                record["captura_observaciones"] = failures
        return BoardResult(board_url=board_url, anuncios=list(unique.values()), clicks=clicks + pages, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = []
        failures = []
        for record_id in PLANNING_IDS:
            url = PLANNING_URL.format(record_id)
            try:
                page, final_url = self._fetch_page(url)
                row = parse_sitex_record(page, final_url, record_id)
                if row:
                    rows.append(row)
            except Exception as exc:
                failures.append(f"{record_id}: {type(exc).__name__}: {exc}")
        if not rows:
            raise RuntimeError("SITEX no devolvió instrumentos verificables")
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": "SITEX", "partial_failures": failures}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
