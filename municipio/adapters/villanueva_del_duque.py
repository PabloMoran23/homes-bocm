"""Public municipal notice feeds for Villanueva del Duque."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup, Comment

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://sede.eprinsa.es/vnuevadq/tablon-de-edictos"
BANDO_URL = "https://www.bandomovil.com/web_widget.php?municipio=villanuevadelduque&pag=1"
WP_BANDOS_URL = "https://www.villanuevadelduque.com/category/bandos/"
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(r"\b(\d{1,2})[-/ ]([A-Za-zÁÉÍÓÚáéíóú]+)[-/ ](\d{4})(?:\s+(\d{1,2}):(\d{2}))?\b")


def _published_date(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    day, month, year = int(match.group(1)), _MONTHS.get(match.group(2).lower()), int(match.group(3))
    if not month:
        return None
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_bando_page(page: str, page_url: str) -> list[dict]:
    """Parse one publicly exposed BandoMovil archive page, without subject filters."""
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for card in soup.select("a.evento[href]"):
        href = urljoin(page_url, card.get("href", ""))
        query = parse_qs(urlparse(href).query)
        doc_id = (query.get("id") or [None])[0]
        if not doc_id or (query.get("sec") or [""])[0].lower() != "bando":
            continue
        title = card.get("title") or (card.select_one("h6").get_text(" ", strip=True) if card.select_one("h6") else "")
        article = card.select_one("article")
        description = article.get_text(" ", strip=True) if article else ""
        spans = card.select("div[style*='justify-content: space-between'] span p")
        date_text = spans[0].get_text(" ", strip=True) if spans else ""
        category = spans[1].get_text(" ", strip=True) if len(spans) > 1 else None
        attachments = []
        # Some attachments are embedded in HTML comments by the public widget.
        for comment in card.find_all(string=lambda value: isinstance(value, Comment)):
            for path in re.findall(r"(?:src|href)=[\"']([^\"']+)[\"']", str(comment), re.I):
                target = urljoin(page_url, path)
                if "/userfiles/" in urlparse(target).path.lower() and urlparse(target).path.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".jpg", ".png")):
                    attachments.append({"url": target})
        rec = {
            "id": f"villanueva-del-duque-bandomovil-{doc_id}",
            "fuente": "bandomovil_municipal_bando",
            "canal": "Villanueva del Duque Informa (BandoMovil)",
            "documento_id": doc_id,
            "url": href,
            "url_listado": page_url,
            "titulo": title.strip(),
            "descripcion": description,
            "categoria": category or None,
            "fecha_publicacion": _published_date(date_text),
            "adjuntos": attachments,
        }
        records.append(rec)
    return records


def _has_pagination(soup: BeautifulSoup, current: int) -> bool:
    return any(
        (parse_qs(urlparse(urljoin(BANDO_URL, a.get("href", ""))).query).get("pag") or [""])[0].isdigit()
        and int((parse_qs(urlparse(urljoin(BANDO_URL, a.get("href", ""))).query).get("pag") or ["0"])[0]) > current
        for a in soup.select("a[href]")
    )


def parse_wordpress_bandos_page(page: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for article in soup.select("article"):
        link = article.select_one("h1 a[href], h2 a[href], h3 a[href], .entry-title a[href]")
        if not link:
            continue
        url = urljoin(page_url, link.get("href", ""))
        title = link.get_text(" ", strip=True)
        excerpt = article.select_one(".entry-summary, .entry-content, .excerpt")
        date_node = article.select_one("time[datetime]")
        date = None
        if date_node:
            try:
                date = datetime.fromisoformat(date_node["datetime"].replace("Z", "+00:00")).date().isoformat()
            except ValueError:
                date = None
        key = "villanueva-del-duque-wordpress-" + hashlib.sha256(url.encode()).hexdigest()[:20]
        records.append({
            "id": key, "fuente": "web_municipal_bandos", "canal": "Archivo municipal Bandos (WordPress)", "titulo": title,
            "url": url, "url_listado": page_url,
            "descripcion": excerpt.get_text(" ", strip=True) if excerpt else "",
            "categoria": "Bandos", "fecha_publicacion": date, "adjuntos": [],
        })
    return records


class VillanuevaDelDuqueAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures the municipal Bando archive; the EPRINSA shell is currently empty."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-villanueva-del-duque/1.0"}
        records: dict[str, dict] = {}
        visited: set[str] = set()
        page_no = 1
        # EPRINSA is the canonical board URL. Its live response is an SPA shell
        # with no server-rendered board entries; preserve that source gap even
        # when the town's public Bando archive is fully readable.
        try:
            official = session.get(board_url, timeout=30, headers=headers)
            official.raise_for_status()
            official_soup = BeautifulSoup(official.text, "html.parser")
            primary_board_available = bool(official_soup.select("a[href*='edicto'], .bulletin, .anuncio"))
        except requests.RequestException:
            primary_board_available = False
        truncated = not primary_board_available
        while page_no <= 100:
            url = f"https://www.bandomovil.com/web_widget.php?municipio=villanuevadelduque&pag={page_no}"
            if url in visited:
                truncated = True
                break
            visited.add(url)
            try:
                response = session.get(url, timeout=30, headers=headers)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            soup = BeautifulSoup(response.text, "html.parser")
            rows = parse_bando_page(response.text, response.url)
            if not rows:
                # The archive's final page is confirmed by its own pagination controls.
                if page_no == 1 or _has_pagination(soup, page_no):
                    truncated = True
                break
            for row in rows:
                records.setdefault(row["id"], row)
            if not _has_pagination(soup, page_no):
                break
            page_no += 1
        else:
            truncated = True

        # The town's own WordPress site exposes a separate, paginated Bandos
        # category archive. Capture it too, including article attachment links.
        wp_url = WP_BANDOS_URL
        wp_seen: set[str] = set()
        wp_pages = 0
        while wp_url and wp_pages < 100:
            if wp_url in wp_seen:
                truncated = True
                break
            wp_seen.add(wp_url)
            try:
                response = session.get(wp_url, timeout=30, headers=headers)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            soup = BeautifulSoup(response.text, "html.parser")
            posts = parse_wordpress_bandos_page(response.text, response.url)
            if not posts:
                truncated = True
                break
            for row in posts:
                try:
                    detail = session.get(row["url"], timeout=30, headers=headers)
                    detail.raise_for_status()
                    detail_soup = BeautifulSoup(detail.text, "html.parser")
                    content = detail_soup.select_one(".entry-content, .article-content-wrap, article .post-content")
                    if content:
                        row["descripcion"] = content.get_text(" ", strip=True)
                        for anchor in content.select("a[href]"):
                            target = urljoin(detail.url, anchor["href"])
                            if urlparse(target).path.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".jpg", ".png")):
                                row["adjuntos"].append({"titulo": anchor.get_text(" ", strip=True), "url": target})
                        for image in content.select("img[src]"):
                            target = urljoin(detail.url, image["src"])
                            if "/wp-content/uploads/" in urlparse(target).path.lower():
                                row["adjuntos"].append({"titulo": image.get("alt") or "", "url": target})
                except requests.RequestException:
                    truncated = True
                records.setdefault(row["id"], row)
            wp_pages += 1
            next_link = soup.select_one("a.next, a[rel='next']")
            wp_url = urljoin(response.url, next_link["href"]) if next_link and next_link.get("href") else ""
        if wp_url:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(visited) - 1) + max(0, wp_pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "disabled": not rows}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
