"""Official notices and planning register for San Cristóbal de Entreviñas."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


MUNICIPAL_NOTICES = "https://aytosancristobale.es/index.php/tablon-de-anuncios"
PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?"
    "bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=49&municipio=187"
)
PLANNING_HOST = "servicios.jcyl.es"
MUNICIPAL_HOST = "aytosancristobale.es"
_DATE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")
_SLUG_ID = re.compile(r"/(\d+)-[^/]+/?$")


def _iso_date(value: str | None) -> str | None:
    match = _DATE.fullmatch((value or "").strip())
    if not match:
        return None
    day, month, year = (int(x) for x in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _clean(value: str) -> str:
    return " ".join(value.split())


def parse_municipal_archive(html: str, page_url: str) -> tuple[list[dict], list[str]]:
    """Parse all notice article links and exposed Joomla pagination links."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select('a[href*="/index.php/tablon-de-anuncios/"]'):
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname != MUNICIPAL_HOST:
            continue
        match = _SLUG_ID.search(parsed.path)
        title = _clean(anchor.get_text(" ", strip=True))
        if not match or not title:
            continue
        item_id = "sancristobal-web-notice-" + match.group(1)
        records.setdefault(item_id, {
            "id": item_id,
            "fuente": "web_municipal",
            "titulo": title,
            "url": url,
            "pagina_listado": page_url,
        })
    next_pages: list[str] = []
    for anchor in soup.select(".pagination a[href], nav[aria-label*=pagination] a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname != MUNICIPAL_HOST or not parsed.path.startswith("/index.php/tablon-de-anuncios"):
            continue
        params = parse_qs(parsed.query)
        if "start" in params or anchor.get("rel") == ["next"] or "siguiente" in _clean(anchor.get_text()).lower():
            next_pages.append(target)
    return list(records.values()), list(dict.fromkeys(next_pages))


def parse_municipal_article(html: str, article_url: str, list_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    title = _clean(soup.title.get_text(" ", strip=True)) if soup.title else ""
    article = soup.select_one(".item-page, article, .com-content-article") or soup
    heading = article.select_one("h1, h2")
    if heading and _clean(heading.get_text(" ", strip=True)):
        title = _clean(heading.get_text(" ", strip=True))
    match = _SLUG_ID.search(urlparse(article_url).path)
    if not match or not title:
        raise ValueError(f"Municipal notice page lacks stable article identity/title: {article_url}")
    description = _clean(article.get_text(" ", strip=True))
    if len(description) > 4000:
        description = description[:4000]
    attachments = []
    for anchor in article.select("a[href]"):
        target = urljoin(article_url, anchor["href"])
        if target == article_url or urlparse(target).hostname != MUNICIPAL_HOST:
            continue
        label = _clean(anchor.get_text(" ", strip=True))
        if any(ext in urlparse(target).path.lower() for ext in (".pdf", ".doc", ".odt", ".zip")) or "documentacion/" in urlparse(target).path.lower():
            attachments.append({"titulo": label or target.rsplit("/", 1)[-1], "url": target})
    # Keep attachment links unique and stable in source order.
    attachments = list({item["url"]: item for item in attachments}.values())
    published = None
    for selector in (".published", ".created", "time[datetime]"):
        node = soup.select_one(selector)
        if node:
            raw = node.get("datetime") or node.get_text(" ", strip=True)
            published = _iso_date(raw) or (raw[:10] if re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", raw) else None)
            if published:
                break
    row = {
        "id": "sancristobal-web-notice-" + match.group(1),
        "fuente": "web_municipal",
        "titulo": title,
        "url": article_url,
        "pagina_listado": list_url,
        "categoria": "Tablón de anuncios",
        "descripcion": description,
        "adjuntos": attachments,
    }
    if published:
        row["fecha_publicacion"] = published
    return row


def parse_planning_register(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    text = _clean(soup.get_text(" ", strip=True))
    if "SAN CRISTÓBAL DE ENTREVIÑAS" not in text.upper() or "Código INE: 49187" not in text:
        raise ValueError("PLAU response does not confirm municipality INE 49187")
    rows = []
    for tr in soup.select("tr"):
        cells = tr.find_all(["td", "th"], recursive=False)
        if len(cells) < 5:
            continue
        values = [_clean(cell.get_text(" ", strip=True)) for cell in cells]
        if len(values) < 5 or not values[4]:
            continue
        publication = _iso_date(values[2])
        agreement = _iso_date(values[3])
        if not publication and not agreement:
            continue
        title = values[4]
        key_text = "|".join((values[0], values[1], publication or "", agreement or "", title))
        key = "sancristobal-plan-" + hashlib.sha256(key_text.encode("utf-8")).hexdigest()[:20]
        rows.append({
            "id": key,
            "municipio": "San Cristóbal de Entreviñas",
            "codigo_ine": "49187",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "instrumento": values[0],
            "documento": values[1],
            "fecha_publicacion": publication,
            "fecha_acuerdo": agreement,
            "url": PLANNING_URL,
            "source": "Junta de Castilla y León",
            "origen": "registro_PLAU_municipal",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("PLAU municipality list has no dated planning records")
    return rows


class SanCristobalDeEntrevinasAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://aytosancristobale.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the public Gestiona board and the town's dedicated notice archive."""
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-san-cristobal-de-entrevinas/1.0")})
        archive_url = self.config.get("municipal_notices_url", MUNICIPAL_NOTICES)
        seen_pages: set[str] = set()
        pending = [archive_url]
        index: dict[str, dict] = {}
        truncated = board.truncated
        while pending:
            current = pending.pop(0)
            if current in seen_pages:
                truncated = True
                continue
            seen_pages.add(current)
            try:
                response = session.get(current, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != MUNICIPAL_HOST:
                    raise ValueError("Municipal archive redirected outside official host")
                cards, next_pages = parse_municipal_archive(response.text, response.url)
                for url in next_pages:
                    if url not in seen_pages and url not in pending:
                        pending.append(url)
                for card in cards:
                    detail = session.get(card["url"], timeout=30)
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname != MUNICIPAL_HOST:
                        raise ValueError("Municipal notice redirected outside official host")
                    record = parse_municipal_article(detail.text, detail.url, response.url)
                    index.setdefault(record["id"], record)
            except Exception:
                truncated = True
                break
        merged = {row["id"]: row for row in board.anuncios}
        merged.update(index)
        return BoardResult(board_url=board_url, anuncios=list(merged.values()), clicks=board.clicks + max(0, len(seen_pages) - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        url = self.config.get("planning_url", PLANNING_URL)
        response = requests.get(url, timeout=30, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-san-cristobal-de-entrevinas/1.0")})
        response.raise_for_status()
        if urlparse(response.url).hostname != PLANNING_HOST:
            raise ValueError("PLAU redirected outside official Castilla y León host")
        rows = parse_planning_register(response.text)
        return {**self._write(out_jsonl, rows), "source": url, "publication_ready": False, "coverage": "municipal_PLAU_register"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
