"""Public municipal announcement listings for Ataun and its Gipuzkoa mirrors."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://erakunde.egoitza.gipuzkoa.eus/?De=01515"
EMPLOYMENT_URL = (
    "https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/"
    "LLEHautaketaProzesuakWEB/concursosAytos/015?idioma=es"
)
MUNICIPAL_ARCHIVES = {
    "https://www.ataun.eus/eu/orria/ordenantzak": "Ordenanzas municipales",
    "https://www.ataun.eus/eu/orria/arautegiak": "Reglamentos municipales",
    "https://www.ataun.eus/eu/orria/udalaren-aurrekontua": "Presupuesto municipal",
}
EMPLOYMENT_ARCHIVES = {
    "https://www.ataun.eus/eu/orria/idazkaritzako-administrari-laguntzailea": "5961",
    "https://www.ataun.eus/eu/orria/liburutegiko-administrariaren-lanpostua": "5962",
    "https://www.ataun.eus/eu/orria/zerbitzu-anitzeko-langilea": "5963",
    "https://www.ataun.eus/eu/orria/garbitzailea": "6087",
}
MAX_LIST_PAGES = 30
MAX_DETAIL_PAGES = 500
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_DATE_RANGE = re.compile(
    r"Periodo de inscripción\s*(\d{1,2}/\d{1,2}/\d{4})\s*[-–a]\s*"
    r"(\d{1,2}/\d{1,2}/\d{4})", re.I
)
_DETAIL_PATH = re.compile(r"/concursosAytos/(\d+)/(?:\d+/)?15/ver(?:\?|$)")


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _soup(content: str | bytes) -> BeautifulSoup:
    return BeautifulSoup(content, "html.parser")


def _pagination_links(soup: BeautifulSoup, current_url: str) -> list[str]:
    """Return explicit next/page links while avoiding unrelated navigation."""
    out = []
    for anchor in soup.select("a[href]"):
        href = urljoin(current_url, anchor["href"])
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        rel = {str(item).lower() for item in (anchor.get("rel") or [])}
        parsed = urlparse(href)
        query = parsed.query.lower()
        numeric_page = bool(re.search(r"(?:^|[&;])(?:page|pagina|p)=\d+", query))
        is_next = "next" in rel or label in {
            "next", "siguiente", "hurrengoa", "aurrekoa", "siguientes"
        }
        if (numeric_page or is_next) and href not in out:
            out.append(href)
    return out


def _walk_listing(
    start_url: str, fetch: Callable[[str], tuple[str, str]], *, cap: int = MAX_LIST_PAGES
) -> tuple[list[tuple[str, str]], bool]:
    pages: list[tuple[str, str]] = []
    seen: set[str] = set()
    pending = [start_url]
    truncated = False
    while pending:
        url = pending.pop(0)
        if url in seen:
            truncated = True
            continue
        if len(pages) >= cap:
            truncated = True
            break
        seen.add(url)
        try:
            body, actual_url = fetch(url)
        except Exception:
            truncated = True
            continue
        pages.append((actual_url, body))
        for nxt in _pagination_links(_soup(body), actual_url):
            if nxt not in seen and nxt not in pending:
                pending.append(nxt)
    return pages, truncated


def _parse_public_board(content: str | bytes, page_url: str) -> tuple[list[dict], bool]:
    """Parse the public exhibition register; an official empty message is valid."""
    soup = _soup(content)
    text = " ".join(soup.stripped_strings)
    records: dict[str, dict] = {}
    table = soup.select_one("#tabla-expedientes")
    if table:
        headers = [node.get_text(" ", strip=True) for node in table.select("thead th")]
        for row in table.select("tbody tr"):
            cells = [cell.get_text(" ", strip=True) for cell in row.select("td")]
            if not any(cells) or any("no data" in value.lower() or "sin datos" in value.lower() for value in cells):
                continue
            names = headers if len(headers) == len(cells) else [f"columna_{index + 1}" for index in range(len(cells))]
            values = {name or f"columna_{index + 1}": value for index, (name, value) in enumerate(zip(names, cells)) if value}
            title = next((value for name, value in values.items() if re.search(r"expediente|asunto|denominaci[oó]n|t[ií]tulo", name, re.I)), None)
            if not title:
                title = " | ".join(value for value in cells if value)
            identity = "|".join(cells)
            key = "ataun-egoitza-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
            attachments = []
            for anchor in row.select("a[href]"):
                href = urljoin(page_url, anchor["href"])
                attachments.append({"titulo": anchor.get_text(" ", strip=True) or None, "url": href})
            date = next((_iso(value) for name, value in values.items()
                         if re.search(r"fecha|date", name, re.I) and _iso(value)), None)
            records.setdefault(key, {
                "id": key, "fuente": "ataun_exposicion_publica", "sede": "Ataun",
                "url": page_url, "source_url": page_url, "titulo": title,
                "expediente": next((value for name, value in values.items() if "expediente" in name.lower()), None),
                "categoria": "Exposición pública", "procedimiento": None,
                "fecha_publicacion": date, "celdas": values, "adjuntos": attachments,
            })
    # Public-case rows expose the case/detail link. Do not select general menu links.
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        title = anchor.get_text(" ", strip=True)
        if not title or "verDetalleExpedientePublicos.do" not in href:
            continue
        form = soup.select_one('form[action*="verDetalleExpedientePublicos.do"]')
        fields = {}
        if form:
            fields = {
                element.get("name", ""): element.get("value", "")
                for element in form.select("input[name]")
            }
        expediente = fields.get("codigoExpedienteStr") or fields.get("codigoExpediente") or ""
        identity = expediente or href + "|" + title
        key = "ataun-egoitza-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key, "fuente": "ataun_exposicion_publica", "sede": "Ataun",
            "url": href, "source_url": page_url, "titulo": title,
            "expediente": expediente or None,
            "categoria": "Exposición pública", "procedimiento": None,
        })
    empty_confirmed = bool(re.search(
        r"no se han encontrado expedientes|ez da espedienterik aurkitu", text, re.I
    ))
    recognized = "jendaurreko erakustaldia" in text.lower() or "exposición pública" in text.lower()
    return list(records.values()), bool(not recognized or (not records and not empty_confirmed))


def _listing_details(content: str | bytes, page_url: str) -> list[tuple[str, str, str]]:
    soup = _soup(content)
    found = []
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        match = _DETAIL_PATH.search(urlparse(href).path)
        title = anchor.get_text(" ", strip=True)
        if match and title:
            found.append((match.group(1), href, title))
    return found


def _parse_employment_detail(
    content: str | bytes, detail_url: str, listed_title: str, detail_id: str
) -> dict:
    soup = _soup(content)
    text = " ".join(soup.stripped_strings)
    title_match = re.search(r"\bExpediente\s+(.+?)\s+Información\b", text, re.I)
    expediente = title_match.group(1).strip() if title_match else listed_title.strip(" ()")
    period = _DATE_RANGE.search(text)
    start_date = _iso(period.group(1)) if period else None
    end_date = _iso(period.group(2)) if period else None
    published = None
    bog = re.search(r"Boletín Oficial de Gipuzkoa\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if bog:
        published = _iso(bog.group(1))
    attachments = []
    for anchor in soup.select("a[href]"):
        href = urljoin(detail_url, anchor["href"])
        if urlparse(href).scheme in {"http", "https"} and (
            ".pdf" in urlparse(href).path.lower() or "gao-bog" in href.lower()
        ):
            attachments.append({"titulo": anchor.get_text(" ", strip=True) or None, "url": href})
    unique = {item["url"]: item for item in attachments}
    stable_id = "ataun-empleo-gipuzkoa-" + detail_id
    return {
        "id": stable_id, "fuente": "ataun_convocatorias_gipuzkoa", "sede": "Ataun",
        "documento_id": detail_id, "url": detail_url, "source_url": detail_url,
        "titulo": expediente, "expediente": expediente,
        "categoria": "Ofertas de empleo público", "procedimiento": expediente,
        "fecha_publicacion": published,
        "fecha_inicio_inscripcion": start_date,
        "fecha_fin_inscripcion": end_date,
        "adjuntos": list(unique.values()),
    }


def _published_date_from_url(url: str) -> str | None:
    match = re.search(r"/bog/(\d{4})/(\d{2})/(\d{2})/", url)
    if not match:
        return None
    try:
        return datetime(*(int(value) for value in match.groups())).date().isoformat()
    except ValueError:
        return None


def _archive_documents(content: str | bytes, page_url: str, category: str) -> list[dict]:
    soup = _soup(content)
    rows = {}
    for anchor in soup.select("a[href]"):
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        path = parsed.path.lower()
        if not (path.endswith(".pdf") and (
            "/files/" in path or "/gao-bog/castell/bog/" in path
        )):
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        key = "ataun-archivo-" + hashlib.sha256(f"{page_url}|{url}".encode()).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key, "fuente": "ataun_archivo_municipal", "sede": "Ataun",
            "url": url, "source_url": page_url, "titulo": title,
            "categoria": category, "fecha_publicacion": _published_date_from_url(url),
            "adjuntos": [{"titulo": title, "url": url}],
        })
    return list(rows.values())


def _employment_archive(content: str | bytes, page_url: str, detail_id: str) -> dict | None:
    soup = _soup(content)
    title = next((node.get_text(" ", strip=True) for node in soup.select("h1, h2")
                  if node.get_text(" ", strip=True)), None)
    if not title:
        return None
    documents = {}
    for anchor in soup.select('a[href*="/files/"]'):
        url = urljoin(page_url, anchor["href"])
        if urlparse(url).hostname != "www.ataun.eus":
            continue
        label = anchor.get_text(" ", strip=True)
        documents.setdefault(url, {"titulo": label or None, "url": url})
    if not documents:
        return None
    summary = None
    for paragraph in soup.select("p"):
        text = paragraph.get_text(" ", strip=True)
        if text and ("hautaketa-prozesuan" in text.lower() or "selección" in text.lower()):
            summary = text
            break
    return {
        "documento_id": detail_id,
        "fuentes_adicionales": [page_url],
        "adjuntos": list(documents.values()),
        **({"descripcion": summary} if summary else {}),
    }


class AtaunAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for Ataun's public exposure register and dedicated public job list."""

    def _fetch(self, session: requests.Session, url: str) -> tuple[str, str]:
        response = session.get(url, timeout=30, headers={
            "User-Agent": "homes-municipio-ataun/1.0 (public read-only capture)"
        })
        response.raise_for_status()
        if urlparse(response.url).scheme not in {"http", "https"}:
            raise ValueError("unexpected non-HTTP redirect")
        return response.text, response.url

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        anuncios: dict[str, dict] = {}
        failures = False
        clicks = 0

        board_pages, board_failed = _walk_listing(
            board_url, lambda url: self._fetch(session, url)
        )
        failures |= board_failed
        for url, content in board_pages:
            rows, malformed = _parse_public_board(content, url)
            failures |= malformed
            clicks += 1
            for record in rows:
                anuncios.setdefault(record["id"], record)

        list_pages, list_failed = _walk_listing(
            EMPLOYMENT_URL, lambda url: self._fetch(session, url)
        )
        failures |= list_failed
        detail_pages: dict[str, tuple[str, str]] = {}
        for page_url, content in list_pages:
            clicks += 1
            page_details = _listing_details(content, page_url)
            if not page_details and not re.search(
                r"no hay convocatorias|no existen convocatorias|ez dago deialdirik|ez dago lan eskaintzarik",
                " ".join(_soup(content).stripped_strings), re.I,
            ):
                failures = True
            for detail_id, detail_url, title in page_details:
                detail_pages.setdefault(detail_id, (detail_url, title))
        if len(detail_pages) > MAX_DETAIL_PAGES:
            failures = True
        for detail_id, (detail_url, title) in list(detail_pages.items())[:MAX_DETAIL_PAGES]:
            try:
                content, actual_url = self._fetch(session, detail_url)
                if "Expediente" not in " ".join(_soup(content).stripped_strings):
                    failures = True
                    continue
                row = _parse_employment_detail(content, actual_url, title, detail_id)
                anuncios.setdefault(row["id"], row)
            except Exception:
                failures = True
            clicks += 1

        # The municipality also keeps dedicated document archives on its own
        # site. Capture all listed ordinances, regulations and budgets, and
        # enrich the corresponding public-employment entries with its mirrors.
        for archive_url, category in MUNICIPAL_ARCHIVES.items():
            try:
                content, actual_url = self._fetch(session, archive_url)
                rows = _archive_documents(content, actual_url, category)
                if not rows:
                    failures = True
                for row in rows:
                    anuncios.setdefault(row["id"], row)
            except Exception:
                failures = True
            clicks += 1

        for archive_url, detail_id in EMPLOYMENT_ARCHIVES.items():
            try:
                content, actual_url = self._fetch(session, archive_url)
                extra = _employment_archive(content, actual_url, detail_id)
                if not extra:
                    failures = True
                    continue
                announcement_id = f"ataun-empleo-gipuzkoa-{detail_id}"
                if announcement_id in anuncios:
                    row = anuncios[announcement_id]
                    row["fuentes_adicionales"] = extra["fuentes_adicionales"]
                    row["adjuntos"] = list({
                        item["url"]: item for item in row.get("adjuntos", []) + extra["adjuntos"]
                    }.values())
                    if extra.get("descripcion"):
                        row["descripcion"] = extra["descripcion"]
                else:
                    key = "ataun-empleo-archivo-" + detail_id
                    anuncios[key] = {
                        "id": key, "fuente": "ataun_empleo_archivo", "sede": "Ataun",
                        "documento_id": detail_id, "url": actual_url, "source_url": actual_url,
                        "titulo": "Empleo municipal - " + detail_id,
                        "categoria": "Empleo", **extra,
                    }
            except Exception:
                failures = True
            clicks += 1
        return BoardResult(
            board_url=board_url, anuncios=list(anuncios.values()), clicks=clicks,
            truncated=failures,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
