"""Boltaña portal adapter; public notices use the shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANEAMIENTO_URL = "https://boltana.sedelectronica.es/transparency/823d4257-d78b-4730-abdd-9f0380ae7942/"
MUNICIPAL_BOARD_URL = "https://www.xn--boltaa-0wa.es/tabl%C3%B3n-de-anuncios"
_MORE = re.compile(r'class="more_results".*?wicketAjaxGet\(\s*[\'\"]([^\'\"]+)', re.I | re.S)
_DATE = re.compile(r"(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo),?\s+(\d{1,2})\s+(?:de\s+)?(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(\d{4})", re.I)
_MONTH = dict(zip("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), range(1, 13)))


class BoltanaAyuntamientoAdapter(AyuntamientoAdapter):
    """Satisfy the municipal adapter contract while leaving notices to Gestiona."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union of the Gestiona board and the municipal site's notice archive."""
        gestiona = read_board(board_url)
        notices = {row["id"]: row for row in gestiona.anuncios}
        truncated = gestiona.truncated
        clicks = gestiona.clicks
        session = requests.Session()
        try:
            response = session.get(MUNICIPAL_BOARD_URL, timeout=30, headers={"User-Agent": "homes-municipio-boltana/1.0"})
            response.raise_for_status()
            if urlparse(response.url).hostname != "www.xn--boltaa-0wa.es":
                raise ValueError("El tablón municipal redirigió fuera del dominio oficial")
            page = BeautifulSoup(response.text, "html.parser")
            cards = page.select(".card")
            if not cards:
                raise ValueError("El listado del tablón municipal no expone tarjetas ni confirma que esté vacío")
            for card in cards:
                anchor = card.select_one("a.card-title[href]")
                if not anchor:
                    continue
                item_url = urljoin(response.url, anchor["href"])
                parsed = urlparse(item_url)
                if parsed.hostname != "www.xn--boltaa-0wa.es" or "/-/asset_publisher/" not in parsed.path:
                    truncated = True
                    continue
                title = anchor.get_text(" ", strip=True)
                item_id = parsed.path.rstrip("/").rsplit("/", 1)[-1]
                if not item_id.isdigit() or not title:
                    truncated = True
                    continue
                description_node = card.select_one(".card-text")
                date_node = card.select_one(".date")
                raw_date = date_node.get_text(" ", strip=True) if date_node else ""
                published = self._published_date(raw_date)
                record = {
                    "id": f"boltana-web-{item_id}",
                    "sede": "www.xn--boltaa-0wa.es",
                    "documento_id": item_id,
                    "url": item_url,
                    "titulo": title,
                    "descripcion": description_node.get_text(" ", strip=True) if description_node else None,
                    "fecha_publicacion": published,
                    "categoria": None,
                    "procedimiento": None,
                    "expediente": None,
                    "origen": "tablon_municipal_web",
                    "adjuntos": [],
                }
                try:
                    detail = session.get(item_url, timeout=30, headers={"User-Agent": "homes-municipio-boltana/1.0"})
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname != "www.xn--boltaa-0wa.es":
                        raise ValueError("La ficha del anuncio redirigió fuera del dominio oficial")
                    detail_soup = BeautifulSoup(detail.text, "html.parser")
                    content = detail_soup.select_one(".asset-full-content") or detail_soup.select_one(".journal-content-article")
                    if content:
                        description = content.get_text(" ", strip=True)
                        if description:
                            record["descripcion"] = description
                    for link in detail_soup.select("a[href]"):
                        target = urljoin(detail.url, link["href"])
                        target_parts = urlparse(target)
                        if target_parts.hostname == "www.xn--boltaa-0wa.es" and target_parts.path.startswith("/documents/"):
                            record["adjuntos"].append({"titulo": link.get_text(" ", strip=True) or None, "url": target})
                except requests.RequestException:
                    truncated = True
                notices.setdefault(record["id"], record)
        except (requests.RequestException, ValueError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _published_date(value: str):
        match = _DATE.search(value)
        if not match:
            return None
        day, month, year = match.groups()
        try:
            return date(int(year), _MONTH[month.lower()], int(day)).isoformat()
        except ValueError:
            return None

    def backfill_licencias(self, out_jsonl: Path):
        return self._write_empty(out_jsonl, "Licencias no habilitadas; no se verificó un registro público")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        session = requests.Session()
        response = session.get(PLANEAMIENTO_URL, timeout=30, headers={"User-Agent": "homes-municipio-boltana/1.0"})
        response.raise_for_status()
        pages = [response.text]
        current = response.text
        seen_responses = set()
        truncated = False
        clicks = 0
        while (match := _MORE.search(current)):
            relative = unquote(match.group(1))
            if clicks >= 60:
                truncated = True
                break
            next_url = urljoin(PLANEAMIENTO_URL, relative)
            try:
                page = session.get(next_url, timeout=30, headers={
                    "User-Agent": "homes-municipio-boltana/1.0",
                    "Wicket-Ajax": "true",
                    "Wicket-Ajax-BaseURL": "transparency/823d4257-d78b-4730-abdd-9f0380ae7942/",
                    "Accept": "text/xml",
                })
                page.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            if "<ajax-response" not in page.text or not page.text.rstrip().endswith("</ajax-response>"):
                truncated = True
                break
            response_key = hashlib.sha256(page.text.encode("utf-8")).hexdigest()
            if response_key in seen_responses:
                truncated = True
                break
            seen_responses.add(response_key)
            pages.append(page.text)
            current = page.text
            clicks += 1
        records = {}
        for page in pages:
            fragments = [page]
            if "<ajax-response" in page:
                try:
                    xml = ElementTree.fromstring(page)
                    fragments = [node.text for node in xml.findall("component") if node.text]
                except ElementTree.ParseError:
                    raise ValueError("Respuesta Wicket inválida en el inventario de planeamiento")
            for fragment in fragments:
                soup = BeautifulSoup(fragment, "html.parser")
                for cell in soup.select("td.class_name"):
                    anchor = cell.select_one("a.gIconLink")
                    if not anchor:
                        continue
                    title = anchor.get_text(" ", strip=True)
                    if not title:
                        continue
                    key = "boltana-plan-" + hashlib.sha256(title.casefold().encode("utf-8")).hexdigest()[:20]
                    records.setdefault(key, {
                        "id": key,
                        "municipio": "Boltaña",
                        "codigo_ine": "22066",
                        "titulo": title,
                        "tipo": "planeamiento urbanístico",
                        "fecha": None,
                        "fecha_publicacion": None,
                        "url": PLANEAMIENTO_URL,
                        "source": "ayuntamiento",
                        "origen": "portal_transparencia_planeamiento_urbanistico",
                        "publication_ready": False,
                        "geometry_status": "No se publican geometrías en el inventario",
                    })
        if not records:
            raise ValueError("El inventario oficial de planeamiento no devolvió registros")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(records), "pages": len(pages), "clicks": clicks,
                "truncated": truncated, "source": PLANEAMIENTO_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text(json.dumps({"complete": not result["truncated"], **result}, ensure_ascii=False, indent=2), encoding="utf-8")
        return result

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str):
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
