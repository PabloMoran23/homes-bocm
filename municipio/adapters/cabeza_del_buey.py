"""Official notices and planning records for Cabeza del Buey."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SEDE_BOARD = "https://cabezadelbuey.sedelectronica.es/board/"
MUNICIPAL_ARCHIVE = "https://cabezadelbuey.es/tablon.php"
MUNICIPAL_ATOM = "https://cabezadelbuey.es/atomtablon.php"
BOP_MUNICIPAL_ARCHIVE = "http://cabezadelbuey.es/bop.php"
PLANNING_REGISTER = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
USER_AGENT = "homes-municipio-cabeza-del-buey/1.0"
DATE_PREFIX = re.compile(r"^\s*(\d{2})-(\d{2})-(\d{4})\s*\.\s*(.*)$", re.S)
ARCHIVE_DETAIL = re.compile(r"(?:^|/)ver\.php$", re.I)


def _iso_dmy(text: str) -> str | None:
    match = DATE_PREFIX.match(text)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups()[:3])
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_municipal_archive(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Extract one page of the Diputación-hosted, municipality-specific archive."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href]'):
        target = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(target)
        if parsed.hostname not in {"cabezadelbuey.es", "www.cabezadelbuey.es"}:
            continue
        if not ARCHIVE_DETAIL.search(parsed.path) or not parse_qs(parsed.query).get("pag"):
            continue
        title_text = " ".join(link.get_text(" ", strip=True).split())
        match = DATE_PREFIX.match(title_text)
        if not match:
            # Some archive entries show the date in a sibling element.
            parent_text = " ".join(link.parent.get_text(" ", strip=True).split()) if link.parent else ""
            match = DATE_PREFIX.match(parent_text)
            if not match:
                continue
            title_text = parent_text
        published = _iso_dmy(title_text)
        title = DATE_PREFIX.match(title_text).group(4).strip()
        canonical = target.split("#", 1)[0]
        stable_key = canonical
        notice_id = "cdb-web-" + hashlib.sha256(stable_key.encode("utf-8")).hexdigest()[:20]
        rows.setdefault(notice_id, {
            "id": notice_id,
            "fuente_original": "tablon_municipal_diputacion_badajoz",
            "fuente_url": page_url,
            "url": canonical,
            "titulo": title,
            "fecha_publicacion": published,
        })

    page_urls: list[str] = []
    for link in soup.select('a[href*="tablon.php"]'):
        target = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(target)
        if parsed.hostname not in {"cabezadelbuey.es", "www.cabezadelbuey.es"}:
            continue
        query = parse_qs(parsed.query)
        label = " ".join(link.get_text(" ", strip=True).split()).casefold()
        # The site emits invalid offsets for its "Siguientes" control (50, 60,
        # ...). Follow numbered page links and its explicit last-page link only.
        is_numbered = bool(re.fullmatch(r"\d+", label))
        is_first = label in {"primera", "first"}
        is_last = "pag=" in parsed.query.lower()
        if query.get("ini") and (is_numbered or is_first or is_last):
            page_urls.append(target)
    # Include the canonical first archive page. Numbered links may be listed
    # directly, so the caller can visit every exposed page without guessing.
    return list(rows.values()), list(dict.fromkeys(page_urls))


def _dedupe_union(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate cross-postings by explicit title/date while retaining URLs."""
    result: dict[str, dict[str, Any]] = {}
    for record in records:
        title = unicodedata.normalize("NFKD", str(record.get("titulo") or "").casefold())
        title = " ".join(title.encode("ascii", "ignore").decode("ascii").split())
        published = record.get("fecha_publicacion") or ""
        expediente = str(record.get("expediente") or "").casefold().strip()
        identity = "|".join((title, str(published), expediente))
        if not title:
            identity = str(record.get("id") or record.get("url"))
        if identity not in result:
            result[identity] = dict(record)
            result[identity]["urls_fuente"] = [record.get("url")] if record.get("url") else []
            result[identity]["fuentes_originales"] = [record.get("fuente_original", "sede_electronica_gestiona")]
            continue
        current = result[identity]
        for key in ("descripcion", "procedimiento", "categoria", "expediente", "documento_id"):
            if not current.get(key) and record.get(key):
                current[key] = record[key]
        if record.get("url") and record["url"] not in current["urls_fuente"]:
            current["urls_fuente"].append(record["url"])
        source = record.get("fuente_original", "sede_electronica_gestiona")
        if source not in current["fuentes_originales"]:
            current["fuentes_originales"].append(source)
    return list(result.values())


