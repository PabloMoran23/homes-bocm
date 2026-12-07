"""Public municipal publications for Masdenverge.

The e-TAULER API is the primary board mirror.  The municipal site's complete
news archive is also captured because it publishes official notices alongside
other municipal items; no subjects are filtered from either source.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=4307860009"
API = "https://tauler.seu-e.cat/api"
ENS = "4307860009"
NEWS_URL = "https://www.masdenverge.cat/noticies"
PLANNING_URL = "https://seu-e.cat/ca/web/masdenverge/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/normativa-d-urbanisme"
USER_AGENT = "homes-municipio-masdenverge/1.0 (public municipal records)"


def _iso(value: str | None) -> str | None:
    value = (value or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_tauler_page(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize one unfiltered e-TAULER API page."""
    rows = []
    for item in data.get("edictes", []):
        doc_id = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not doc_id or not title:
            continue
        cats = item.get("classificacions") or []
        category = next((x.get("categoria") for x in cats if x.get("concepte") == "Tipus de documents"), None)
        procedure = next((x.get("subcategoria") or x.get("categoria") for x in cats if x.get("concepte") == "Procedència"), None)
        rows.append({
            "id": f"masdenverge-etauler-{doc_id}",
            "fuente": "etauler_municipal",
            "documento_id": doc_id,
            "url": f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={doc_id}",
            "titulo": title,
            "descripcion": item.get("descripcio"),
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": category,
            "procedimiento": procedure,
            "clasificaciones_originales": cats,
            "etiquetas_originales": item.get("tags") or [],
        })
    return rows


def parse_tauler_rss(xml: str) -> list[dict[str, Any]]:
    """Parse the public active-edict RSS feed (separate from its history API)."""
    root = ElementTree.fromstring(xml)
    rows = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        query = parse_qs(urlparse(url).query)
        doc_id = (query.get("idEdicte") or [""])[0]
        if not title or not doc_id:
            continue
        published = item.findtext("{http://purl.org/dc/elements/1.1/}date")
        if not published:
            raw = item.findtext("pubDate")
            try:
                published = parsedate_to_datetime(raw).date().isoformat() if raw else None
            except (TypeError, ValueError):
                published = None
        rows.append({
            "id": f"masdenverge-etauler-{doc_id}", "fuente": "etauler_municipal",
            "documento_id": doc_id, "url": url, "titulo": title,
            "descripcion": item.findtext("description"),
            "fecha_publicacion": _iso(published[:10] if published else None),
        })
    return rows


def parse_news_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all municipal news archive entries and its next page link."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for card in soup.select(".views-row .node-news"):
        anchor = card.select_one(".field-name-title a[href]")
        if not anchor:
            continue
        url = urljoin(page_url, anchor["href"])
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        ident = url.rstrip("/").rsplit("/", 1)[-1]
        date_node = card.select_one(".field-name-info-news")
        raw_date = date_node.get_text(" ", strip=True) if date_node else ""
        date_match = re.search(r"\d{1,2}/\d{1,2}/\d{4}", raw_date)
        summary_node = card.select_one(".field-name-body")
        summary = summary_node.get_text(" ", strip=True) if summary_node else None
        key = f"masdenverge-webnews-{ident}"
        rows[key] = {
            "id": key, "fuente": "web_municipal_publicaciones", "documento_id": ident,
            "url": url, "titulo": title,
            "fecha_publicacion": _iso(date_match.group(0) if date_match else None),
            "descripcion": summary,
        }
    next_link = soup.select_one(".pager-next a[href]") or soup.select_one("a[rel=next][href]")
    return list(rows.values()), urljoin(page_url, next_link["href"]) if next_link else None


def crawl_news(fetch: Callable[[str], str], start_url: str = NEWS_URL) -> tuple[list[dict[str, Any]], int, bool]:
    """Walk every linked news page, detecting failed pages and repeated URLs."""
    seen_urls: set[str] = set()
    seen_ids: set[str] = set()
    rows: dict[str, dict[str, Any]] = {}
    url: str | None = start_url
    pages = 0
    truncated = False
    while url:
        if url in seen_urls:
            truncated = True
            break
        seen_urls.add(url)
        try:
            page_rows, next_url = parse_news_page(fetch(url), url)
        except Exception:
            truncated = True
            break
        pages += 1
        for row in page_rows:
            rows.setdefault(row["id"], row)
        if not page_rows and next_url:
            truncated = True
            break
        if next_url in seen_ids:
            truncated = True
            break
        if next_url:
            seen_ids.add(next_url)
        url = next_url
    return list(rows.values()), pages, truncated


