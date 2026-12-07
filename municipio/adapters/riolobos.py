"""Riolobos municipal notices and verified SITEX planning register record."""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text


class RiolobosAyuntamientoAdapter(AyuntamientoAdapter):
    BOARD_URL = "https://riolobos.sedelectronica.es/board/"
    PLANNING_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/36457"

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The town's official notice board is Gestiona; use its shared session
        # and Wicket pagination reader without applying subject/date filters.
        return read_board(board_url)

    @classmethod
    def parse_planning(cls, page: str) -> list[dict]:
        soup = BeautifulSoup(page, "html.parser")
        text = soup.get_text(" ", strip=True)
        if "Riolobos" not in text or "PROYECTO DE DELIMITACION DE SUELO URBANO" not in text:
            raise ValueError("SITEX page does not contain the reviewed Riolobos planning record")
        if "Estado Vigente" not in text:
            raise ValueError("SITEX no longer marks the Riolobos planning figure as vigente")
        attachments = []
        for a in soup.select("a[download][href]"):
            title = a.get("download", "").strip()
            if title.lower().endswith(".pdf"):
                attachments.append({"titulo": title, "url": urljoin(cls.PLANNING_URL, a["href"])})
        if not attachments:
            raise ValueError("SITEX planning record has no accessible document links")
        approved = re.search(r"(\d{2})/(\d{2})/(\d{4})\s+Aprobación Definitiva", text, re.I)
        published = re.search(r"(\d{2})/(\d{2})/(\d{4})\s+Publicación en BOP de la aprobación definitiva", text, re.I)
        rows = []
        if approved:
            day, month, year = approved.groups()
            approval_date = f"{year}-{month}-{day}"
            publication_date = None
            if published:
                pday, pmonth, pyear = published.groups()
                publication_date = f"{pyear}-{pmonth}-{pday}"
            rows.append({
                "id": "sitex-riolobos-pdsu-36457",
                "municipio": "Riolobos",
                "titulo": "Proyecto de Delimitación de Suelo Urbano",
                "tipo": "planeamiento_urbanistico",
                "fecha": approval_date,
                "fecha_aprob": approval_date,
                "fecha_acuerdo": approval_date,
                "fecha_publicacion": publication_date,
                "estado": "Vigente",
                "url": cls.PLANNING_URL,
                "source": "SITEX Junta de Extremadura",
                "expediente": "36457",
                "documentos": attachments,
                "geometry_status": "unavailable",
                "publication_ready": False,
            })
        if not rows:
            raise ValueError("SITEX no longer exposes the explicit approval date")
        return rows

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(self.PLANNING_URL, headers={"User-Agent": "homes-municipio-riolobos/1.0"})
        page = fetch_text(request, timeout=35)
        return self._write(out_jsonl, self.parse_planning(page))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
