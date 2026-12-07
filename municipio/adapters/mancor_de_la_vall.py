"""Municipal planning snapshot for Mancor de la Vall."""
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

PLANNING_INDEX = "https://ajmancordelavall.net/ca/enlla%C3%A7os/normes-subsidiaries"
PLANNING_PAGE = "https://ajmancordelavall.net/ca/aprovacio-provisional-modificacio-puntual-num-3-de-les-nnss"
MUNICIPAL_HOST = "ajmancordelavall.net"
USER_AGENT = "homes-municipio-mancor-de-la-vall/1.0"


def parse_planning_page(page_html: str, page_url: str = PLANNING_PAGE) -> list[dict]:
    """Extract the named NNSS modification and its municipal source documents."""
    if urlparse(page_url).hostname != MUNICIPAL_HOST:
        raise ValueError("Unexpected Mancor planning page host")
    soup = BeautifulSoup(page_html, "html.parser")
    heading = soup.find(lambda tag: tag.name in {"h1", "h2"} and
                        "aprovació provisional modificació puntual núm. 3" in tag.get_text(" ", strip=True).lower())
    if heading is None:
        raise ValueError("Mancor municipal NNSS modification heading not found")

    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname != MUNICIPAL_HOST or "/sites/cilma_mancor_de_la_vall/files/" not in parsed.path:
            continue
        card = anchor.parent
        heading = card.find("h3")
        title = heading.get_text(" ", strip=True) if heading else anchor.get_text(" ", strip=True)
        if not title:
            continue
        card_text = card.get_text(" ", strip=True)
        match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", card_text)
        file_date = None
        if match:
            try:
                file_date = date(int(match[3]), int(match[2]), int(match[1])).isoformat()
            except ValueError:
                pass
        attachments.setdefault(href, {"titulo": title, "url": href, "fecha_documento": file_date})
    if not attachments:
        raise ValueError("Mancor municipal NNSS page has no source attachments")

    title = heading.get_text(" ", strip=True)
    identity = "mancor-de-la-vall|nnss-modificacion-puntual-3"
    main = soup.find("main") or soup
    body = main.get_text(" ", strip=True)
    return [{
        "id": "mancor-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
        "municipio": "Mancor de la Vall",
        "codigo_ine": "07034",
        "titulo": title,
        "tipo": "modificación de planeamiento urbanístico",
        "fase": "aprobación provisional",
        "fecha": None,
        "fecha_publicacion": None,
        "url": page_url,
        "inventory_url": PLANNING_INDEX,
        "url_documento": attachments[sorted(attachments)[0]]["url"],
        "documentos": [attachments[url] for url in sorted(attachments)],
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "descripcion": body,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría pública del proyecto.",
    }]


class MancorDeLaVallAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_PAGE, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != MUNICIPAL_HOST:
            raise ValueError("Unexpected redirect from Mancor municipal planning page")
        rows = parse_planning_page(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No se verificó un registro público de licencias concedidas")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
