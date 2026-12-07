"""Adapter shell for Navalcán's non-planning portal feeds.

The municipal notice board is Gestiona and is read by the shared
``municipio.gestiona_board`` reader, configured in the manifest. No reliable
municipal planning or granted-licence feed was verified.
"""

from __future__ import annotations

import html
import re
import time
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BANDOMOVIL_URL = "https://www.bandomovil.com/web.php?municipio=navalcan"
_SPANISH_MONTHS = {
    "enero": "01", "febrero": "02", "marzo": "03", "abril": "04",
    "mayo": "05", "junio": "06", "julio": "07", "agosto": "08",
    "septiembre": "09", "octubre": "10", "noviembre": "11", "diciembre": "12",
}
_EXPLICIT_DATE = re.compile(r"\b(\d{1,2})[-/]([A-Za-zÁÉÍÓÚáéíóú]+)[-/](\d{4})(?:\s+(\d{1,2}):(\d{2}))?\b")
_PAGE_URL = re.compile(r"/web\.php\?municipio=navalcan&pag=(\d+)")


def _iso_explicit_date(value: str) -> str | None:
    match = _EXPLICIT_DATE.search(value)
    if not match:
        return None
    day, month, year = match.groups()[:3]
    month_num = _SPANISH_MONTHS.get(month.lower())
    if month_num is None:
        return None
    return f"{year}-{month_num}-{int(day):02d}"


def _cross_source_dedupe_key(row: dict[str, Any]) -> str | None:
    """Build a fallback key only where the feeds publish a documented date."""
    title = unicodedata.normalize("NFKC", str(row.get("titulo") or "")).casefold()
    title = re.sub(r"\s+", " ", title).strip()
    date = row.get("fecha_publicacion")
    expediente = str(row.get("expediente") or "").casefold().strip()
    return f"notice|{title}|{date}|{expediente}" if date and title else None


def parse_bandomovil_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one public archive page and return records plus its next-page links."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for item in soup.select("ul.post-list > li"):
        anchor = item.select_one('a[href^="/navalcan/"]')
        if not anchor:
            continue
        match = re.search(r"/navalcan/(\d+)/", anchor.get("href", ""))
        if not match:
            continue
        title_node = item.select_one(".post-category h3")
        title = title_node.get_text(" ", strip=True) if title_node else ""
        if not title:
            continue
        published_node = item.select_one(".post-publication")
        published_text = published_node.get_text(" ", strip=True) if published_node else ""
        category_node = item.select_one(".badge")
        body = item.select_one(".comunicadobody")
        description = body.get_text(" ", strip=True) if body else ""
        attachments: dict[str, dict[str, str]] = {}
        if body:
            for link in body.select("a[href]"):
                href = html.unescape(link.get("href", "")).strip()
                if href and href != "#" and not href.startswith(("mailto:", "javascript:")):
                    absolute = urljoin(page_url, href)
                    attachments.setdefault(absolute, {"titulo": link.get_text(" ", strip=True) or absolute.rsplit("/", 1)[-1], "url": absolute})
            for image in body.select("ul.adjuntos img[src]"):
                absolute = urljoin(page_url, html.unescape(image.get("src", "")))
                if absolute:
                    attachments.setdefault(absolute, {"titulo": image.get("alt") or absolute.rsplit("/", 1)[-1], "url": absolute})
        article_id = match.group(1)
        rows.append({
            "id": f"bandomovil-navalcan-{article_id}",
            "fuente": "bandomovil",
            "sede": "bandomovil.com/navalcan",
            "documento_id": article_id,
            "url": urljoin(page_url, anchor["href"]),
            "titulo": title,
            "fecha_publicacion": _iso_explicit_date(published_text),
            "fecha_publicacion_texto": published_text or None,
            "categoria": category_node.get_text(" ", strip=True) if category_node else None,
            "descripcion": description or None,
            "adjuntos": list(attachments.values()),
        })
    offered: list[tuple[int, str]] = []
    for link in soup.select("a.numerador[onclick]"):
        match = _PAGE_URL.search(link.get("onclick", ""))
        if match:
            offered.append((int(match.group(1)), link.get_text(" ", strip=True)))
    last_page = next((number for number, label in offered if label == ">>"), None)
    next_pages = sorted({
        number for number, _ in offered
        if number > 0 and (last_page is None or number <= last_page)
    })
    return rows, next_pages


def read_bandomovil_archive(
    archive_url: str = BANDOMOVIL_URL,
    *,
    fetch=None,
    sleep=time.sleep,
    delay_s: float = 0.05,
    timeout: float = 30,
    save_dir: Path | None = None,
) -> BoardResult:
    """Read every page exposed by the public Bando Móvil archive."""
    if fetch is None:
        def fetch(url: str) -> str:
            request = Request(url, headers={"User-Agent": "homes-municipio-navalcan/1.0"})
            with urlopen(request, timeout=timeout) as response:
                return response.read().decode("utf-8", errors="replace")

    base = "https://www.bandomovil.com/web.php?municipio=navalcan"
    by_id: dict[str, dict[str, Any]] = {}
    visited: set[int] = set()
    pending = [1]
    truncated = False
    while pending:
        page_no = pending.pop(0)
        if page_no in visited:
            truncated = True
            break
        visited.add(page_no)
        page_url = base if page_no == 1 else f"{base}&pag={page_no}"
        if len(visited) > 1:
            sleep(delay_s)
        try:
            page = fetch(page_url)
        except Exception:  # noqa: BLE001 - preserve partial archive on a page failure
            truncated = True
            break
        if save_dir is not None:
            save_dir.mkdir(parents=True, exist_ok=True)
            (save_dir / f"page-{page_no:03d}.html").write_text(page, encoding="utf-8")
        rows, offered_pages = parse_bandomovil_page(page, page_url)
        if not rows:
            truncated = True
            break
        for row in rows:
            by_id.setdefault(row["id"], row)
        for offered in offered_pages:
            if offered not in visited and offered not in pending:
                pending.append(offered)
    return BoardResult(
        board_url=archive_url,
        anuncios=list(by_id.values()),
        clicks=max(0, len(visited) - 1),
        truncated=truncated,
    )


class NavalcanAyuntamientoAdapter(AyuntamientoAdapter):
    """No-op project/licence adapter while those feeds remain unverified."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        gestiona = read_board(board_url)
        evidence_dir = self.config.get("evidence_dir")
        save_dir = Path(evidence_dir) / "bandomovil-pages" if evidence_dir else None
        bandomovil = read_bandomovil_archive(save_dir=save_dir)
        union: dict[str, dict[str, Any]] = {}
        cross_source: dict[str, str] = {}
        for row in [*gestiona.anuncios, *bandomovil.anuncios]:
            if row["id"] in union:
                continue
            key = _cross_source_dedupe_key(row)
            source = str(row.get("sede") or row.get("fuente") or "")
            if key and key in cross_source and cross_source[key] != source:
                continue
            union[row["id"]] = row
            if key:
                cross_source.setdefault(key, source)
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=gestiona.clicks + bandomovil.clicks,
            truncated=gestiona.truncated or bandomovil.truncated,
        )

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

