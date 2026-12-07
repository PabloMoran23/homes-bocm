"""Capture the official Ezcabarte notice board and its municipal archive."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sedeelectronica.ezcabarte.es/tablondeanuncios/"
RSS = "https://sedeelectronica.ezcabarte.es/tablondeanuncios/tablon_rss.aspx"
ARCHIVES = ("https://ezcabarte.animsa.es/anuncios/", "https://ezcabarte.animsa.es/eu/anuncios/")
USER_AGENT = "homes-municipio-ezcabarte/1.0"
MAX_ARCHIVE_PAGES = 100


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)) if node else ""


def parse_board(html: str, board_url: str = BOARD) -> list[dict]:
    """Parse the public Sedipualb@ current-notice listing."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for row in soup.select("#ctl00_ctl00_cphM_cph_pnlAnuncios tbody tr"):
        link = row.select_one("a[href*='anuncio.aspx?id=']")
        cells = row.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        title = _text(cells[2])
        match = re.search(r"[?&]id=(\d+)", link["href"])
        if not title or not match:
            continue
        dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", _text(cells[1]))
        rows.append({
            "id": f"ezcabarte-sedipualba-{match.group(1)}",
            "fuente": "sedipualba",
            "sistema_origen": "Sedipualb@",
            "fuente_url": board_url,
            "url": urljoin(board_url, link["href"]),
            "documento_id": match.group(1),
            "titulo": title,
            "fecha_publicacion": _iso(dates[0]) if dates else None,
            "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None,
        })
    return rows


def parse_archive(html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one Spanish/Basque municipal archive page and its next link."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for item in soup.select("article, .type-anuncios"):
        link = item.select_one("h2 a[href], h3 a[href]") or item.select_one("a[href*='/anuncios/']")
        if not link:
            continue
        url = urljoin(page_url, link.get("href", ""))
        if urlparse(url).hostname != "ezcabarte.animsa.es" or "/anuncios/" not in urlparse(url).path:
            continue
        title = _text(link)
        if not title:
            continue
        date_node = item.select_one("time[datetime], time, .fecha, .entry-date, .pieNoticia .pull-right")
        date = _iso((date_node.get("datetime") if date_node else None) or _text(date_node))
        category = _text(item.select_one(".cat-links, .categoria, .anuncio-categoria, .pieNoticia a")) or None
        canonical = url.split("?")[0].replace("/eu/anuncios/", "/anuncios/")
        rows.append({
            "id": "ezcabarte-animsa-" + hashlib.sha256(canonical.encode()).hexdigest()[:20],
            "fuente": "animsa_archivo",
            "sistema_origen": "ANIMSA WordPress",
            "fuente_url": page_url,
            "url": url.split("?")[0],
            "titulo": title,
            "fecha_publicacion": date,
            "categoria": category,
        })
    next_link = soup.select_one("a.next.page-numbers, a[rel='next'], .nav-links a.next")
    if not next_link:
        next_link = next((a for a in soup.select("a[href]") if _text(a).lower() in {"siguiente", "hurrengoa"}), None)
    next_url = urljoin(page_url, next_link["href"]) if next_link and next_link.get("href") else None
    return rows, next_url


def _details(row: dict, session: requests.Session) -> dict:
    """Enrich an item with explicitly published details and document links."""
    response = session.get(row["url"], timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    text = _text(soup)
    body = soup.select_one(".contenido.content, .entry-content, #contenido")
    if body and _text(body):
        row["descripcion"] = _text(body)
    for label, key in (("Código de anuncio:", "codigo_anuncio"), ("Procedimiento:", "procedimiento"), ("Categoría:", "categoria")):
        match = re.search(re.escape(label) + r"\s*([^|]{1,160}?)(?=\s+(?:Código de anuncio:|Procedimiento:|Categoría:|Documentos del anuncio|EZCABARTE -)|$)", text, re.I)
        if match and match.group(1).strip():
            row[key] = match.group(1).strip()
    attachments = []
    for link in soup.select("a[href]"):
        href = urljoin(row["url"], link["href"])
        if "/documento.aspx?" in href or urlparse(href).path.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx")):
            attachments.append({"titulo": _text(link) or row["titulo"], "url": href})
    if attachments:
        row["adjuntos"] = attachments
    return row


class EzcabarteAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        collected: dict[str, dict] = {}
        clicks = 0
        truncated = False
        # Current notices from the municipality's explicitly linked official electronic seat.
        response = session.get(board_url, timeout=30)
        response.raise_for_status()
        current = parse_board(response.text, board_url)
        if not current and "pnlAnuncios" not in response.text:
            raise RuntimeError(f"El tablón oficial no devolvió un listado reconocible: {board_url}")
        for row in current:
            row["categoria"] = None  # The source list has no displayed category; don't infer one.
            try:
                _details(row, session)
            except requests.RequestException:
                truncated = True
            collected[row["id"]] = row
        # The seat links a public RSS feed; union it with the visible board in
        # case one endpoint is temporarily ahead of the other.
        try:
            feed_response = session.get(RSS, timeout=30)
            feed_response.raise_for_status()
            feed_root = ET.fromstring(feed_response.content)
            for item in feed_root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                url = (item.findtext("link") or "").strip()
                if not title or not url:
                    continue
                match = re.search(r"[?&]id=(\d+)", url)
                if not match:
                    continue
                pub = item.findtext("pubDate") or ""
                try:
                    date = datetime.strptime(pub.strip(), "%a, %d %b %Y %H:%M:%S GMT").date().isoformat()
                except ValueError:
                    date = None
                row = {
                    "id": f"ezcabarte-sedipualba-{match.group(1)}",
                    "fuente": "sedipualba",
                    "sistema_origen": "Sedipualb@ RSS",
                    "fuente_url": RSS,
                    "url": url,
                    "documento_id": match.group(1),
                    "titulo": title,
                    "fecha_publicacion": date,
                }
                if row["id"] not in collected:
                    try:
                        _details(row, session)
                    except requests.RequestException:
                        truncated = True
                    collected[row["id"]] = row
        except (requests.RequestException, ET.ParseError):
            truncated = True
        # Also traverse every public page in both language archives (WordPress archive pages).
        for start in ARCHIVES:
            page_url = start
            seen = set()
            for _ in range(MAX_ARCHIVE_PAGES):
                if page_url in seen:
                    truncated = True
                    break
                seen.add(page_url)
                try:
                    page = session.get(page_url, timeout=30)
                    page.raise_for_status()
                except requests.RequestException:
                    truncated = True
                    break
                rows, next_url = parse_archive(page.text, page_url)
                clicks += 1
                for row in rows:
                    # URLs identify the same publication across language archives.
                    canonical = row["url"].replace("/eu/anuncios/", "/anuncios/")
                    row["url"] = canonical
                    try:
                        _details(row, session)
                    except requests.RequestException:
                        truncated = True
                    collected.setdefault(row["id"], row)
                if not next_url:
                    break
                page_url = next_url
            else:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(collected.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "status": "ok"}

    def backfill_licencias(self, out_jsonl: Path):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
