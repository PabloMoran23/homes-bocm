"""Adapter shell for Campillo de Altobuey's official municipal portal.

Notices are read by the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://urbanismo.castillalamancha.es/acuerdos-expedientes"
USER_AGENT = "homes-municipio-campillo-de-altobuey/1.0"


class CampilloDeAltobueyAyuntamientoAdapter(AyuntamientoAdapter):
    """Read notices from Gestiona and regional urbanism archive entries."""

    @staticmethod
    def parse_planning_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
        soup = BeautifulSoup(page, "html.parser")
        records: dict[str, dict[str, Any]] = {}
        for article in soup.select(".views-row article.node--type-acuerdo-expediente-urbanistico"):
            population = article.select_one(".field--name-field-poblacion")
            if not population or population.get_text(" ", strip=True).casefold() != "campillo de altobuey":
                continue
            title_node = article.select_one("h3.article__title")
            if not title_node:
                continue
            title = title_node.get_text(" ", strip=True)
            date_node = article.select_one(".field--name-field-expediente-fecha")
            date_text = date_node.get_text(" ", strip=True) if date_node else ""
            date = datetime.strptime(date_text, "%d/%m/%Y").date().isoformat() if date_text else None
            detail_url = urljoin(page_url, article.get("about", ""))
            document = article.select_one("a.article__download[href]")
            attachment = urljoin(page_url, document["href"]) if document else None
            identity = article.get("data-history-node-id") or detail_url
            record_id = "jccm-urbanismo-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
            records[record_id] = {
                "id": record_id,
                "municipio": "Campillo de Altobuey",
                "codigo_ine": "16042",
                "titulo": title,
                "tipo": "expediente_urbanismo",
                "fecha": date,
                "fecha_acuerdo": date,
                "url": detail_url,
                "documentos": ([{"titulo": document.get_text(" ", strip=True), "url": attachment}]
                               if document and attachment else []),
                "source": "Junta de Comunidades de Castilla-La Mancha",
                "origen": "acuerdos_expedientes_urbanismo",
                "inventory_url": page_url,
                "publication_ready": False,
                "geometry_status": "unavailable",
            }
        next_pages: list[str] = []
        for link in soup.select(".pager a[href]"):
            label = link.get_text(" ", strip=True).casefold()
            if label.startswith("siguiente") or "pager__item--next" in link.get("class", []):
                next_pages.append(urljoin(page_url, link["href"]))
        return list(records.values()), next_pages

    def _planning_records(self) -> list[dict[str, Any]]:
        source = str(self.config.get("planning_url") or PLANNING_URL)
        parsed_source = urlparse(source)
        if parsed_source.scheme != "https" or parsed_source.netloc != "urbanismo.castillalamancha.es":
            raise ValueError(f"Unexpected planning source URL: {source}")
        pending = [f"{source}?title=Campillo+de+Altobuey"]
        seen_pages: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        while pending:
            page_url = pending.pop(0)
            if page_url in seen_pages:
                continue
            if len(seen_pages) >= 20:
                raise ValueError("Planning archive pagination exceeded 20 pages")
            response = requests.get(page_url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlparse(response.url).netloc != parsed_source.netloc:
                raise ValueError("Planning archive redirected outside the official regional domain")
            seen_pages.add(page_url)
            rows, next_pages = self.parse_planning_page(response.text, response.url)
            for row in rows:
                records.setdefault(row["id"], row)
            pending.extend(url for url in next_pages if url not in seen_pages)
        if not records:
            raise ValueError("No Campillo de Altobuey entries found in the official planning archive")
        return list(records.values())

    @staticmethod
    def _write_records(out_jsonl: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write_empty(out_jsonl), "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_records(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
