"""La Roca de la Sierra: official SITEX planning register records."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import HTTPCookieProcessor, Request, build_opener
from http.cookiejar import CookieJar
from urllib.parse import urlencode

from municipio.adapters.portal import AyuntamientoAdapter

SITEX = "https://sitex.juntaex.es/SITEX"
PLANEAMIENTO_URL = f"{SITEX}/planeamiento?ptofigura=38832"
FIGURE_URL = f"{SITEX}/ptofiguras/viewsigcat/"
FIGURE_LIST_URL = f"{SITEX}/ptofiguras/listadoresultadossigcat"
SITEX_MUNICIPALITY_ID = "160"


class _VisibleText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.parts: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "a":
            self._href = attrs_dict.get("href") or ""
            self._link_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        if tag == "a" and self._href is not None:
            label = " ".join("".join(self._link_text).split())
            self.links.append((self._href, label))
            self._href = None
            self._link_text = []

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)
            if self._href is not None:
                self._link_text.append(data)


def _iso_dmy(value: str | None) -> str | None:
    if not value:
        return None
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_sitex_figure(source: str, figure_id: str) -> dict[str, Any]:
    """Parse one public SITEX figure detail response, rejecting empty shells."""
    parsed = _VisibleText()
    parsed.feed(source)
    text = " ".join(" ".join(parsed.parts).split())
    title_match = re.search(r"Figura urbanística\s+(.*?)\s+Ámbito territorial Roca de la Sierra, La", text, re.I)
    if not title_match or "Ámbito territorial Roca de la Sierra, La" not in text:
        raise ValueError(f"SITEX figure {figure_id} is not a La Roca planning record")
    title = title_match.group(1).strip()
    if not title:
        raise ValueError(f"SITEX figure {figure_id} lacks its published planning title")
    status_match = re.search(r"Estado\s+(Vigente|No vigente)\s+Equipo redactor", text, re.I)
    if not status_match:
        raise ValueError(f"SITEX figure {figure_id} lacks a planning status")
    approval_match = re.search(r"Fecha AD\s+(\d{2}/\d{2}/\d{4})", text)
    publication_match = re.search(r"Fecha de publicación AD\s+(\d{2}/\d{2}/\d{4})", text)
    doe_links = [
        ("https://doe.juntaex.es" + href if href.startswith("/") else href.replace("http://doe.juntaex.es/", "https://doe.juntaex.es/"))
        for href, _ in parsed.links
        if "doe.juntaex.es/pdfs/doe/" in href
    ]
    detail_url = f"{SITEX}/planeamiento?ptofigura={figure_id}"
    ident = hashlib.sha256(f"sitex:{figure_id}".encode()).hexdigest()[:16]
    return {
        "id": f"la-roca-sitex-{ident}",
        "municipio": "La Roca de la Sierra",
        "codigo_ine": "06115",
        "titulo": title,
        "tipo": "planeamiento urbanístico",
        "fase": status_match.group(1).lower(),
        "fecha": None,
        "fecha_aprob": _iso_dmy(approval_match.group(1)) if approval_match else None,
        "fecha_publicacion": _iso_dmy(publication_match.group(1)) if publication_match else None,
        "url": detail_url,
        "url_documento": doe_links[-1] if doe_links else None,
        "documentos": doe_links,
        "source": "ayuntamiento",
        "origen": "SITEX Extremadura",
        "sitex_figure_id": figure_id,
        "descripcion": text[:6000],
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "SITEX detail page has no verified project geometry",
    }


class LaRocaDeLaSierraAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://larocadelasierra.sedelectronica.es")

    def _read_projects(self) -> list[dict[str, Any]]:
        opener = build_opener(HTTPCookieProcessor(CookieJar()))
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-la-roca-de-la-sierra/1.0")}
        # SITEX initializes an anonymous session on the public planning index.
        with opener.open(Request(PLANEAMIENTO_URL, headers=headers), timeout=30) as response:
            index = response.read(2_000_001)
            if len(index) > 2_000_000:
                raise ValueError("SITEX planning index exceeds response limit")
        listing_request = Request(
            FIGURE_LIST_URL,
            data=urlencode({"municipioseleccionado": SITEX_MUNICIPALITY_ID}).encode("ascii"),
            headers={
                **headers,
                "Referer": PLANEAMIENTO_URL,
                "X-Requested-With": "XMLHttpRequest",
                "X-Update": "planeamientosindex",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        with opener.open(listing_request, timeout=30) as response:
            listing = response.read(2_000_001)
            if len(listing) > 2_000_000:
                raise ValueError("SITEX municipal planning list exceeds response limit")
        listing_text = listing.decode("utf-8", errors="replace")
        if "Roca de la Sierra, La" not in listing_text:
            raise ValueError("SITEX municipal planning list no longer identifies La Roca")
        figure_ids = list(dict.fromkeys(re.findall(r"addTab\('/SITEX/ptofiguras/viewsigcat/(\d+)'", listing_text)))
        if not figure_ids:
            raise ValueError("SITEX municipal planning list exposes no figure records")
        rows = []
        for figure_id in figure_ids:
            request = Request(
                FIGURE_URL + figure_id,
                headers={**headers, "X-Requested-With": "XMLHttpRequest", "Referer": PLANEAMIENTO_URL},
            )
            with opener.open(request, timeout=30) as response:
                body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise ValueError(f"SITEX figure {figure_id} exceeds response limit")
                rows.append(parse_sitex_figure(body.decode(response.headers.get_content_charset() or "utf-8"), figure_id))
        return rows

    @staticmethod
    def _write(rows: list[dict[str, Any]], out_jsonl: Path) -> None:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._read_projects()
        self._write(rows, out_jsonl)
        return {"status": "ok", "rows": len(rows), "source": PLANEAMIENTO_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write([], out_jsonl)
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
