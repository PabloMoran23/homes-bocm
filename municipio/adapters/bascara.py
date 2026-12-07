"""Bàscara official notices and municipal planning document inventories."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

EDICTES_URL = "https://bascara.cat/seu-electronica/edictes/"
URBANISME_URL = "https://bascara.cat/urbanisme-i-medi-ambient/"
HOST = "bascara.cat"
UA = "homes-municipio-bascara/1.0"
MAX_BOARD_PAGES = 100


def _session_get(url: str, *, session=requests) -> str:
    response = session.get(url, timeout=30, headers={"User-Agent": UA})
    response.raise_for_status()
    if urlparse(response.url).hostname != urlparse(url).hostname:
        raise ValueError(f"Unexpected redirect: {response.url}")
    return response.text


def parse_notice_page(source: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(source, "html.parser")
    article = soup.select_one("article .entry-content")
    if not article:
        raise ValueError("Bàscara Edictes page has no entry-content")
    # Each source notice is a linked title followed by the BOP exercise/issue/id
    # line and a repeated title link. Keep only the first BOP document link.
    rows: dict[str, dict[str, Any]] = {}
    for link in article.select('a[href]'):
        href = urljoin(page_url, link.get("href", ""))
        if not re.search(r"/bopV1/pdf/\d{4}/\d+(?:-\d+)?/\d+\.pdf(?:$|#)", href):
            continue
        title = " ".join(link.get_text(" ", strip=True).split())
        if not title:
            continue
        container = link.parent.parent if link.parent else link
        metadata = " ".join(container.get_text(" ", strip=True).split())
        match = re.search(r"Exercici:\s*(\d{4})\s+Bop:\s*(\d+-\d+)\s+Edicte:\s*(\d+)", metadata, re.I)
        exercise, issue, edict = match.groups() if match else (None, None, None)
        # A BOP document URL is the stable source/document identity.
        key = "bascara-edictes-" + hashlib.sha256(href.split("#", 1)[0].encode()).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key, "fuente": "bascara_edictes", "sede": HOST,
            "url": href, "url_tablero": page_url, "titulo": title,
            "fecha_publicacion": None, "fecha_fin": None,
            "expediente": None, "procedimiento": None, "categoria": None,
            "descripcion": None, "adjuntos": [href],
            "bop_ejercicio": exercise, "bop_numero": issue, "bop_edicte": edict,
        })
    next_link = soup.select_one('a[rel="next"], .pagination a.next, .nav-links a.next')
    next_url = urljoin(page_url, next_link["href"]) if next_link and next_link.get("href") else None
    return list(rows.values()), next_url


def parse_planning_page(source: str, page_url: str) -> list[dict[str, Any]]:
    """Return linked planning/project records from the official urbanism page."""
    soup = BeautifulSoup(source, "html.parser")
    article = soup.select_one("article .entry-content")
    if not article:
        raise ValueError("Bàscara urbanism page has no entry-content")
    records: dict[str, dict[str, Any]] = {}
    for link in article.select("a[href]"):
        title = " ".join(link.get_text(" ", strip=True).split())
        if not title:
            continue
        # Scope to municipal planning, urbanisation and reparcel·lació headings.
        preceding = link.find_previous(["h2", "h3", "h4", "strong"])
        section = " ".join(preceding.get_text(" ", strip=True).split()) if preceding else ""
        if not re.search(r"urbanisme|projectes|modificacions puntuals|pla parcial|projectes urbanitzaci[oó]|projectes reparcel", section + " " + title, re.I):
            continue
        target = urljoin(page_url, link["href"])
        if urlparse(target).scheme not in ("http", "https"):
            continue
        identity = hashlib.sha256(target.encode()).hexdigest()[:18]
        key = "bascara-plan-" + identity
        records.setdefault(key, {
            "id": key, "municipio": "Bàscara", "codigo_ine": "17016",
            "titulo": title, "tipo": section, "url": page_url,
            "url_documento": target, "source": "ayuntamiento",
            "origen": "planejament_municipal", "fecha": None,
            "publication_ready": False, "geometry_status": "No verified project geometry available",
        })
    if not records:
        raise ValueError("No planning/project documents found on Bàscara urbanism page")
    return list(records.values())


class BascaraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://bascara.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        current: str | None = board_url
        truncated = False
        while current and len(visited) < MAX_BOARD_PAGES:
            if current in visited:
                truncated = True
                break
            visited.add(current)
            try:
                page = _session_get(current)
                rows, next_page = parse_notice_page(page, current)
            except Exception:
                if len(visited) <= 1:
                    raise
                truncated = True
                break
            for row in rows:
                records.setdefault(row["id"], row)
            current = next_page
        if current and len(visited) >= MAX_BOARD_PAGES:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(visited)-1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_planning_page(_session_get(URBANISME_URL), URBANISME_URL)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": URBANISME_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
