"""Lectores públicos de los tablones oficiales de Puebla de Don Fadrique."""

from __future__ import annotations

import hashlib
import html
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

_NUMBER = re.compile(r"N\.?\s*[ºo]?\s*(\d{4}/\d+)", re.I)
_DATE = re.compile(r"Publicado el\s+(\d{2}/\d{2}/\d{4})", re.I)
_END = re.compile(r"Fecha fin el\s+(\d{2}/\d{2}/\d{4})", re.I)


def _iso(match: re.Match[str] | None) -> str | None:
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_moad_board(page: str, board_url: str) -> list[dict[str, Any]]:
    """Parse all returned rows from Diputación's public G·TABLÓN page."""
    soup = BeautifulSoup(page, "html.parser")
    out: list[dict[str, Any]] = []
    for card in soup.select("tr.rich-table-row"):
        text = card.get_text(" ", strip=True)
        number = _NUMBER.search(text)
        links = [a for a in card.select("a") if a.get_text(" ", strip=True)]
        title = links[1].get_text(" ", strip=True) if len(links) > 1 else ""
        if not title:
            continue
        number_value = number.group(1) if number else ""
        identity = number_value or f"{title}|{_iso(_DATE.search(text)) or ''}"
        rec: dict[str, Any] = {
            "id": "moad-ta164-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente": "moad-dipgra-ta164",
            "sede": urlparse(board_url).netloc,
            "url": board_url,
            "titulo": title,
            "fecha_publicacion": _iso(_DATE.search(text)),
            "fecha_fin": _iso(_END.search(text)),
        }
        if number_value:
            rec["documento_id"] = number_value
        labels = [label.get_text(" ", strip=True) for label in card.select("label")]
        if len(labels) >= 3 and labels[2] and labels[2] != title:
            rec["descripcion"] = labels[2]
        out.append(rec)
    return out


def parse_municipal_mirror(page: str, mirror_url: str) -> list[dict[str, Any]]:
    """Parse the municipality's recent combined Sede and Alcaldía mirror."""
    soup = BeautifulSoup(page, "html.parser")
    out: list[dict[str, Any]] = []
    for card in soup.select("a.anuncio[href]"):
        title_el = card.select_one("h3")
        title = title_el.get_text(" ", strip=True) if title_el else ""
        if not title:
            continue
        date_el = card.select_one(".anuncio__f")
        date_text = date_el.get_text(" ", strip=True) if date_el else ""
        chips = [chip.get_text(" ", strip=True) for chip in card.select(".chip")]
        footer = [item.get_text(" ", strip=True) for item in card.select(".anuncio__pie span")]
        expediente = next((re.sub(r"^Expediente\s+", "", item, flags=re.I)
                           for item in footer if item.lower().startswith("expediente ")), None)
        identity = f"{expediente}|{title}" if expediente else f"{title}|{date_text}"
        source_url = card.get("href") or mirror_url
        rec: dict[str, Any] = {
            "id": "puebla-mirror-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente_original": "municipal-mirror",
            "url": source_url,
            "url_tablero": mirror_url,
            "titulo": title,
            # The mirror gives day and month but no year. Keep it as source text.
            "fecha_publicacion_texto": date_text or None,
        }
        if expediente:
            rec["expediente"] = expediente
        if len(chips) > 1:
            rec["categoria"] = chips[1]
        references = [item for item in footer if not item.lower().startswith("expediente ")]
        if references:
            rec["referencias_fuente"] = references
        out.append(rec)
    return out


