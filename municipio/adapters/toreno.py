"""Official Toreno planning record and Gestiona notice board configuration."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://toreno.net/normativa-municipal/"
PLAN_PDF = "https://toreno.net/wp-content/uploads/2020/12/0-MEMORIA-Toreno-AP-completa-sin-planos.pdf"
ARCHIVE_URL = "https://toreno.net/noticias/tablon-de-anuncios/"
BANDOS_URL = "https://toreno.net/bandos/"
MAX_ARCHIVE_PAGES = 100


class _PlanParser(HTMLParser):
    """Extract the published approval date and the official approved-plan PDF."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._text: list[str] = []
        self._href: str | None = None
        self._anchor: list[str] = []
        self.records: list[tuple[str, str]] = []
        self.page_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._anchor = []

    def handle_data(self, data: str) -> None:
        self.page_text.append(data)
        if self._href:
            self._anchor.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href:
            self.records.append((" ".join("".join(self._anchor).split()), self._href))
            self._href = None


def parse_plan(html: str) -> dict:
    parser = _PlanParser()
    parser.feed(html)
    text = " ".join(" ".join(parser.page_text).split())
    # The date is explicitly displayed alongside the official BOCYL publication.
    match = re.search(r"Publicaci[oó]n\s+BOCYL\s+(\d{2})/(\d{2})/(\d{4})", text, re.I)
    if not match:
        raise ValueError("Toreno planning page no longer documents the BOCYL publication date")
    published = date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    pdfs = [href for _, href in parser.records if href == PLAN_PDF]
    if len(set(pdfs)) != 1:
        raise ValueError("Toreno planning page no longer links the approved-plan memory")
    identity = "toreno-ap-approved-memory"
    row_id = "toreno-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16]
    return {
        "id": row_id,
        "municipio": "Toreno",
        "codigo_ine": "24169",
        "titulo": "Plan de Urbanismo de Toreno (aprobación definitiva)",
        "tipo": "Plan General de Ordenación Urbana",
        "fase": "aprobación definitiva",
        "fecha": None,
        "fecha_publicacion": published,
        "fecha_aprob": None,
        "url": PLANNING_URL,
        "url_documento": PLAN_PDF,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento",
        "publication_ready": False,
        "geometry_status": "No se ha verificado geometría del plan en esta fuente",
    }


