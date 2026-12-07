"""Public notice board and verified planning inventory for Toques."""
from __future__ import annotations

import hashlib
import json
import re
from calendar import monthrange
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.toques.es/sxc/gl/informacion/tablon/index.html"
SIOTUGA = "https://siotuga.xunta.gal/siotuga/urb"
HOST = "sede.toques.es"
MAX_REQUESTS = 1500


def _iso_dmy(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_listing(html: str, page_url: str = BOARD) -> tuple[list[dict], list[str], int | None]:
    """Return notice summaries, all explicit pagination URLs and reported count."""
    soup = BeautifulSoup(html, "html.parser")
    notices = []
    for block in soup.select(".noticia"):
        link = block.select_one("h3 a[href]")
        if not link:
            continue
        description = block.find("p", class_="fecha")
        text_nodes = [p.get_text(" ", strip=True) for p in block.find_all("p")]
        summary = next((t for t in text_nodes if t and p_class(block, t) != "fecha"), "")
        # Current markup has one date paragraph and one summary paragraph.
        if description:
            summary = next((p.get_text(" ", strip=True) for p in block.find_all("p") if p is not description), "")
        url = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(url)
        if parsed.hostname != HOST or "/informacion/tablon/" not in parsed.path:
            continue
        notices.append({
            "url": url,
            "titulo": summary or link.get_text(" ", strip=True),
            "fecha_publicacion": _iso_dmy(description.get_text(" ", strip=True) if description else None),
            "publicador": link.get_text(" ", strip=True),
        })
    pages = []
    for anchor in soup.select(".pagination a[href]"):
        target = urljoin(page_url, anchor["href"])
        if urlparse(target).hostname == HOST and target not in pages:
            pages.append(target)
    count = None
    notice = soup.select_one(".avisoNoticia")
    if notice:
        found = re.search(r"(\d+)\s+resultados?\s+atopados", notice.get_text(" ", strip=True), re.I)
        if found:
            count = int(found.group(1))
    return notices, pages, count


def p_class(block, text):
    """Small helper retained for markup variants where summary paragraphs move."""
    for p in block.find_all("p"):
        if p.get_text(" ", strip=True) == text:
            return " ".join(p.get("class", []))
    return ""


def parse_detail(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.select_one(".col-md-9 h2") or soup.find("h2")
    date_node = soup.select_one(".col-md-9 h2 + div")
    if not date_node:
        for node in soup.select(".col-md-9 div"):
            if _iso_dmy(node.get_text(" ", strip=True)):
                date_node = node
                break
    content = soup.select_one(".article")
    paragraphs = content.find_all("p") if content else []
    description = paragraphs[0].get_text(" ", strip=True) if paragraphs else ""
    expediente = None
    if content:
        match = re.search(r"\bEXP(?:EDIENTE)?\s*:\s*([^<\n]+)", str(content), re.I)
        if match:
            expediente = BeautifulSoup(match[1], "html.parser").get_text(" ", strip=True).strip()
    attachments = []
    if content:
        for a in content.select("a[href]"):
            target = urljoin(url, a["href"])
            if urlparse(target).hostname == HOST and "/recursos/downloads/Tablon/" in urlparse(target).path:
                attachments.append({"titulo": a.get("title") or a.get_text(" ", strip=True), "url": target})
    return {
        "publicador": heading.get_text(" ", strip=True) if heading else None,
        "fecha_publicacion": _iso_dmy(date_node.get_text(" ", strip=True) if date_node else None),
        "descripcion": description or None,
        "expediente": expediente,
        "adjuntos": attachments,
    }


def _date_range(start: date, end: date) -> dict[str, str]:
    return {"query": "", "search": "search", "startDate": start.strftime("%d/%m/%Y"), "endDate": end.strftime("%d/%m/%Y")}


class ToquesAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads the official tablon and exposes the SIOTUGA PXOM record."""

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://sede.toques.es/sxc/gl/")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-toques/1.0")})
        records: dict[str, dict] = {}
        visited: set[tuple[date, date]] = set()
        requests_made = 0
        truncated = False
        today = date.today()

        def fetch_range(start: date, end: date) -> None:
            nonlocal requests_made, truncated
            key = (start, end)
            if key in visited:
                truncated = True
                return
            visited.add(key)
            if requests_made >= MAX_REQUESTS:
                truncated = True
                return
            response = session.post(board_url, data=_date_range(start, end), timeout=30)
            requests_made += 1
            response.raise_for_status()
            rows, pages, total = parse_listing(response.text, response.url)
            # A broad search is capped at the 50 newest; subdivide until every
            # date interval is fully represented by the public search results.
            if total is not None and total > len(rows):
                if start.year != end.year:
                    mid = date((start.toordinal() + end.toordinal()) // 2)
                    fetch_range(start, mid)
                    if mid < end:
                        fetch_range(date.fromordinal(mid.toordinal() + 1), end)
                    return
                if start.month != end.month:
                    mid_day = (monthrange(start.year, start.month)[1] + start.day) // 2
                    mid = date(start.year, start.month, mid_day)
                elif start < end:
                    mid = date.fromordinal((start.toordinal() + end.toordinal()) // 2)
                else:
                    truncated = True
                    return
                fetch_range(start, mid)
                if mid < end:
                    fetch_range(date.fromordinal(mid.toordinal() + 1), end)
                return
            page_urls = list(dict.fromkeys([response.url, *pages]))
            # Explicit page links are followed on every search result, including
            # the unfiltered first-page archive (the portal exposes ten pages).
            for page_url in page_urls:
                if page_url != response.url:
                    if requests_made >= MAX_REQUESTS:
                        truncated = True
                        break
                    page_response = session.get(page_url, timeout=30)
                    requests_made += 1
                    page_response.raise_for_status()
                    page_rows, _, _ = parse_listing(page_response.text, page_response.url)
                else:
                    page_rows = rows
                for item in page_rows:
                    records[item["url"]] = item

        # The sede’s own archive goes back to its 2014 launch. Yearly searches
        # avoid the search endpoint’s 50-result display cap.
        try:
            for year in range(2014, today.year + 1):
                fetch_range(date(year, 1, 1), min(date(year, 12, 31), today))
            output = []
            for item in records.values():
                detail = session.get(item["url"], timeout=30)
                requests_made += 1
                detail.raise_for_status()
                enriched = parse_detail(detail.text, item["url"])
                item.update({k: v for k, v in enriched.items() if v not in (None, "", [])})
                path = urlparse(item["url"]).path
                document = path.rsplit("/", 1)[-1]
                item.update({
                    "id": "toques-tablon-" + hashlib.sha256(f"{HOST}|{document}".encode()).hexdigest()[:24],
                    "fuente": "tablon_municipal",
                    "sede": HOST,
                    "documento_id": document.removesuffix(".html"),
                    "url": item["url"],
                    "categoria": None,
                    "procedimiento": None,
                    "captura_detalle": item["url"],
                })
                output.append(item)
                if requests_made >= MAX_REQUESTS:
                    truncated = True
                    break
            return BoardResult(board_url=board_url, anuncios=output, clicks=max(0, requests_made - len(output)), truncated=truncated)
        except (requests.RequestException, ValueError):
            truncated = True
            # Return the notice summaries already recovered when a later page fails.
            partial = list(records.values())
            for item in partial:
                document = urlparse(item["url"]).path.rsplit("/", 1)[-1]
                item.update({
                    "id": "toques-tablon-" + hashlib.sha256(f"{HOST}|{document}".encode()).hexdigest()[:24],
                    "fuente": "tablon_municipal", "sede": HOST,
                    "documento_id": document.removesuffix(".html"),
                })
            return BoardResult(board_url=board_url, anuncios=partial, clicks=requests_made, truncated=True)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        row = {
            "id": "toques-pxom-siotuga-15083",
            "municipio": "Toques", "codigo_ine": "15083",
            "titulo": "Plan xeral de ordenación municipal de Toques",
            "tipo": "PXOM", "fase": "planeamiento general vigente",
            "fecha": "2007-12-21", "fecha_publicacion": None,
            "url": SIOTUGA, "source": "Xunta de Galicia / SIOTUGA",
            "origen": "inventario_planeamiento_oficial",
            "descripcion": "Planeamento xeral adaptado á LOUG; instrumento mostrado en SIOTUGA.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "No se verificó geometría del expediente",
        }
        return {**self._write(out_jsonl, [row]), "source": SIOTUGA, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No se verificó un registro público fiable de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
