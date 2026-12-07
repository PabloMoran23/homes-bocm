"""Public notice board and verified planning record for Vila-rodona."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://vila-rodona.eadministracio.cat/board/"
POUM_PAGE = "https://www.vila-rodona.cat/urbanisme/poum"
RPUC_RECORD = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=veureExpedient&codiPublic=2012/049321/T"
MAX_PAGES = 100


def _clean(value: str) -> str:
    return " ".join(value.split())


def _date(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_board_page(html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse all rows in a public board page and an optional next-page link."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        raise ValueError(f"No se encontró el listado oficial del tablón en {page_url}")
    for tr in table.select("tr"):
        title_cell = tr.select_one("td.class_name")
        if title_cell is None:
            continue
        link = title_cell.select_one("a[href]")
        title = _clean(title_cell.get_text(" ", strip=True))
        if not title or link is None:
            continue
        url = urljoin(page_url, link.get("href", ""))
        if urlparse(url).hostname != urlparse(BOARD_URL).hostname or "/preview-document/" not in urlparse(url).path:
            raise ValueError("El tablón publicó un enlace de documento inesperado")
        document_id = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]

        def cell(css: str) -> str | None:
            node = tr.select_one(f"td.{css}")
            value = _clean(node.get_text(" ", strip=True)) if node else ""
            return value or None

        date_text = cell("class_dateFrom")
        attachments = []
        for a in tr.select("a[href]"):
            attachment = urljoin(page_url, a["href"])
            if attachment != url and urlparse(attachment).hostname == urlparse(BOARD_URL).hostname:
                attachments.append({"titulo": _clean(a.get_text(" ", strip=True)), "url": attachment})
        rows.append({
            "id": "vila-rodona-board-" + hashlib.sha256(f"{urlparse(BOARD_URL).netloc}|{document_id}".encode()).hexdigest()[:24],
            "fuente": "vila_rodona_eadministracio",
            "sede": urlparse(BOARD_URL).netloc,
            "documento_id": document_id,
            "url": url,
            "titulo": title,
            "expediente": cell("class_folderCode"),
            "procedimiento": cell("class_folderName"),
            "categoria": cell("class_boardCategory"),
            "descripcion": cell("class_description"),
            "fecha_publicacion": _date(date_text),
            "adjuntos": attachments,
        })

    next_url = None
    for a in soup.select("a[rel~=next][href], a[aria-label*=iguiente][href], a[title*=iguiente][href]"):
        next_url = urljoin(page_url, a.get("href", ""))
        break
    if next_url is None:
        for a in soup.select("a[href]"):
            label = _clean(a.get_text(" ", strip=True)).casefold()
            if label in {"següent", "següent pàgina", "siguiente", "siguiente página", "next", "next page", "›", "»"}:
                next_url = urljoin(page_url, a["href"])
                break
    if next_url and urlparse(next_url).netloc != urlparse(BOARD_URL).netloc:
        raise ValueError("Enllaç de paginació fora del domini oficial")
    return rows, next_url


def parse_preview_attachments(html: str, preview_url: str) -> list[dict]:
    """Extract the public PDF preview embedded in an official notice page."""
    soup = BeautifulSoup(html, "html.parser")
    found = []
    for frame in soup.select("iframe[src]"):
        url = urljoin(preview_url, frame["src"])
        if urlparse(url).hostname == urlparse(BOARD_URL).hostname and "/preview/pdf/" in urlparse(url).path:
            found.append({"titulo": _clean(frame.get("title", "Document adjunt")), "url": url})
    return found


def parse_poum_page(html: str) -> list[dict]:
    """Return the municipal POUM record only when approval and RPUC link exist."""
    soup = BeautifulSoup(html, "html.parser")
    text = _clean(soup.get_text(" ", strip=True))
    if "va ser aprovat definitivament" not in text or "20 de setembre del 2018" not in text:
        raise ValueError("No consta l'aprovació definitiva esperada del POUM de Vila-rodona")
    links = [urljoin(POUM_PAGE, a.get("href", "")) for a in soup.select("a[href]")]
    rpuc = next((url for url in links if "codiPublic=2012/049321/T" in url), None)
    if not rpuc:
        raise ValueError("El registre oficial del POUM ja no és enllaçat des de la pàgina municipal")
    docs = [{"titulo": _clean(a.get_text(" ", strip=True)), "url": urljoin(POUM_PAGE, a["href"])}
            for a in soup.select("a[href]")
            if "normativa_poum.pdf" in a.get("href", "")]
    return [{
        "id": "vila-rodona-proy-" + hashlib.sha256(rpuc.encode()).hexdigest()[:18],
        "municipio": "Vila-rodona", "codigo_ine": "43170",
        "titulo": "Pla d'Ordenació Urbanística Municipal de Vila-rodona (POUM)",
        "tipo": "planeamiento_urbanistico", "fase": "aprobación definitiva",
        "fecha": None, "fecha_aprob": "2018-09-20", "fecha_publicacion": None,
        "url": POUM_PAGE, "url_documento": rpuc,
        "documentos": docs, "source": "ayuntamiento", "origen": "planejament_municipal",
        "publication_ready": False, "geometry_status": "No se verificó geometría de proyectos individuales",
    }]


class VilaRodonaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.vila-rodona.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"URL de tablón no reconocida: {board_url}")
        url = BOARD_URL
        visited: set[str] = set()
        by_id: dict[str, dict] = {}
        board_pages = 0
        truncated = False
        while url:
            if url in visited or board_pages >= MAX_PAGES:
                truncated = True
                break
            visited.add(url)
            try:
                response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-vila-rodona/1.0"})
                response.raise_for_status()
                rows, next_url = parse_board_page(response.text, response.url)
            except Exception:
                if board_pages == 0:
                    raise
                truncated = True
                break
            board_pages += 1
            for row in rows:
                by_id.setdefault(row["id"], row)
            url = next_url
        # The notice preview exposes the actual PDF through a public iframe.
        # Keep the board row even if a preview fails, but mark the read partial.
        for row in list(by_id.values()):
            try:
                response = requests.get(row["url"], timeout=30,
                                        headers={"User-Agent": "homes-municipio-vila-rodona/1.0"})
                response.raise_for_status()
                row["adjuntos"] = parse_preview_attachments(response.text, response.url)
            except Exception:
                truncated = True
        return BoardResult(board_url=BOARD_URL, anuncios=list(by_id.values()), clicks=max(0, board_pages - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(POUM_PAGE, timeout=30, verify=False,
                               headers={"User-Agent": "homes-municipio-vila-rodona/1.0"})
        response.raise_for_status()
        rows = parse_poum_page(response.text)
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": POUM_PAGE, "planning_source": RPUC_RECORD,
                "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