def parse_municipal_archive(page: str, page_url: str) -> list[dict[str, Any]]:
    """Capture the official Seu-e archive's exposed document links."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select(".journal-content-article a[href], table.table a[href]"):
        href = link["href"]
        absolute = urljoin(page_url, href)
        if "/documents/" not in absolute and "diputaciodetarragona.cat/ebop/index.php?op=dwn" not in absolute:
            continue
        title = link.get_text(" ", strip=True)
        if title.lower().startswith("descarrega "):
            title = title[len("descarrega "):].strip()
        if not title:
            continue
        digest = hashlib.sha256(absolute.encode()).hexdigest()[:20]
        rows[digest] = {
            "id": f"masdenverge-seue-archive-{digest}", "fuente": "seue_municipal_archive",
            "documento_id": digest, "url": absolute, "titulo": title,
            "url_listado": page_url,
        }
    return list(rows.values())


class MasdenvergeAyuntamientoAdapter(AyuntamientoAdapter):
    """e-TAULER + all pages of the official municipal publications archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json,text/html"})
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        first: dict[str, Any] | None = None
        api_received = 0
        try:
            page = 1
            while True:
                response = session.get(f"{API}/edictes", params={"page": page, "ens": ENS, "locale": "ca"}, timeout=30)
                response.raise_for_status()
                data = response.json()
                if not isinstance(data.get("edictes"), list) or not isinstance(data.get("totalPages"), int):
                    raise ValueError("unexpected e-TAULER API response")
                if first is None:
                    first = data
                pages += 1
                api_received += len(data["edictes"])
                for row in parse_tauler_page(data):
                    rows.setdefault(row["id"], row)
                if page >= data["totalPages"]:
                    break
                page += 1
            if first is not None and api_received != first.get("totalEdictes"):
                truncated = True
        except Exception as exc:
            if first is None:
                raise RuntimeError(f"e-TAULER public API unavailable: {exc}") from exc
            truncated = True

        try:
            response = session.get(f"{API}/rss", params={"ens": ENS, "locale": "ca", "page": 1}, timeout=30)
            response.raise_for_status()
            for row in parse_tauler_rss(response.text):
                rows.setdefault(row["id"], row)
        except Exception:
            truncated = True

        # Fetch per-edict detail pages to retain attachment/reference metadata.
        for row in list(rows.values()):
            try:
                response = session.get(f"{API}/edictes/{row['documento_id']}", params={"ens": ENS, "locale": "ca"}, timeout=30)
                response.raise_for_status()
                detail = response.json()
                classifications = detail.get("classificacions") or row.get("clasificaciones_originales") or []
                row["clasificaciones_originales"] = classifications
                if not row.get("categoria"):
                    row["categoria"] = next((x.get("categoria") for x in classifications if x.get("concepte") == "Tipus de documents"), None)
                if not row.get("procedimiento"):
                    row["procedimiento"] = next((x.get("subcategoria") or x.get("categoria") for x in classifications if x.get("concepte") == "Procedència"), None)
                if not row.get("fecha_fin"):
                    row["fecha_fin"] = _iso(detail.get("data_retirada"))
                row["referencias"] = detail.get("referencias") or detail.get("referencies") or []
                row["adjuntos"] = detail.get("adjunts") or []
                row["expediente"] = detail.get("expediente") or detail.get("numero_expedient")
                row["documentos"] = [
                    {"id": doc.get("uuidEdicte"), "url": f"{API}/documents/{doc.get('uuidEdicte')}/info?ens={ENS}"}
                    for doc in detail.get("documents", []) if doc.get("uuidEdicte")
                ]
                for attachment in row["adjuntos"]:
                    if attachment.get("uuid") and not attachment.get("url"):
                        attachment["url"] = f"{API}/documents/{attachment['uuid']}/info?ens={ENS}"
            except Exception:
                truncated = True

        def fetch_news(url: str) -> str:
            # masdenverge.cat and its Seu-e pages present an incomplete public
            # certificate chain; access remains anonymous and read-only.
            response = session.get(url, timeout=30, verify=False)
            response.raise_for_status()
            return response.text

        news_rows, news_pages, news_truncated = crawl_news(fetch_news)
        for row in news_rows:
            rows.setdefault(row["id"], row)
        try:
            archive = fetch_news("https://seu-e.cat/ca/web/masdenverge/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis")
            for row in parse_municipal_archive(archive, "https://seu-e.cat/ca/web/masdenverge/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"):
                rows.setdefault(row["id"], row)
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1) + max(0, news_pages - 1), truncated=truncated or news_truncated)

    @staticmethod
    def _write(path: Path, records: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
        return {"status": "ok", "rows": len(records)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT}, verify=False)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        records = []
        for link in soup.select("a[href]"):
            title = link.get_text(" ", strip=True)
            if "Normes Subsidiàries" not in title and "Normes subsidiàries" not in title:
                continue
            url = urljoin(PLANNING_URL, link["href"])
            key = "masdenverge-planejament-" + hashlib.sha256(url.encode()).hexdigest()[:16]
            records.append({"id": key, "municipio": "Masdenverge", "codigo_ine": "43078", "titulo": title,
                            "tipo": "planeamiento_urbanistico", "url": url, "source_url": PLANNING_URL,
                            "source": "ayuntamiento", "origen": "normativa_urbanisme_vigente",
                            "publication_ready": False, "geometry_status": "unavailable"})
        if not records:
            raise ValueError("No se encontró el instrumento urbanístico vigente en la página municipal")
        return self._write(out_jsonl, records)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
