"""Public notice and planning sources for Peñas de San Pedro."""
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
from municipio.gestiona_board import BoardResult

BOARD = "https://penasdesanpedro.sedipualba.es/tablondeanuncios/default.aspx"
RSS = "https://penasdesanpedro.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
WP_ANNOUNCEMENTS = "https://penasdesanpedro.es/anuncios/"
PLANNING = "https://penasdesanpedro.es/plan-de-ordenacion-municipal/"
UA = "homes-municipio-penas-de-san-pedro/1.0"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_SPANISH_DATE = re.compile(r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})\b", re.I)
_MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
           "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(x) for x in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _stable(prefix: str, identity: str) -> str:
    return prefix + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def parse_board(html: str, board_url: str = BOARD) -> list[dict]:
    """Parse all notice rows in the board's published archive page."""
    soup = BeautifulSoup(html, "html.parser")
    rows = {}
    for tr in soup.select("#ctl00_ctl00_cphM_cph_pnlAnuncios tr"):
        a = tr.select_one('a[href*="anuncio.aspx?id="]')
        if not a:
            continue
        img = a.select_one("img[alt]")
        title = (img.get("alt", "").strip() if img else "") or a.get_text(" ", strip=True)
        if not title:
            continue
        url = urljoin(board_url, a["href"])
        parsed = urlparse(url)
        if parsed.hostname != "penasdesanpedro.sedipualba.es":
            continue
        match = re.search(r"[?&]id=(\d+)", url)
        notice_code = match.group(1) if match else None
        date_el = tr.select_one("td span")
        row = {
            "id": _stable("sedipualba-penas-", notice_code or url),
            "fuente": "sedipualba",
            "fuente_original": "sedipualba",
            "documento_id": notice_code,
            "url": url,
            "titulo": title,
            "fecha_publicacion": _iso(date_el.get_text(" ", strip=True) if date_el else None),
            "source_url": board_url,
        }
        rows[row["id"]] = row
    return list(rows.values())


def parse_rss(xml: str) -> list[dict]:
    """Parse the authority's RSS archive (a second, overlapping list)."""
    root = ElementTree.fromstring(xml)
    rows = {}
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        if not title or not url:
            continue
        parsed = urlparse(url)
        match = re.search(r"(?:^|&)id=(\d+)", parsed.query)
        if parsed.hostname != "penasdesanpedro.sedipualba.es" or not match:
            continue
        pub = item.findtext("pubDate")
        try:
            date = datetime.strptime(pub.strip(), "%a, %d %b %Y %H:%M:%S %Z").date().isoformat() if pub else None
        except ValueError:
            date = None
        row = {
            "id": _stable("sedipualba-penas-", match.group(1)),
            "fuente": "sedipualba",
            "fuente_original": "sedipualba",
            "documento_id": match.group(1),
            "url": url,
            "titulo": title,
            "fecha_publicacion": date,
            "source_url": RSS,
        }
        rows[row["id"]] = row
    return list(rows.values())


def parse_municipal_archive(html: str, page_url: str = WP_ANNOUNCEMENTS) -> tuple[list[dict], str | None]:
    """Parse one municipal-site Anuncios page and return a discovered next page."""
    soup = BeautifulSoup(html, "html.parser")
    rows = {}
    for a in soup.select("table a[href]"):
        title = a.get_text(" ", strip=True)
        url = urljoin(page_url, a["href"])
        p = urlparse(url)
        if p.hostname != "penasdesanpedro.es" or not title:
            continue
        row = {
            "id": _stable("penas-web-", p.path.rstrip("/").lower()),
            "fuente": "web_municipal_anuncios",
            "fuente_original": "web_municipal_anuncios",
            "url": url,
            "titulo": title,
            "source_url": page_url,
        }
        rows[row["id"]] = row
    next_url = None
    for a in soup.select('a[rel="next"], .pagination a[href], a.next[href]'):
        label = (a.get_text(" ", strip=True) + " " + str(a.get("aria-label", ""))).lower()
        if a.get("rel") == ["next"] or re.search(r"siguiente|next|»|›", label):
            next_url = urljoin(page_url, a["href"])
            break
    return list(rows.values()), next_url


def _details(html: str, row: dict) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    data = dict(row)
    code = soup.select_one("[id$='lblCodigo']")
    if code:
        m = re.search(r"(\d+)", code.get_text(" ", strip=True))
        if m:
            data["expediente"] = m.group(1)
    exposition = soup.select_one(".fechas-exposicion")
    if exposition:
        span = exposition.get_text(" ", strip=True)
        dates = [datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))).date().isoformat()
                 for m in _DATE.finditer(span)]
        if dates and dates[0]:
            data.setdefault("fecha_publicacion", dates[0])
        if len(dates) > 1 and dates[1]:
            data["fecha_fin"] = dates[1]
    heading = soup.find("h2")
    main = heading.find_next("p") if heading else None
    if main:
        description = main.get_text(" ", strip=True)
        if description:
            data["descripcion"] = description
    attachments = []
    for block in soup.select(".adjunto"):
        link = block.select_one("a.adjunto-descargar[href]") or block.select_one("a[href]")
        title = block.select_one(".adjunto-titulo")
        if link:
            attachments.append({"titulo": title.get_text(" ", strip=True) if title else "", "url": urljoin(row["url"], link["href"])})
    if attachments:
        data["adjuntos"] = attachments
    return data


