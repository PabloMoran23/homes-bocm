"""Public municipal announcement sources for Güevéjar."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

WEBSITE = "https://ayuntamientoguevejar.com/tablon_anuncios.php"
DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def parse_municipal_archive(page: str, page_url: str = WEBSITE) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for card in soup.select(".tablon-card"):
        link = card.select_one('a[href*="single_tablon_anuncio.php"]')
        title = card.select_one("h5")
        if not link or not title:
            continue
        url = urljoin(page_url, link["href"])
        match = re.search(r"[?&]id=(\d+)", url)
        if not match:
            continue
        category = card.select_one(".tablon-type")
        date_el = card.select_one("p.small")
        date_text = date_el.get_text(" ", strip=True) if date_el else ""
        dm = DATE.search(date_text)
        date = None
        if dm:
            try:
                date = datetime(*(int(x) for x in dm.groups()[::-1])).date().isoformat()
            except ValueError:
                pass
        description = card.select_one(".text-truncate-3")
        doc_id = match.group(1)
        records.append({
            "id": f"guevejar-webtablon-{doc_id}", "fuente": "web_municipal",
            "documento_id": doc_id, "url": url, "titulo": title.get_text(" ", strip=True),
            "fecha_publicacion": date,
            "categoria": category.get_text(" ", strip=True) if category else None,
            "descripcion": description.get_text(" ", strip=True) if description else None,
            "archivo_url": url,
        })
    return records


class GuevejarAyuntamientoAdapter(AyuntamientoAdapter):
    """Union del tablón Gestiona y el tablón web municipal, sin filtros."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        official = read_board(board_url)
        records = {row["id"]: row for row in official.anuncios}
        truncated = official.truncated
        # The municipal website exposes one unfiltered listing and type-filtered
        # views. Query every published type to recover records beyond its 50-row
        # unfiltered view; union by stable source document id.
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-guevejar/1.0"})
        categories = ["", "bando", "anuncio", "edicto", "convocatoria", "licitacion",
                      "resoluciones", "ofertas de empleo público", "subvencion", "aviso",
                      "avisos urgentes", "reuniones", "asambleas", "plazas temporales",
                      "exposiciones públicas", "resoluciones de baremación",
                      "concursos públicos", "otros"]
        visited: set[str] = set()
        for category in categories:
            params = {"tipo": category} if category else {}
            try:
                response = session.get(WEBSITE, params=params, timeout=30)
                response.raise_for_status()
                if response.url in visited:
                    continue
                visited.add(response.url)
                parsed = parse_municipal_archive(response.text, response.url)
                if not parsed and ".tablon-card" not in response.text:
                    truncated = True
                for row in parsed:
                    try:
                        detail = session.get(row["url"], timeout=30)
                        detail.raise_for_status()
                        detail_soup = BeautifulSoup(detail.text, "html.parser")
                        attachments = []
                        for anchor in detail_soup.select("a[href]"):
                            target = urljoin(detail.url, anchor["href"])
                            if urlparse(target).hostname != "ayuntamientoguevejar.com":
                                continue
                            label = anchor.get_text(" ", strip=True)
                            if "/assets/documentos/" in urlparse(target).path:
                                attachments.append({"titulo": label or "Documento adjunto", "url": target})
                        if attachments:
                            row["adjuntos"] = attachments
                        full = detail_soup.select_one(".tablon-detalle p, .descripcion-anuncio")
                        if full:
                            row["descripcion"] = full.get_text(" ", strip=True)
                    except (requests.RequestException, ValueError):
                        truncated = True
                    records.setdefault(row["id"], row)
                # The public listing presents a fixed 50-item window and no
                # pagination control. If filled, completeness cannot be proven.
                if len(parsed) >= 50:
                    truncated = True
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()),
                           clicks=official.clicks + len(visited), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
