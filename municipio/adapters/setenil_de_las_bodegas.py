"""Public notices and planning documents for Setenil de las Bodegas."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://setenildelasbodegas.sedelectronica.es/board/"
LEGACY = "https://www.setenildelasbodegas.es/ayuntamiento/tablon-de-anuncios"
PBOM = "https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/setenil/pbom/"
_DATE = re.compile(r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?!\d)")
_START = re.compile(r"(?:\?|&)start=(\d+)")


def _iso_in(text: str) -> str | None:
    m = _DATE.search(text)
    if not m:
        return None
    d, mth, y = map(int, m.groups())
    try:
        from datetime import date
        return date(y, mth, d).isoformat()
    except ValueError:
        return None


def _slug_id(source: str, identity: str) -> str:
    return f"setenil-{source}-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def parse_legacy_page(page: str, page_url: str = LEGACY) -> list[dict[str, Any]]:
    """Parse one official Joomla/Phoca page without filtering its categories."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for box in soup.select(".pd-filenamebox-bt"):
        a = box.select_one(".pd-filename a[href]")
        if not a:
            continue
        title = a.get_text(" ", strip=True)
        url = urljoin(page_url, a["href"])
        query = parse_qs(urlparse(url).query).get("download", [""])[0]
        ident = query.split(":", 1)[0] or url
        details = box.find_parent(class_=re.compile(r"col-")) or box.parent
        category = ""
        # Category context is present on category pages; generic list cards
        # keep their own source classification when one is displayed.
        category_node = details.select_one(".pd-category, .pd-categories") if details else None
        if category_node:
            category = category_node.get_text(" ", strip=True)
        row = {
            "id": _slug_id("archivo", f"{ident}|{url}"),
            "fuente": "web_municipal_phoca",
            "fuente_origen": "web_municipal_phoca",
            "pagina_fuente": page_url,
            "documento_id": ident,
            "titulo": title,
            "url": url,
            "adjuntos": [{"titulo": title, "url": url}],
            "categoria": category or None,
            # Legacy cards provide no publication-date field. Preserve a date
            # only as a documented date from the title, without assigning it
            # publication semantics the page does not establish.
            "fecha_documentada": _iso_in(title),
        }
        rows.setdefault(url, row)
    return list(rows.values())


def _next_start(page: str, current_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    candidates = []
    current = int(parse_qs(urlparse(current_url).query).get("start", ["0"])[0])
    for a in soup.select("a[href]"):
        m = _START.search(a["href"])
        if m and int(m.group(1)) > current:
            candidates.append((int(m.group(1)), urljoin(current_url, a["href"])))
    return min(candidates)[1] if candidates else None


class SetenilDeLasBodegasAdapter(AyuntamientoAdapter):
    """Reader for the municipal Gestiona board, Joomla archive, and PBOM."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self._get = requests.get

    def read_anuncios(self, board_url: str) -> BoardResult:
        timeout = float(self.config.get("timeout", 35))
        headers = {"User-Agent": str(self.config.get("user_agent", "homes-municipio-setenil/1.0"))}
        rows: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        truncated = False
        clicks = 0

        # The current official notice board is Gestiona; its shared reader
        # handles Wicket pagination and its session cookie.
        try:
            result = read_board(board_url, delay_s=0, timeout=timeout, user_agent=headers["User-Agent"])
            for row in result.anuncios:
                # Preserve the shared reader's stable document identity and
                # all catalogue fields, while namespacing IDs across sources.
                row = dict(row)
                row["id"] = _slug_id("gestiona", row["id"])
                row["fuente"] = "gestiona_setenil"
                row["fuente_origen"] = "gestiona_setenil"
                row["pagina_fuente"] = board_url
                rows.setdefault("gestiona:" + str(row.get("documento_id") or row["id"]), row)
            clicks += result.clicks
            truncated |= result.truncated
        except Exception:
            truncated = True

        # Discover and walk every category offered by the municipal archive,
        # as well as the root list. Pagination is followed until no next page.
        try:
            first = self._get(LEGACY, headers=headers, timeout=timeout)
            first.raise_for_status()
            root_page = first.text
            discovered: list[tuple[str, str]] = [(LEGACY, "Tablón de anuncios")]
            expected_by_category: dict[str, int] = {}
            soup = BeautifulSoup(root_page, "html.parser")
            for a in soup.select("a[href]"):
                href = urljoin(LEGACY, a["href"])
                if urlparse(href).hostname == urlparse(LEGACY).hostname and re.match(
                    r"/ayuntamiento/tablon-de-anuncios/\d+-", urlparse(href).path
                ):
                    if all(href != found for found, _ in discovered):
                        label = a.parent.get_text(" ", strip=True) if a.parent else a.get_text(" ", strip=True)
                        count_match = re.search(r"\((\d+)\)\s*$", label)
                        if count_match:
                            expected_by_category[label[:count_match.start()].strip()] = int(count_match.group(1))
                            label = label[:count_match.start()].strip()
                        discovered.append((href, label or "Tablón de anuncios"))
            category_ids: dict[str, set[str]] = {}
            for start_url, category_name in discovered:
                current = start_url
                while current and current not in visited:
                    visited.add(current)
                    if current == LEGACY:
                        page = root_page
                    else:
                        response = self._get(current, headers=headers, timeout=timeout)
                        response.raise_for_status()
                        page = response.text
                    for row in parse_legacy_page(page, current):
                        row["categoria"] = category_name
                        key = "doc:" + str(row.get("documento_id"))
                        rows.setdefault(key, row)
                        if start_url != LEGACY:
                            category_ids.setdefault(category_name, set()).add(key)
                    current = _next_start(page, current)
                    clicks += bool(current)
                if current:
                    truncated = True
            # Phoca's live category counters are displayed by the official
            # archive. A larger counter than the complete paginated rendering
            # indicates publicly advertised records that this listing omits.
            if any(expected > len(category_ids.get(name, set()))
                   for name, expected in expected_by_category.items()):
                truncated = True
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    def _planning_records(self) -> list[dict[str, Any]]:
        response = self._get(PBOM, headers={"User-Agent": "homes-municipio-setenil/1.0"}, timeout=35)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        records = []
        for a in soup.select("a[href]"):
            title = a.get_text(" ", strip=True)
            if title not in {"Documento completo", "Cartografía"}:
                continue
            url = urljoin(PBOM, a["href"])
            records.append({
                "id": _slug_id("pbom", url),
                "municipio": "Setenil de las Bodegas",
                "titulo": title,
                "tipo": "planeamiento_urbanistico",
                "fecha": None,
                "fecha_publicacion": None,
                "url": url,
                "source": "ayuntamiento",
                "origen": "PBOM Setenil de las Bodegas",
                "documentos": [{"titulo": title, "url": url}],
            })
        if not records:
            raise ValueError("PBOM de Diputación dejó de publicar los documentos verificados")
        return records

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        import json
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
