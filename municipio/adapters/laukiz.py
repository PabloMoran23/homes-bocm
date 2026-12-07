"""Laukiz municipal public-notice archive reader."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class LaukizAyuntamientoAdapter(AyuntamientoAdapter):
    SOURCE = "https://www.laukiz.eus/es-ES/Ayuntamiento/Exposicion-publica/Paginas/default.aspx"
    PROJECTS_SOURCE = "https://www.laukiz.eus/es-ES/Ayuntamiento/Urbanismo/Paginas/default.aspx"
    HOST = "www.laukiz.eus"
    MAX_PAGES = 100

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            self.PROJECTS_SOURCE,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-laukiz/1.0")},
            timeout=float(self.config.get("timeout", 25)),
        )
        response.raise_for_status()
        rows = self.parse_projects(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": self.PROJECTS_SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @classmethod
    def parse_projects(cls, page: str, page_url: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page, "html.parser")
        records: dict[str, dict[str, Any]] = {}
        for anchor in soup.select("a[href]"):
            title = " ".join(anchor.get_text(" ", strip=True).split())
            target = urljoin(page_url, anchor["href"])
            parsed = urlparse(target)
            if parsed.hostname != cls.HOST or parsed.scheme != "https":
                continue
            if not re.search(r"plan\s+parcial\s+unbe\s+mendi", title, re.I):
                continue
            key = "laukiz-proy-" + hashlib.sha256(target.split("#", 1)[0].encode("utf-8")).hexdigest()[:20]
            records[key] = {
                "id": key,
                "municipio": "Laukiz",
                "codigo_ine": "48053",
                "titulo": title,
                "tipo": "plan_parcial",
                "url": page_url,
                "url_documento": target.split("#", 1)[0],
                "source": "ayuntamiento",
                "origen": "inventario_planeamiento_municipal",
                "publication_ready": False,
                "geometry_status": "unavailable",
            }
        if not records:
            raise ValueError(f"El inventario municipal de Urbanismo no expone el Plan Parcial Unbe Mendi: {page_url}")
        return list(records.values())

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    @classmethod
    def parse_page(cls, page: str, page_url: str, source_url: str | None = None) -> tuple[list[dict[str, Any]], str | None]:
        """Return all official archive files on a page and its explicit next link."""
        soup = BeautifulSoup(page, "html.parser")
        records: list[dict[str, Any]] = []
        seen: set[str] = set()
        for cell in soup.select("td.CSPFileName"):
            anchor = cell.select_one("a[href]")
            if not anchor:
                continue
            url = urljoin(page_url, anchor["href"])
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.hostname != cls.HOST:
                continue
            title = " ".join(anchor.get_text(" ", strip=True).split())
            canonical = url.split("#", 1)[0]
            if not title or canonical in seen:
                continue
            seen.add(canonical)
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
            records.append({
                "id": f"laukiz-web-{digest}",
                "fuente": "web_municipal_exposicion_publica",
                "url": canonical,
                "fuente_url": source_url or page_url,
                "titulo": title,
                "adjuntos": [{"titulo": title, "url": canonical}],
            })

        next_url = None
        for anchor in soup.select("a[href]"):
            if " ".join(anchor.get_text(" ", strip=True).split()) == ">":
                candidate = urljoin(page_url, anchor["href"])
                parsed = urlparse(candidate)
                if parsed.scheme == "https" and parsed.hostname == cls.HOST:
                    next_url = candidate
                    break
        if not soup.select("td.CSPFileName") and not soup.select(".CSPListView, table"):
            raise ValueError(f"La respuesta no parece el archivo municipal: {page_url}")
        return records, next_url

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-laukiz/1.0")}
        timeout = float(self.config.get("timeout", 25))
        delay = float(self.config.get("request_delay_s", 0.2))
        current = board_url
        page_count = 0
        rows: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        truncated = False
        while current:
            if current in visited or page_count >= self.MAX_PAGES:
                truncated = True
                break
            visited.add(current)
            try:
                response = session.get(current, headers=headers, timeout=timeout)
                response.raise_for_status()
                page_count += 1
                page_rows, next_url = self.parse_page(response.text, response.url)
            except Exception:
                if page_count == 0:
                    raise
                truncated = True
                break
            for record in page_rows:
                rows.setdefault(record["id"], record)
            if next_url in visited:
                truncated = True
                break
            current = next_url
            if current:
                time.sleep(delay)
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=max(page_count - 1, 0),
            # The municipal archive is a public mirror, but it does not prove
            # completeness of the inaccessible live Gestiona notice board.
            truncated=True if page_count else truncated,
        )
