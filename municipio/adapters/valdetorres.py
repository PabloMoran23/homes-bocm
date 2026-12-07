"""Capture all public notice lists exposed for Valdetorres.

The official site currently exposes the Gestiona board, municipal document and
older notice archives, an employment notice page, an Atom mirror, and a
municipality-specific BOP archive. The shared Gestiona reader is used unchanged;
the other official lists are added to its result.
"""
from __future__ import annotations

import hashlib
import re
import time
import unicodedata
from xml.etree import ElementTree
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://valdetorres.sedelectronica.es/board/"
MUNICIPAL_LIST_URL = "https://valdetorres.es/plantilla.php?enlace=tablondeanuncios"
LEGACY_LIST_URL = "https://valdetorres.es/tablon.php"
LEGACY_DETAIL_URL = "https://valdetorres.es/ver.php?pag=121"
LEGACY_ATOM_URL = "https://valdetorres.es/atomtablon.php"
EMPLOYMENT_LIST_URL = "https://valdetorres.es/plantilla.php?enlace=ofertalaboral"
BOP_LIST_URL = "https://valdetorres.es/bop.php"
USER_AGENT = "homes-municipio-valdetorres/1.0"
MAX_PAGE_BYTES = 5_000_000
_DMY = re.compile(r"(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})(?!\d)")
_ISO = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
_BOP_NO = re.compile(r"\[(\d{1,6}/\d{4})\]")


def _iso_date(text: str) -> str | None:
    match = _ISO.search(text) or _DMY.search(text)
    if not match:
        return None
    try:
        if len(match.groups()[0]) == 4:
            year, month, day = map(int, match.groups())
        else:
            day, month, year = map(int, match.groups())
            if year < 100:
                year += 2000
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _digest(prefix: str, value: str) -> str:
    return prefix + hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def parse_municipal_archive(page: str, page_url: str = MUNICIPAL_LIST_URL) -> list[dict[str, Any]]:
    """Parse document entries from the municipal notice archive, all subjects."""
    soup = BeautifulSoup(page, "html.parser")
    result: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href*="/documentos/"]'):
        # The gallery carousel also links to image files. Those are event-photo
        # material, not notice records. A notice entry has its own metadata box.
        box = link.parent
        box_text = " ".join(box.get_text(" ", strip=True).split())
        if "Fecha de Alta:" not in box_text:
            continue
        title = " ".join(link.get_text(" ", strip=True).split())
        if not title:
            continue
        document_url = urljoin(page_url, link.get("href", ""))
        # Restrict attachments to the official municipal host.
        if urlparse(document_url).hostname not in {"valdetorres.es", "www.valdetorres.es"}:
            continue
        date_text = box_text.split("Fecha de Alta:", 1)[1].split("Descripción:", 1)[0]
        description = ""
        if "Descripción:" in box_text:
            description = box_text.split("Descripción:", 1)[1].strip()
        attachment = {
            "titulo": title,
            "url": document_url,
            "tipo": Path(urlparse(document_url).path).suffix.lstrip(".").lower() or None,
        }
        row = {
            "id": _digest("valdetorres-web-", document_url),
            "fuente": "web_municipal",
            "url": page_url,
            "url_listado": page_url,
            "url_documento": document_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "descripcion": description or None,
            "adjuntos": [attachment],
        }
        result.setdefault(row["id"], row)
    return list(result.values())


def parse_bop_archive(page: str, page_url: str = BOP_LIST_URL) -> list[dict[str, Any]]:
    """Parse the municipality-specific BOP list linked from the official site."""
    soup = BeautifulSoup(page, "html.parser")
    result: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href*="dip-badajoz.es/bop/ventana_anuncio.php"]'):
        title = " ".join((link.get("title") or link.get_text(" ", strip=True)).split())
        published_text = " ".join(link.parent.get_text(" ", strip=True).split())
        published = _iso_date(published_text)
        article_url = urljoin(page_url, link.get("href", ""))
        if not title or urlparse(article_url).hostname != "www.dip-badajoz.es":
            continue
        number = _BOP_NO.search(title)
        identity = article_url
        row = {
            "id": _digest("valdetorres-bop-", identity),
            "fuente": "bop_municipal",
            "url": article_url,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": published,
            "numero_anuncio": number.group(1) if number else None,
            "adjuntos": [],
        }
        result.setdefault(row["id"], row)
    return list(result.values())


