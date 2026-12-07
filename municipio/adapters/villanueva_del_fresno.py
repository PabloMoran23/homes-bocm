"""Municipal notices for Villanueva del Fresno.

The official e-sede uses Gestiona; its shared reader handles all Wicket pages.
The municipality also exposes an official legacy board and an Atom archive on
the Diputación-hosted municipal website.  The two official lists are unioned.
"""
from __future__ import annotations

import hashlib
import html
import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://villanuevadelfresno.sedelectronica.es/board/"
LEGACY_BOARD_URL = "https://villanuevadelfresno.es/tablon.php"
LEGACY_ATOM_URL = "https://villanuevadelfresno.es/atomtablon.php"
LEGACY_HOST = "villanuevadelfresno.es"
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DMY = re.compile(r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?!\d)")
_SPANISH_DATE = re.compile(r"\b\d{1,2}\s+de\s+([a-záéíóú]+)\s+de\s+\d{4}\b", re.I)


def _iso_date(text: str) -> str | None:
    match = _DMY.search(text)
    try:
        if match:
            day, month, year = (int(value) for value in match.groups())
            return date(year, month, day).isoformat()
        match = _SPANISH_DATE.search(text.lower())
        if match:
            prefix = text.lower()[match.start():match.end()]
            parts = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", prefix)
            month_name = parts.group(2).replace("é", "e") if parts else ""
            if parts and month_name in _MONTHS:
                return date(int(parts.group(3)), _MONTHS[month_name], int(parts.group(1))).isoformat()
    except ValueError:
        return None
    return None


def parse_legacy_board(page: str, atom: str, *, board_url: str = LEGACY_BOARD_URL) -> list[dict[str, Any]]:
    """Parse the visible legacy list and its official Atom archive, without filters."""
    parsed_board = BeautifulSoup(page, "html.parser")
    links: dict[str, dict[str, str]] = {}
    for anchor in parsed_board.select("a[href]"):
        target = urljoin(board_url, anchor["href"])
        if urlparse(target).hostname not in {LEGACY_HOST, "www." + LEGACY_HOST}:
            continue
        match = re.search(r"(?:ver|ver_txt)\.php\?pag=(\d+)", target)
        if not match:
            continue
        page_id = match.group(1)
        label = anchor.get_text(" ", strip=True)
        links.setdefault(page_id, {"title": label, "url": f"https://{LEGACY_HOST}/ver.php?pag={page_id}"})

    # Atom's entries are the public archive; include entries absent from the
    # current visible board and preserve their published attachments/metadata.
    root = ET.fromstring(atom)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    records: dict[str, dict[str, Any]] = {}
    for entry in root.findall("a:entry", ns):
        entry_id = (entry.findtext("a:id", default="", namespaces=ns) or "").strip()
        match = re.search(r"(?:^|:)(\d+)$", entry_id)
        if not match:
            raise ValueError(f"Legacy Atom entry has no stable municipal record id: {entry_id!r}")
        page_id = match.group(1)
        title_node = entry.find("a:title", ns)
        title = " ".join("".join(title_node.itertext()).split()) if title_node is not None else ""
        alternate = next((node for node in entry.findall("a:link", ns)
                          if node.get("rel", "alternate") == "alternate" and node.get("href")), None)
        detail_url = links.get(page_id, {}).get("url") or (alternate.get("href") if alternate is not None else "")
        if not detail_url:
            detail_url = f"https://{LEGACY_HOST}/ver.php?pag={page_id}"
        if urlparse(detail_url).hostname not in {LEGACY_HOST, "www." + LEGACY_HOST}:
            raise ValueError("Legacy Atom detail link leaves the official municipal host")
        content_node = entry.find("a:content", ns)
        content = "".join(content_node.itertext()).strip() if content_node is not None else ""
        content_soup = BeautifulSoup(content, "html.parser")
        attachments = []
        for anchor in content_soup.select("a[href]"):
            attachment = urljoin(LEGACY_BOARD_URL, html.unescape(anchor["href"]))
            if urlparse(attachment).scheme in {"http", "https"}:
                attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": attachment})
        visible_title = links.get(page_id, {}).get("title", "")
        title = visible_title.split(" . ", 1)[-1].strip() if visible_title else title
        detail_text = content_soup.get_text(" ", strip=True)
        published = _iso_date(visible_title) or _iso_date(detail_text)
        category = next((item.get("term") for item in entry.findall("a:category", ns) if item.get("term")), None)
        identity = f"{LEGACY_HOST}|{page_id}"
        record: dict[str, Any] = {
            "id": "villanuevadelfresno-legacy-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "web_municipal_tablon", "documento_id": page_id,
            "url": detail_url, "url_listado": LEGACY_BOARD_URL,
            "titulo": title, "descripcion": detail_text or None,
            "fecha_publicacion": published, "categoria": category,
            "adjuntos": attachments,
        }
        # Explicit source date as surfaced by Atom; not the Atom feed's refresh date.
        records[record["id"]] = record
    # A listed item missing from Atom means the source sets disagree; caller
    # marks the result truncated rather than silently presenting a full union.
    return list(records.values())


