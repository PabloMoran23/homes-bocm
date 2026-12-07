"""Official Chimeneas planning documents and disabled licence inventory."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SOURCE = "https://www.chimeneas.es/ayuntamiento/plan-de-ordenacion-urbana/"
NOTICE_ARCHIVE = "https://www.chimeneas.es/participacion/anuncios/"
HOST = "www.chimeneas.es"
ALLOWED_PATH = "/export/sites/Chimeneas/.galleries/Plan-de-Ordenacion-Urbana-Documentos/"
MONTHS = {"enero": "01", "febrero": "02", "marzo": "03", "abril": "04", "mayo": "05", "junio": "06", "julio": "07", "agosto": "08", "septiembre": "09", "octubre": "10", "noviembre": "11", "diciembre": "12"}


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._href: str | None = None
        self._parts: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._parts = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            title = " ".join("".join(self._parts).split())
            self.links.append((title, self._href))
            self._href = None
            self._parts = []


def parse_planning_documents(document: str, source_url: str = SOURCE) -> list[dict]:
    """Return the official plan files linked from the municipal inventory."""
    parser = _Links()
    parser.feed(document)
    records: dict[str, dict] = {}
    for title, href in parser.links:
        target = urljoin(source_url, href)
        parsed = urlparse(target)
        if (parsed.scheme != "https" or parsed.hostname != HOST
                or not parsed.path.startswith(ALLOWED_PATH) or not parsed.path.lower().endswith(".pdf")):
            continue
        if not title:
            continue
        canonical = target.split("?", 1)[0]
        identity = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
        records.setdefault(identity, {
            "id": f"chimeneas-plan-{identity}",
            "municipio": "Chimeneas",
            "codigo_ine": "18061",
            "titulo": title,
            "tipo": "instrumento_planeamiento",
            "url": canonical,
            "inventory_url": source_url,
            "source": "ayuntamiento",
            "origen": "documentos_planeamiento_municipal",
            "fecha": None,
            "fecha_publicacion": None,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El inventario municipal no vincula geometría a estos documentos",
        })
    if not records:
        raise ValueError("El inventario municipal ya no expone documentos oficiales de planeamiento")
    return list(records.values())


class ChimeneasAyuntamientoAdapter(AyuntamientoAdapter):
    @staticmethod
    def _key(text: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read Gestiona plus the municipal site's exposed notice archive.

        Gestiona remains the complete active board. The municipal archive adds
        an older notice with its source PDF; cards already represented by their
        matching Gestiona attachment titles are omitted as duplicates.
        """
        result = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4),
                            insecure_ssl=self.config.get("insecure_ssl") is True)
        by_id = {row["id"]: row for row in result.anuncios}
        known_titles = {self._key(str(row.get("titulo") or "")) for row in result.anuncios}
        truncated = result.truncated
        try:
            listing = requests.get(NOTICE_ARCHIVE, timeout=30, headers={"User-Agent": "homes-municipio-chimeneas/1.0"})
            listing.raise_for_status()
            if urlparse(listing.url).hostname != HOST:
                raise ValueError("Redirección inesperada en el archivo municipal de anuncios")
            soup = BeautifulSoup(listing.text, "html.parser")
            entries = []
            for link in soup.select('a[href*="/participacion/anuncios/"]'):
                target = urljoin(listing.url, link["href"])
                parsed = urlparse(target)
                if parsed.hostname != HOST or parsed.path.rstrip("/") == "/participacion/anuncios":
                    continue
                title = link.get_text(" ", strip=True)
                if title:
                    entries.append((title, target))
            # The site's homepage presents the same links in several widgets.
            entries = list(dict.fromkeys(entries))
            for _listing_title, article_url in entries[:100]:
                try:
                    article = requests.get(article_url, timeout=30, headers={"User-Agent": "homes-municipio-chimeneas/1.0"})
                    article.raise_for_status()
                    if urlparse(article.url).hostname != HOST:
                        raise ValueError("Redirección inesperada en un anuncio municipal")
                    page = BeautifulSoup(article.text, "html.parser")
                    heading = page.select_one(".formatter.noticia h1.tituloCabecera")
                    title = heading.get_text(" ", strip=True) if heading else _listing_title
                    content = page.select_one(".formatter.noticia") or page
                    body = content.get_text(" ", strip=True)
                    date_match = re.search(r"(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo)?\s*(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(\d{4})", body, re.I)
                    published = None
                    if date_match:
                        day, month, year = date_match.groups()
                        published = f"{int(year):04d}-{MONTHS[month.lower()]}-{int(day):02d}"
                    attachments = []
                    for anchor in content.select('a[href]'):
                        label = anchor.get_text(" ", strip=True)
                        target = urljoin(article.url, anchor["href"])
                        parsed_target = urlparse(target)
                        if parsed_target.hostname == HOST and parsed_target.path.lower().endswith(".pdf") and label:
                            attachments.append({"titulo": label, "url": target})
                    meaningful = [item for item in attachments if self._key(item["titulo"]) not in {"descargar en pdf", "descargar pdf"}]
                    if meaningful and all(self._key(item["titulo"].rsplit(".", 1)[0]) in known_titles for item in meaningful):
                        continue
                    if self._key(title) in known_titles:
                        continue
                    identity = hashlib.sha256(article.url.split("?", 1)[0].encode("utf-8")).hexdigest()[:20]
                    record = {
                        "id": f"chimeneas-web-anuncio-{identity}",
                        "fuente": "web_municipal",
                        "origen_fuente": "archivo_municipal_anuncios",
                        "sede": HOST,
                        "url": article.url.split("?", 1)[0],
                        "titulo": title,
                        "fecha_publicacion": published,
                        "adjuntos": attachments,
                    }
                    by_id.setdefault(record["id"], record)
                    known_titles.add(self._key(title))
                except (requests.RequestException, ValueError):
                    truncated = True
            if len(entries) > 100:
                truncated = True
        except (requests.RequestException, ValueError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=result.clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(SOURCE, timeout=30, headers={"User-Agent": "homes-municipio-chimeneas/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != HOST:
            raise ValueError("Redirección inesperada en el inventario de planeamiento")
        rows = parse_planning_documents(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
