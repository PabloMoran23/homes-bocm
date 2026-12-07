"""Rosalejo notice capture and official SITEX planning record."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37073"
BOARD_URL = "https://rosalejo.sedelectronica.es/board/"
MUNICIPAL_ARCHIVE_URL = "https://www.rosalejo.es/tablon-de-anuncios"
_MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
           "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
           "octubre": 10, "noviembre": 11, "diciembre": 12}


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tag_stack: list[str] = []
        self.blocks: list[tuple[str, str]] = []
        self.parts: list[str] = []
        self.hrefs: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag in ("td", "th", "h1", "h2"):
            self.tag_stack.append(tag)
            self.parts = []
        if tag == "a" and attrs_dict.get("href"):
            self.hrefs.append((attrs_dict["href"] or "", ""))

    def handle_data(self, data: str) -> None:
        if self.tag_stack:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.tag_stack and tag == self.tag_stack[-1]:
            self.blocks.append((tag, " ".join("".join(self.parts).split())))
            self.tag_stack.pop()
            self.parts = []


def _iso_dmy(value: str) -> str | None:
    try:
        return date(*(int(x) for x in reversed(value.split("/")))).isoformat()
    except (ValueError, TypeError):
        return None


class RosalejoAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona is read by the shared session-aware reader. The municipality
        # also publishes a separate Liferay notice archive, which is unioned in.
        records: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        try:
            gestiona = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            for record in gestiona.anuncios:
                record["origen_fuente"] = "gestiona"
                records[record["id"]] = record
            clicks += gestiona.clicks
            truncated = gestiona.truncated
        except Exception:
            truncated = True
        try:
            archived, pages, archive_truncated = self._read_municipal_archive()
            for record in archived:
                record["origen_fuente"] = "portal_municipal_liferay"
                records.setdefault(record["id"], record)
            clicks += pages
            truncated = truncated or archive_truncated
        except Exception:
            # Keep successful Gestiona rows if the official mirror is down.
            truncated = True
        if not records:
            raise RuntimeError("Both official Rosalejo notice sources failed or returned no records")
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def parse_archive_listing(source: str) -> list[dict[str, str]]:
        soup = BeautifulSoup(source, "html.parser")
        portlet = soup.select_one(".portlet-asset-publisher")
        if portlet is None:
            raise ValueError("Rosalejo municipal notice archive is missing")
        entries = []
        for anchor in portlet.select('a[href*="/content/id/"]'):
            match = re.search(r"/content/id/(\d+)", anchor.get("href", ""))
            title = anchor.get_text(" ", strip=True)
            if match and title:
                entries.append({"document_id": match.group(1), "titulo": title,
                                "url": urljoin(MUNICIPAL_ARCHIVE_URL, anchor["href"])})
        if not entries:
            raise ValueError("Rosalejo municipal notice archive returned no entries")
        return entries

    @staticmethod
    def parse_archive_detail(source: str, entry: dict[str, str]) -> dict[str, Any]:
        soup = BeautifulSoup(source, "html.parser")
        content = soup.select_one(".asset-content")
        if content is None:
            raise ValueError(f"Municipal archive detail {entry['document_id']} is unavailable")
        text = " ".join(content.get_text(" ", strip=True).split())
        date_match = re.search(r"\b(\d{1,2})\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(\d{4})\b", text, re.I)
        published = None
        if date_match:
            published = date(int(date_match.group(3)), _MONTHS[date_match.group(2).lower()], int(date_match.group(1))).isoformat()
        attachments = []
        for anchor in content.select("a[href]"):
            link = urljoin(entry["url"], anchor["href"])
            if link.startswith(("http://", "https://")):
                attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": link})
        return {
            "id": f"rosalejo-liferay-{entry['document_id']}", "fuente": "tablon_municipal_liferay",
            "documento_id": entry["document_id"], "titulo": entry["titulo"],
            "url": entry["url"], "fecha_publicacion": published,
            "descripcion": text, "adjuntos": attachments,
        }

    def _read_municipal_archive(self) -> tuple[list[dict[str, Any]], int, bool]:
        def fetch(url: str) -> str:
            req = Request(url, headers={"User-Agent": "homes-municipio-rosalejo/1.0"})
            with urlopen(req, timeout=30) as response:
                body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise ValueError(f"Rosalejo archive page exceeds size limit: {url}")
                return body.decode(response.headers.get_content_charset() or "utf-8")

        entries = self.parse_archive_listing(fetch(MUNICIPAL_ARCHIVE_URL))
        # The public listing presents exactly 100 entries and exposes no pager;
        # mark it capped so this historical mirror is never treated as complete.
        capped = len(entries) >= 100
        rows: list[dict[str, Any]] = []
        visited = 1
        failed = False
        for entry in entries:
            try:
                time.sleep(float(self.config.get("request_delay_s", 0.15)))
                rows.append(self.parse_archive_detail(fetch(entry["url"]), entry))
                visited += 1
            except Exception:
                failed = True
        return rows, visited, capped or failed

    @staticmethod
    def parse_planning(html: str, url: str = PLANNING_URL) -> list[dict[str, Any]]:
        page = _Page()
        page.feed(html)
        text = " ".join(value for _, value in page.blocks)
        if "Rosalejo" not in html or "PGM.M-001" not in text or "MÁS INFORMACIÓN" not in html:
            raise ValueError("SITEX page does not expose the verified Rosalejo PGM.M-001 record")
        # SITEX exposes the approval and deposit dates in its metadata table.
        # Keep the publication date specifically tied to the DOE row.
        found = {m.group(1): m.group(2) for m in re.finditer(
            r"<th[^>]*>\s*(Referencia|Tipo de tramitación|Fecha AD|Fecha de depósito|Nº de depósito|Fecha de publicación AD|Diario de publicación AD)\s*</th>\s*<td[^>]*>(.*?)</td>",
            html, re.I | re.S)}
        clean = {k: re.sub(r"<[^>]+>", "", v).strip() for k, v in found.items()}
        publication = _iso_dmy(clean.get("Fecha de publicación AD", ""))
        approval = _iso_dmy(clean.get("Fecha AD", ""))
        doe = re.search(r"href=['\"](https?://doe\.juntaex\.es/[^'\"]+\.pdf)['\"][^>]*>\s*Publicación en DOE de la aprobación definitiva", html, re.I)
        if not publication or not approval or not doe:
            raise ValueError("SITEX Rosalejo planning metadata or DOE publication link is missing")
        stable = hashlib.sha256((url + "|" + clean["Referencia"]).encode()).hexdigest()[:16]
        return [{
            "id": f"rosalejo-planning-{stable}", "municipio": "Rosalejo", "codigo_ine": "10901",
            "titulo": "Plan General Municipal de Rosalejo, modificación 001",
            "tipo": "planeamiento_urbanistico", "fase": "aprobación definitiva",
            "fecha": None, "fecha_aprob": approval, "fecha_publicacion": publication,
            "url": url, "url_documento": re.sub(r"^http://", "https://", doe.group(1)), "source": "ayuntamiento",
            "origen": "SITEX", "expediente": clean.get("Referencia"),
            "procedimiento": clean.get("Tipo de tramitación"),
            "descripcion": f"Aprobación definitiva publicada en DOE; depósito {clean.get('Nº de depósito', '')}.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "SITEX record has no verified project geometry",
        }]

    def _planning(self) -> list[dict[str, Any]]:
        req = Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-rosalejo/1.0"})
        with urlopen(req, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SITEX planning page exceeds bounded response size")
            return self.parse_planning(body.decode(response.headers.get_content_charset() or "utf-8"))

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning()
        return {**self._write(out_jsonl, rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
