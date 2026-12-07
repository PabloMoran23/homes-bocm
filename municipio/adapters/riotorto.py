"""Riotorto public notice board and official municipal document archive."""
from __future__ import annotations

import hashlib
import json
import re
import http.cookiejar
from datetime import date
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
import urllib.parse
import urllib.request

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://riotorto.sedelectronica.gal/board/"
ARCHIVE_URL = "https://concelloderiotorto.gal/gl/documentacion"
SIOTUGA_BASE = "https://siotuga.xunta.gal/siotuga/"
SIOTUGA_INVENTORY = SIOTUGA_BASE + "inventario.php?inv=1&idconcello=27054"
SIOTUGA_CLASSES = (14, 13, 16, 18)
USER_AGENT = "homes-municipio-riotorto/1.0"
MAX_ARCHIVE_PAGES = 100
MONTHS = {
    "xaneiro": 1, "enero": 1, "febreiro": 2, "febrero": 2, "marzo": 3,
    "abril": 4, "maio": 5, "mayo": 5, "xuño": 6, "junio": 6,
    "xullo": 7, "julio": 7, "agosto": 8, "setembro": 9, "septiembre": 9,
    "outubro": 10, "octubre": 10, "novembro": 11, "noviembre": 11,
    "decembro": 12, "diciembre": 12,
}


def _stable_id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]
    return f"riotorto-{source}-{digest}"


def _normal_title(value: str) -> str:
    return " ".join(value.casefold().split())


def _explicit_date(value: str) -> str | None:
    match = re.search(r"\b(\d{1,2})\s+de\s+([\wáéíóúñ]+)\s+de\s+(\d{4})\b", value, re.I)
    if not match:
        return None
    month = MONTHS.get(match.group(2).casefold())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


class RiotortoAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the complete active board plus the municipality's archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concelloderiotorto.gal")
        self.user_agent = str(self.config.get("user_agent") or USER_AGENT)

    @staticmethod
    def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
        """Parse all archive rows, preserving their category and linked files."""
        soup = BeautifulSoup(page, "html.parser")
        rows: list[dict[str, Any]] = []
        for table in soup.select(".view-content table"):
            category = table.select_one("caption")
            category_text = category.get_text(" ", strip=True) if category else None
            for tr in table.select("tbody tr"):
                cells = tr.find_all("td", recursive=False)
                if not cells:
                    continue
                title = cells[0].get_text(" ", strip=True)
                if not title:
                    continue
                attachments = []
                if len(cells) > 1:
                    for anchor in cells[1].select("a[href]"):
                        href = urljoin(page_url, anchor.get("href", ""))
                        if urlparse(href).scheme in {"http", "https"}:
                            attachments.append({
                                "titulo": anchor.get_text(" ", strip=True) or title,
                                "url": href,
                            })
                attachments = list({item["url"]: item for item in attachments}.values())
                explicit_end = next(
                    (_explicit_date(item["titulo"]) for item in attachments if _explicit_date(item["titulo"])),
                    None,
                )
                identity = json.dumps(
                    [category_text, title, sorted(item["url"] for item in attachments)],
                    ensure_ascii=False,
                )
                rows.append({
                    "id": _stable_id("archivo", identity),
                    "fuente": "archivo_municipal",
                    "url": ARCHIVE_URL,
                    "titulo": title,
                    "fuente_original": "archivo_municipal",
                    "categoria": category_text,
                    "descripcion": None,
                    "fecha_publicacion": None,
                    "fecha_fin": explicit_end,
                    "expediente": None,
                    "procedimiento": None,
                    "adjuntos": attachments,
                    "pagina_fuente": page_url,
                })
        next_anchor = soup.select_one('.pager a[rel="next"][href]')
        next_url = urljoin(page_url, next_anchor["href"]) if next_anchor else None
        return rows, next_url

    def _fetch_archive(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": self.user_agent})
        with urlopen(request, timeout=30) as response:
            data = response.read(3_000_001)
        if len(data) > 3_000_000:
            raise ValueError(f"archive page exceeds 3 MB: {url}")
        return data.decode("utf-8", "replace")

    @staticmethod
    def parse_planning_records(
        inventory: list[dict[str, Any]], details: dict[str, dict[str, Any]]
    ) -> list[dict[str, Any]]:
        rows = []
        for item in inventory:
            key = str(item.get("id") or "")
            if not key or key not in details:
                raise ValueError(f"SIOTUGA planning item lacks detail payload: {key!r}")
            detail = details[key]
            general = detail.get("datos_xerais") or {}
            documents = []
            for group in detail.get("elementos") or []:
                group_name = str(group.get("description") or "")
                for component in group.get("componentes") or []:
                    filename = str(component.get("pathesperado") or "")
                    if not filename:
                        continue
                    href = urljoin(
                        SIOTUGA_BASE,
                        f"{general.get('filesroot', 'documentos/urbanismo/')}{general.get('folder', 'RIOTORTO')}/documents/{filename}",
                    )
                    documents.append({
                        "titulo": str(component.get("descripcion") or group_name or filename),
                        "categoria": group_name or None,
                        "url": href,
                    })
            def iso(value: Any) -> str | None:
                return str(value) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value or "")) else None

            record_id = str(general.get("id") or key)
            title = str(general.get("denominacion") or item.get("docnome") or "").strip()
            if not title:
                raise ValueError(f"SIOTUGA planning item has no title: {key}")
            rows.append({
                "id": f"riotorto-proy-siotuga-{record_id}",
                "municipio": "Riotorto",
                "codigo_ine": "27054",
                "titulo": title,
                "tipo": str(general.get("figura") or item.get("figura") or "planeamiento"),
                "fase": "aprobación definitiva",
                "fecha": None,
                "fecha_aprob": iso(general.get("fechaaddef") or item.get("fechaaddef")),
                "fecha_publicacion": iso(general.get("fechadog") or item.get("fechadog")),
                "fecha_publicacion_bop": iso(general.get("fechabop") or item.get("fechabop")),
                "url": SIOTUGA_INVENTORY,
                "url_documento": documents[0]["url"] if documents else None,
                "documentos": documents,
                "source": "ayuntamiento",
                "origen": "siotuga_planeamiento_municipal",
                "siotuga_id": record_id,
                "descripcion": str(general.get("incidencias_iuris") or "") or None,
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "SIOTUGA publica el registro y sus documentos, sin geometría vinculada al proyecto.",
            })
        return rows

    def _read_planning_feed(self) -> list[dict[str, Any]]:
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        headers = {"User-Agent": self.user_agent}
        req = Request(SIOTUGA_INVENTORY, headers=headers)
        with opener.open(req, timeout=30) as response:
            page = response.read(2_000_001)
        if len(page) > 2_000_000:
            raise ValueError("SIOTUGA inventory page exceeds 2 MB")
        soup = BeautifulSoup(page, "html.parser")
        token = soup.select_one("#token")
        if token is None or not token.get("value"):
            raise ValueError("SIOTUGA inventory no longer exposes its session token")
        session_token = token["value"]
        inventory: list[dict[str, Any]] = []
        details: dict[str, dict[str, Any]] = {}
        for class_id in SIOTUGA_CLASSES:
            payload = urllib.parse.urlencode({
                "id": "27054", "token": session_token, "idclase": str(class_id),
            }).encode("ascii")
            request = Request(
                SIOTUGA_BASE + "assets/inventario/query_document.php",
                data=payload,
                headers={
                    **headers,
                    "Referer": SIOTUGA_INVENTORY,
                    "X-Requested-With": "XMLHttpRequest",
                    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                },
            )
            with opener.open(request, timeout=30) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError(f"SIOTUGA class {class_id} response exceeds 2 MB")
            parsed = json.loads(raw.decode("utf-8"))
            if parsed is None:
                continue
            if not isinstance(parsed, list):
                raise ValueError(f"Unexpected SIOTUGA class {class_id} response")
            for item in parsed:
                key = str(item.get("id") or "")
                if not key:
                    raise ValueError(f"SIOTUGA class {class_id} returned an item without ID")
                inventory.append(item)
                detail_payload = urllib.parse.urlencode({
                    "iddoc": key, "idp": "0", "lang": "gl_ES", "token": session_token,
                }).encode("ascii")
                detail_request = Request(
                    SIOTUGA_BASE + "assets/inventario/getIOTPU.php",
                    data=detail_payload,
                    headers={
                        **headers,
                        "Referer": SIOTUGA_INVENTORY,
                        "X-Requested-With": "XMLHttpRequest",
                        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                    },
                )
                with opener.open(detail_request, timeout=30) as response:
                    detail_raw = response.read(5_000_001)
                if len(detail_raw) > 5_000_000:
                    raise ValueError(f"SIOTUGA document {key} response exceeds 5 MB")
                detail = json.loads(detail_raw.decode("utf-8"))
                if not isinstance(detail, dict) or not detail.get("datos_xerais"):
                    raise ValueError(f"SIOTUGA document detail unavailable: {key}")
                details[key] = detail
        return self.parse_planning_records(inventory, details)

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, user_agent=self.user_agent)
        records: dict[str, dict[str, Any]] = {row["id"]: dict(row) for row in board.anuncios}
        for row in records.values():
            row.setdefault("fuente_original", "tablon_gestiona")
        board_titles = {_normal_title(row.get("titulo", "")) for row in board.anuncios}
        visited: set[str] = set()
        page_url: str | None = ARCHIVE_URL
        truncated = board.truncated
        archive_pages = 0
        while page_url and archive_pages < MAX_ARCHIVE_PAGES:
            if page_url in visited:
                truncated = True
                break
            visited.add(page_url)
            try:
                page = self._fetch_archive(page_url)
            except (OSError, URLError, TimeoutError, ValueError):
                truncated = True
                break
            page_rows, next_url = self.parse_archive_page(page, page_url)
            archive_pages += 1
            for row in page_rows:
                # The live board is authoritative for a notice shown in both places;
                # retain the archive attachment URLs on that record.
                if _normal_title(row["titulo"]) in board_titles:
                    for board_row in records.values():
                        if _normal_title(board_row.get("titulo", "")) == _normal_title(row["titulo"]):
                            existing = {item.get("url") for item in board_row.get("adjuntos", [])}
                            board_row.setdefault("adjuntos", []).extend(
                                item for item in row["adjuntos"] if item["url"] not in existing
                            )
                    continue
                records.setdefault(row["id"], row)
            if next_url and not page_rows:
                truncated = True
                break
            page_url = next_url
        if page_url:
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=board.clicks + archive_pages,
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._read_planning_feed()
        return {**self._write(out_jsonl, rows), "source": SIOTUGA_INVENTORY}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
