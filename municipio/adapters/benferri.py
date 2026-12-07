"""Benferri municipal planning registry adapter.

Public announcements are read by the shared Gestiona reader. The municipality's
separate ``REGISTRO DE PROGRAMAS Y AIU`` page is a small planning inventory.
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


REGISTRY_URL = "https://www.benferri.es/registro-de-programas-y-aiu/"
ALLOWED_HOST = "www.benferri.es"
USER_AGENT = "homes-municipio-benferri/1.0"


def _article_text(soup: BeautifulSoup) -> str:
    article = soup.select_one("article")
    if article is None:
        raise ValueError("Benferri planning page has no article")
    return " ".join(article.get_text(" ", strip=True).split())


def parse_registry_links(html: str, page_url: str = REGISTRY_URL) -> list[dict[str, str]]:
    """Return official detail pages linked by the municipal register listing."""
    soup = BeautifulSoup(html, "html.parser")
    article = soup.select_one("article")
    if article is None:
        raise ValueError("Benferri planning register article missing")
    records: dict[str, dict[str, str]] = {}
    for anchor in article.select("a[href]"):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
            continue
        if not title or "altos del pino" not in title.lower():
            continue
        canonical = target.split("#", 1)[0].split("?", 1)[0]
        records.setdefault(canonical, {"titulo": title, "url": canonical})
    if not records:
        raise ValueError("No official Altos del Pino item found in the municipal register")
    return list(records.values())


def parse_project_detail(html: str, url: str) -> dict:
    """Parse the explicitly published AIU registration and inscription date."""
    parsed_url = urlparse(url)
    if parsed_url.scheme != "https" or parsed_url.hostname != ALLOWED_HOST:
        raise ValueError("Unexpected Benferri planning detail host")
    soup = BeautifulSoup(html, "html.parser")
    article = soup.select_one("article")
    title_node = article.select_one("h1, h2, .entry-title") if article else None
    title = " ".join(title_node.get_text(" ", strip=True).split()) if title_node else ""
    text = _article_text(soup)
    if "altos del pino" not in title.lower() or "número de registro" not in text.lower():
        raise ValueError("Benferri AIU detail no longer has the expected registered project")

    registration = re.search(r"N[uú]mero de registro\.?\s*(\d{1,4}/\d{4})", text, re.I)
    inscription = re.search(r"Fecha de Inscripci[oó]n\.?\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if not registration:
        raise ValueError("Benferri AIU registration number missing")
    inscription_date = None
    if inscription:
        day, month, year = (int(value) for value in inscription.group(1).split("/"))
        inscription_date = date(year, month, day).isoformat()

    identity = hashlib.sha256(url.split("?", 1)[0].encode()).hexdigest()[:16]
    purpose = re.search(
        r"Objeto de la agrupaci[oó]n[^.]*\.\s*(.*?)\s+Fecha de Constituci[oó]n\.",
        text,
        re.I,
    )
    return {
        "id": f"benferri-proyecto-{identity}",
        "municipio": "Benferri",
        "codigo_ine": "03025",
        "titulo": title,
        "tipo": "agrupacion_interes_urbanistico",
        "instrumento": "Plan Parcial Altos del Pino",
        "numero_registro": registration.group(1),
        "fecha_inscripcion": inscription_date,
        "descripcion": purpose.group(1).strip() if purpose else None,
        "url": url.split("?", 1)[0],
        "inventory_url": REGISTRY_URL,
        "source": "ayuntamiento",
        "origen": "registro_municipal_programas_y_aiu",
        "publication_ready": False,
        "geometry_status": "No se ha verificado geometría vinculada al proyecto",
        "lat": None,
        "lon": None,
        "geometry": None,
    }


class BenferriAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.benferri.es")

    def _fetch(self, url: str) -> str:
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", USER_AGENT)},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != ALLOWED_HOST:
            raise ValueError("Unexpected redirect while reading Benferri planning source")
        return response.text

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        listing = self._fetch(REGISTRY_URL)
        details = parse_registry_links(listing, REGISTRY_URL)
        rows = [parse_project_detail(self._fetch(item["url"]), item["url"]) for item in details]
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {
            "status": "ok",
            "rows": len(rows),
            "source": REGISTRY_URL,
            "publication_ready": False,
            "coverage": "municipal_programs_and_urban_interest_groups_register",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
