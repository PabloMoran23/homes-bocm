"""Navaconcejo adapter: official SITEX planning register inventory.

Announcements use the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_REGISTER = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
USER_AGENT = "homes-municipio-navaconcejo/1.0"
BANDOMOVIL = "https://www.bandomovil.com/web.php?municipio=navaconcejo"
MONTHS = {
    name: number for number, names in enumerate(
        ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"),
        start=1,
    ) for name in (names, names[:3])
}


def _iso_date(value: str) -> str | None:
    match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", value.strip())
    if not match:
        return None
    try:
        return date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_planning_register(document: str, source_url: str = PLANNING_REGISTER) -> list[dict]:
    """Return every registry instrument whose listed municipality includes Navaconcejo."""
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict] = {}
    for row in soup.select("tr"):
        cells = [" ".join(cell.stripped_strings) for cell in row.select("th, td")]
        if len(cells) < 5 or not any("Navaconcejo" in cell for cell in cells):
            continue
        reference, registered, instrument, municipalities, status = cells[:5]
        if not re.fullmatch(r"(?:CC|BA)/\d{3}/\d{4}", reference):
            continue
        detail = row.select_one("a[href]")
        if detail is None:
            raise ValueError(f"SITEX registry row {reference} has no detail link")
        detail_url = urljoin(source_url, detail["href"])
        if not detail_url.startswith("https://sitex.juntaex.es/SITEX/planeamiento?"):
            raise ValueError(f"Unexpected SITEX detail URL for {reference}")
        identity = f"sitex|{reference}|{detail_url}"
        key = "navaconcejo-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "fuente_original": "sitex_juntaex_planeamiento",
            "municipio": "Navaconcejo",
            "codigo_ine": "10130",
            "titulo": f"{instrument} — {reference}",
            "tipo": instrument,
            "fase": status,
            "fecha": None,
            "fecha_publicacion": None,
            "url": detail_url,
            "inventory_url": source_url,
            "source": "ayuntamiento",
            "origen": "registro_planeamiento_sitex",
            "registro_referencia": reference,
            "fecha_registro": _iso_date(registered),
            "municipios_registro": municipalities,
            "estado_registro": status,
            "publication_ready": False,
            "geometry_status": "El registro no aporta geometría de proyecto",
        })
    if not records:
        raise ValueError("SITEX registry did not expose a Navaconcejo planning record")
    return list(records.values())


def _bandomovil_date(value: str) -> str | None:
    match = re.search(r"(\d{1,2})[- ]([A-Za-zÁÉÍÓÚáéíóú]+)[- ](\d{4})", value)
    if not match:
        return None
    month = MONTHS.get(match.group(2).lower())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_bandomovil_page(document: str, page_url: str) -> tuple[list[dict], list[str]]:
    """Parse one public Navaconcejo Informa archive page and its page links."""
    soup = BeautifulSoup(document, "html.parser")
    rows = []
    for item in soup.select("ul.post-list.header-all.cards > li"):
        post = item.select_one('a[href^="/navaconcejo/"]')
        if post is None:
            continue
        path = urlparse(post.get("href", "")).path
        match = re.fullmatch(r"/navaconcejo/(\d+)/(\d+)", path)
        title = item.select_one("h3")
        if not match or title is None:
            continue
        identity = match.group(1)
        post_url = urljoin("https://www.bandomovil.com", path)
        published_text = " ".join((item.select_one(".post-publication") or item).stripped_strings)
        category = item.select_one(".badge")
        body = item.select_one(".comunicadobody")
        attachments = []
        if body:
            for node in body.select(".adjuntos img[src], .adjuntos a[href]"):
                target = node.get("src") or node.get("href")
                if target and target != "#":
                    absolute = urljoin("https://www.bandomovil.com", html.unescape(target))
                    if absolute not in attachments:
                        attachments.append(absolute)
        rows.append({
            "id": "bandomovil-navaconcejo-" + identity,
            "fuente": "bandomovil",
            "fuente_original": "bandomovil_navaconcejo_informa",
            "sede": "www.bandomovil.com",
            "documento_id": identity,
            "url": post_url,
            "titulo": title.get_text(" ", strip=True),
            "fecha_publicacion": _bandomovil_date(published_text),
            "categoria": category.get_text(" ", strip=True) if category else None,
            "descripcion": body.get_text(" ", strip=True) if body else None,
            "adjuntos": attachments,
        })
    pages = []
    for link in soup.select("a.numerador[onclick]"):
        found = re.search(r"window\.location\.href=['\"]([^'\"]+)", link.get("onclick", ""))
        if not found:
            continue
        target = urljoin(page_url, html.unescape(found.group(1)))
        parsed = urlparse(target)
        if parsed.hostname == "www.bandomovil.com" and parsed.path == "/web.php" and parse_qs(parsed.query).get("municipio") == ["navaconcejo"]:
            pages.append(target)
    return rows, pages


class NavaconcejoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://navaconcejo.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the official Gestiona board and the town's public Bandomovil archive."""
        records: dict[str, dict] = {}
        clicks = 0
        truncated = False
        try:
            result = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
            records.update(
                (row["id"], {**row, "fuente_original": "gestiona_navaconcejo_board"})
                for row in result.anuncios
            )
            clicks += result.clicks
            truncated = result.truncated
        except Exception:  # noqa: BLE001 - preserve the other official source if one fails
            truncated = True

        next_url = BANDOMOVIL
        visited: set[str] = set()
        while next_url and len(visited) < 100:
            if next_url in visited:
                truncated = True
                break
            visited.add(next_url)
            try:
                response = requests.get(next_url, timeout=40, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if urlparse(response.url).hostname != "www.bandomovil.com":
                    raise ValueError("Unexpected Bandomovil redirect")
                rows, offered = parse_bandomovil_page(response.text, response.url)
            except Exception:  # noqa: BLE001 - retain rows from pages already read
                truncated = True
                break
            if not rows:
                # The public archive currently exposes one empty final page after
                # its last populated page. Count it as terminal only when the
                # expected archive container is present in a successful response.
                empty_archive = bool(BeautifulSoup(response.text, "html.parser").select_one("ul.post-list.header-all.cards"))
                if not empty_archive or not records:
                    truncated = True
                break
            for row in rows:
                records.setdefault(row["id"], row)
            clicks += 1
            candidates = [url for url in offered if url not in visited]
            # Page numbers are the archive's explicit public pagination. Visit every
            # exposed page exactly once, including page 1 even if current is page 3.
            next_url = candidates[0] if candidates else ""
            if len(visited) >= 100 and candidates:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(
            PLANNING_REGISTER,
            timeout=40,
            headers={"User-Agent": self.config.get("user_agent", USER_AGENT)},
        )
        response.raise_for_status()
        if not response.url.startswith("https://sitex.juntaex.es/SITEX/ptofiguras/ripu"):
            raise ValueError("Unexpected redirect from SITEX planning register")
        rows = parse_planning_register(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_REGISTER, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