def parse_municipal_atom(page: str, feed_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse the municipality's explicit Atom channel for its notice board."""
    try:
        root = ElementTree.fromstring(page)
    except ElementTree.ParseError as exc:
        raise ValueError(f"invalid municipal Atom feed: {exc}") from exc
    ns = {"a": "http://www.w3.org/2005/Atom"}
    if root.tag != "{http://www.w3.org/2005/Atom}feed":
        raise ValueError("municipal notice channel is not an Atom feed")
    rows = []
    for entry in root.findall("a:entry", ns):
        title = " ".join((entry.findtext("a:title", default="", namespaces=ns)).split())
        if not title:
            continue
        entry_id = entry.findtext("a:id", default="", namespaces=ns)
        alternate = next((node.get("href") for node in entry.findall("a:link", ns)
                          if node.get("href") and node.get("rel", "alternate") == "alternate"), None)
        target = urljoin(feed_url, alternate or MUNICIPAL_ARCHIVE)
        updated = entry.findtext("a:updated", default="", namespaces=ns)
        published = entry.findtext("a:published", default="", namespaces=ns)
        published_date = None
        # The official Atom id embeds the archive publication day; retain it
        # when available, alongside the exact feed update timestamp.
        id_date = re.search(r"tag:[^,]+,(\d{4}-\d{2}-\d{2}):", entry_id)
        if id_date:
            try:
                published_date = date.fromisoformat(id_date.group(1)).isoformat()
            except ValueError:
                published_date = None
        rows.append({
            "id": "cdb-atom-" + hashlib.sha256((entry_id or target).encode("utf-8")).hexdigest()[:20],
            "fuente_original": "tablon_municipal_atom_diputacion_badajoz",
            "fuente_url": feed_url,
            "url": target,
            "titulo": title,
            "fecha_publicacion": published_date,
            "fecha_atom_publicada": published[:10] if published else None,
            "fecha_actualizacion": updated or None,
            "documento_id": entry_id or None,
            "categoria": next((node.get("term") for node in entry.findall("a:category", ns) if node.get("term")), None),
        })
    next_urls = [urljoin(feed_url, node.get("href")) for node in root.findall("a:link", ns)
                 if node.get("href") and node.get("rel") == "next"]
    return rows, next_urls


def parse_municipal_bop(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse the municipality-specific BOP archive hosted by Diputación."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href]'):
        target = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(target)
        if parsed.hostname not in {"dip-badajoz.es", "www.dip-badajoz.es"} or parsed.path != "/bop/ventana_anuncio.php":
            continue
        link_text = " ".join(link.get_text(" ", strip=True).split())
        reference = re.match(r"^\[(\d+/\d{4})\]\s*(.*)$", link_text)
        if not reference:
            continue
        parent_text = " ".join(link.parent.get_text(" ", strip=True).split()) if link.parent else link_text
        date_match = re.search(r"\b(\d{2})-(\d{2})-(\d{2})\b", parent_text)
        published = None
        if date_match:
            day, month, year2 = (int(value) for value in date_match.groups())
            year = 2000 + year2 if year2 < 70 else 1900 + year2
            try:
                published = date(year, month, day).isoformat()
            except ValueError:
                published = None
        notice_ref = reference.group(1)
        title = reference.group(2).strip()
        query = parse_qs(parsed.query)
        announcement_id = (query.get("id_anuncio") or [None])[0]
        key = announcement_id or target
        notice_id = "cdb-bop-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:20]
        rows.setdefault(notice_id, {
            "id": notice_id,
            "fuente_original": "bop_municipal_diputacion_badajoz",
            "fuente_url": page_url,
            "url": target,
            "titulo": title,
            "fecha_publicacion": published,
            "expediente": notice_ref,
            "documento_id": announcement_id,
        })
    page_urls = []
    for link in soup.select('a[href*="bop.php"]'):
        target = urljoin(page_url, link.get("href", ""))
        query = parse_qs(urlparse(target).query)
        label = " ".join(link.get_text(" ", strip=True).split()).casefold()
        if query and (re.fullmatch(r"\d+", label) or any(key in query for key in ("page", "ini", "pag"))):
            page_urls.append(target)
    return list(rows.values()), list(dict.fromkeys(page_urls))


class CabezaDelBueyAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str = "cabeza-del-buey", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://cabezadelbuey.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The e-sede is Gestiona; use its shared session and Wicket pager.
        sede_result = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        records = [
            {**record, "fuente_original": "sede_electronica_gestiona", "fuente_url": board_url}
            for record in sede_result.anuncios
        ]
        truncated = sede_result.truncated
        clicks = sede_result.clicks

        # Diputación de Badajoz serves a second, dedicated municipal tablon.php
        # archive. Follow every exposed numbered page, with loop and cap guards.
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "es-ES,es;q=0.9"})
        pending = [MUNICIPAL_ARCHIVE]
        visited: set[str] = set()
        while pending and len(visited) < 40:
            url = pending.pop(0)
            if url in visited:
                truncated = True
                continue
            visited.add(url)
            try:
                response = session.get(url, timeout=25)
                response.raise_for_status()
                if "Acceso Denegado" in response.text or "error403.php" in response.url:
                    raise ValueError(f"municipal archive denied at {response.url}")
                page_records, page_urls = parse_municipal_archive(response.text, response.url)
                if not page_records and not re.search(r"Tabl[oó]n de Anuncios", response.text, re.I):
                    raise ValueError(f"municipal archive did not return a notice list: {response.url}")
                records.extend(page_records)
                pending.extend(url for url in page_urls if url not in visited and url not in pending)
            except (requests.RequestException, ValueError):
                truncated = True
                break
        if pending:
            truncated = True

        # This is the municipality-filtered BOP mirror on Diputación's website,
        # separate from its general provincial gazette and procurement pages.
        bop_pending = [BOP_MUNICIPAL_ARCHIVE]
        bop_visited: set[str] = set()
        while bop_pending and len(bop_visited) < 40:
            bop_url = bop_pending.pop(0)
            if bop_url in bop_visited:
                truncated = True
                continue
            bop_visited.add(bop_url)
            try:
                response = session.get(bop_url, timeout=25)
                response.raise_for_status()
                if "error403.php" in response.url or "Acceso Denegado" in response.text:
                    raise ValueError(f"municipal BOP mirror denied at {response.url}")
                bop_rows, page_urls = parse_municipal_bop(response.text, response.url)
                if not bop_rows:
                    raise ValueError(f"municipal BOP mirror returned no listed notices: {response.url}")
                records.extend(bop_rows)
                bop_pending.extend(url for url in page_urls if url not in bop_visited and url not in bop_pending)
                # The verified municipal BOP page exposes exactly its latest
                # 35 records and no older-page control or total count.
                if len(bop_rows) >= 35 and not page_urls:
                    truncated = True
            except (requests.RequestException, ValueError):
                truncated = True
                break
        if bop_pending:
            truncated = True
        clicks += max(0, len(bop_visited) - 1)

        # The official homepage exposes a dedicated Atom subscription channel
        # for the municipal notice board. It can contain current notices that
        # have not yet appeared on the e-sede board.
        feed_pending = [MUNICIPAL_ATOM]
        feed_visited: set[str] = set()
        while feed_pending and len(feed_visited) < 20:
            feed_url = feed_pending.pop(0)
            if feed_url in feed_visited:
                truncated = True
                continue
            feed_visited.add(feed_url)
            try:
                response = session.get(feed_url, timeout=25)
                response.raise_for_status()
                if "error403.php" in response.url or "Acceso Denegado" in response.text:
                    raise ValueError(f"municipal Atom channel denied at {response.url}")
                feed_rows, next_urls = parse_municipal_atom(response.text, response.url)
                records.extend(feed_rows)
                feed_pending.extend(url for url in next_urls if url not in feed_visited and url not in feed_pending)
            except (requests.RequestException, ValueError):
                truncated = True
                break
        if feed_pending:
            truncated = True
        clicks += max(0, len(feed_visited) - 1)
        union = _dedupe_union(records)
        # Reassign IDs after union to make cross-post IDs stable and globally
        # unique even where both official boards carry the same item.
        for row in union:
            seed = "|".join((
                "cabeza-del-buey",
                str(unicodedata.normalize("NFKD", row.get("titulo", "")).encode("ascii", "ignore").decode("ascii").casefold()),
                str(row.get("fecha_publicacion") or ""),
                str(row.get("expediente") or row.get("documento_id") or ""),
            ))
            row["id"] = "cdb-anuncio-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:22]
        return BoardResult(board_url=board_url, anuncios=union, clicks=clicks + max(0, len(visited) - 1), truncated=truncated)

    @staticmethod
    def parse_planning_register(page: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page, "html.parser")
        records: dict[str, dict[str, Any]] = {}
        for row in soup.select("tr"):
            cells = [" ".join(cell.get_text(" ", strip=True).split()) for cell in row.select("th, td")]
            if len(cells) < 5 or "Cabeza del Buey" not in cells[3]:
                continue
            registration, registered, figure, municipalities, status = cells[:5]
            link = row.select_one('a[href*="ptofigura="]')
            if not link:
                continue
            target = urljoin(PLANNING_REGISTER, link["href"])
            try:
                registered_iso = date(*reversed([int(value) for value in registered.split("/")])).isoformat()
            except (ValueError, TypeError):
                registered_iso = None
            key = registration or target
            notice_id = "cdb-plan-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:18]
            records[notice_id] = {
                "id": notice_id,
                "municipio": "Cabeza del Buey",
                "codigo_ine": "06023",
                "titulo": figure,
                "tipo": "instrumento de planeamiento urbanístico",
                "fase": status,
                "fecha": None,
                "fecha_registro": registered_iso,
                "url": target,
                "url_inventario": PLANNING_REGISTER,
                "expediente": registration or None,
                "municipios": municipalities,
                "source": "Junta de Extremadura — SITEX",
                "origen": "registro_administrativo_instrumentos_planeamiento",
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El registro no publica geometría de proyecto en esta ficha.",
            }
        if not records:
            raise ValueError("SITEX no devolvió figuras de planeamiento de Cabeza del Buey")
        return list(records.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_REGISTER, timeout=35, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = self.parse_planning_register(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        import json
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_REGISTER, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se configuró un registro público de licencias."}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
