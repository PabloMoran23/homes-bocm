"""Barajas de Melo: official Gestiona notice board and no verified project feed."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class BarajasDeMeloAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's complete public Gestiona notice list."""

    BOARD_URL = "https://barajasdemelo.sedelectronica.es/board/"
    PLANNING_URL = "https://urbanismo.castillalamancha.es/acuerdos-expedientes"
    MUNICIPALITY = "Barajas de Melo"
    MAX_PLANNING_PAGES = 100

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://barajasdemelo.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Shared Gestiona reader follows every exposed “Mostrar más” page and
        # preserves source IDs, title, dates, category, procedure and document URL.
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            user_agent=str(self.config.get("user_agent") or "homes-municipio-barajas-de-melo/1.0"),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    @classmethod
    def parse_planning_page(cls, page: str) -> tuple[list[dict[str, Any]], int]:
        soup = BeautifulSoup(page, "html.parser")
        summary = soup.select_one(".news__result")
        if summary is None:
            raise ValueError("JCCM urbanism agreements page has no result summary")
        summary_text = summary.get_text(" ", strip=True)
        count = re.search(r"Mostrando\s+\d+\s*-\s*\d+\s+de\s+(\d+)", summary_text, re.I)
        if not count:
            raise ValueError("JCCM urbanism agreements count is missing")
        total = int(count.group(1))
        rows: list[dict[str, Any]] = []
        for item in soup.select(".views-row article.node--type-acuerdo-expediente-urbanistico"):
            title_node = item.select_one("h3.article__title")
            date_node = item.select_one(".field--name-field-expediente-fecha")
            municipality_node = item.select_one(".field--name-field-poblacion")
            if not title_node or not municipality_node:
                continue
            municipality = municipality_node.get_text(" ", strip=True)
            if municipality.casefold() != cls.MUNICIPALITY.casefold():
                continue
            title = title_node.get_text(" ", strip=True)
            date_text = date_node.get_text(" ", strip=True) if date_node else ""
            agreement_date = datetime.strptime(date_text, "%d/%m/%Y").date().isoformat() if date_text else None
            detail_url = urljoin(cls.PLANNING_URL, item.get("about", ""))
            article_id = item.get("data-history-node-id")
            if not article_id or not detail_url.startswith("https://urbanismo.castillalamancha.es/urbanismo/acuerdos/"):
                raise ValueError("JCCM planning record lacks stable official identity")
            documents = []
            for link in item.select(".field--name-field-expediente-fichero a[href]"):
                file_url = urljoin(cls.PLANNING_URL, link["href"])
                file_title = link.select_one(".file--title")
                documents.append({"titulo": file_title.get_text(" ", strip=True) if file_title else link.get_text(" ", strip=True), "url": file_url})
            rows.append({
                "id": f"jccm-urbanismo-{article_id}",
                "municipio": cls.MUNICIPALITY,
                "codigo_ine": "16027",
                "titulo": title,
                "tipo": "calificacion_urbanistica",
                "fase": "acuerdo de expediente urbanístico",
                "fecha": None,
                "fecha_acuerdo": agreement_date,
                "url": detail_url,
                "url_documento": documents[0]["url"] if documents else None,
                "documentos": documents,
                "source": "ayuntamiento",
                "origen": "jccm_acuerdos_expedientes_urbanismo",
                "descripcion": title,
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El feed oficial no publica geometría asociada a estos acuerdos",
            })
        return rows, total

    def read_planning(self, *, fetch=None, page_cap: int | None = None, delay_s: float = 0.0) -> tuple[list[dict[str, Any]], int, bool]:
        """Read every page of the official municipal search result."""
        if fetch is None:
            def fetch(url: str) -> str:
                req = Request(url, headers={"User-Agent": str(self.config.get("user_agent") or "homes-municipio-barajas-de-melo/1.0")})
                with urlopen(req, timeout=30) as response:
                    body = response.read(3_000_001)
                if len(body) > 3_000_000:
                    raise ValueError("JCCM urbanism page exceeds response size limit")
                return body.decode("utf-8", "replace")

        limit = page_cap if page_cap is not None else self.MAX_PLANNING_PAGES
        results: dict[str, dict[str, Any]] = {}
        total: int | None = None
        page = 0
        while page < limit:
            query = {"title": "Barajas"}
            if page:
                query["page"] = str(page)
            url = f"{self.PLANNING_URL}?{urlencode(query)}"
            if page:
                time.sleep(delay_s)
            parsed, reported_total = self.parse_planning_page(fetch(url))
            if total is None:
                total = reported_total
            elif reported_total != total:
                return list(results.values()), total, True
            before = len(results)
            for row in parsed:
                results.setdefault(row["id"], row)
            if len(results) >= total:
                return list(results.values()), total, False
            if not parsed or len(results) == before:
                return list(results.values()), total, True
            page += 1
        return list(results.values()), total or 0, bool(total and len(results) < total)

    @staticmethod
    def _write_projects(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public register of granted licences"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows, total, truncated = self.read_planning(delay_s=float(self.config.get("request_delay_s") or 0.4))
        result = self._write_projects(out_jsonl, rows)
        return {**result, "source": self.PLANNING_URL, "reported_total": total, "truncated": truncated}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
