"""Almadén notice sources and its adapter contract."""
from __future__ import annotations

import hashlib
import re
import time
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

EMPLEO_URL = "https://www.ayto-almaden.com/empleo-ayuntamiento-almaden.php?Buscar_por=&Desde=&Hasta=&Pagina=1"
EMPLEO_HOST = "www.ayto-almaden.com"
DIPUCR_URL = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=084"
PLAN_URL = "https://www.ayto-almaden.com/normativa-urbanistica-Almaden-15"
_DATE = re.compile(r"(\d{1,2})-(\d{1,2})-(\d{4})")


def parse_empleo_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one official employment archive page and its numbered pagination."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for card in soup.select(".item-services"):
        anchor = card.select_one("a[href]")
        heading = card.select_one("h5")
        if not anchor or not heading:
            continue
        url = urljoin(page_url, anchor["href"])
        if urlparse(url).hostname != EMPLEO_HOST:
            continue
        title = heading.get_text(" ", strip=True)
        date_text = card.select_one("h4")
        match = _DATE.search(date_text.get_text(" ", strip=True) if date_text else "")
        date = None
        if match:
            day, month, year = (int(value) for value in match.groups())
            try:
                from datetime import date as _date
                date = _date(year, month, day).isoformat()
            except ValueError:
                pass
        description = card.select_one(".caption p")
        if description:
            description = " ".join(description.stripped_strings)
            description = description.replace(title, "", 1).strip()
        else:
            description = ""
        key = "almaden-empleo-" + hashlib.sha256(url.encode()).hexdigest()[:20]
        rows.append({
            "id": key, "fuente_origen": "web_municipal_empleo", "titulo": title,
            "url": url, "fecha_publicacion": date, "categoria": "Empleo",
            "descripcion": description,
        })
    pages = []
    for anchor in soup.select("a[href]"):
        if re.search(r"Pagina=\d+", anchor.get("href", "")):
            target = urljoin(page_url, anchor["href"])
            if urlparse(target).hostname == EMPLEO_HOST and target not in pages:
                pages.append(target)
    return rows, pages


def read_empleo_archive(fetch, start_url: str = EMPLEO_URL) -> tuple[list[dict[str, Any]], int, bool]:
    """Follow every official numbered archive page; stop with a gap on loops/failures."""
    try:
        first = fetch(start_url)
        first.raise_for_status()
    except (requests.RequestException, ValueError):
        return [], 0, True
    first_url = getattr(first, "url", start_url)
    queue = [first_url]
    page_rows: list[dict[str, Any]] = []
    visited: set[str] = set()
    pending = {first_url: first}
    truncated = False
    while queue:
        url = queue.pop(0)
        if url in visited:
            truncated = True
            break
        visited.add(url)
        try:
            response = pending.pop(url, None) or fetch(url)
            response.raise_for_status()
            rows, listed_pages = parse_empleo_page(response.text, response.url)
        except (requests.RequestException, ValueError):
            truncated = True
            break
        page_rows.extend(rows)
        for next_url in listed_pages:
            if next_url not in visited and next_url not in queue:
                queue.append(next_url)
    return page_rows, len(visited), truncated or bool(queue)


