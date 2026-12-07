"""Public notice and planning inventories for Estella-Lizarra."""
from __future__ import annotations

import hashlib
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BASE = "https://sedeelectronica.estella-lizarra.com"
BOARD = BASE + "/tablondeanuncios/"
CURRENT = BOARD + "default.aspx"
ARCHIVE = CURRENT + "?pub=false"
RSS = BOARD + "tablon_rss.aspx"
OLD_BOARD = "https://www.estella-lizarra.com/actualidad/tablon/"
PLANNING = "https://www.estella-lizarra.com/servicios/urbanismo/"
USER_AGENT = "homes-municipio-estella-lizarra/1.0"
DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")


def _iso(value: str | None) -> str | None:
    match = DATE.search(value or "")
    if not match:
        return None
    try:
        return datetime(*(int(x) for x in (match.group(3), match.group(2), match.group(1)))).date().isoformat()
    except ValueError:
        return None


def _stable_id(source: str, key: str) -> str:
    return "estella-" + hashlib.sha256(f"{source}|{key}".encode()).hexdigest()[:24]


def _text(node) -> str:
    return re.sub(r"\s+", " ", unescape(node.get_text(" ", strip=True))).strip()


def parse_board_page(body: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse all notice rows and an exposed next-page link, if the portal adds one."""
    soup = BeautifulSoup(body, "html.parser")
    rows = []
    for link in soup.select('a[href*="anuncio.aspx?id="]'):
        href = urljoin(page_url, link.get("href", ""))
        if urlparse(href).hostname != urlparse(BASE).hostname:
            continue
        match = re.search(r"[?&]id=(\d+)", href)
        if not match:
            continue
        row = link.find_parent("tr")
        title = link.get("title") or ""
        image = link.select_one("img[alt]")
        if image and image.get("alt"):
            title = image["alt"]
        if not title:
            title = _text(link)
        date = None
        if row:
            cells = row.find_all("td", recursive=False)
            for cell in cells:
                date = _iso(_text(cell)) or date
        if not title:
            continue
        rows.append({"id": _stable_id("sede", match.group(1)), "source_id": match.group(1),
                     "fuente_original": "Tablón electrónico municipal", "url": href,
                     "titulo": title, "fecha_publicacion": date})
    next_url = None
    for link in soup.select('a[rel~="next"], a[href]'):
        label = " ".join([_text(link), link.get("title", ""), link.get("aria-label", "")]).lower()
        if link.get("rel") and "next" in link.get("rel", []):
            next_url = urljoin(page_url, link.get("href", ""))
            break
        if re.search(r"\b(siguiente|next|>\s*$|»)", label) and link.get("href"):
            next_url = urljoin(page_url, link["href"])
            break
    return rows, next_url


def parse_detail(body: str, row: dict) -> dict:
    soup = BeautifulSoup(body, "html.parser")
    content = soup.select_one("#contenido") or soup
    text = _text(content)
    dates = re.search(r"Expuesto (?:actualmente|anteriormente) desde el día\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+al\s+(\d{1,2}/\d{1,2}/\d{4}))?", text, re.I)
    out = dict(row)
    if dates:
        out["fecha_publicacion"] = _iso(dates.group(1)) or out.get("fecha_publicacion")
        if dates.group(2):
            out["fecha_fin"] = _iso(dates.group(2))
    code = re.search(r"Código de anuncio:\s*(\w+)", text, re.I)
    if code:
        out["expediente"] = code.group(1)
    stamp = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})\s*(\d{1,2}:\d{2})?", text, re.I)
    if stamp:
        out["fecha_sello"] = _iso(stamp.group(1))
        if stamp.group(2):
            out["sello_tiempo"] = stamp.group(2)
    attachments = []
    for link in content.select("a[href]"):
        href = urljoin(row["url"], link["href"])
        if "/documento.aspx?" in href:
            attachments.append({"titulo": _text(link) or "Documento del anuncio", "url": href})
    if attachments:
        out["adjuntos"] = attachments
    out["descripcion"] = text[:4000]
    return out


def parse_rss(body: bytes | str) -> list[dict]:
    raw = body.encode("iso-8859-1") if isinstance(body, str) else body
    root = ET.fromstring(raw)
    rows = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        match = re.search(r"[?&]id=(\d+)", url)
        if not title or not match:
            continue
        try:
            date = datetime.strptime(item.findtext("pubDate") or "", "%a, %d %b %Y %H:%M:%S %Z").date().isoformat()
        except ValueError:
            date = None
        rows.append({"id": _stable_id("sede", match.group(1)), "source_id": match.group(1),
                     "fuente_original": "Tablón electrónico municipal (RSS)", "url": url,
                     "titulo": title, "fecha_publicacion": date})
    return rows


def parse_legacy_archive(body: str) -> list[dict]:
    """Capture older municipal tablón documents still exposed on the website."""
    soup = BeautifulSoup(body, "html.parser")
    rows = {}
    main = soup.select_one("main") or soup
    for link in main.select("a[href]"):
        url = urljoin(OLD_BOARD, link["href"])
        host = urlparse(url).hostname or ""
        if host not in {"www.estella-lizarra.com", "sedeelectronica.estella-lizarra.com", "bon.navarra.es"}:
            continue
        path = urlparse(url).path.lower()
        if not ("/wp-content/uploads/" in path or "/tablondeanuncios/anuncio.aspx" in path or "/anuncio/-/texto/" in path):
            continue
        title = _text(link)
        if not title:
            title = _text(link.parent)
        if not title:
            continue
        key = url.split("#", 1)[0]
        sede_id = re.search(r"/tablondeanuncios/anuncio\.aspx\?id=(\d+)", key)
        stable = _stable_id("sede", sede_id.group(1)) if sede_id else _stable_id("legacy", key)
        rows[stable] = {"id": stable, "source_id": sede_id.group(1) if sede_id else None,
                        "fuente_original": "Tablón histórico municipal", "url": key,
                        "titulo": title, "fecha_publicacion": None}
    return list(rows.values())


def parse_planning(body: str) -> list[dict]:
    """Turn named items on the municipality's urbanism inventory into projects."""
    soup = BeautifulSoup(body, "html.parser")
    main = soup.select_one("main") or soup
    content = main.select_one(".contenido.content.mb-3")
    if content is None:
        return []
    children = list(content.find_all(["p", "h3"], recursive=False))
    candidates = []
    generic = {"contacto", "documentación", "documentacion", "texto", "otros",
               "proyectos y planes de participación ciudadana ya finalizados"}
    for heading in children:
        title = _text(heading)
        if not title or title.lower() in generic or re.fullmatch(r"anuncio\.?\s*\d{1,2}/\d{1,2}/\d{4}", title, re.I):
            continue
        if heading.name == "p" and not heading.find("strong"):
            continue
        candidates.append((heading, title))
    rows = {}
    for index, (heading, title) in enumerate(candidates):
        docs = []
        stop = candidates[index + 1][0] if index + 1 < len(candidates) else None
        for sibling in heading.next_siblings:
            if sibling is stop:
                break
            if getattr(sibling, "name", None) == "hr":
                break
            if getattr(sibling, "name", None) and getattr(sibling, "select", None):
                for link in sibling.select("a[href]"):
                    url = urljoin(PLANNING, link["href"])
                    if urlparse(url).hostname == "www.estella-lizarra.com" and "/wp-content/uploads/" in urlparse(url).path:
                        docs.append({"titulo": _text(link) or title, "url": url})
        if not docs:
            continue
        key = title + "|" + "|".join(d["url"] for d in docs)
        rows[key] = {"id": _stable_id("planning", key), "municipio": "Estella-Lizarra",
                     "codigo_ine": "31097", "titulo": title,
                     "tipo": "planeamiento_urbanistico", "url": PLANNING,
                     "source": "ayuntamiento", "origen": "inventario_urbanismo_municipal",
                     "publication_ready": False, "geometry_status": "unavailable", "documentos": docs}
    return list(rows.values())


class EstellaLizarraAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the Sedipualba notice board and the municipality's historic mirror."""

    @staticmethod
    def _fetch(url: str) -> bytes:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=40) as response:
            if response.status != 200:
                raise OSError(f"HTTP {response.status} for {url}")
            return response.read()

    def read_anuncios(self, board_url: str) -> BoardResult:
        fetch = self.config.get("fetch") or self._fetch
        records: dict[str, dict] = {}
        failed = False
        pages = 0
        visited: set[str] = set()

        # Current notices and the board's publicly exposed previously published list.
        for start in (CURRENT, ARCHIVE):
            page_url = start
            while page_url:
                if page_url in visited or pages >= 100:
                    failed = True
                    break
                visited.add(page_url)
                try:
                    body = fetch(page_url).decode("utf-8", "replace")
                    rows, next_url = parse_board_page(body, page_url)
                    if not rows and "tabla gridview" not in body and "No se han encontrado" not in body:
                        raise ValueError("La respuesta no confirma un listado del tablón")
                    pages += 1
                    for row in rows:
                        records.setdefault(row["id"], row)
                    page_url = next_url
                except Exception:
                    failed = True
                    break

        # The RSS feed may expose items outside a rendered list page; union by board ID.
        try:
            for row in parse_rss(fetch(RSS)):
                records.setdefault(row["id"], row)
        except Exception:
            failed = True

        # The municipality points to its historic tablón archive; retain its official documents.
        try:
            for row in parse_legacy_archive(fetch(OLD_BOARD).decode("utf-8", "replace")):
                records.setdefault(row["id"], row)
        except Exception:
            failed = True

        # Enrich board notices with the official detail page fields and attachment links.
        for key, row in list(records.items()):
            if row.get("source_id"):
                try:
                    records[key] = parse_detail(fetch(row["url"]).decode("utf-8", "replace"), row)
                except Exception:
                    failed = True
        if not records:
            raise RuntimeError(f"Sin anuncios capturados desde fuentes oficiales; revisar {board_url}")
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages - 2),
                           truncated=failed)

    def _planning(self, output: Path):
        body = self._fetch(PLANNING).decode("utf-8", "replace")
        rows = parse_planning(body)
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(__import__("json").dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "coverage": "municipal_urbanism_inventory", "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path):
        return self._planning(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._planning(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se ha verificado un registro público de licencias"}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
