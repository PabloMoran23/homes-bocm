"""Polán official notice boards and verified regional planning record."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

GESTIONA_BOARD = "https://aytopolan.sedelectronica.es/board/"
MUNICIPAL_ARCHIVE = "https://aytopolan.es/ayuntamiento/tablon-de-anuncios"
PLANNING_DOCUMENT = "https://urbanismo.castillalamancha.es/sites/default/files/expedientes/expte_001_19_pl_polan.pdf"
PLANNING_PAGE = "https://urbanismo.castillalamancha.es/acuerdos-expedientes?page=223"
USER_AGENT = "homes-municipio-polan/1.0 (public read-only municipal capture)"
MAX_ARCHIVE_PAGES = 200


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    query = [(k, v) for k, values in parse_qs(parsed.query, keep_blank_values=True).items() for v in values
             if k.lower() not in {"fbclid", "gclid"}]
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path, "", urlencode(query), ""))


def _published_date(text: str) -> str | None:
    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
              "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
    match = re.search(r"\b(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(20\d{2})\b", text, re.I)
    if not match or match[2].lower() not in months:
        return None
    try:
        return date(int(match[3]), months[match[2].lower()], int(match[1])).isoformat()
    except ValueError:
        return None


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Extract announcement cards and explicit Joomla pagination targets."""
    soup = BeautifulSoup(document, "html.parser")
    archive_host = urlparse(MUNICIPAL_ARCHIVE).netloc
    items: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        absolute = _canonical(urljoin(page_url, unescape(anchor.get("href", ""))))
        parsed = urlparse(absolute)
        if parsed.netloc != archive_host or not parsed.path.startswith("/ayuntamiento/tablon-de-anuncios/"):
            continue
        if re.search(r"\.(?:pdf|docx?|xlsx?|jpe?g|png)$", parsed.path, re.I):
            continue
        title = anchor.get_text(" ", strip=True)
        if len(title) < 3:
            title = anchor.get("title", "").strip()
        if not title:
            continue
        # Restrict the card text to its nearest article/listing block, when present.
        card = anchor.find_parent(["article", "div", "li"]) or anchor.parent
        card_text = " ".join(card.get_text(" ", strip=True).split())
        attachments = []
        for file_link in card.select("a[href]"):
            target = _canonical(urljoin(page_url, unescape(file_link.get("href", ""))))
            if target == absolute:
                continue
            target_path = urlparse(target).path
            label = file_link.get_text(" ", strip=True) or file_link.get("title", "").strip()
            if re.search(r"\.(?:pdf|docx?|xlsx?|jpe?g|png)$", target_path, re.I) or re.search(r"descarg|fichero|bases|document", label, re.I):
                attachments.append({"titulo": label or "Documento adjunto", "url": target})
        record_id = "polan-ayto-" + hashlib.sha256(absolute.encode("utf-8")).hexdigest()[:20]
        items.setdefault(absolute, {
            "id": record_id,
            "fuente": "portal_municipal_tablon",
            "sede": archive_host,
            "url": absolute,
            "titulo": title,
            "fecha_publicacion": _published_date(card_text),
            "categoria": "Tablón de anuncios",
            "descripcion": card_text,
            "adjuntos": attachments,
        })

    next_urls: list[str] = []
    page_offsets: list[tuple[int, str]] = []
    current_offsets = parse_qs(urlparse(page_url).query).get("start", ["0"])
    try:
        current_offset = int(current_offsets[0])
    except (TypeError, ValueError):
        current_offset = 0
    for anchor in soup.select("a[href]"):
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        classes = " ".join(anchor.get("class", [])).lower()
        target = _canonical(urljoin(page_url, unescape(anchor.get("href", ""))))
        parsed = urlparse(target)
        start_values = parse_qs(parsed.query).get("start", [])
        is_pager = ("pagination" in classes or label in {"siguiente", "next", "›", "»", ">"}
                    or (start_values and (label.isdigit() or "page-link" in classes)))
        if parsed.netloc != archive_host or parsed.path.rstrip("/") != urlparse(MUNICIPAL_ARCHIVE).path.rstrip("/"):
            continue
        if start_values and is_pager:
            try:
                offset = int(start_values[0])
            except ValueError:
                continue
            if offset > current_offset:
                page_offsets.append((offset, target))
        elif is_pager and target != _canonical(page_url):
            next_urls.append(target)
    # Joomla prints a window of page numbers and a last-page shortcut. Follow
    # the immediate next page only; crawling every visible number makes normal
    # overlapping pagination look like duplicate pages and creates false gaps.
    if page_offsets:
        next_urls.insert(0, min(page_offsets, key=lambda item: item[0])[1])
    return list(items.values()), list(dict.fromkeys(next_urls[:1]))


