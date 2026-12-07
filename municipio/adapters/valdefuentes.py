"""Valdefuentes municipal notices and official Extremadura planning register."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://valdefuentes.sedelectronica.es/board/"
MIRROR = "https://www.valdefuentes.es/tablon-de-anuncios"
SITEX_REGISTRY = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
SITEX_ROOT = "https://sitex.juntaex.es/SITEX"
UA = "homes-municipio-valdefuentes/1.0"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(
    r"(?:lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo)?[,]?\s*"
    r"(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})", re.I
)
_BOP_CODE = re.compile(r"BOP-\d{4}-\d+", re.I)


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text.lower())
    if not match:
        return None
    month = match[2].replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u")
    if month not in MONTHS:
        return None
    try:
        return date(int(match[3]), MONTHS[month], int(match[1])).isoformat()
    except ValueError:
        return None


def _dmy_iso(text: str) -> str | None:
    match = re.search(r"\b(\d{2})/(\d{2})/(\d{4})\b", text)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_mirror_page(page: str, page_url: str = MIRROR) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one page of the municipality's official, paginated notice archive."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href*="/tablon-de-anuncios/"][href*="/content/id/"]'):
        href = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(href)
        if parsed.scheme != "https" or parsed.hostname != "www.valdefuentes.es":
            continue
        match = re.search(r"/content/id/(\d+)", parsed.path)
        title = link.get("title") or link.get_text(" ", strip=True)
        title = re.sub(r"^Ir a\s+", "", title).strip()
        if not match or not title:
            continue
        content_id = match.group(1)
        row_id = f"valdefuentes-mirror-{content_id}"
        card = link.find_parent(class_="card")
        card_text = card.get_text(" ", strip=True) if card else link.parent.get_text(" ", strip=True)
        row: dict[str, Any] = {
            "id": row_id,
            "fuente": "valdefuentes_web_mirror",
            "sede": "www.valdefuentes.es",
            "documento_id": content_id,
            "url": href,
            "titulo": title,
            "fecha_publicacion": _iso_date(card_text),
            "descripcion": "",
            "adjuntos": [],
        }
        # The municipal archive supplies the official BOP identifier and an
        # exposed first party PDF URL for these entries.
        bop = _BOP_CODE.search(title)
        if bop:
            row["adjuntos"].append({
                "titulo": "Publicación en el Boletín Oficial de la Provincia de Cáceres",
                "url": f"https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv={bop.group(0).upper()}",
            })
        rows[row_id] = row

    next_url = None
    for link in soup.select(".lfr-pagination a[href]"):
        if link.get_text(" ", strip=True).lower() == "siguiente" and link.get("href") != "javascript:;":
            candidate = urljoin(page_url, link["href"])
            if urlparse(candidate).scheme == "https" and urlparse(candidate).hostname == "www.valdefuentes.es":
                next_url = candidate
            break
    return list(rows.values()), next_url


def parse_sitex_registry(page: str) -> list[dict[str, Any]]:
    """Extract every Valdefuentes instrument listed in the Junta's official register."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for tr in soup.select("tr"):
        text = tr.get_text(" ", strip=True)
        if not re.search(r"\bValdefuentes\b", text, re.I):
            continue
        link = tr.select_one('a[href*="ptofigura="]')
        if not link:
            continue
        match = re.search(r"ptofigura=(\d+)", link["href"])
        if not match:
            continue
        figure_id = match.group(1)
        cells = [c.get_text(" ", strip=True) for c in tr.select("td")]
        rows.append({
            "id": f"valdefuentes-sitex-{figure_id}",
            "municipio": "Valdefuentes",
            "codigo_ine": "10198",
            "titulo": cells[2] if len(cells) > 2 else text,
            "tipo": "figura de planeamiento urbanístico",
            "url": f"{SITEX_ROOT}/ptofiguras/viewsigcat/{figure_id}",
            "source": "Junta de Extremadura - SITEX",
            "origen": "registro_instrumentos_planeamiento",
            "registro": text,
            "publication_ready": False,
            "geometry_status": "No se publica geometría en esta ficha",
        })
    return rows


class ValdefuentesAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the complete Gestiona board and its official municipal archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.valdefuentes.es")
        self.last_capture: dict[str, Any] = {}
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": UA})

    def _save_evidence(self, name: str, content: str) -> None:
        evidence_dir = self.config.get("evidence_dir")
        if evidence_dir:
            path = Path(str(evidence_dir)) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        by_id: dict[str, dict[str, Any]] = {}
        failures: list[str] = []
        clicks = 0
        try:
            response = self.session.get(board_url, timeout=30)
            response.raise_for_status()
            self._save_evidence("valdefuentes-gestiona-board.html", response.text)
            managed = read_board(board_url, delay_s=0.1)
            clicks = managed.clicks
            for row in managed.anuncios:
                by_id.setdefault(row["id"], row)
            if managed.truncated:
                failures.append("Gestiona board reached its paging limit or an incomplete page")
        except Exception as exc:  # noqa: BLE001 - preserve archive results if a source fails
            failures.append(f"Gestiona board: {type(exc).__name__}: {exc}")

        url: str | None = MIRROR
        seen: set[str] = set()
        pages = 0
        mirror_rows = 0
        first_archive_date: str | None = None
        last_archive_date: str | None = None
        while url and pages < 500:
            if url in seen:
                failures.append(f"Archive pagination loop at {url}")
                break
            seen.add(url)
            try:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).scheme != "https" or urlparse(response.url).hostname != "www.valdefuentes.es":
                    failures.append(f"Archive redirected outside official municipal host: {response.url}")
                    break
                pages += 1
                self._save_evidence(f"valdefuentes-mirror-page-{pages:03d}.html", response.text)
                rows, next_url = parse_mirror_page(response.text, response.url)
                if not rows:
                    failures.append(f"Archive page {pages} had no parseable entries: {response.url}")
                    break
                for row in rows:
                    by_id.setdefault(row["id"], row)
                    mirror_rows += 1
                    pub_date = row.get("fecha_publicacion")
                    if pub_date:
                        first_archive_date = min(first_archive_date, pub_date) if first_archive_date else pub_date
                        last_archive_date = max(last_archive_date, pub_date) if last_archive_date else pub_date
                url = next_url
            except Exception as exc:  # noqa: BLE001 - retain rows from earlier archive pages
                failures.append(f"Municipal archive page {pages + 1}: {type(exc).__name__}: {exc}")
                break
        if url and pages >= 500:
            failures.append("Municipal archive exceeded 500 page safety cap")

        self.last_capture = {
            "gestiona_rows": len(by_id) - mirror_rows,
            "gestiona_clicks": clicks,
            "mirror_pages": pages,
            "mirror_rows": mirror_rows,
            "mirror_date_min": first_archive_date,
            "mirror_date_max": last_archive_date,
            "gaps": failures,
        }
        if failures and not by_id:
            raise RuntimeError("; ".join(failures))
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks + max(0, pages - 1), truncated=bool(failures))

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = self.session.get(SITEX_REGISTRY, timeout=45)
        response.raise_for_status()
        self._save_evidence("valdefuentes-sitex-registry.html", response.text)
        rows = parse_sitex_registry(response.text)
        if not rows:
            raise ValueError("El registro SITEX no devolvió figuras de Valdefuentes")
        for row in rows:
            detail = self.session.get(row["url"], timeout=30)
            detail.raise_for_status()
            self._save_evidence(f"valdefuentes-sitex-figure-{row['id'].rsplit('-', 1)[-1]}.html", detail.text)
            soup = BeautifulSoup(detail.text, "html.parser")
            detail_rows = [tr.get_text(" | ", strip=True) for tr in soup.select("tr") if tr.get_text(" ", strip=True)]
            row["descripcion"] = "\n".join(detail_rows[:35])
            info = {cells[0].strip().rstrip(":"): cells[1].strip() for tr in soup.select("tr")
                    if len(cells := [cell.get_text(" ", strip=True) for cell in tr.select("th, td")]) >= 2}
            row["fecha_aprob"] = _dmy_iso(info.get("Fecha AD", ""))
            row["fecha_deposito"] = _dmy_iso(info.get("Fecha de depósito", ""))
            row["fecha_publicacion"] = _dmy_iso(info.get("Fecha de publicación AD", ""))
            documentos = {}
            for a in soup.select("a[href]"):
                href = urljoin(SITEX_ROOT + "/", a["href"])
                host = urlparse(href).hostname or ""
                if ("/downloaddocumento/" in urlparse(href).path or
                        (host.endswith("doe.juntaex.es") and ("/pdfs/doe/" in urlparse(href).path or "mostrardoe.php" in urlparse(href).path))):
                    documentos.setdefault(href, {"titulo": a.get_text(" ", strip=True) or "Documento oficial", "url": href})
            row["documentos"] = list(documentos.values())
        report = self._write(out_jsonl, rows)
        return {**report, "source": SITEX_REGISTRY, "coverage": "SITEX current registered planning figures"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public licence-grant register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
