"""Capture the Cifuentes Gestiona board and its linked municipal notice archive."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://cifuentes.sedelectronica.es/board/"
ARCHIVE_URL = "https://portaldetransparenciacifuentes.wordpress.com/pagina-de-inicio/65-2/tablon-de-anuncios/"
USER_AGENT = "homes-municipio-cifuentes/1.0"
_DATE = re.compile(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)|(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")


def _explicit_date(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    try:
        if match.group(1):
            return date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
        return date(int(match.group(4)), int(match.group(5)), int(match.group(6))).isoformat()
    except ValueError:
        return None


def parse_archive(html: str, archive_url: str = ARCHIVE_URL) -> list[dict[str, Any]]:
    """Parse the transparency site's linked public notice documents."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".entry-content") or soup.select_one("main") or soup
    if soup.select_one('a[rel="next"]') or any(
        re.search(r"\b(?:older posts|siguiente|más antiguas)\b", a.get_text(" ", strip=True), re.I)
        for a in content.select("a[href]")
    ):
        raise ValueError("El archivo de transparencia tiene paginación no recorrida")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in content.select("a[href]"):
        href = urljoin(archive_url, anchor.get("href", ""))
        parsed = urlparse(href)
        # WordPress appends share links to the article body; they are controls,
        # not publication records.
        if parsed.scheme not in {"http", "https"} or "share" in parse_qs(parsed.query):
            continue
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if not title or title.lower() == "descarga":
            title = " ".join(anchor.parent.get_text(" ", strip=True).split())
        if not title:
            continue
        url = href.split("#", 1)[0]
        identity = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        date_text = title + " " + " ".join(anchor.parent.get_text(" ", strip=True).split())
        row = {
            "id": f"cifuentes-archivo-{identity}",
            "fuente": "archivo_transparencia_municipal",
            "titulo": title,
            "url": url,
            "url_fuente": archive_url,
            "adjuntos": [{"titulo": title, "url": url}],
        }
        published = _explicit_date(date_text)
        if published:
            row["fecha_publicacion"] = published
        rows.setdefault(url, row)
    return list(rows.values())


def _dedupe_key(row: dict[str, Any]) -> tuple[str, ...]:
    document = str(row.get("documento_id") or "").strip().lower()
    if document:
        return ("doc", document)
    title = re.sub(r"\W+", " ", str(row.get("titulo") or "").casefold()).strip()
    expediente = str(row.get("expediente") or "").casefold().strip()
    published = str(row.get("fecha_publicacion") or "")
    return ("text", title, expediente, published)


class CifuentesAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.cifuentes.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Keep the shared Gestiona reader's session-aware paging and merge its
        # live results with the official municipal transparency archive.
        board = read_board(board_url)
        if not board.anuncios:
            raise RuntimeError(f"El tablón oficial de Cifuentes está vacío: {board_url}")
        truncated = board.truncated
        try:
            request = urllib.request.Request(ARCHIVE_URL, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError("El archivo de transparencia supera el límite de lectura")
            archive = parse_archive(payload.decode("utf-8", "replace"))
        except Exception:
            # Keep successful board results while preserving the visible gap.
            archive = []
            truncated = True

        union: dict[tuple[str, ...], dict[str, Any]] = {}
        for row in [*board.anuncios, *archive]:
            key = _dedupe_key(row)
            if key not in union:
                union[key] = row
            elif row.get("url") and row.get("url") != union[key].get("url"):
                prior = union[key]
                prior.setdefault("fuentes_adicionales", []).append(row.get("url"))
                if row.get("adjuntos"):
                    prior.setdefault("adjuntos", []).extend(row["adjuntos"])
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=board.clicks,
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {
            "status": "disabled",
            "reason": "La documentación oficial localizada describe el planeamiento vigente, pero no ofrece un feed fiable de proyectos urbanísticos municipales.",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
