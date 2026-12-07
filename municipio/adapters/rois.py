"""Readers for Rois's official notice board and Xunta planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD = "https://sede.rois.gal/sxc/gl/informacion/tablon/index.html"
SIOTUGA = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
_NOTICE_PATH = re.compile(r"/informacion/tablon/(\d{4})/(ANUNCIO_PROG_[A-Za-z0-9_-]+\.html)$")
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_EXPEDIENTE = re.compile(r"\bEXP(?:EDIENTE)?\s*:\s*([^\s]+)", re.I)


def _iso(value: str | None) -> str | None:
    match = _DATE.fullmatch((value or "").strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _listing_rows(page: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for block in soup.select(".noticia"):
        link = block.select_one('h3 a[href*="ANUNCIO_PROG_"]')
        if not link:
            continue
        url = urljoin(page_url, link["href"])
        match = _NOTICE_PATH.search(urlparse(url).path)
        if not match or urlparse(url).hostname != "sede.rois.gal":
            continue
        paragraphs = block.find_all("p", recursive=False)
        pub_date = _iso(next((p.get_text(" ", strip=True) for p in paragraphs if "fecha" in (p.get("class") or [])), None))
        title = next((p.get_text(" ", strip=True) for p in paragraphs if "fecha" not in (p.get("class") or []) and p.get_text(" ", strip=True)), "")
        records.append({"url": url, "fecha_publicacion": pub_date, "titulo": title})
    return records


def _parse_detail(page: str, row: dict, board_url: str) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    category = soup.find("h2")
    if not category:
        raise ValueError(f"Rois notice detail has no content: {row['url']}")
    # The category heading is nested in a narrow grid column; its enclosing
    # content column contains the published title, expediente and attachments.
    row_container = category.find_parent("div", class_="row")
    detail = row_container.parent if row_container else category.parent
    category_text = category.get_text(" ", strip=True)
    content = detail
    paragraphs = [p.get_text(" ", strip=True) for p in content.find_all("p") if p.get_text(" ", strip=True)]
    title = row.get("titulo") or (paragraphs[0] if paragraphs else "")
    expediente = None
    for paragraph in paragraphs:
        match = _EXPEDIENTE.search(paragraph)
        if match:
            expediente = match.group(1).rstrip(".,;")
            break
    attachments = []
    for link in detail.select('a[href]'):
        target = urljoin(row["url"], link["href"])
        if "/recursos/downloads/Tablon/" in urlparse(target).path:
            attachments.append({"titulo": link.get_text(" ", strip=True) or None, "url": target})
    identity = _NOTICE_PATH.search(urlparse(row["url"]).path).group(2).removesuffix(".html")
    description = " ".join(p for p in paragraphs if p != title and not _EXPEDIENTE.search(p)) or None
    return {
        "id": "rois-anuncio-" + hashlib.sha256(f"{urlparse(row['url']).netloc}|{identity}".encode()).hexdigest()[:20],
        "fuente": "tablon_municipal",
        "sede": "sede.rois.gal",
        "url": row["url"],
        "board_url": board_url,
        "titulo": title,
        "fecha_publicacion": row.get("fecha_publicacion"),
        "categoria": category_text,
        "expediente": expediente,
        "descripcion": description,
        "adjuntos": attachments,
    }


def parse_siotuga(html: str) -> list[dict]:
    """Return Rois's named current general plan and its explicit approval date."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.select("#inventoryTableSortable tbody tr"):
        cells = [td.get_text(" ", strip=True) for td in tr.find_all("td", recursive=False)]
        if len(cells) < 5 or cells[0] != "15074" or cells[1].casefold() != "rois":
            continue
        if "plan xeral" not in cells[2].casefold():
            continue
        approval = cells[3] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", cells[3]) else None
        inventory_link = tr.select_one('a[href*="inventario.php"]')
        inventory_url = urljoin(SIOTUGA, inventory_link["href"]) if inventory_link else None
        key = hashlib.sha256(("15074|" + cells[2] + "|" + (approval or "")).encode()).hexdigest()[:16]
        rows.append({
            "id": "rois-plan-" + key,
            "municipio": "Rois",
            "codigo_ine": "15074",
            "titulo": cells[2],
            "tipo": "plan_general_municipal",
            "fecha_aprob": approval,
            "estado_adaptacion": cells[4],
            "url": SIOTUGA,
            "url_inventario": inventory_url,
            "source": "xunta_siotuga",
            "origen": "inventario_planeamiento_general",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "SIOTUGA lists the municipal plan but this row exposes no project geometry",
        })
    if len(rows) != 1:
        raise ValueError(f"Expected one SIOTUGA general plan row for Rois, found {len(rows)}")
    return rows


class RoisAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.rois.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the archive and both language mirrors of the official board."""
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-rois/1.0")}
        notices: dict[str, dict] = {}
        pages_visited = 0
        truncated = False
        board_urls = [board_url]
        if "/gl/" in board_url:
            board_urls.append(board_url.replace("/gl/", "/es/"))

        def fetch_listing(url: str, data: dict | None = None) -> str:
            nonlocal pages_visited, truncated
            try:
                response = session.post(url, data=data, headers=headers, timeout=30) if data else session.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                pages_visited += 1
                return response.text
            except requests.RequestException:
                truncated = True
                return ""

        for source_board in board_urls:
            # The public date search has no keyword filter and reaches notices
            # older than the ordinary 100-entry list.
            archive = fetch_listing(source_board, {
                "search": "search", "query": "", "startDate": "01/01/1900", "endDate": "31/12/2099",
            })
            for item in _listing_rows(archive, source_board):
                key = _NOTICE_PATH.search(urlparse(item["url"]).path).group(2)
                notices.setdefault(key, item)

            # Also follow every numbered page exposed by the ordinary list.
            first = fetch_listing(source_board + ("&" if "?" in source_board else "?") + "page=1")
            pages = [first]
            soup = BeautifulSoup(first, "html.parser")
            page_numbers = []
            for link in soup.select('a[href*="page="]'):
                m = re.search(r"[?&]page=(\d+)", link.get("href", ""))
                if m:
                    page_numbers.append(int(m.group(1)))
            max_page = max(page_numbers, default=1)
            if max_page > 10:
                truncated = True
                max_page = 10
            for number in range(2, max_page + 1):
                page = fetch_listing(source_board + ("&" if "?" in source_board else "?") + f"page={number}")
                if page:
                    pages.append(page)
            for page in pages:
                for item in _listing_rows(page, source_board):
                    key = _NOTICE_PATH.search(urlparse(item["url"]).path).group(2)
                    notices.setdefault(key, item)

        results = []
        for item in notices.values():
            try:
                response = session.get(item["url"], headers=headers, timeout=30)
                response.raise_for_status()
                pages_visited += 1
                results.append(_parse_detail(response.text, item, board_url))
            except (requests.RequestException, ValueError):
                truncated = True
            time.sleep(float(self.config.get("request_delay_s", 0.05)))
        return BoardResult(board_url=board_url, anuncios=results, clicks=pages_visited, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(SIOTUGA, timeout=30, headers={"User-Agent": "homes-municipio-rois/1.0"})
        response.raise_for_status()
        rows = parse_siotuga(response.content.decode("utf-8"))
        self._write(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": SIOTUGA, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No reliable public municipal licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
