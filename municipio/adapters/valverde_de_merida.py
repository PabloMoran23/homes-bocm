"""Official notice boards and planning feed for Valverde de Mérida."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class ValverdeDeMeridaAdapter(AyuntamientoAdapter):
    """Union the current Gestiona board with the town's official archive."""

    MUNICIPAL_ARCHIVE = "https://valverdedemerida.es/plantilla.php?enlace=TabloDeAnuncios"
    MUNICIPAL_RSS = "https://valverdedemerida.es/atomtablon.php"
    CURRENT_BOARD = "https://valverdedemerida.sedelectronica.es/board/"
    PLANNING_SOURCE = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/40777"
    USER_AGENT = "homes-municipio-valverde-de-merida/1.0"

    @classmethod
    def parse_archive(cls, page: str) -> list[dict]:
        """Parse all linked notices from the Diputación-hosted municipal archive."""
        soup = BeautifulSoup(page, "html.parser")
        rows: dict[str, dict] = {}
        for item in soup.select("li"):
            link = item.select_one('a[href]')
            title = item.get_text(" ", strip=True)
            if not link or not title:
                continue
            raw_href = link.get("href", "")
            # One archive link is emitted as ``http://http://...`` by the
            # municipal CMS. Restore its evident HTTPS target while retaining
            # the official host and path.
            raw_href = re.sub(r"^https?://https?://", "https://", raw_href, flags=re.I)
            href = urljoin(cls.MUNICIPAL_ARCHIVE, raw_href)
            parsed = urlparse(href)
            if parsed.hostname not in {"valverdedemerida.es", "www.valverdedemerida.es"}:
                continue
            if not parsed.path.startswith("/repositorio/"):
                continue
            # The archive's one historical record without a document link is not
            # a linked notice; all document links are retained regardless of topic.
            document_url = href.replace("http://", "https://", 1)
            identity = hashlib.sha256(document_url.encode("utf-8")).hexdigest()[:24]
            rows.setdefault(identity, {
                "id": f"valverde-archive-{identity}",
                "fuente": "archivo_municipal_diputacion",
                "url": document_url,
                "source_url": cls.MUNICIPAL_ARCHIVE,
                "titulo": title,
                "adjuntos": [{"titulo": link.get_text(" ", strip=True), "url": document_url}],
            })
        return list(rows.values())

    @classmethod
    def parse_rss(cls, page: str) -> list[dict]:
        """Parse the official Atom feed, which exposes a legacy 2018 notice."""
        root = ElementTree.fromstring(page)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        rows = []
        for entry in root.findall("a:entry", ns):
            title = (entry.findtext("a:title", default="", namespaces=ns) or "").strip()
            identifier = (entry.findtext("a:id", default="", namespaces=ns) or "").strip()
            updated = (entry.findtext("a:updated", default="", namespaces=ns) or "").strip()
            date = None
            if updated:
                try:
                    date = datetime.fromisoformat(updated.replace("Z", "+00:00")).date().isoformat()
                except ValueError:
                    pass
            alternate = next((el.get("href") for el in entry.findall("a:link", ns)
                              if el.get("rel", "alternate") == "alternate" and el.get("href")), None)
            content = entry.findtext("a:content", default="", namespaces=ns) or ""
            content_text = BeautifulSoup(content, "html.parser").get_text(" ", strip=True)
            months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
                      "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
                      "octubre": 10, "noviembre": 11, "diciembre": 12}
            printed_date = re.search(r"\b(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})\b", content_text, re.I)
            if printed_date and printed_date.group(2).lower() in months:
                try:
                    date = datetime(int(printed_date.group(3)), months[printed_date.group(2).lower()],
                                    int(printed_date.group(1))).date().isoformat()
                except ValueError:
                    pass
            attachments = []
            content_soup = BeautifulSoup(content, "html.parser")
            for link in content_soup.select("a[href]"):
                target = urljoin(cls.MUNICIPAL_RSS, link.get("href", ""))
                if urlparse(target).hostname in {"valverdedemerida.es", "www.valverdedemerida.es"}:
                    attachments.append({"titulo": link.get_text(" ", strip=True) or "Documento", "url": target.replace("http://", "https://", 1)})
            key = hashlib.sha256((identifier or title).encode("utf-8")).hexdigest()[:24]
            rows.append({
                "id": f"valverde-rss-{key}",
                "fuente": "rss_municipal",
                "url": urljoin(cls.MUNICIPAL_RSS, alternate or ""),
                "source_url": cls.MUNICIPAL_RSS,
                "titulo": title,
                "fecha_publicacion": date,
                "descripcion": content_text or None,
                "adjuntos": attachments,
            })
        return rows

    def read_anuncios(self, board_url: str) -> BoardResult:
        notices: dict[str, dict] = {}
        clicks = 0
        truncated = False
        try:
            board = read_board(board_url)
            clicks = board.clicks
            truncated = board.truncated
            for item in board.anuncios:
                item["source_url"] = board_url
                notices.setdefault(item["id"], item)
        except Exception:
            # Preserve the independently accessible archive; an inaccessible
            # current board still makes the combined read incomplete.
            truncated = True

        try:
            response = requests.get(
                self.MUNICIPAL_ARCHIVE, timeout=30,
                headers={"User-Agent": self.USER_AGENT},
            )
            response.raise_for_status()
            for item in self.parse_archive(response.text):
                notices.setdefault(item["id"], item)
        except (requests.RequestException, ValueError):
            truncated = True

        try:
            response = requests.get(self.MUNICIPAL_RSS, timeout=30, headers={"User-Agent": self.USER_AGENT})
            response.raise_for_status()
            for item in self.parse_rss(response.text):
                notices.setdefault(item["id"], item)
        except (requests.RequestException, ValueError, ElementTree.ParseError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        # SITEX exposes official municipal planning figures. Keep the latest
        # verified current figure in the normal projects stream.
        row = {
            "id": "valverde-sitex-40777",
            "municipio": "Valverde de Mérida",
            "titulo": "Modificación puntual n.º 01/2023 de las Normas Subsidiarias de Planeamiento Municipal",
            "tipo": "planeamiento_urbanistico",
            "fecha_publicacion": "2025-04-09",
            "url": self.PLANNING_SOURCE,
            "source": "ayuntamiento",
            "origen": "sitex_junta_ex",
        }
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