class TorenoAyuntamientoAdapter(AyuntamientoAdapter):
    @staticmethod
    def parse_archive(html: str, page_url: str) -> tuple[list[dict], str | None]:
        soup = BeautifulSoup(html, "html.parser")
        records: list[dict] = []
        for post in soup.select(".post-item.category-tablon-de-anuncios"):
            heading = post.select_one(".post-title a[href]")
            if heading is None:
                continue
            url = urljoin(page_url, heading.get("href", ""))
            if urlparse(url).hostname != "toreno.net":
                continue
            title = heading.get_text(" ", strip=True)
            date_node = post.select_one(".date, time[datetime]")
            raw_date = (date_node.get("datetime") or date_node.get_text(" ", strip=True)) if date_node else ""
            date_match = re.search(r"(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})", raw_date)
            published = None
            if date_match:
                months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
                          "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
                month = months.get(date_match[2].lower())
                if month:
                    try:
                        published = date(int(date_match[3]), month, int(date_match[1])).isoformat()
                    except ValueError:
                        pass
            description_node = post.select_one(".post-excerpt")
            description = description_node.get_text(" ", strip=True) if description_node else None
            cats = [a.get_text(" ", strip=True) for a in post.select(".post-meta a[rel~='category']")]
            attachments = [urljoin(page_url, a["href"]) for a in post.select("a[href]")
                           if re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)", a["href"], re.I)]
            row_id = "toreno-webnotice-" + hashlib.sha256(url.encode()).hexdigest()[:20]
            records.append({
                "id": row_id, "fuente": "toreno.net", "sede": "toreno.net", "url": url,
                "titulo": title, "fecha_publicacion": published,
                "categoria": ", ".join(cats) if cats else "Tablón de anuncios",
                "descripcion": description, "adjuntos": attachments,
            })
        next_node = soup.select_one("a.next_page[href], link[rel='next'][href]")
        next_url = urljoin(page_url, next_node["href"]) if next_node else None
        if next_url and urlparse(next_url).hostname != "toreno.net":
            raise ValueError("Unexpected external pagination link in Toreno notice archive")
        return records, next_url

    @staticmethod
    def parse_bandos(html: str, page_url: str) -> list[dict]:
        soup = BeautifulSoup(html, "html.parser")
        rows: list[dict] = []
        for tr in soup.select("tr"):
            link = tr.select_one("a[href]")
            cells = tr.select("td")
            if not link or not cells:
                continue
            title = cells[0].get_text(" ", strip=True)
            target = urljoin(page_url, link["href"])
            if urlparse(target).hostname != "toreno.net" or ".pdf" not in target.lower():
                continue
            published = None
            match = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", title)
            if match:
                try:
                    published = date(int(match[3]), int(match[2]), int(match[1])).isoformat()
                except ValueError:
                    pass
            identity = "toreno-bando|" + target
            row_id = "toreno-bando-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
            rows.append({
                "id": row_id, "fuente": "toreno.net", "sede": "toreno.net", "url": page_url,
                "url_documento": target, "adjuntos": [target], "titulo": title,
                "fecha_publicacion": published, "categoria": "Bandos",
            })
        return rows

    @staticmethod
    def parse_post_details(html: str, page_url: str) -> tuple[str | None, list[str]]:
        soup = BeautifulSoup(html, "html.parser")
        content = soup.select_one(".the_content_wrapper, .post-content")
        description = content.get_text(" ", strip=True) if content else None
        attachments = []
        if content:
            for link in content.select("a[href]"):
                target = urljoin(page_url, link["href"])
                if (urlparse(target).hostname == "toreno.net" and
                        re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)", target, re.I)):
                    attachments.append(target)
        return description, list(dict.fromkeys(attachments))

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the complete Gestiona board and the official municipal archive."""
        rows: dict[str, dict] = {}
        clicks = 0
        truncated = False
        try:
            live = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
            rows.update((row["id"], row) for row in live.anuncios)
            clicks += live.clicks
            truncated = live.truncated
        except Exception:
            # Keep archive records if Gestiona has a temporary outage; mark the
            # union incomplete so a failed source never implies a full snapshot.
            truncated = True

        page_url: str | None = ARCHIVE_URL
        visited: set[str] = set()
        pages = 0
        while page_url and pages < MAX_ARCHIVE_PAGES:
            if page_url in visited:
                truncated = True
                break
            visited.add(page_url)
            try:
                response = requests.get(page_url, timeout=30, headers={"User-Agent": "homes-municipio-toreno/1.0"})
                response.raise_for_status()
                if urlparse(response.url).hostname != "toreno.net":
                    raise ValueError("Unexpected redirect from Toreno notice archive")
                page_rows, next_url = self.parse_archive(response.text, response.url)
            except Exception:
                truncated = True
                break
            pages += 1
            for row in page_rows:
                rows.setdefault(row["id"], row)
            page_url = next_url
        if page_url:
            truncated = True
        # Individual archive entries can expose the published document and
        # more of its text than the archive excerpt. Preserve those links.
        post_urls = sorted({row["url"] for row in rows.values()
                            if row.get("id", "").startswith("toreno-webnotice-")})
        for post_url in post_urls:
            try:
                response = requests.get(post_url, timeout=30, headers={"User-Agent": "homes-municipio-toreno/1.0"})
                response.raise_for_status()
                if urlparse(response.url).hostname != "toreno.net":
                    raise ValueError("Unexpected redirect from Toreno notice post")
                description, attachments = self.parse_post_details(response.text, response.url)
                row_id = "toreno-webnotice-" + hashlib.sha256(post_url.encode()).hexdigest()[:20]
                if row_id in rows:
                    if description:
                        rows[row_id]["descripcion"] = description
                    if attachments:
                        rows[row_id]["adjuntos"] = attachments
                        rows[row_id]["url_documento"] = attachments[0]
            except Exception:
                truncated = True
        try:
            response = requests.get(BANDOS_URL, timeout=30, headers={"User-Agent": "homes-municipio-toreno/1.0"})
            response.raise_for_status()
            if urlparse(response.url).hostname != "toreno.net":
                raise ValueError("Unexpected redirect from Toreno bandos page")
            for row in self.parse_bandos(response.text, response.url):
                rows.setdefault(row["id"], row)
        except Exception:
            truncated = True
        # If official sources yield no records, do not treat that as a
        # confirmed empty board: each must have yielded a page/empty marker.
        if not rows:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks + max(0, pages - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        request = Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-toreno/1.0"})
        with urlopen(request, timeout=30) as response:
            if response.geturl().split("/", 3)[2] != "toreno.net":
                raise ValueError("Unexpected redirect from Toreno planning source")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Toreno planning source exceeds bounded response size")
            rows = [parse_plan(body.decode(response.headers.get_content_charset() or "utf-8"))]
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