class AlmadenAyuntamientoAdapter(AyuntamientoAdapter):
    """The municipal planning and licence inventories are not publicly verified."""

    slug = "almaden"
    base_url = "https://almaden.sedelectronica.es"

    def __init__(self, slug: str = "almaden", config: dict[str, Any] | None = None,
                 base_url: str = ""):
        super().__init__(slug, config, base_url or self.base_url)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLAN_URL, timeout=30, headers={"User-Agent": "homes-municipio-almaden/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != EMPLEO_HOST:
            raise ValueError("Unexpected planning inventory redirect")
        soup = BeautifulSoup(response.text, "html.parser")
        text = soup.get_text(" ", strip=True)
        title = ("Información pública del Plan Especial de Protección del Conjunto histórico minero "
                 "(PEPCHM) de Almadén (Ciudad Real)")
        if ("Información pública del Plan Especial" not in text or
                "Definitivamente aprobado el Plan Especial" not in text or
                "30 de Junio de 2016" not in text or "04 de mayo de 2015" not in text):
            raise ValueError("Official PEPCHM planning notice no longer matches the reviewed source")
        docs = []
        for anchor in soup.select('a[href*="/imagenes/"]'):
            target = urljoin(response.url, anchor["href"])
            if (urlparse(target).hostname == EMPLEO_HOST and target.lower().endswith(".pdf")
                    and "/doc" in urlparse(target).path.lower()
                    and all(item["url"] != target for item in docs)):
                docs.append({"titulo": anchor.get_text(" ", strip=True), "url": target})
        if not docs:
            raise ValueError("PEPCHM source documents were not found")
        row = {
            "id": "almaden-plan-pepchm",
            "municipio": "Almadén",
            "codigo_ine": "13011",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "descripcion": ("Instrumento urbanístico definitivo; el Ayuntamiento publica su normativa "
                            "y documentación gráfica del ámbito del conjunto histórico minero."),
            "fecha_publicacion": "2016-06-30",
            "fecha_aprob": "2015-05-04",
            "url": response.url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "unavailable",
            "documentos": docs,
        }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        import json
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": PLAN_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the Gestiona board and dedicated municipal publication mirrors."""
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-almaden/1.0"})
        def fetch(url):
            time.sleep(float(self.config.get("request_delay_s") or 0.4))
            return session.get(url, timeout=30)

        page_rows, page_count, truncated = read_empleo_archive(fetch)

        # Article pages expose the official source documents and attachments.
        for row in page_rows:
            try:
                response = session.get(row["url"], timeout=30)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "html.parser")
                docs = []
                for anchor in soup.select("a[href]"):
                    target = urljoin(response.url, anchor["href"])
                    path = urlparse(target).path.lower()
                    if (urlparse(target).hostname == EMPLEO_HOST and
                            (path.startswith("/imagenes/") or re.search(r"\.(pdf|docx?|xlsx?|odt|zip)$", path))):
                        docs.append({"titulo": anchor.get_text(" ", strip=True), "url": target})
                if docs:
                    row["adjuntos"] = docs
            except requests.RequestException:
                truncated = True

        # Official Diputación mirror, explicitly branded for the municipality.
        # Its current list is readable, but the offered historical view did not
        # return an archive/list in the verified public session.
        try:
            mirror = session.get(DIPUCR_URL, timeout=30)
            mirror.raise_for_status()
            mirror_soup = BeautifulSoup(mirror.text, "html.parser")
            if "Ayuntamiento de Almad" not in mirror.text:
                truncated = True
            table = mirror_soup.select_one('table[id$="tabla_publicaciones"]')
            if table is None:
                truncated = True
            else:
                for tr in table.select("tbody tr"):
                    cells = tr.find_all("td", recursive=False)
                    values = [cell.get_text(" ", strip=True) for cell in cells]
                    if len(values) < 5 or not values[0]:
                        continue
                    anchors = tr.select("a[href]")
                    url = urljoin(mirror.url, anchors[0]["href"]) if anchors else mirror.url
                    identity = url if anchors else "|".join(values)
                    key = "dipucr-almaden-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
                    combined_row = {
                        "id": key, "fuente_origen": "dipucr_etablon",
                        "titulo": values[0], "descripcion": values[1],
                        "origen": values[2], "categoria": values[3],
                        "vigencia": values[4], "url": url,
                    }
                    page_rows.append(combined_row)
            # The mirror offers a "Ver Histórico" control. Its public JSF
            # view was checked, but returned no verifiable historical rows.
            if mirror_soup.select_one("a.enlace_historico"):
                truncated = True
        except requests.RequestException:
            truncated = True
        combined = {row["id"]: row for row in board.anuncios}
        for row in combined.values():
            row.setdefault("fuente_origen", "gestiona")
        for row in page_rows:
            target = None
            employment_tokens = _notice_tokens(row)
            if row.get("fuente_origen") == "web_municipal_empleo" and row.get("fecha_publicacion"):
                for candidate in combined.values():
                    if candidate.get("fecha_publicacion") != row["fecha_publicacion"]:
                        continue
                    board_tokens = _notice_tokens(candidate)
                    if employment_tokens and len(employment_tokens & board_tokens) / len(employment_tokens) >= 0.6:
                        target = candidate
                        break
            if target is None:
                combined[row["id"]] = row
                continue
            target["fuentes_origen"] = [target["fuente_origen"], row["fuente_origen"]]
            related = {"url": row["url"], "titulo": row["titulo"],
                       "fuente": row["fuente_origen"], "descripcion": row.get("descripcion")}
            target.setdefault("fuentes_relacionadas", []).append(related)
            attachments = {item["url"]: item for item in target.get("adjuntos", [])}
            attachments.update({item["url"]: item for item in row.get("adjuntos", [])})
            if attachments:
                target["adjuntos"] = list(attachments.values())
        return BoardResult(
            board_url=board_url, anuncios=list(combined.values()),
            clicks=board.clicks + max(0, page_count - 1),
            truncated=board.truncated or truncated,
        )


def _notice_tokens(row: dict[str, Any]) -> set[str]:
    text = " ".join(str(row.get(key) or "") for key in ("titulo", "descripcion"))
    normalized = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return {token for token in re.findall(r"[a-z0-9]+", normalized) if len(token) > 3}
