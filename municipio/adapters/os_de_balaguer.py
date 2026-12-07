"""Public AOC e-TAULER reader for Os de Balaguer."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from html.parser import HTMLParser
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "2515690004"
BOARD = "https://tauler.seu-e.cat/inici?idEns=2515690004"
API = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 10
POUM = "https://www.osbalaguer.cat/ajuntament/informacio-urbanistica/poum"


def _get_json(url: str) -> dict[str, Any]:
    req = Request(url, headers={"User-Agent": "homes-municipio-os-de-balaguer/1.0", "Accept": "application/json"})
    with urlopen(req, timeout=30) as response:
        return json.loads(response.read(2_000_001).decode("utf-8"))


class OsDeBalaguerAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.osbalaguer.cat")

    @staticmethod
    def parse_board_page(payload: dict[str, Any]) -> list[dict[str, Any]]:
        records = payload.get("edictes")
        if not isinstance(records, list):
            raise ValueError("AOC e-TAULER response has no edictes list")
        return records

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") not in {BOARD.rstrip("/"), "https://tauler.seu-e.cat/inici"}:
            raise ValueError("Unexpected Os de Balaguer official e-TAULER URL")
        base = f"{API}/edictes?ens={ENS}&locale=ca"
        first = _get_json(base)
        total = first.get("totalEdictes")
        if not isinstance(total, int) or total < 0:
            raise ValueError("AOC e-TAULER response has no reliable total count")
        rows: dict[str, dict[str, Any]] = {}
        pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
        for page in range(pages):
            payload = first if page == 0 else _get_json(f"{base}&page={page}")
            listed = self.parse_board_page(payload)
            if not listed:
                return BoardResult(board_url, list(rows.values()), page, True)
            for item in listed:
                uid = str(item.get("id_edicte") or "")
                if not uid:
                    continue
                detail = _get_json(f"{API}/edictes/{uid}?ens={ENS}&locale=ca")
                classes = detail.get("classificacions", item.get("classificacions", []))
                categoria = " | ".join(
                    " / ".join(str(c.get(k)) for k in ("concepte", "categoria", "subcategoria") if c.get(k))
                    for c in classes if isinstance(c, dict)
                )
                attachments = []
                for doc in detail.get("documents", []):
                    for key in ("uuidEdicte", "uuidDiligencia"):
                        if doc.get(key):
                            attachments.append({"url": f"{API}/documents/{doc[key]}/info?ens={ENS}", "documento_id": doc[key]})
                for attachment in detail.get("adjunts", []):
                    if isinstance(attachment, dict):
                        attachments.append(attachment)
                identity = f"{ENS}|{uid}"
                rows[uid] = {
                    "id": "aoc-tauler-osbalaguer-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
                    "fuente": "aoc_tauler", "sede": "tauler.seu-e.cat", "documento_id": uid,
                    "url": f"https://tauler.seu-e.cat/edictes/{uid}?idEns={ENS}",
                    "titulo": detail.get("titol") or item.get("titol", ""),
                    "descripcion": detail.get("descripcio") or item.get("descripcio"),
                    "fecha_publicacion": _date(detail.get("data_publicacio") or item.get("data_publicacio")),
                    "fecha_fin": _date(detail.get("data_retirada") or item.get("data_retirada")),
                    "categoria": categoria or None, "procedimiento": None,
                    "expediente": None, "adjuntos": attachments,
                    "clasificaciones_originales": classes,
                    "tags_originales": detail.get("tags", item.get("tags", [])),
                }
        return BoardResult(board_url, list(rows.values()), max(0, pages - 1), len(rows) < total)

    @staticmethod
    def parse_projects_page(page: str) -> list[dict[str, Any]]:
        parser = _Links()
        parser.feed(page)
        title = re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S)
        if not title or "poum" not in title.group(1).lower():
            raise ValueError("Municipal POUM source does not identify a planning page")
        docs = [{"titulo": text, "url": urljoin(POUM, href)} for text, href in parser.links
                if href.lower().split("?")[0].endswith((".pdf", ".zip"))]
        return [{
            "id": "os-de-balaguer-poum", "municipio": "Os de Balaguer", "codigo_ine": "25156",
            "titulo": "Pla d'ordenació urbanística municipal (POUM) d'Os de Balaguer",
            "tipo": "POUM", "fase": None, "fecha": None, "fecha_publicacion": None,
            "url": POUM, "source": "ayuntamiento", "origen": "planejament_municipal",
            "documentos": docs, "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "No se verificó geometría asociada al POUM",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        req = Request(POUM, headers={"User-Agent": "homes-municipio-os-de-balaguer/1.0"})
        with urlopen(req, timeout=30) as response:
            page = response.read(2_000_001).decode(response.headers.get_content_charset() or "utf-8")
        rows = self.parse_projects_page(page)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": POUM, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.href = ""
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href") or ""
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((" ".join("".join(self.text).split()), self.href))
            self.href, self.text = "", []


def _date(value: Any) -> str | None:
    if not value:
        return None
    value = str(value)
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