def parse_legacy_list(page: str, page_url: str = LEGACY_LIST_URL) -> list[dict[str, Any]]:
    """Parse the municipal site's older notices index (currently one item)."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for link in soup.select('a[href*="ver.php?pag="]'):
        title = " ".join(link.get_text(" ", strip=True).split())
        item_text = " ".join(link.parent.get_text(" ", strip=True).split())
        if not title:
            continue
        rows.append({
            "id": _digest("valdetorres-legacy-", urljoin(page_url, link.get("href", ""))),
            "fuente": "web_tablon_indice",
            "url": urljoin(page_url, link.get("href", "")),
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(item_text),
            "adjuntos": [],
        })
    return rows


def parse_legacy_detail(page: str, page_url: str = LEGACY_DETAIL_URL) -> list[dict[str, Any]]:
    """Parse every dated document and image attached to the older board post."""
    soup = BeautifulSoup(page, "html.parser")
    result: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href*="/documentos/"]'):
        box = link.parent
        box_text = " ".join(box.get_text(" ", strip=True).split())
        if "Fecha de Alta:" not in box_text:
            continue
        title = " ".join(link.get_text(" ", strip=True).split())
        if not title:
            continue
        document_url = urljoin(page_url, link.get("href", ""))
        if urlparse(document_url).hostname not in {"valdetorres.es", "www.valdetorres.es"}:
            continue
        date_text = box_text.split("Fecha de Alta:", 1)[1].split(title, 1)[0]
        description = box_text.split("Descripción:", 1)[1].strip() if "Descripción:" in box_text else ""
        kind = "Imagen" if "Imagen|" in box_text else "Documento"
        ext = Path(urlparse(document_url).path).suffix.lstrip(".").lower() or None
        row = {
            "id": _digest("valdetorres-legacy-doc-", document_url),
            "fuente": "web_tablon_archivo",
            "url": page_url,
            "url_listado": LEGACY_LIST_URL,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "descripcion": description or None,
            "tipo_publicacion": kind,
            "url_documento": document_url,
            "adjuntos": [{"titulo": title, "url": document_url, "tipo": ext}],
        }
        result.setdefault(row["id"], row)
    return list(result.values())


def parse_legacy_atom(page: str, page_url: str = LEGACY_ATOM_URL) -> list[dict[str, Any]]:
    """Parse the public Atom mirror of the older board index."""
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    root = ElementTree.fromstring(page)
    rows = []
    for entry in root.findall("atom:entry", ns):
        title = " ".join((entry.findtext("atom:title", default="", namespaces=ns)).split())
        entry_id = entry.findtext("atom:id", default="", namespaces=ns)
        if not title or not entry_id:
            continue
        # The feed's numeric tag suffix corresponds to the linked ver.php page.
        match = re.search(r":(\d+)$", entry_id)
        target = f"https://valdetorres.es/ver.php?pag={match.group(1)}" if match else LEGACY_LIST_URL
        updated = entry.findtext("atom:updated", default="", namespaces=ns)
        rows.append({
            "id": _digest("valdetorres-legacy-", target),
            "fuente": "web_tablon_atom",
            "url": target,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(entry.findtext("atom:published", default="", namespaces=ns)),
            "fecha_actualizacion": _iso_date(updated),
            "adjuntos": [],
        })
    return rows


def parse_employment_list(page: str, page_url: str = EMPLOYMENT_LIST_URL) -> list[dict[str, Any]]:
    """Parse the separate municipal job notice page, including a verified empty page."""
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.select_one("#titulo")
    if heading is None or "oferta laboral" not in heading.get_text(" ", strip=True).casefold():
        raise ValueError("La página de Ofertas Laborales ya no muestra su sección oficial")
    rows = parse_municipal_archive(page, page_url)
    for row in rows:
        row["fuente"] = "web_oferta_laboral"
    return rows


def enrich_bop_detail(row: dict[str, Any], page: str) -> dict[str, Any]:
    """Keep the explicit article title, issue metadata and published text."""
    soup = BeautifulSoup(page, "html.parser")
    article = soup.select_one("article.bloque_anuncio")
    if article is None or "Ayuntamiento de Valdetorres" not in article.get_text(" ", strip=True):
        raise ValueError(f"El detalle BOP no es un anuncio de Valdetorres: {row.get('url')}")
    heading = article.select_one(".epigrafe")
    body = article.select_one(".contenido_anuncio")
    issue = soup.select_one(".datos_especificos")
    if heading and heading.get_text(" ", strip=True):
        row["titulo"] = " ".join(heading.get_text(" ", strip=True).split())
    if body:
        row["descripcion"] = "\n".join(
            " ".join(part.get_text(" ", strip=True).split())
            for part in body.find_all(["p", "li"])
            if part.get_text(" ", strip=True)
        ) or " ".join(body.get_text(" ", strip=True).split())
    header = article.select_one("header.cabecera_anuncio")
    if header:
        levels = [
            " ".join(node.get_text(" ", strip=True).split())
            for node in header.select(".nivel1, .nivel2, .nivel3")
        ]
        if levels:
            row["categoria"] = " / ".join(levels[:2])
        if len(levels) >= 3:
            row["organismo"] = levels[2]
    if issue:
        issue_text = " ".join(issue.get_text(" ", strip=True).split())
        row["boletin"] = issue_text
        row["fecha_publicacion"] = _iso_date(issue_text) or row.get("fecha_publicacion")
    attachments = []
    for link in article.select('a[href]'):
        target = urljoin(str(row.get("url") or ""), link.get("href", ""))
        if Path(urlparse(target).path).suffix.lower() in {".pdf", ".doc", ".docx", ".odt", ".jpg", ".png"}:
            attachments.append({"titulo": " ".join(link.get_text(" ", strip=True).split()) or None, "url": target})
    if attachments:
        row["adjuntos"] = attachments
    return row


def _normalize(text: Any) -> str:
    value = unicodedata.normalize("NFKD", str(text or "").casefold())
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


def _merge_union(groups: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Deduplicate exact documents and same dated notice across official mirrors."""
    rows: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    semantic: dict[tuple[str, str, str, str], list[tuple[dict[str, Any], set[str]]]] = {}
    for group in groups:
        for raw in group:
            row = dict(raw)
            if row["id"] in by_id:
                continue
            title = _normalize(row.get("titulo"))
            pubdate = row.get("fecha_publicacion")
            expediente = _normalize(row.get("expediente"))
            description = _normalize(row.get("descripcion"))
            source = str(row.get("fuente") or "")
            # Only collapse cross-feed records when the source explicitly gives
            # a date and same source rows remain separate, even when titles
            # repeat. Requiring the source description also avoids merging
            # unrelated notices that happen to share a title and date.
            key = (title, str(pubdate), expediente, description)
            matches = semantic.get(key, []) if pubdate and title else []
            previous = next((candidate for candidate, sources in matches if source not in sources), None)
            if previous is not None:
                known = {item.get("url") for item in previous.get("adjuntos", [])}
                for item in row.get("adjuntos", []):
                    if item.get("url") not in known:
                        previous.setdefault("adjuntos", []).append(item)
                        known.add(item.get("url"))
                previous.setdefault("fuentes_adicionales", []).append(row.get("url"))
                previous_sources = next(sources for candidate, sources in matches if candidate is previous)
                previous_sources.add(source)
                continue
            by_id[row["id"]] = row
            rows.append(row)
            if pubdate and title:
                semantic.setdefault(key, []).append((row, {source}))
    return rows