def _legacy_source(fetch: Callable[[str], str]) -> tuple[list[dict[str, Any]], bool]:
    page = fetch(LEGACY_BOARD_URL)
    atom = fetch(LEGACY_ATOM_URL)
    rows = parse_legacy_board(page, atom)
    soup = BeautifulSoup(page, "html.parser")
    listed = {re.search(r"pag=(\d+)", urljoin(LEGACY_BOARD_URL, a["href"])).group(1)
              for a in soup.select("a[href]")
              if re.search(r"(?:ver|ver_txt)\.php\?pag=(\d+)", urljoin(LEGACY_BOARD_URL, a["href"]))}
    root = ET.fromstring(atom)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    archived = {re.search(r"(?:^|:)(\d+)$", (node.findtext("a:id", default="", namespaces=ns) or "").strip()).group(1)
                for node in root.findall("a:entry", ns)
                if re.search(r"(?:^|:)(\d+)$", (node.findtext("a:id", default="", namespaces=ns) or "").strip())}
    return rows, not listed.issubset(archived)


def _fetch_official(url: str) -> str:
    response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-villanueva-del-fresno/1.0"})
    response.raise_for_status()
    if urlparse(response.url).hostname not in {LEGACY_HOST, "www." + LEGACY_HOST}:
        raise ValueError(f"Unexpected legacy-site redirect: {response.url}")
    if len(response.content) > 3_000_000:
        raise ValueError(f"Official page exceeds the 3 MB response limit: {url}")
    return response.text


def _notice_signature(row: dict[str, Any]) -> tuple[str, str] | None:
    title = unicodedata.normalize("NFKD", str(row.get("titulo") or "").lower())
    title = "".join(char for char in title if not unicodedata.combining(char))
    title = re.sub(r"[^a-z0-9]+", " ", title).strip()
    published = str(row.get("fecha_publicacion") or "")
    return (title, published) if title and published else None


class VillanuevaDelFresnoAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return the deduplicated union of Gestiona and the official legacy board."""
        gestiona = read_board(board_url)
        try:
            legacy, mismatch = _legacy_source(_fetch_official)
        except Exception:
            # Retain successful Gestiona rows while making the gap explicit.
            return BoardResult(board_url=board_url, anuncios=gestiona.anuncios,
                               clicks=gestiona.clicks, truncated=True)
        merged: dict[str, dict[str, Any]] = {row["id"]: row for row in gestiona.anuncios}
        signatures = {_notice_signature(row): row for row in gestiona.anuncios
                      if _notice_signature(row) is not None}
        for row in legacy:
            signature = _notice_signature(row)
            existing = signatures.get(signature) if signature is not None else None
            if existing is not None:
                for key, value in row.items():
                    if key == "adjuntos" and value:
                        current = existing.setdefault("adjuntos", [])
                        known = {item.get("url") for item in current if isinstance(item, dict)}
                        current.extend(item for item in value if item.get("url") not in known)
                    elif existing.get(key) in (None, "", []) and value not in (None, "", []):
                        existing[key] = value
                continue
            merged.setdefault(row["id"], row)
            if signature is not None:
                signatures[signature] = row
        return BoardResult(board_url=board_url, anuncios=list(merged.values()),
                           clicks=gestiona.clicks, truncated=gestiona.truncated or mismatch)

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No reliable current municipal planning feed verified")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
