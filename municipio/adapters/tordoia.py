"""Read Tordoia's public e-office notice board and planning inventory."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

BOARD = "https://sede.tordoia.gal/sxc/es/informacion/tablon/index.html"
PLANNING = "https://www.tordoia.es/pxom-2/"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_ID = re.compile(r"ANUNCIO_PROG_(\d+)")


def _iso(value):
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_notice_list(page, page_url):
    soup = BeautifulSoup(page, "html.parser")
    records = {}
    for a in soup.select('a[href*="ANUNCIO_PROG_"]'):
        target = urljoin(page_url, a["href"])
        parsed = urlparse(target)
        match = _ID.search(parsed.path)
        if parsed.hostname != "sede.tordoia.gal" or not match:
            continue
        block = a.find_parent(class_="noticia") or a.parent
        text = block.get_text(" ", strip=True)
        # Listing item includes office, explicit publication date and title.
        date = _iso(text)
        title_node = block.select_one("p")
        title = title_node.get_text(" ", strip=True) if title_node else a.get_text(" ", strip=True)
        key = match.group(1)
        records[key] = {"id": "tordoia-board-" + key, "fuente": "tablon_municipal",
                        "url": target, "titulo": title, "fecha_publicacion": date,
                        "pagina_fuente": page_url}
    return list(records.values())


def parse_notice_detail(page, notice):
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text(" ", strip=True)
    title = soup.select_one("p.top40")
    if title:
        notice["titulo"] = title.get_text(" ", strip=True)
    office = soup.select_one(".fondoContendor h2")
    if office:
        notice["categoria"] = office.get_text(" ", strip=True)
    expediente = re.search(r"EXP\s*:\s*([^ ]+)", text, re.I)
    if expediente:
        notice["expediente"] = expediente.group(1)
    # Detail carries the exact title and any source attachment / signed receipt.
    ident = _ID.search(urlparse(notice["url"]).path)
    for a in soup.select('a[href]'):
        href = urljoin(notice["url"], a["href"])
        if urlparse(href).hostname != "sede.tordoia.gal":
            continue
        label = a.get_text(" ", strip=True)
        if "/downloads/Tablon/" in href:
            notice.setdefault("adjuntos", []).append({"titulo": label, "url": href})
    if ident:
        dates = re.findall(r"\d{1,2}/\d{1,2}/\d{2,4}", text)
        if dates and not notice.get("fecha_publicacion"):
            notice["fecha_publicacion"] = _iso(dates[0])
    return notice


class TordoiaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url):
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})
        announcements = {}
        visited = []
        truncated = False
        cap_seen = False
        page_num = 1
        while page_num <= 100:
            url = board_url + ("&" if "?" in board_url else "?") + f"page={page_num}"
            response = session.get(url, timeout=30)
            response.raise_for_status()
            visited.append(url)
            cap_seen = cap_seen or "100 anuncios más recientes" in response.text or "100 anuncios" in response.text
            if "Tablón de anuncios" not in response.text and "Taboleiro de anuncios" not in response.text:
                truncated = True
                break
            rows = parse_notice_list(response.text, url)
            if not rows:
                # The e-office has an explicit, stable final empty page after its numbered archive.
                break
            for row in rows:
                announcements.setdefault(row["id"], row)
            page_num += 1
        else:
            truncated = True
        # Detail pages expose files, expediente and fuller notice metadata.
        for row in announcements.values():
            try:
                response = session.get(row["url"], timeout=30)
                response.raise_for_status()
                parse_notice_detail(response.text, row)
            except requests.RequestException:
                truncated = True
        # The board says it only shows the 100 most recent and directs readers to
        # its search form for older notices; that form cannot enumerate the archive.
        truncated = truncated or cap_seen
        self.visited_notice_pages = visited
        return type("BoardResult", (), {"board_url": board_url, "anuncios": list(announcements.values()),
                                          "clicks": max(0, len(visited)-1), "truncated": truncated})()

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(PLANNING, timeout=30, headers={"User-Agent": "homes-municipio/1.0"})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        link = soup.find("a", href=re.compile(r"modificacion-puntual-no-01-do-pxom-de-tordoia"))
        rows = []
        if link:
            url = urljoin(response.url, link["href"])
            key = hashlib.sha256(url.encode()).hexdigest()[:16]
            rows.append({"id": "tordoia-plan-" + key, "municipio": "Tordoia", "codigo_ine": "15084",
                         "titulo": link.get_text(" ", strip=True), "tipo": "modificacion_planeamiento_urbanistico",
                         "url": url, "inventory_url": PLANNING, "source": "ayuntamiento",
                         "origen": "inventario_pxom_municipal", "publication_ready": False,
                         "geometry_status": "unavailable"})
        output = Path(out_jsonl); output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(__import__("json").dumps(r, ensure_ascii=False)+"\n" for r in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "coverage": "municipal_pxom_inventory"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