def _municipal_post_details(html: str, row: dict) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    data = dict(row)
    time_el = soup.select_one("time[datetime]")
    if time_el:
        value = time_el.get("datetime", "")
        match = re.match(r"(\d{4}-\d{2}-\d{2})", value)
        if match:
            data["fecha_publicacion"] = match.group(1)
    content = soup.select_one(".entry-content, .post-content, article, main .content.hentry")
    if content:
        heading = content.select_one("h1.entry-title")
        if heading:
            heading.decompose()
        description = content.get_text(" ", strip=True)
        if description:
            data["descripcion"] = description
        if not data.get("fecha_publicacion"):
            match = _SPANISH_DATE.search(description)
            if match:
                try:
                    data["fecha_publicacion"] = datetime(int(match.group(3)), _MONTHS[match.group(2).lower()], int(match.group(1))).date().isoformat()
                except ValueError:
                    pass
        docs = []
        for a in content.select("a[href]"):
            target = urljoin(row["url"], a["href"])
            if re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods)(?:$|[?#])", target, re.I):
                docs.append({"titulo": a.get_text(" ", strip=True), "url": target})
        if docs:
            data["adjuntos"] = docs
    return data


class PenasDeSanPedroAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the official Sedipualb@ board/RSS and the dedicated municipal archive."""

    def __init__(self, slug="penas-de-san-pedro", config=None, base_url=""):
        super().__init__(slug, config, base_url)
        self.fetch = self.config.get("fetch") or self._fetch

    @staticmethod
    def _fetch(url: str) -> str:
        response = requests.get(url, timeout=40, headers={"User-Agent": UA})
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        by_id: dict[str, dict] = {}
        # Until the two official 2026 homepage notices can be reconciled with the
        # directly readable archive/RSS, preserve the union but never claim completeness.
        truncated = bool(self.config.get("known_anuncios_gap"))
        visits: list[str] = []

        def load(url: str) -> str:
            body = self.fetch(url)
            evidence = self.config.get("evidence_dir")
            if evidence:
                root = Path(evidence)
                root.mkdir(parents=True, exist_ok=True)
                suffix = ".xml" if "rss" in url.lower() else ".html"
                name = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16] + suffix
                (root / name).write_text(body, encoding="utf-8")
            return body

        # Board and RSS overlap; their union also catches records omitted from either view.
        try:
            page = load(board_url)
            visits.append(board_url)
            rows = parse_board(page, board_url)
            if not rows:
                raise ValueError("La lista Sedipualb@ no contiene filas reconocibles")
            by_id.update((row["id"], row) for row in rows)
        except Exception:
            truncated = True
        try:
            xml = load(RSS)
            visits.append(RSS)
            rows = parse_rss(xml)
            if not rows:
                raise ValueError("El RSS Sedipualb@ no contiene anuncios reconocibles")
            by_id.update((row["id"], {**by_id.get(row["id"], {}), **row}) for row in rows)
        except Exception:
            truncated = True

        # Public detail pages provide the published description, official file links,
        # exhibition end dates and the notice code. Keep the whole capture if one fails.
        detailed = {}
        for row in list(by_id.values()):
            try:
                visits.append(row["url"])
                detailed[row["id"]] = _details(load(row["url"]), row)
            except Exception:
                truncated = True
                detailed[row["id"]] = row
        by_id.update(detailed)

        # Municipal-site archive is a second official public notices list. Follow every
        # exposed next-page link, with a URL loop guard and a conservative hard cap.
        url = self.config.get("announcements_url", WP_ANNOUNCEMENTS)
        seen_pages = set()
        for _ in range(50):
            if url in seen_pages:
                truncated = True
                break
            seen_pages.add(url)
            try:
                visits.append(url)
                page = load(url)
                rows, next_url = parse_municipal_archive(page, url)
                if not rows:
                    raise ValueError("El archivo municipal Anuncios no contiene entradas")
                for row in rows:
                    by_id[row["id"]] = row
                    try:
                        visits.append(row["url"])
                        by_id[row["id"]] = _municipal_post_details(load(row["url"]), row)
                    except Exception:
                        truncated = True
            except Exception:
                truncated = True
                break
            if not next_url:
                break
            url = next_url
        else:
            truncated = True

        # Save useful source evidence for the batch's evidence directory when supplied.
        # Evidence writes are optional so the adapter remains usable in the normal runner.
        evidence = self.config.get("evidence_dir")
        if evidence:
            out = Path(evidence)
            out.mkdir(parents=True, exist_ok=True)
            (out / "anuncios_pages_visited.json").write_text(json.dumps(visits, ensure_ascii=False, indent=2), encoding="utf-8")
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, len(visits) - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path):
        url = self.config.get("planning_url", PLANNING)
        response = requests.get(url, timeout=40, headers={"User-Agent": UA})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        records = {}
        for a in soup.select("a[href]"):
            title = a.get_text(" ", strip=True).strip(" .")
            target = urljoin(url, a["href"])
            parsed = urlparse(target)
            if parsed.hostname not in {"www.dipualba.es", "estaticos.dipualba.es"} or not title:
                continue
            if not any(term in title.lower() for term in ("plan", "modificación", "modificacion", "ordenación", "ordenacion", "normas", "catálogo", "catalogo", "memoria")):
                continue
            key = _stable("penas-pom-", target)
            records[key] = {"id": key, "municipio": "Peñas de San Pedro", "codigo_ine": "02060", "titulo": title,
                            "tipo": "documento de planeamiento urbanístico", "url": target, "inventory_url": url,
                            "source": "ayuntamiento", "origen": "inventario_plan_ordenacion_municipal",
                            "publication_ready": False, "geometry_status": "unavailable"}
        if not records:
            raise ValueError("El inventario municipal del POM no contiene enlaces de planeamiento reconocibles")
        result = self._write(out_jsonl, list(records.values()))
        result.update({"publication_ready": False, "coverage": "municipal_pom_document_inventory"})
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        result = self._write(out_jsonl, [])
        result.update({"disabled": True, "reason": "No se verificó un registro público de licencias"})
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
