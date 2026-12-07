"""Menasalbas source configuration and explicit no-feed project adapter."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BANDOS_URL = "https://www.menasalbas.es/"
EMPLOYMENT_URL = "https://www.menasalbas.es/area-de-empleo-y-desarrollo-ofertas-empleo-publico.html"
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_BANDO_DATE = re.compile(r"(?<!\d)(\d{1,2})-([A-Za-zÁÉÍÓÚáéíóú]+)-(\d{4})(?!\d)")
_EMPLOYMENT_DATE = re.compile(r"(?<!\d)(\d{1,2})\s+de\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})(?!\d)", re.I)


def _iso_spanish_date(match: re.Match[str] | None) -> str | None:
    if not match:
        return None
    day, month_name, year = match.groups()
    month = _MONTHS.get(month_name.casefold())
    if not month:
        return None
    try:
        from datetime import date
        return date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def parse_bandos(html: str, page_url: str = BANDOS_URL) -> list[dict[str, Any]]:
    """Parse the public municipal notice gallery, preserving its captions."""
    soup = BeautifulSoup(html, "html.parser")
    section = soup.select_one("#bandos")
    if section is None:
        raise ValueError("Menasalbas homepage no longer exposes the Bandos Municipales section")
    records: dict[str, dict[str, Any]] = {}
    for image in section.select("img[data-caption][data-highres]"):
        caption = " ".join(image.get("data-caption", "").split())
        attachment = urljoin(page_url, image.get("data-highres", ""))
        parsed = urlparse(attachment)
        if not caption or parsed.scheme != "https" or parsed.hostname != "www.menasalbas.es":
            continue
        date_match = _BANDO_DATE.search(caption)
        publication_date = _iso_spanish_date(date_match)
        title = caption.split("|", 1)[0].strip()
        category = next((name for name in ("Bando Municipal", "Aviso Municipal", "Nota Informativa") if title.startswith(name)), None)
        digest = hashlib.sha256(f"{attachment}|{caption}".encode("utf-8")).hexdigest()[:20]
        record: dict[str, Any] = {
            "id": f"menasalbas-bando-{digest}",
            "fuente": "bandos_municipales",
            "sede": "www.menasalbas.es",
            "documento_id": parsed.path.rsplit("/", 1)[-1],
            "url": attachment,
            "source_url": page_url,
            "titulo": title,
            "categoria": category or "Bandos Municipales",
            "categoria_seccion": "Bandos Municipales",
            "origen_fuente": "bandos_municipales",
            "descripcion": caption,
            "adjuntos": [{"titulo": title, "url": attachment}],
        }
        if publication_date:
            record["fecha_publicacion"] = publication_date
        records.setdefault(record["id"], record)
    if not records:
        raise ValueError("Menasalbas Bandos Municipales section contains no published notices")
    return list(records.values())


def parse_empleo(html: str, page_url: str = EMPLOYMENT_URL) -> list[dict[str, Any]]:
    """Parse all entries and linked documents in the municipal public jobs list."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for block in soup.select(".news-w3ls"):
        heading = block.select_one("h3")
        if not heading:
            continue
        title = " ".join(heading.get_text(" ", strip=True).split())
        if not title:
            continue
        date_node = block.select_one(".news-agileits2")
        publication_date = _iso_spanish_date(_EMPLOYMENT_DATE.search(date_node.get_text(" ", strip=True)) if date_node else None)
        description_node = block.select_one(".news-agileits3")
        description = " ".join(description_node.get_text(" ", strip=True).split()) if description_node else None
        attachments = []
        for link in block.select("a[href]"):
            target = urljoin(page_url, link.get("href", ""))
            parsed = urlparse(target)
            if target == page_url + "#" or parsed.scheme != "https" or parsed.hostname != "www.menasalbas.es" or parsed.path.endswith(".html"):
                continue
            label = " ".join(link.get_text(" ", strip=True).split()) or title
            attachments.append({"titulo": label, "url": target})
        identity = "|".join((page_url, title, publication_date or ""))
        digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        record: dict[str, Any] = {
            "id": f"menasalbas-empleo-{digest}",
            "fuente": "empleo_publico_municipal",
            "origen_fuente": "empleo_publico_municipal",
            "sede": "www.menasalbas.es",
            "documento_id": digest,
            "url": page_url,
            "source_url": page_url,
            "titulo": title,
            "categoria": "Ofertas de Empleo Público",
            "descripcion": description or title,
            "adjuntos": attachments,
        }
        if publication_date:
            record["fecha_publicacion"] = publication_date
        if attachments:
            record["url_documento"] = attachments[0]["url"]
        records.setdefault(record["id"], record)
    if not records:
        raise ValueError("Menasalbas public employment page contains no notices")
    return list(records.values())


class MenasalbasAyuntamientoAdapter(AyuntamientoAdapter):
    """The Gestiona notice board is read by ``municipio.gestiona_board``.

    Research found no separate reliable planning feed or public licence
    register. These methods keep the portal contract explicit without turning
    unrelated municipal documents into projects or granted licences.
    """

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://menasalbas.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the shared Gestiona board with the official municipal bando archive."""
        board_result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        records = {record["id"]: record for record in board_result.anuncios}
        truncated = board_result.truncated
        try:
            response = requests.get(
                BANDOS_URL,
                timeout=30,
                headers={"User-Agent": "homes-municipio-anuncios/1.0"},
            )
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(BANDOS_URL).hostname:
                raise ValueError("Unexpected redirect while reading municipal bandos")
            for record in parse_bandos(response.text, response.url):
                records.setdefault(record["id"], record)
        except Exception:
            # Keep the board records while making the missing mirror visible to
            # the shared capture state; the union cannot be considered complete.
            truncated = True
        try:
            response = requests.get(
                EMPLOYMENT_URL,
                timeout=30,
                headers={"User-Agent": "homes-municipio-anuncios/1.0"},
            )
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(EMPLOYMENT_URL).hostname:
                raise ValueError("Unexpected redirect while reading public employment notices")
            for record in parse_empleo(response.text, response.url):
                records.setdefault(record["id"], record)
        except Exception:
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=board_result.clicks,
            truncated=truncated,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
