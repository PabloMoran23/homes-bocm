"""Public notice archive for Llanera de Ranes' Sedipualba seat."""

from __future__ import annotations

import json
import csv
import io
import re
import sys
import time
from datetime import datetime
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from pyproj import Transformer
from shapely import transform as transform_geometry, wkt
from shapely.geometry import mapping

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class LlaneraDeRanesAdapter(AyuntamientoAdapter):
    BOARD = "https://llaneraderanes.sede.dival.es/tablondeanuncios/default.aspx?pub=false"
    HOST = "llaneraderanes.sede.dival.es"
    PAGE_FIELD = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
    PAGE_PATTERN = re.compile(r"Página\s+(\d+)\s+de\s+(\d+)", re.I)
    MAX_ARCHIVE_PAGES = 100
    PLANNING_CSV = (
        "https://terramapas.icv.gva.es/0702_Planeamiento?request=GetFeature"
        "&service=WFS&version=2.0.0&typename=InventarioSuSuz&outputformat=csv"
    )
    PLANNING_PAGE = "https://dadesobertes.gva.es/es/dataset/inventario-de-suelo-urbano-y-urbanizable-su-suz-en-la-comunitat-valenciana"
    PLANNING_WFS = "https://terramapas.icv.gva.es/0702_Planeamiento?service=WFS&request=GetCapabilities"

    @staticmethod
    def _iso(value: str | None) -> str | None:
        if not value:
            return None
        try:
            return datetime.strptime(value.strip(), "%Y-%m-%d").date().isoformat()
        except ValueError:
            pass
        match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
        if not match:
            return None
        day, month, year = map(int, match.groups())
        try:
            return datetime(year, month, day).date().isoformat()
        except ValueError:
            return None

    @classmethod
    def parse_listing(cls, page: str) -> tuple[list[dict], int, int]:
        """Return page notices and (current page, page count) from WebForms HTML."""
        soup = BeautifulSoup(page, "html.parser")
        rows: list[dict] = []
        for tr in soup.select("table tr"):
            link = tr.select_one('a[href*="anuncio.aspx?id="]')
            if not link:
                continue
            href = urljoin(cls.BOARD, link.get("href", ""))
            parsed = urlparse(href)
            if parsed.hostname != cls.HOST:
                continue
            match = re.search(r"(?:^|&)id=(\d+)(?:&|$)", parsed.query)
            if not match:
                continue
            cells = tr.find_all(["td", "th"])
            if len(cells) < 2:
                continue
            cell_text = [" ".join(cell.stripped_strings) for cell in cells]
            date_cell = next((value for value in cell_text if re.search(r"\d{1,2}/\d{1,2}/\d{4}", value)), "")
            dates = re.search(r"(\d{1,2}/\d{1,2}/\d{4})(?:\s*[-–]\s*(\d{1,2}/\d{1,2}/\d{4}))?", date_cell)
            image = link.select_one("img[alt]")
            title = " ".join(link.stripped_strings) or (image.get("alt", "").strip() if image else "")
            if not title:
                title = next((value for value in cell_text if value and value != date_cell), "")
            if not title:
                continue
            rows.append({
                "documento_id": match.group(1),
                "titulo": title,
                "url": href,
                "fecha_publicacion": cls._iso(dates.group(1)) if dates else None,
                "fecha_fin": cls._iso(dates.group(2)) if dates and dates.group(2) else None,
            })
        selector = soup.select_one(f'select[name="{cls.PAGE_FIELD}"]')
        options = selector.find_all("option") if selector else []
        page_count = len(options)
        current = 1
        if options:
            selected = next((option for option in options if option.has_attr("selected")), options[0])
            label = " ".join(selected.stripped_strings)
            parsed_label = cls.PAGE_PATTERN.search(label)
            if parsed_label:
                current = int(parsed_label.group(1))
                page_count = int(parsed_label.group(2))
            elif selected.get("value", "").isdigit():
                current = int(selected["value"]) + 1
        return rows, current, page_count

    @classmethod
    def listing_post_data(cls, page: str, next_page: int) -> dict[str, str]:
        soup = BeautifulSoup(page, "html.parser")
        data = {
            field.get("name"): field.get("value", "")
            for field in soup.select('input[type="hidden"][name]')
        }
        data["__EVENTTARGET"] = cls.PAGE_FIELD
        data["__EVENTARGUMENT"] = ""
        data[cls.PAGE_FIELD] = str(next_page - 1)
        return data

    @classmethod
    def parse_detail(cls, page: str, listing_row: dict) -> dict:
        soup = BeautifulSoup(page, "html.parser")
        heading = soup.select_one("#leer h2")
        if not heading:
            raise ValueError("El detalle oficial no contiene título")
        title = " ".join(heading.stripped_strings)
        code = soup.select_one("#leer [id$='lblCodigo']")
        code_text = " ".join(code.stripped_strings) if code else ""
        match = re.search(r"(\d+)", code_text)
        if match and match.group(1) != listing_row["documento_id"]:
            raise ValueError("El código de anuncio no coincide con su enlace")

        exposed = soup.select_one("#leer .fechas-exposicion")
        exposure = " ".join(exposed.stripped_strings) if exposed else ""
        published = re.search(r"(?:d[ií]a\s+)?(\d{1,2}/\d{1,2}/\d{4}).*?(?:al|hasta)\s+(\d{1,2}/\d{1,2}/\d{4})", exposure, re.I)
        desc_node = soup.select_one("#leer > div[style*='padding'] p")
        description = " ".join(desc_node.stripped_strings) if desc_node else ""
        attachments = []
        for block in soup.select("#leer .adjunto"):
            anchor = block.select_one('a[href*="documento.aspx"]')
            if not anchor:
                continue
            url = urljoin(listing_row["url"], unescape(anchor.get("href", "")))
            if urlparse(url).hostname != cls.HOST:
                continue
            label = block.select_one(".adjunto-titulo")
            attachments.append({"titulo": " ".join(label.stripped_strings) if label else "", "url": url})
        seal = soup.select_one("#leer [id$='lblFechaHoraSello']")
        seal_date = cls._iso(" ".join(seal.stripped_strings)) if seal else None
        result = dict(listing_row)
        result["titulo"] = title
        result["codigo_anuncio"] = listing_row["documento_id"]
        if published:
            result["fecha_publicacion"] = cls._iso(published.group(1))
            result["fecha_fin"] = cls._iso(published.group(2))
        result["documentos"] = attachments
        if description:
            result["descripcion"] = description
        if seal_date:
            result["fecha_sello"] = seal_date
        return result

    @classmethod
    def parse_planning_csv(cls, payload: str) -> list[dict]:
        """Convert the Generalitat's current SU/SUZ inventory to project records."""
        csv.field_size_limit(sys.maxsize)
        source_crs = Transformer.from_crs("EPSG:25830", "EPSG:4326", always_xy=True)
        records = []
        for item in csv.DictReader(io.StringIO(payload)):
            if item.get("cod_ine_mun", "").strip() != "46154":
                continue
            feature_id = item.get("id", "").strip()
            label = (item.get("pp") or item.get("ue") or item.get("ue_val") or "").strip()
            if not feature_id or not label:
                continue
            geometry = None
            geometry_wkt = item.get("WKT", "").strip()
            if geometry_wkt:
                parsed = wkt.loads(geometry_wkt)
                import numpy as np

                def transform_coords(coords):
                    return np.column_stack(source_crs.transform(coords[:, 0], coords[:, 1]))

                geometry = mapping(transform_geometry(parsed, transform_coords))
            approval = cls._iso(item.get("f_aprob"))
            publication = cls._iso(item.get("f_public"))
            records.append({
                "id": f"gva-susuz-46154-{feature_id}",
                "municipio": "Llanera de Ranes",
                "codigo_ine": "46154",
                "titulo": label,
                "tipo": "planeamiento_urbanistico",
                "clasificacion_suelo": item.get("clasificacion") or None,
                "uso": item.get("uso_val") or item.get("uso") or None,
                "fase": item.get("situacion_val") or None,
                "fecha_aprob": approval,
                "fecha_publicacion": publication,
                "url": cls.PLANNING_PAGE,
                "url_fuente_geometria": cls.PLANNING_WFS,
                "source": "Generalitat Valenciana - ICV",
                "origen": "inventario_suelo_urbano_urbanizable",
                "expediente": item.get("ue_val") or item.get("ue") or item.get("pp") or None,
                "descripcion": "; ".join(filter(None, [
                    f"Superficie: {item['sup_m2']} m²" if item.get("sup_m2") else "",
                    f"Gestión: {item['gestion_val']}" if item.get("gestion_val") else "",
                    f"Programa de actuación integrada: {item['pai_val']}" if item.get("pai_val") else "",
                    f"Reparcelación: {item['pr_repc_val']}" if item.get("pr_repc_val") else "",
                    f"Urbanización: {item['p_urbaniz']}" if item.get("p_urbaniz") else "",
                ])) or None,
                "geometry": geometry,
                "lat": None,
                "lon": None,
                "publication_ready": bool(geometry),
                "geometry_status": "polígono del inventario oficial ICV, transformado de EPSG:25830 a EPSG:4326" if geometry else "sin geometría en el inventario",
            })
        if not records:
            raise ValueError("El inventario oficial SU/SUZ no contiene Llanera de Ranes")
        return records

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-llanera-de-ranes/1.0"})
        timeout = float(self.config.get("timeout", 35))
        delay = float(self.config.get("request_delay_s", 0.1))
        first = session.get(board_url, timeout=timeout)
        first.raise_for_status()
        page_html = first.text
        listing, current, total = self.parse_listing(page_html)
        if not listing:
            raise ValueError(f"El archivo oficial no contiene filas: {board_url}")
        notices = {row["documento_id"]: row for row in listing}
        visited_pages = {current}
        page_limit = min(total, self.MAX_ARCHIVE_PAGES)
        truncated = total > self.MAX_ARCHIVE_PAGES
        while current < page_limit:
            next_page = current + 1
            if next_page in visited_pages:
                truncated = True
                break
            if delay:
                time.sleep(delay)
            try:
                response = session.post(
                    board_url,
                    data=self.listing_post_data(page_html, next_page),
                    timeout=timeout,
                )
                response.raise_for_status()
                next_listing, actual, reported_total = self.parse_listing(response.text)
                if actual != next_page or reported_total != total or not next_listing:
                    truncated = True
                    break
            except Exception:
                truncated = True
                break
            before = len(notices)
            for row in next_listing:
                notices.setdefault(row["documento_id"], row)
            if len(notices) == before:
                truncated = True
                break
            page_html, current = response.text, actual
            visited_pages.add(current)

        detailed = []
        for row in notices.values():
            if delay:
                time.sleep(delay)
            try:
                response = session.get(row["url"], timeout=timeout)
                response.raise_for_status()
                detailed.append(self.parse_detail(response.text, row))
            except Exception:
                truncated = True
                detailed.append(row)
        for row in detailed:
            row["id"] = f"sedipualba-46154-{row['documento_id']}"
            row["fuente"] = "sedipualba"
            row["sede"] = self.HOST
        return BoardResult(board_url=board_url, anuncios=detailed, clicks=len(visited_pages) - 1, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(self.PLANNING_CSV, timeout=float(self.config.get("timeout", 60)))
        response.raise_for_status()
        response.encoding = "utf-8"
        records = self.parse_planning_csv(response.text)
        return self._write(out_jsonl, records)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