def _fetch_html(url: str, *, timeout: float = 35, fetch: Callable[..., Any] | None = None) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
    opener = fetch or urlopen
    for attempt in range(2):
        try:
            with opener(request, timeout=timeout) as response:
                body = response.read(MAX_PAGE_BYTES + 1)
                if len(body) > MAX_PAGE_BYTES:
                    raise ValueError(f"Respuesta demasiado grande: {url}")
                final_url = response.geturl()
                allowed_hosts = {"valdetorres.es", "www.valdetorres.es", "www.dip-badajoz.es"}
                if urlparse(final_url).hostname not in allowed_hosts:
                    raise ValueError(f"Redirección fuera del dominio municipal: {final_url}")
                charset = response.headers.get_content_charset() or "utf-8"
                return body.decode(charset, errors="replace")
        except (OSError, URLError, TimeoutError):
            if attempt:
                raise
            time.sleep(0.25)
    raise AssertionError("unreachable")


class ValdetorresAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://valdetorres.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the Gestiona board, municipal archive and municipal BOP mirror."""
        groups: list[list[dict[str, Any]]] = []
        errors: list[str] = []
        clicks = 0
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            groups.append(board.anuncios)
            clicks += board.clicks
            if board.truncated:
                errors.append("paginación Gestiona incompleta")
        except Exception as exc:  # each official source is independently useful
            errors.append(f"Gestiona: {type(exc).__name__}: {exc}")

        for url, parser, label, allow_empty in (
            (MUNICIPAL_LIST_URL, parse_municipal_archive, "archivo municipal", False),
            (EMPLOYMENT_LIST_URL, parse_employment_list, "página municipal de ofertas laborales", True),
            (LEGACY_LIST_URL, parse_legacy_list, "índice histórico del tablón", False),
            (LEGACY_DETAIL_URL, parse_legacy_detail, "archivo histórico del tablón", False),
            (LEGACY_ATOM_URL, parse_legacy_atom, "Atom del tablón histórico", False),
            (BOP_LIST_URL, parse_bop_archive, "archivo BOP municipal", False),
        ):
            try:
                page = _fetch_html(url)
                records = parser(page, url)
                if not records and not allow_empty:
                    raise ValueError("listado sin registros reconocibles")
                if label == "archivo BOP municipal":
                    enriched = []
                    for record in records:
                        try:
                            detail = _fetch_html(record["url"])
                            enriched.append(enrich_bop_detail(record, detail))
                        except Exception as exc:
                            errors.append(f"detalle BOP {record.get('url')}: {type(exc).__name__}: {exc}")
                            enriched.append(record)
                    records = enriched
                groups.append(records)
            except Exception as exc:
                errors.append(f"{label}: {type(exc).__name__}: {exc}")

        if not groups:
            raise RuntimeError("No se pudo leer ninguna fuente oficial: " + "; ".join(errors))
        rows = _merge_union(groups)
        for row in rows:
            row.setdefault("fuente_original", row.get("fuente"))
        return BoardResult(
            board_url=board_url,
            anuncios=rows,
            clicks=clicks,
            truncated=bool(errors),
        )

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Sin un inventario municipal público de planeamiento verificado"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

