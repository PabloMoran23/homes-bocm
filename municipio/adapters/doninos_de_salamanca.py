"""Official planning-document inventory for Doñinos de Salamanca."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class DoninosDeSalamancaAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads the municipality's published urban-planning document inventory."""

    SOURCE = "https://ayto-doninos.com/el-ayuntamiento/urbanismo/planeamiento-urbanistico/"
    HOME = "https://ayto-doninos.com/"
    USER_AGENT = "homes-municipio-doninos-de-salamanca/1.0"
    _DATE = re.compile(
        r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+"
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+"
        r"(\d{1,2})\s+\d{2}:\d{2}:\d{2}\s+(?:CEST|CET)\s+(\d{4})",
        re.I,
    )
    _MONTHS = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }

    @classmethod
    def _iso_date(cls, value: str) -> str | None:
        match = cls._DATE.search(value)
        if not match:
            return None
        month, day, year = match.groups()
        try:
            return date(int(year), cls._MONTHS[month.lower()], int(day)).isoformat()
        except ValueError:
            return None

    @classmethod
    def parse_inventory(cls, page: str, source_url: str | None = None) -> list[dict]:
        """Parse all published rows from the dedicated planning inventory page."""
        source_url = source_url or cls.SOURCE
        soup = BeautifulSoup(page, "html.parser")
        rows: list[dict] = []
        seen: set[str] = set()
        for table in soup.select("table"):
            heading = table.find_previous(["h2", "h3", "h4"])
            section = heading.get_text(" ", strip=True) if heading else "Planeamiento urbanístico"
            for tr in table.select("tr"):
                cells = tr.find_all("td", recursive=False)
                if len(cells) < 2:
                    continue
                title = cells[0].get_text(" ", strip=True)
                if not title:
                    continue
                headers = table.find("tr")
                date_header = " ".join(
                    cell.get_text(" ", strip=True).lower()
                    for cell in (headers.find_all(["th", "td"], recursive=False) if headers else [])
                )
                anchors = cells[2].select("a[href]") if len(cells) > 2 else tr.select("a[href]")
                links: list[dict[str, str]] = []
                for anchor in anchors:
                    raw_url = urljoin(source_url, anchor["href"])
                    clean_url, _fragment = urldefrag(raw_url)
                    if urlparse(clean_url).scheme not in {"http", "https"}:
                        continue
                    links.append({"titulo": anchor.get_text(" ", strip=True) or title, "url": clean_url})
                if not links:
                    continue
                identity = links[0]["url"]
                if identity in seen:
                    continue
                seen.add(identity)
                published = cls._iso_date(cells[1].get_text(" ", strip=True))
                digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
                record = {
                    "id": f"doninos-plan-{digest}",
                    "municipio": "Doñinos de Salamanca",
                    "titulo": title,
                    "tipo": "planeamiento_urbanistico",
                    "categoria": section,
                    "descripcion": title,
                    "fecha": published,
                    "url": identity,
                    "source": "ayuntamiento",
                    "origen": "inventario_planeamiento_urbanistico",
                    "documentos": links,
                }
                if "public" in date_header:
                    record["fecha_publicacion"] = published
                rows.append(record)
        return rows

    @classmethod
    def parse_home_board(cls, page: str) -> list[dict]:
        """Parse the additional four-item notice panel on the municipal home page."""
        soup = BeautifulSoup(page, "html.parser")
        heading = next((
            item for item in soup.find_all(["h2", "h3", "h4"])
            if item.get_text(" ", strip=True).casefold() == "tablón de anuncios"
        ), None)
        if heading is None:
            return []
        panel_group = heading.find_next("div", class_="panel-group")
        if panel_group is None:
            return []
        rows: list[dict] = []
        for panel in panel_group.select(".panel"):
            title_link = panel.select_one(".panel-title a")
            detail = panel.select_one(".panel-collapse a[href]")
            if title_link is None or detail is None:
                continue
            title = title_link.get_text(" ", strip=True)
            url = urljoin(cls.HOME, detail["href"])
            digest = hashlib.sha256(f"{title}|{url}".encode("utf-8")).hexdigest()[:20]
            rows.append({
                "id": f"doninos-web-aviso-{digest}",
                "fuente": "web_municipal",
                "sede": "ayto-doninos.com",
                "titulo": title,
                "url": url,
                "fuente_url": cls.HOME,
                "documentos": [{
                    "titulo": detail.get_text(" ", strip=True) or title,
                    "url": url,
                }],
            })
        return rows

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the full Gestiona board and the municipal site's notice panel."""
        board = read_board(board_url)
        by_id = {row["id"]: row for row in board.anuncios}
        truncated = board.truncated
        try:
            response = requests.get(self.HOME, timeout=30, headers={"User-Agent": self.USER_AGENT})
            response.raise_for_status()
            home_rows = self.parse_home_board(response.text)
            if not home_rows:
                truncated = True
            for row in home_rows:
                by_id.setdefault(row["id"], row)
        except requests.RequestException:
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks,
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        temporary.replace(path)
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(self.SOURCE, timeout=30, headers={"User-Agent": self.USER_AGENT})
        response.raise_for_status()
        rows = self.parse_inventory(response.text)
        if not rows:
            raise ValueError(f"No se encontraron documentos en el inventario oficial: {self.SOURCE}")
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
