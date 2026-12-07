"""Villalón de Campos: official Castilla y León planning register reader."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLAU_LIST = "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
PLAU_INDEX = "https://servicios.jcyl.es/PlanPublica/lmuni_plau.do?provincia=47"
MUNICIPALITY = "https://villalondecampos.sedelectronica.es/board/"


def _iso(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


class _Rows(HTMLParser):
    """Extract PLAU table rows while retaining link/document metadata."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[dict[str, Any]]] = []
        self.row: list[dict[str, Any]] | None = None
        self.cell: dict[str, Any] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "tr":
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = {"text": [], "attrs": attrs_dict, "links": []}
            self.row.append(self.cell)
        elif tag == "a" and self.cell is not None:
            self.cell["links"].append({
                "href": attrs_dict.get("href", ""), "title": attrs_dict.get("title", ""),
                "onclick": attrs_dict.get("onclick", ""),
            })
        elif tag == "span" and self.cell is not None:
            title = attrs_dict.get("title")
            if title:
                self.cell["title"] = title

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell["text"].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"}:
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def parse_plau_page(source: str, *, include_history: bool = True) -> list[dict[str, Any]]:
    parser = _Rows()
    parser.feed(source)
    records: list[dict[str, Any]] = []
    for row in parser.rows:
        if len(row) < 6 or "tituloTabla" in str(row[0].get("attrs", {}).get("class", "")):
            continue
        cells = [" ".join("".join(c["text"]).split()) for c in row]
        if not any(cells):
            continue
        # Official archive uses a historical marker image in the final cell.
        # Historical entries are retained by default; callers can explicitly
        # request current records only.
        lastcell = str(row[-1])
        historical = "bot_historico.gif" in lastcell
        if historical and not include_history:
            continue
        title = cells[4]
        if not title:
            continue
        pub_date = _iso(cells[2])
        agreement_date = _iso(cells[3])
        doc_id = None
        bulletin_url = None
        attachments: list[str] = []
        for cell in row:
            for link in cell.get("links", []):
                href = html.unescape(str(link.get("href") or ""))
                stable_href = re.sub(r";jsessionid=[^?]+", "", href, flags=re.I)
                doc_match = re.search(r"[?&]cDocId=(\d+)", href)
                if doc_match:
                    doc_id = doc_match.group(1)
                    attachments.append("https://servicios.jcyl.es" + stable_href if stable_href.startswith("/") else stable_href)
        identity = doc_id or "|".join((title, pub_date or "", agreement_date or "", cells[0], cells[1]))
        records.append({
            "id": "villalon-plau-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20],
            "municipio": "Villalón de Campos", "codigo_ine": "47214",
            "titulo": title, "tipo": row[1].get("title") or cells[1],
            "figura": row[1].get("title") or cells[1], "libro": row[0].get("title") or cells[0],
            "fecha_publicacion": pub_date, "fecha_acuerdo": agreement_date,
            "fecha": pub_date, "url": PLAU_INDEX,
            "url_documento": attachments[0] if attachments else None,
            "adjuntos": attachments, "url_boletin": bulletin_url,
            "source": "plau_jcyl", "expediente": doc_id,
            "historico": historical,
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro PLAU no ofrece geometría municipal vinculada al instrumento",
        })
    return records


class VillalonDeCamposAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://villalondecampos.sedelectronica.es")

    @staticmethod
    def parse_projects(source: str, *, include_history: bool = True) -> list[dict[str, Any]]:
        return parse_plau_page(source, include_history=include_history)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # PLAU lists up to 15 items per page; request its documented historical
        # toggle so the municipal planning archive is not silently omitted.
        params = {
            "provincia": "47", "municipio": "214", "bInfoPublica": "N",
            "filtroSelDoc": "TODOS", "bIncluirHist": "S", "pager.size": "15",
            "pager.reload": "no", "pager.sortname": "fPublicacion", "pager.sortindex": "-3",
        }
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        offset = 0
        seen: set[int] = set()
        while offset not in seen and pages < 100:
            seen.add(offset)
            query = urlencode({**params, "pager.offset": str(offset)})
            url = f"{PLAU_LIST}?{query}"
            request = Request(url, headers={"User-Agent": "homes-municipio-villalon/1.0"})
            with urlopen(request, timeout=30) as response:
                body = response.read(3_000_001)
                if len(body) > 3_000_000:
                    raise ValueError("PLAU response exceeds 3 MB limit")
                source = body.decode(response.headers.get_content_charset() or "utf-8", "replace")
            # This action returns the result-table fragment, not the page shell;
            # the explicit province/municipality query identifies the scope.
            if 'class="cuadroAplicacion"' not in source:
                raise ValueError("PLAU response does not contain its result table")
            page_rows = parse_plau_page(source)
            for record in page_rows:
                rows.setdefault(record["id"], record)
            pages += 1
            # Current and historical list are small; the table's pager links
            # expose a last offset where additional pages exist.
            offsets = [int(x) for x in re.findall(r"pager\.offset=(\d+)", source)]
            next_offsets = [x for x in offsets if x > offset]
            if not next_offsets or not page_rows:
                break
            offset = min(next_offsets)
        else:
            raise ValueError("PLAU pagination loop or 100 page cap")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "pages": pages, "source": PLAU_LIST}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
