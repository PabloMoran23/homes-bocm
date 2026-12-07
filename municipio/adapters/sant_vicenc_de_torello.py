"""Municipal notices and the verified POUM record for Sant Vicenç de Torelló."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

INE = "08265"
NOMBRE = "Sant Vicenç de Torelló"
GESTIONA_BOARD = "https://santvicencdetorello.eadministracio.cat/board/"
AOC_BOARD = "https://tauler.seu-e.cat/inici?idEns=826520002"
AOC_API = "https://tauler.seu-e.cat/api"
AOC_ENS = "826520002"
AOC_PAGE_SIZE = 250
POUM_SOURCE = "https://www.santvicencdetorello.cat/sant-vicenc/poum"
RPUC_URL = "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/230710/documents"
USER_AGENT = "homes-municipio-sant-vicenc-de-torello/1.0"


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.active: str | None = None
        self.parts: list[str] = []
        self.blocks: list[tuple[str, str]] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"h1", "h2", "p"}:
            self.active, self.parts = tag, []
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)

    def handle_data(self, data: str) -> None:
        if self.active:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == self.active:
            self.blocks.append((tag, " ".join("".join(self.parts).split())))
            self.active = None


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        pass
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _norm(value: str) -> str:
    raw = unicodedata.normalize("NFKD", value.casefold())
    return " ".join("".join(c for c in raw if not unicodedata.combining(c)).split())


def parse_project_page(page: str) -> list[dict[str, Any]]:
    """Return the explicitly linked current POUM, with no inferred coordinates."""
    parsed = _Page()
    parsed.feed(page)
    text = " ".join(value for _, value in parsed.blocks)
    if "aprov" not in _norm(text) or "definitivament" not in _norm(text):
        raise ValueError("Municipal POUM page no longer confirms definitive approval")
    if RPUC_URL not in parsed.links and not any("230710" in link for link in parsed.links):
        # Some official CMS pages render a bare URL rather than an anchor.
        if "230710" not in text:
            raise ValueError("Municipal POUM page no longer links RPUC dossier 230710")
    return [{
        "id": "sant-vicenc-de-torello-proy-rpuc-230710",
        "municipio": NOMBRE,
        "codigo_ine": INE,
        "titulo": "Pla d'Ordenació Urbanística Municipal de Sant Vicenç de Torelló",
        "tipo": "POUM",
        "fase": "aprobación definitiva",
        "fecha": None,
        "fecha_aprob": "2021-03-15",
        "fecha_publicacion": None,
        "url": POUM_SOURCE,
        "url_documento": RPUC_URL,
        "source": "ayuntamiento",
        "origen": "planejament_municipal",
        "rpuc_id": "230710",
        "descripcion": text,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría del expediente RPUC.",
    }]


class SantVicencDeTorelloAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.santvicencdetorello.cat")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})

    def _get_json(self, url: str) -> dict[str, Any]:
        response = self.session.get(url, timeout=35)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError(f"Expected a JSON object from {url}")
        return data

    def _aoc_details(self, record_id: str) -> dict[str, Any]:
        url = f"{AOC_API}/edictes/{record_id}?ens={AOC_ENS}&locale=ca"
        return self._get_json(url)

    def _aoc_rows(self) -> tuple[list[dict[str, Any]], int, bool]:
        first_url = f"{AOC_API}/edictes?ens={AOC_ENS}&locale=ca&page=0&size={AOC_PAGE_SIZE}&sort=dataPublicacio,desc"
        first = self._get_json(first_url)
        total_pages = int(first.get("totalPages", 0))
        total_records = int(first.get("totalEdictes", 0))
        if total_pages < 1 and total_records:
            raise ValueError("e-Tauler returned records without a page count")
        raw: list[dict[str, Any]] = []
        truncated = False
        seen_ids: set[str] = set()
        for page_no in range(total_pages):
            try:
                page = first if page_no == 0 else self._get_json(
                    f"{AOC_API}/edictes?ens={AOC_ENS}&locale=ca&page={page_no}&size={AOC_PAGE_SIZE}&sort=dataPublicacio,desc"
                )
            except Exception:  # noqa: BLE001 - preserve captured pages and signal the gap
                truncated = True
                break
            if int(page.get("currentPage", page_no)) != page_no:
                truncated = True
                break
            entries = page.get("edictes")
            if not isinstance(entries, list):
                truncated = True
                break
            for entry in entries:
                if not isinstance(entry, dict):
                    truncated = True
                    continue
                record_id = str(entry.get("id_edicte") or "")
                if record_id and record_id in seen_ids:
                    truncated = True
                    continue
                if record_id:
                    seen_ids.add(record_id)
                raw.append(entry)
        if len(raw) != total_records:
            truncated = True

        rows: list[dict[str, Any]] = []
        details: dict[str, dict[str, Any]] = {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = {pool.submit(self._aoc_details, str(row["id_edicte"])): row
                       for row in raw if row.get("id_edicte")}
            for future in as_completed(futures):
                record = futures[future]
                try:
                    details[str(record["id_edicte"])] = future.result()
                except Exception:  # noqa: BLE001 - include list capture and flag detail gaps
                    truncated = True
        for item in raw:
            record_id = str(item.get("id_edicte") or "")
            detail = details.get(record_id, {})
            classifications = detail.get("classificacions") or item.get("classificacions") or []
            attachments = []
            for attachment in detail.get("adjunts") or []:
                if not isinstance(attachment, dict):
                    continue
                uid = attachment.get("uuid") or attachment.get("uuidDocument")
                target = attachment.get("url")
                if not target and uid:
                    target = f"{AOC_API}/documents/{uid}/info?ens={AOC_ENS}"
                if target:
                    attachments.append({"titulo": attachment.get("descripcio") or attachment.get("titol"),
                                        "url": target})
            for document in detail.get("documents") or []:
                if not isinstance(document, dict):
                    continue
                uid = document.get("uuidEdicte")
                if uid:
                    attachments.append({"titulo": "Document de l'edicte", "url":
                                        f"{AOC_API}/documents/{uid}/info?ens={AOC_ENS}"})
            procedure = next((
                " / ".join(str(part) for part in (c.get("categoria"), c.get("subcategoria")) if part)
                for c in classifications if c.get("concepte") == "Procedència"
            ), None)
            official_url = f"https://tauler.seu-e.cat/detall?idEns={AOC_ENS}&idEdicte={record_id}"
            rows.append({
                "id": f"aoc-etau-08265-{record_id}",
                "fuente": "aoc_e_tauler",
                "sede": "tauler.seu-e.cat",
                "documento_id": record_id,
                "url": official_url,
                "titulo": item.get("titol"),
                "descripcion": item.get("descripcio"),
                "fecha_publicacion": _iso_date(item.get("data_publicacio")),
                "fecha_fin": _iso_date(item.get("data_retirada")),
                "categoria": classifications,
                "procedimiento": procedure,
                "estado_fuente": item.get("tags"),
                "adjuntos": attachments,
                "referencias": detail.get("referencies") or [],
                "detalle_url": f"{AOC_API}/edictes/{record_id}?ens={AOC_ENS}&locale=ca",
            })
        return rows, total_pages, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != AOC_BOARD.rstrip("/"):
            raise ValueError(f"Unexpected e-Tauler URL: {board_url}")
        aoc_rows, pages, truncated = self._aoc_rows()
        try:
            gestiona = read_board(GESTIONA_BOARD, delay_s=0.4)
            truncated = truncated or gestiona.truncated
        except Exception:  # noqa: BLE001 - keep the other official source's results
            gestiona = None
            truncated = True
        # Match title, publication date and description to collapse the same notice
        # shown on both official boards. Different source documents stay distinct.
        by_content = {
            (_norm(str(row.get("titulo") or "")), row.get("fecha_publicacion"),
             _norm(str(row.get("descripcion") or ""))): row for row in aoc_rows
        }
        for item in gestiona.anuncios if gestiona is not None else []:
            key = (_norm(str(item.get("titulo") or "")), item.get("fecha_publicacion"),
                   _norm(str(item.get("descripcion") or "")))
            if key in by_content:
                by_content[key].setdefault("fuentes_adicionales", []).append({
                    "fuente": "gestiona",
                    "sede": item.get("sede"),
                    "documento_id": item.get("documento_id"),
                    "url": item.get("url"),
                })
                continue
            row = dict(item)
            row["fuente"] = "gestiona"
            row["fecha_fin"] = _iso_date(item.get("fecha_fin"))
            row["adjuntos"] = []
            by_content[key] = row
        # For this endpoint, currentPage and totalPages prove the archive bound.
        return BoardResult(board_url=board_url, anuncios=list(by_content.values()),
                           clicks=pages + (gestiona.clicks if gestiona is not None else 0), truncated=truncated)

    def _planning(self) -> list[dict[str, Any]]:
        response = self.session.get(POUM_SOURCE, timeout=35)
        response.raise_for_status()
        return parse_project_page(response.text)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "No verified complete public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
