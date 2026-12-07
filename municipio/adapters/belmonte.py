"""Adapter shell for Belmonte; public notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
import hashlib
import re
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


MIRROR_BOARD = "https://belmonte.dipucuenca.es/index.php/joomla/2014-01-17-01-10-07"
DATE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b")


class BelmonteAyuntamientoAdapter(AyuntamientoAdapter):
    """Belmonte has no verified public project or licence feed to ingest."""

    @staticmethod
    def _parse_mirror(html: str, page_url: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        host = urlparse(page_url).hostname
        records: dict[str, dict[str, Any]] = {}
        blocks = soup.select(".item-page article, .item-page .item, article")
        for block in blocks:
            heading = block.select_one("h1, h2, h3, .item-title")
            link = block.select_one("h1 a[href], h2 a[href], h3 a[href], .item-title a[href], a[href]")
            title = heading.get_text(" ", strip=True) if heading else ""
            if not title or not link:
                continue
            target = urljoin(page_url, link.get("href", ""))
            if urlparse(target).hostname != host:
                continue
            text = block.get_text(" ", strip=True)
            match = DATE.search(text)
            fecha = None
            if match:
                day, month, year = (int(value) for value in match.groups())
                try:
                    from datetime import date
                    fecha = date(year, month, day).isoformat()
                except ValueError:
                    pass
            stable = "belmonte-dipucuenca-" + hashlib.sha256(target.split("?", 1)[0].encode()).hexdigest()[:20]
            records.setdefault(stable, {
                "id": stable, "fuente": "belmonte_dipucuenca", "url": target,
                "titulo": title, "fecha_publicacion": fecha,
                "descripcion": text, "categoria": None, "procedimiento": None,
            })
        if records:
            return list(records.values())
        # Empty is complete only while the official dedicated board still says
        # it is a notice board and has no article/list entries.
        if "tablón de anuncios" in soup.get_text(" ", strip=True).lower():
            return []
        raise ValueError("Diputación mirror no longer exposes the verified notice-board page")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union Gestiona's complete board with Belmonte's Diputación mirror."""
        try:
            primary = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
            primary_rows = primary.anuncios
            clicks = primary.clicks
            truncated = primary.truncated
        except Exception:  # noqa: BLE001 - attempt the official mirror as an alternative
            primary_rows = []
            clicks = 0
            truncated = True
        try:
            response = requests.get(
                MIRROR_BOARD,
                timeout=30,
                headers={"User-Agent": "homes-municipio-belmonte/1.0"},
            )
            response.raise_for_status()
            mirror_rows = self._parse_mirror(response.text, response.url)
        except Exception:  # noqa: BLE001 - preserve accessible records and flag the gap
            mirror_rows = []
            truncated = True
        by_id = {row["id"]: row for row in primary_rows}
        seen_content = {
            (str(row.get("titulo", "")).casefold(), row.get("expediente"), row.get("fecha_publicacion"))
            for row in by_id.values()
        }
        for row in mirror_rows:
            content_key = (str(row.get("titulo", "")).casefold(), row.get("expediente"), row.get("fecha_publicacion"))
            if row["id"] not in by_id and content_key not in seen_content:
                by_id[row["id"]] = row
                seen_content.add(content_key)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=clicks,
            truncated=truncated,
        )

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified municipal planning updates feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
