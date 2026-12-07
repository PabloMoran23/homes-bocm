"""La Coronada's Gestiona board; notice pagination is handled by shared reader."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, parse_rows, read_board


BOARD_URL = "https://lacoronada.sedelectronica.es/board/"
SITEX_URL = "https://sitex.juntaex.es/SITEX/planeamiento?municipio=55"
SITEX_LIST_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/listadoresultadossigcat"
SITEX_BASE = "https://sitex.juntaex.es/SITEX"


def parse_notice_page(page: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse one official Gestiona board page without filtering its categories."""
    return parse_rows(page, board_url)


def parse_planning_inventory(fragment: str) -> list[dict[str, Any]]:
    """Parse SITEX's municipality-specific official planning inventory fragment."""
    soup = BeautifulSoup(fragment, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for item in soup.select('li[id^="enlaceexpediente"]'):
        match = re.fullmatch(r"enlaceexpediente(\d+)", item.get("id", ""))
        link = item.select_one('a[id^="identificadordelenlaceaplaneamiento"]')
        if not match or link is None:
            continue
        sitex_id = match.group(1)
        title = link.get("title", "").strip()
        raw = link.get_text(" ", strip=True)
        if not title:
            title = re.sub(r"\s+", " ", raw)
        title = re.sub(r"\s*-\s*\(fecha publicación A\.D\.\s*:.*?\)\s*$", "", title, flags=re.I)
        status_img = item.select_one("img[title]")
        status = (status_img.get("title") or "").strip() if status_img else None
        date_match = re.search(r"fecha publicación A\.D\.\s*:\s*(\d{2})/(\d{2})/(\d{4})", link.get("title", "") + " " + raw, re.I)
        published = f"{date_match.group(3)}-{date_match.group(2)}-{date_match.group(1)}" if date_match else None
        details = urljoin(SITEX_BASE + "/", f"ptofiguras/viewsigcat/{sitex_id}")
        print_record = urljoin(SITEX_BASE + "/", f"ptofiguras/imprimirinfogeneral/{sitex_id}")
        rows[sitex_id] = {
            "id": f"sitex-la-coronada-{sitex_id}",
            "municipio": "La Coronada",
            "codigo_ine": "06039",
            "titulo": title,
            "tipo": re.sub(r"\s+-\s+(?:V|NV|TR)\s*$", "", raw).strip(),
            "fase": status,
            "fecha": None,
            "fecha_publicacion": published,
            "url": details,
            "url_documento": print_record,
            "source": "sitex",
            "origen": "registro_autonomico_planeamiento",
            "sitex_id": sitex_id,
            "descripcion": re.sub(r"\s+", " ", raw),
        }
    return list(rows.values())


class LaCoronadaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter shell for the standard project/licence contract plus shared board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-la-coronada/1.0"}
        page = session.get(SITEX_URL, timeout=40, headers=headers)
        page.raise_for_status()
        result = session.post(
            SITEX_LIST_URL,
            data={"data[municipioseleccionado]": "55"},
            headers={
                **headers,
                "X-Update": "planeamientosindex",
                "X-Requested-With": "XMLHttpRequest",
                "Referer": SITEX_URL,
            },
            timeout=40,
        )
        result.raise_for_status()
        rows = parse_planning_inventory(result.text)
        if not rows or "Coronada, La" not in result.text:
            raise ValueError("SITEX returned no verifiable La Coronada planning inventory")
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SITEX_URL}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified complete public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
