"""Read the official Zalamea de la Serena notice archives and sede board."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import date, datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

NOTICE_BOARD = "https://zalamea.com/tablon-de-anuncios/"
BANDOS_BOARD = "https://zalamea.com/bandos-municipales/"
NOTICE_CATEGORY = "https://zalamea.com/category/tablon-de-anuncios/"
SEDE_BOARD = "https://sede.zalameadelaserena.es/portal/noEstatica.do?opc_id=268&pes_cod=-1&ent_id=128&idioma=1"
ARCHIVES = (NOTICE_BOARD, BANDOS_BOARD, NOTICE_CATEGORY)
USER_AGENT = "homes-municipio-zalamea-de-la-serena/1.0"
_MONTHS = {
    "ene": 1, "enero": 1, "jan": 1, "feb": 2, "febrero": 2, "mar": 3,
    "marzo": 3, "apr": 4, "abr": 4, "abril": 4, "may": 5, "mayo": 5,
    "jun": 6, "junio": 6, "jul": 7, "julio": 7, "ago": 8, "agosto": 8,
    "aug": 8, "sep": 9, "septiembre": 9, "setiembre": 9, "oct": 10,
    "octubre": 10, "nov": 11, "noviembre": 11, "dec": 12, "dic": 12,
    "diciembre": 12,
}
_DATE = re.compile(r"\b(\d{1,2})[ ./·-]+([A-Za-zÁÉÍÓÚáéíóúñÑ]+)[ ./·,-]+(\d{4})\b")
_ATTACHMENT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|zip|jpg|jpeg|png)(?:$|[?#])", re.I)


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text)
    if match:
        month = _MONTHS.get(match.group(2).lower().rstrip("."))
        if month:
            try:
                return date(int(match.group(3)), month, int(match.group(1))).isoformat()
            except ValueError:
                return None
    spanish_month = re.search(r"\b([A-Za-zÁÉÍÓÚáéíóúñÑ]+)\s+(\d{1,2}),\s+(\d{4})", text)
    if spanish_month:
        month = _MONTHS.get(spanish_month.group(1).lower().rstrip("."))
        if month:
            try:
                return date(int(spanish_month.group(3)), month, int(spanish_month.group(2))).isoformat()
            except ValueError:
                return None
    english = re.search(r"\b([A-Za-z]+\s+\d{1,2},\s+\d{4})", text)
    if not english:
        return None
    for fmt in ("%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(english.group(1), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _archive_posts(html: str, archive_url: str) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    posts: list[dict[str, Any]] = []
    for article in soup.select("article"):
        classes = article.get("class", [])
        if "type-post" not in classes and not any(re.fullmatch(r"post-\d+", c) for c in classes):
            continue
        title_link = article.select_one("h2.entry-title a[href], h3.entry-title a[href]")
        if not title_link:
            continue
        title = title_link.get_text(" ", strip=True)
        url = urljoin(archive_url, title_link.get("href", "")).split("#", 1)[0]
        if urlparse(url).hostname != "zalamea.com":
            continue
        post_id = next((c.removeprefix("post-") for c in classes if re.fullmatch(r"post-\d+", c)), None)
        key = post_id or hashlib.sha256(url.encode()).hexdigest()[:20]
        meta = article.select_one(".post-meta, .published, time")
        raw_date = " ".join(meta.stripped_strings) if meta else ""
        pubdate = meta.get("datetime") if meta and meta.name == "time" else None
        if pubdate and not re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", pubdate):
            pubdate = None
        pubdate = pubdate[:10] if pubdate else _iso_date(raw_date)
        excerpt_node = article.select_one(".post-content, .entry-content, .post-content-inner")
        description = excerpt_node.get_text(" ", strip=True) if excerpt_node else ""
        category = [a.get_text(" ", strip=True) for a in article.select(".post-meta a, .post-categories a")]
        attachments = []
        for link in article.select("a[href]"):
            href = urljoin(archive_url, link["href"])
            if _ATTACHMENT.search(href):
                attachments.append({"titulo": link.get_text(" ", strip=True), "url": href})
        posts.append({
            "id": f"zalamea-notice-{key}", "fuente": "web_municipal",
            "documento_id": key, "titulo": title, "url": url,
            "fuente_url": archive_url, "fecha_publicacion": pubdate,
            "fecha_fin": None, "expediente": None,
            "categoria": ", ".join(dict.fromkeys(category)) or None,
            "descripcion": description or None, "procedimiento": None,
            "adjuntos": list({item["url"]: item for item in attachments}.values()),
        })

    older = None
    for link in soup.select("a[href]"):
        text = link.get_text(" ", strip=True).lower()
        if text in {"entradas anteriores", "older entries", "older posts"}:
            older = urljoin(archive_url, link["href"])
            break
    # WordPress category archives may publish pagination only in the document
    # head as rel=next (the visible pagination controls are theme-dependent).
    if older is None:
        next_link = soup.find("link", rel=lambda value: value and "next" in value)
        if next_link and next_link.get("href"):
            older = urljoin(archive_url, next_link["href"])
    if not posts and not any(text in " ".join(soup.stripped_strings).lower() for text in (
        "no hay anuncios", "no existen anuncios", "no se han encontrado anuncios",
    )):
        raise ValueError(f"El archivo no contiene una lista reconocible: {archive_url}")
    return posts, older


def _is_confirmed_empty_sede(html: str) -> bool:
    text = " ".join(BeautifulSoup(html, "html.parser").stripped_strings).lower()
    return "no se han encontrado expedientes" in text and "no se han encontrado documentos" in text


def _detail_metadata(html: str, url: str) -> tuple[str | None, list[dict[str, str]]]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one("article .entry-content, article .post-content")
    description = content.get_text(" ", strip=True) if content else None
    attachments: dict[str, dict[str, str]] = {}
    if content:
        for link in content.select("a[href]"):
            target = urljoin(url, link["href"])
            if _ATTACHMENT.search(target):
                attachments.setdefault(target, {"titulo": link.get_text(" ", strip=True), "url": target})
    return description or None, list(attachments.values())


class ZalameaDeLaSerenaAyuntamientoAdapter(AyuntamientoAdapter):
    """All municipal website notice posts, bandos and the official sede board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://zalamea.com")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        delay = float(self.config.get("request_delay_s", 0.15))
        timeout = float(self.config.get("timeout", 35))
        max_pages = int(self.config.get("max_archive_pages", 500))
        detail_workers = max(1, min(int(self.config.get("detail_workers", 4)), 8))
        evidence = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)

        by_id: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        visited_urls: list[str] = []
        failures: list[dict[str, str]] = []
        truncated = False
        pages = 0

        def fetch(url: str, *, verify: bool = True) -> str:
            nonlocal pages
            response = session.get(url, timeout=timeout, verify=verify)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(url).hostname:
                raise ValueError(f"Redirección a otro host: {url} -> {response.url}")
            pages += 1
            visited_urls.append(url)
            if evidence:
                filename = hashlib.sha256(url.encode()).hexdigest()[:16] + ".html"
                (evidence / filename).write_text(response.text, encoding="utf-8")
            return response.text

        # The sede lists its public expedientes and documents separately. Its
        # explicit empty-state is a complete, confirmed zero-result source.
        try:
            sede_html = fetch(SEDE_BOARD, verify=False)
            if not _is_confirmed_empty_sede(sede_html):
                # Do not silently drop newly exposed records if the sede changes.
                sede_soup = BeautifulSoup(sede_html, "html.parser")
                tables = sede_soup.select("#gridExpedientes6 tr, #gridDocumentos6 tr")
                if tables:
                    truncated = True  # Needs a reviewed parser for the changed portal schema.
                    failures.append({"url": SEDE_BOARD, "reason": "public board contains rows outside the confirmed empty state"})
                elif not any("Tablón virtual" in x for x in sede_soup.stripped_strings):
                    truncated = True
                    failures.append({"url": SEDE_BOARD, "reason": "response is not a recognizable virtual board"})
        except Exception as exc:
            truncated = True
            failures.append({"url": SEDE_BOARD, "reason": f"{type(exc).__name__}: {exc}"[:500]})

        for archive in ARCHIVES:
            current: str | None = archive
            archive_seen: set[str] = set()
            archive_pages: set[frozenset[str]] = set()
            count = 0
            while current:
                canonical = current.split("#", 1)[0]
                if canonical in archive_seen or canonical in visited:
                    if canonical in archive_seen:
                        truncated = True
                        failures.append({"url": canonical, "reason": "pagination loop"})
                    break
                if count >= max_pages:
                    truncated = True
                    failures.append({"url": canonical, "reason": f"archive page cap ({max_pages}) reached"})
                    break
                archive_seen.add(canonical)
                visited.add(canonical)
                try:
                    if pages:
                        time.sleep(delay)
                    body = fetch(canonical)
                    records, older = _archive_posts(body, canonical)
                    signature = frozenset(record["id"] for record in records)
                    if signature and signature in archive_pages:
                        truncated = True
                        failures.append({"url": canonical, "reason": "repeated notice page; later archive pages are not exposed reliably"})
                        break
                    archive_pages.add(signature)
                    for record in records:
                        by_id.setdefault(record["id"], record)
                    current = older
                    count += 1
                except Exception as exc:
                    truncated = True
                    failures.append({"url": canonical, "reason": f"{type(exc).__name__}: {exc}"[:500]})
                    break

        # Individual official notice pages can expose full text and downloadable
        # files omitted from the archive cards. Retrieve all of them without
        # selecting by subject or category.
        def fetch_detail(record: dict[str, Any]) -> tuple[str, str | None, list[dict[str, str]]]:
            if delay:
                time.sleep(delay)
            detail_session = requests.Session()
            detail_session.headers.update(session.headers)
            response = detail_session.get(record["url"], timeout=timeout)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(record["url"]).hostname:
                raise ValueError(f"Redirección a otro host: {record['url']} -> {response.url}")
            if evidence:
                filename = hashlib.sha256(record["url"].encode()).hexdigest()[:16] + ".html"
                (evidence / filename).write_text(response.text, encoding="utf-8")
            description, attachments = _detail_metadata(response.text, record["url"])
            return record["id"], description, attachments

        records = list(by_id.values())
        with ThreadPoolExecutor(max_workers=detail_workers) as pool:
            futures = {pool.submit(fetch_detail, row): row for row in records}
            for future in as_completed(futures):
                record = futures[future]
                try:
                    _key, description, attachments = future.result()
                    if description:
                        record["descripcion"] = description
                    if attachments:
                        record["adjuntos"] = attachments
                    visited_urls.append(record["url"])
                    pages += 1
                except Exception as exc:
                    truncated = True
                    failures.append({"url": record["url"], "reason": f"{type(exc).__name__}: {exc}"[:500]})

        if evidence:
            (evidence / "pages_visited.json").write_text(
                json.dumps(visited_urls, ensure_ascii=False, indent=2), encoding="utf-8",
            )
            (evidence / "capture_errors.json").write_text(
                json.dumps(failures, ensure_ascii=False, indent=2), encoding="utf-8",
            )
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un inventario oficial de planeamiento; la oficina municipal y anuncios individuales no constituyen un feed completo."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
