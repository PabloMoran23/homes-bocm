"""Mayorga portal metadata; announcements use the shared Gestiona reader."""
from __future__ import annotations

import json
import hashlib
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from datetime import date

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


DEFAULT_BOPVA_FEED = (
    "https://bop.sede.diputaciondevalladolid.es/buscarenbop/-/resultado-busqueda/rss"
    "?jsonDataAsHash=eyJvcmdhbmlzbW8iOiIxNDAifQ%3D%3D"
)
_BOP_CODE = re.compile(r"BOPVA-A-\d{4}-\d{5}", re.I)
_PATH_DATE = re.compile(r"/boletines/(\d{4})/([a-z]+)/([0-3]?\d)/", re.I)
_MONTHS = {
    name: number for number, name in enumerate(
        ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"), 1
    )
}


def _published_date(url: str) -> str | None:
    match = _PATH_DATE.search(urlparse(url).path)
    if not match or match.group(2).lower() not in _MONTHS:
        return None
    try:
        return date(int(match.group(1)), _MONTHS[match.group(2).lower()], int(match.group(3))).isoformat()
    except ValueError:
        return None


def parse_bopva_feed(xml_text: str, feed_url: str = DEFAULT_BOPVA_FEED) -> BoardResult:
    """Parse the Diputación's Mayorga-filtered BOP RSS result archive."""
    root = ET.fromstring(xml_text)
    if root.tag != "rss" or root.find("./channel") is None:
        raise ValueError("La respuesta RSS del BOPVA no tiene estructura reconocible")
    items = root.findall("./channel/item")
    by_id: dict[str, dict[str, Any]] = {}
    for item in items:
        title = " ".join((item.findtext("title") or "").split())
        target = (item.findtext("link") or "").strip()
        if not title or not target or urlparse(target).scheme not in ("http", "https"):
            continue
        if urlparse(target).hostname != "bop.sede.diputaciondevalladolid.es":
            continue
        guid = (item.findtext("guid") or target).strip()
        code = _BOP_CODE.search(target) or _BOP_CODE.search(guid)
        stable = code.group(0).lower() if code else hashlib.sha256(guid.encode()).hexdigest()[:24]
        rec: dict[str, Any] = {
            "id": f"bopva-mayorga-{stable}",
            "fuente_original": "bopva_mayorga",
            "sede": "bop.sede.diputaciondevalladolid.es",
            "documento_id": code.group(0).upper() if code else None,
            "url": target,
            "titulo": title,
            "fecha_publicacion": _published_date(target),
        }
        category = " ".join((item.findtext("category") or "").split())
        if category:
            rec["categoria_boletin"] = category
        by_id.setdefault(rec["id"], rec)
    # The configured public feed has a fixed 500-item window. Exactly 500
    # results cannot prove the dedicated archive was fully read.
    return BoardResult(feed_url, list(by_id.values()), clicks=0, truncated=len(items) >= 500)


def _bop_code_from_notice(rec: dict[str, Any]) -> str | None:
    for key in ("titulo", "descripcion", "documento_id", "url"):
        match = _BOP_CODE.search(str(rec.get(key) or ""))
        if match:
            return match.group(0).upper()
    return None


def _merge_sources(board: BoardResult, gazette: BoardResult) -> BoardResult:
    merged = list(board.anuncios)
    index = {_bop_code_from_notice(rec): rec for rec in merged if _bop_code_from_notice(rec)}
    seen = {rec.get("id") for rec in merged}
    for rec in gazette.anuncios:
        code = _bop_code_from_notice(rec)
        existing = index.get(code) if code else None
        if existing is not None:
            existing["url_boletin"] = rec["url"]
            existing["fuentes_adicionales"] = ["bopva_mayorga"]
            if rec.get("categoria_boletin"):
                existing["categoria_boletin"] = rec["categoria_boletin"]
            continue
        if rec["id"] not in seen:
            merged.append(rec)
            seen.add(rec["id"])
    return BoardResult(
        board_url=board.board_url,
        anuncios=merged,
        clicks=board.clicks + gazette.clicks,
        truncated=board.truncated or gazette.truncated,
    )


class MayorgaAyuntamientoAdapter(AyuntamientoAdapter):
    """No project or licence inventory is enabled without a verified feed."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona notices continue to use the project's shared reader; the
        # adapter adds the town-specific BOPVA RSS archive linked by the town.
        board = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        feed_url = str(self.config.get("bopva_mayorga_feed_url") or DEFAULT_BOPVA_FEED)
        request = urllib.request.Request(
            feed_url,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-mayorga/1.0")},
        )
        with urllib.request.urlopen(request, timeout=45) as response:
            data = response.read(5_000_001)
            if len(data) > 5_000_000:
                raise ValueError("El feed RSS del BOPVA supera el tamaño máximo de lectura")
            charset = response.headers.get_content_charset() or "utf-8"
            gazette = parse_bopva_feed(data.decode(charset), feed_url)
        return _merge_sources(board, gazette)

    @staticmethod
    def _disabled(path: Path, reason: str) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