def _read_moad_history(board_url: str, *, max_pages: int = 100, delay_s: float = 0.15) -> tuple[list[dict[str, Any]], int, bool]:
    """Use the public historical checkbox and JSF pager on the municipal TA164 board."""
    session = requests.Session()
    response = session.get(board_url, timeout=45, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
    response.raise_for_status()
    action_url = response.url
    headers = {
        "Faces-Request": "partial/ajax",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": action_url,
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    }
    initial = BeautifulSoup(response.text, "html.parser")
    viewstate = initial.select_one('input[name="javax.faces.ViewState"]')
    if not viewstate:
        raise ValueError("G·TABLÓN no expone el estado de sesión público")
    state = viewstate.get("value", "")
    advanced = session.post(
        action_url,
        data={"AJAXREQUEST": "j_id33", "j_id33": "j_id33", "j_id33:j_id35": "j_id33:j_id35",
              "javax.faces.ViewState": state, "AJAX:EVENTS_COUNT": "1"},
        headers=headers, timeout=45,
    )
    advanced.raise_for_status()
    if "j_id89" not in advanced.text:
        raise ValueError("G·TABLÓN no mostró la búsqueda histórica")
    state_match = re.search(r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"', advanced.text)
    if state_match:
        state = html.unescape(state_match.group(1))
    search = session.post(
        action_url,
        data={"AJAXREQUEST": "idBandejaAnuncios", "idBandejaAnuncios": "idBandejaAnuncios",
              "idBandejaAnuncios:j_id89": "on", "idBandejaAnuncios:j_id94": "idBandejaAnuncios:j_id94",
              "javax.faces.ViewState": state, "AJAX:EVENTS_COUNT": "1"},
        headers=headers, timeout=45,
    )
    search.raise_for_status()
    page_html = search.text
    page_state = re.search(r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"', page_html)
    if page_state:
        state = html.unescape(page_state.group(1))
    soup = BeautifulSoup(page_html, "html.parser")
    pages = [int(td.get_text(strip=True)) for td in soup.select("td.rich-datascr-inact")
             if td.get_text(strip=True).isdigit()]
    pages.extend(int(td.get_text(strip=True)) for td in soup.select("td.rich-datascr-act")
                 if td.get_text(strip=True).isdigit())
    last_page = max(pages, default=1)
    collected: dict[str, dict[str, Any]] = {}
    visited: set[int] = set()
    truncated = last_page > max_pages
    current_html = page_html
    for page_number in range(1, min(last_page, max_pages) + 1):
        if page_number > 1:
            if page_number in visited:
                truncated = True
                break
            visited.add(page_number)
            time.sleep(delay_s)
            page_response = session.post(
                action_url,
                data={"AJAXREQUEST": "idBandejaAnuncios:j_id104:ds", "idBandejaAnuncios": "idBandejaAnuncios",
                      "idBandejaAnuncios:j_id104:ds": str(page_number), "javax.faces.ViewState": state,
                      "AJAX:EVENTS_COUNT": "1"},
                headers=headers, timeout=45,
            )
            if not page_response.ok or "<html" not in page_response.text.lower():
                truncated = True
                break
            current_html = page_response.text
            page_state = re.search(r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"', current_html)
            if page_state:
                state = html.unescape(page_state.group(1))
        rows = parse_moad_board(current_html, board_url)
        if not rows:
            truncated = True
            break
        for row in rows:
            collected.setdefault(row["id"], row)
    return list(collected.values()), 2 + len(visited), truncated


class PueblaDeDonFadriqueAdapter(AyuntamientoAdapter):
    """Uses the shared Gestiona reader and unions the Diputación TA164 mirror."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("licencias.enabled is false: no verified source")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("licencias.enabled is false: no verified source")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("proyectos.enabled is false: no verified source")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("proyectos.enabled is false: no verified source")

    def read_anuncios(self, board_url: str) -> BoardResult:
        primary = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        for row in primary.anuncios:
            row["fuente_original"] = "gestiona"
        legacy_url = str(self.config.get("legacy_board_url") or "")
        if not legacy_url:
            return primary
        try:
            older, legacy_clicks, legacy_truncated = _read_moad_history(
                legacy_url, delay_s=float(self.config.get("legacy_delay_s") or 0.15)
            )
        except Exception:  # Keep the readable Gestiona rows when the mirror fails.
            primary.truncated = True
            older, legacy_clicks, legacy_truncated = [], 1, True
        combined = list(primary.anuncios)
        primary_titles = {re.sub(r"\W+", " ", str(row.get("titulo", "")).casefold()).strip() for row in combined}
        seen_ids = {row["id"] for row in combined}
        for row in older:
            title_key = re.sub(r"\W+", " ", str(row.get("titulo", "")).casefold()).strip()
            row["fuente_original"] = "moad-dipgra-ta164"
            # Cross-board duplicates can have different posting dates. Keep same-source
            # repeated titles when the official document numbers distinguish them.
            if row["id"] not in seen_ids and title_key not in primary_titles:
                combined.append(row)
                seen_ids.add(row["id"])
        mirror_url = str(self.config.get("mirror_url") or "")
        if mirror_url:
            try:
                mirror_response = requests.get(
                    mirror_url, timeout=45, headers={"User-Agent": "homes-municipio-anuncios/1.0"}
                )
                mirror_response.raise_for_status()
                mirror_rows = parse_municipal_mirror(mirror_response.text, mirror_url)
            except Exception:
                primary.truncated = True
                mirror_rows = []
            known_titles = {re.sub(r"\W+", " ", str(row.get("titulo", "")).casefold()).strip()
                            for row in combined}
            for row in mirror_rows:
                title_key = re.sub(r"\W+", " ", str(row.get("titulo", "")).casefold()).strip()
                if row["id"] not in seen_ids and title_key not in known_titles:
                    combined.append(row)
                    seen_ids.add(row["id"])
                    known_titles.add(title_key)
        return BoardResult(
            board_url=board_url,
            anuncios=combined,
            clicks=primary.clicks + legacy_clicks + (1 if mirror_url else 0),
            truncated=primary.truncated or legacy_truncated,
        )