def read_archive(
    fetch: Callable[[str], str],
    *,
    start_url: str = MUNICIPAL_ARCHIVE,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Walk every linked public archive page; failures and loops are incomplete."""
    visited: set[str] = set()
    seen_page_records: set[tuple[str, ...]] = set()
    pending = [_canonical(start_url)]
    records: dict[str, dict[str, Any]] = {}
    truncated = False
    while pending and len(visited) < max_pages:
        current = pending.pop(0)
        if current in visited:
            truncated = True
            continue
        visited.add(current)
        try:
            page = fetch(current)
        except Exception:  # noqa: BLE001 - keep other public sources in the union
            truncated = True
            continue
        rows, next_urls = parse_archive_page(page, current)
        signature = tuple(sorted(row["id"] for row in rows))
        if signature and signature in seen_page_records:
            truncated = True
            break
        if signature:
            seen_page_records.add(signature)
        for row in rows:
            records.setdefault(row["url"], row)
        for url in next_urls:
            if url in visited:
                truncated = True
                continue
            if url in pending:
                # The pager may expose the same immediate target in both its
                # numbered and directional controls; it is not a crawl loop.
                continue
            pending.append(url)
    if pending:
        truncated = True
    # Cards are summaries. Read each linked official notice page to retain its
    # full published description and any exposed document or procedure links.
    for row in records.values():
        try:
            detail = fetch(row["url"])
            parsed = BeautifulSoup(detail, "html.parser")
            body = parsed.select_one('[itemprop="articleBody"]') or parsed.select_one(".item-page")
            if body:
                description = " ".join(body.get_text(" ", strip=True).split())
                if description:
                    row["descripcion"] = description
                for link in body.select("a[href]"):
                    target = _canonical(urljoin(row["url"], unescape(link.get("href", ""))))
                    label = link.get_text(" ", strip=True) or link.get("title", "").strip()
                    if not target or target == row["url"]:
                        continue
                    parsed_target = urlparse(target)
                    if parsed_target.scheme not in {"http", "https"}:
                        continue
                    entry = {"titulo": label or "Enlace publicado", "url": target}
                    row.setdefault("enlaces", [])
                    if entry not in row["enlaces"]:
                        row["enlaces"].append(entry)
                    if re.search(r"\.(?:pdf|docx?|xlsx?|jpe?g|png)(?:$|\?)", target, re.I):
                        row.setdefault("adjuntos", [])
                        if entry not in row["adjuntos"]:
                            row["adjuntos"].append(entry)
            date_text = " ".join(parsed.select_one(".published").get_text(" ", strip=True).split()) if parsed.select_one(".published") else ""
            row["fecha_publicacion"] = _published_date(date_text) or row.get("fecha_publicacion")
            category = parsed.select_one('[itemprop="genre"]')
            if category and category.get_text(" ", strip=True):
                row["categoria"] = category.get_text(" ", strip=True)
        except Exception:  # noqa: BLE001 - retain list record and expose partial coverage
            truncated = True
    return BoardResult(board_url=start_url, anuncios=list(records.values()), clicks=max(0, len(visited) - 1), truncated=truncated)


def _fetch_text(url: str, timeout: float = 20) -> str:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
    with urlopen(req, timeout=timeout) as response:
        final = urlparse(response.geturl())
        if final.netloc.lower() != urlparse(MUNICIPAL_ARCHIVE).netloc:
            raise ValueError(f"Unexpected archive redirect: {response.geturl()}")
        data = response.read(4_000_001)
        if len(data) > 4_000_000:
            raise ValueError(f"Archive page too large: {url}")
        return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


class PolanAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://aytopolan.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The primary official board is Gestiona; retain its session-aware shared pagination.
        primary = read_board(board_url, delay_s=0.1)
        # The Ayuntamiento also exposes an older, separately paginated official board archive.
        archive = read_archive(_fetch_text)
        merged: dict[str, dict[str, Any]] = {}
        for row in [*primary.anuncios, *archive.anuncios]:
            merged.setdefault(str(row.get("id") or row.get("url")), row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(merged.values()),
            clicks=primary.clicks + archive.clicks,
            truncated=primary.truncated or archive.truncated,
        )

    @staticmethod
    def planning_records() -> list[dict[str, Any]]:
        # Official JCCM document with the dated CPOTU decision for this PERI.
        title = "Plan Especial de Reforma Interior del Polígono 34 de las Normas Subsidiarias de Polán"
        return [{
            "id": "polan-plan-001-19-pl-peri-poligono-34",
            "municipio": "Polán",
            "codigo_ine": "45133",
            "titulo": title,
            "tipo": "Plan Especial de Reforma Interior",
            "fase": "informe de la CPOTU conforme al artículo 38.1.b del TRLOTAU",
            "expediente": "001/19 PL",
            "fecha": None,
            "fecha_acuerdo": "2019-02-13",
            "url": PLANNING_PAGE,
            "url_documento": PLANNING_DOCUMENT,
            "source": "Junta de Comunidades de Castilla-La Mancha",
            "origen": "acuerdos de expedientes de urbanismo",
            "descripcion": "La Comisión Provincial de Ordenación del Territorio y Urbanismo de Toledo emitió informe sobre el PERI del Polígono 34 de las Normas Subsidiarias. El documento recoge consideraciones de tramitación; no acredita por sí solo aprobación definitiva.",
            "publication_ready": False,
            "geometry_status": "No se identificó geometría en el registro público consultado",
        }]

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self.planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
