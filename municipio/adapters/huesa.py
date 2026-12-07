"""Huesa: official Gestiona notice board and published municipal plan record."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://www.huesa.es/blog/2026/03/10/titulo-de-prueba/"
SITE_HOST = "www.huesa.es"
USER_AGENT = "homes-municipio-huesa/1.0"


def parse_plan_publication(page: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Return the explicitly announced municipal plan, without inferred geometry."""
    if urlparse(page_url).hostname != SITE_HOST:
        raise ValueError("Unexpected Huesa planning source host")
    soup = BeautifulSoup(page, "html.parser")
    post = soup.select_one(".post") or soup.select_one("article") or soup
    title_node = post.select_one(".colibri-word-wrap, h1, h2, h3, h4")
    title = title_node.get_text(" ", strip=True) if title_node else ""
    if not title and soup.title:
        title = re.split(r"\s+[–-]\s+", soup.title.get_text(" ", strip=True), maxsplit=1)[0]
    content = post.select_one(".colibri-post-content") or post
    text = content.get_text(" ", strip=True)
    publication_match = re.search(r"fecha de publicación del\s+(\d{2}/\d{2}/\d{4})", text, re.I)
    if "Plan General de Urbanización" not in title or not publication_match:
        raise ValueError("Huesa planning page no longer confirms the published plan")
    publication_date = datetime.strptime(publication_match.group(1), "%d/%m/%Y").date().isoformat()

    doc_links = []
    for link in content.select("a[href]"):
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.scheme in {"http", "https"} and parsed.hostname in {SITE_HOST, "huesa.sedelectronica.es"}:
            doc_links.append({"titulo": link.get_text(" ", strip=True), "url": target})
    doc_links = [link for link in doc_links if link["url"] not in {page_url, page_url + "#respond"}]

    identifier = hashlib.sha256(page_url.encode("utf-8")).hexdigest()[:16]
    return [{
        "id": f"huesa-plan-{identifier}",
        "municipio": "Huesa",
        "codigo_ine": "23045",
        "titulo": title,
        "tipo": "planeamiento_urbanistico",
        "fase": "publicación municipal",
        "fecha": None,
        "fecha_publicacion": publication_date,
        "url": page_url,
        "documentos": doc_links,
        "descripcion": "Publicación del Plan General de Urbanización Municipal de Huesa; la página indica que la documentación se ofrece en la sede electrónica y en el Tablón de Edictos municipal.",
        "source": "ayuntamiento",
        "origen": "publicacion_planeamiento_municipal",
        "publication_ready": False,
        "geometry_status": "No se obtuvo geometría del feed municipal verificado",
    }]


class HuesaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read all current board rows using the shared Gestiona pagination reader."""
        if urlparse(board_url).hostname != "huesa.sedelectronica.es":
            raise ValueError("Unexpected Huesa notice board host")
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(PLANNING_URL, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != SITE_HOST:
                raise ValueError("Unexpected redirect from Huesa planning page")
            payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError("Huesa planning page exceeds response limit")
            page = payload.decode(response.headers.get_content_charset() or "utf-8")
        rows = parse_plan_publication(page)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
