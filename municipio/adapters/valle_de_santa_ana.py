"""Public notice capture for Valle de Santa Ana's municipal sites."""
from __future__ import annotations

import hashlib
import json
import re
from xml.etree import ElementTree
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD = "https://valledesantaana.es/tablon.php"
ATOM = "https://valledesantaana.es/atomtablon.php"
MUNICIPAL_HOME = "https://valledesantaana.com/"
NOTICES = "https://valledesantaana.com/actualidad/"
BOP_ARCHIVE = "https://valledesantaana.es/bop.php"
USER_AGENT = "homes-municipio-valle-de-santa-ana/1.0"
_DATE_DMY = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_DATE_ISO = re.compile(r"(\d{4}-\d{2}-\d{2})")
_FILE_EXT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods|jpg|jpeg|png|zip)(?:$|[?#])", re.I)


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    found = _DATE_ISO.search(raw)
    if found:
        try:
            return date.fromisoformat(found.group(1)).isoformat()
        except ValueError:
            return None
    found = re.search(r"\b(\d{4})(\d{2})(\d{2})\d{4}\b", raw)
    if found:
        try:
            year, month, day = (int(value) for value in found.groups())
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    found = _DATE_DMY.search(raw)
    if not found:
        return None
    try:
        day, month, year = (int(value) for value in found.groups())
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _text(node) -> str:
    return " ".join(node.get_text(" ", strip=True).split()) if node else ""


def parse_notice_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one WordPress Otras archive page and return records and next URL."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for article in soup.select("article.post"):
        title_link = article.select_one("h2.entry-title a[href]")
        if not title_link:
            continue
        target = urljoin(page_url, title_link["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "valledesantaana.com":
            continue
        post_match = re.search(r"post-(\d+)", article.get("id", ""))
        if not post_match:
            # WordPress permalinks are stable when an explicit post ID is absent.
            identity = hashlib.sha256(target.split("#", 1)[0].encode()).hexdigest()[:20]
        else:
            identity = post_match.group(1)
        meta = article.select_one(".fusion-meta-info")
        raw_date = _text(meta.select_one(".updated")) if meta else ""
        if not raw_date and meta:
            raw_date = _text(meta)
        category = _text(meta.select_one('a[rel~="category"]')) if meta else ""
        snippet = _text(article.select_one(".fusion-post-content-container"))
        rows.append({
            "id": f"valle-santa-ana-wp-{identity}",
            "fuente": "web_municipal",
            "fuente_url": NOTICES,
            "url": target,
            "documento_id": identity,
            "titulo": _text(title_link),
            "fecha_publicacion": _iso_date(raw_date),
            "categoria": category or None,
            "descripcion": snippet,
            "adjuntos": [],
        })

    next_link = None
    for link in soup.select("a[href]"):
        label = _text(link).lower()
        if label in {"siguiente", "next", "siguiente página"}:
            candidate = urljoin(page_url, link["href"])
            parsed = urlparse(candidate)
            if parsed.scheme in {"http", "https"} and parsed.hostname == "valledesantaana.com":
                next_link = candidate
            break
    return rows, next_link


def parse_bop_page(page: str, page_url: str) -> list[dict]:
    """Parse the municipality-specific BOP list exposed by its official site."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for link in soup.select('a[href*="/bop/ventana_anuncio.php"]'):
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "www.dip-badajoz.es":
            continue
        title = _text(link)
        notice_number = re.search(r"\[(\d+/\d{4})\]", title)
        parent = link.parent
        raw_date = _text(parent) + " " + target
        identity = re.search(r"[?&]id_anuncio=(\d+)", target)
        if not identity:
            continue
        rows.append({
            "id": f"valle-santa-ana-bop-{identity.group(1)}",
            "fuente": "bop_municipal",
            "fuente_url": BOP_ARCHIVE,
            "url": target,
            "documento_id": identity.group(1),
            "numero_anuncio": notice_number.group(1) if notice_number else None,
            "titulo": re.sub(r"^\[\d+/\d{4}\]\s*", "", title),
            "fecha_publicacion": _iso_date(raw_date),
            "descripcion": None,
            "adjuntos": [],
        })
    return rows


def _legacy_board_is_publicly_empty(session: requests.Session, board_url: str) -> bool:
    response = session.get(board_url, timeout=30)
    response.raise_for_status()
    text = _text(BeautifulSoup(response.text, "html.parser")).lower()
    return "no hay información" in text


class ValleDeSantaAnaAdapter(AyuntamientoAdapter):
    """Reads the linked full municipal notice archive and the Diputación board."""

    def _session(self):
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        retry = Retry(total=2, connect=2, read=2, status=2, backoff_factor=0.25,
                      status_forcelist=(429, 500, 502, 503, 504),
                      allowed_methods=frozenset({"GET"}))
        session.mount("https://", HTTPAdapter(max_retries=retry))
        session.mount("http://", HTTPAdapter(max_retries=retry))
        return session

    @staticmethod
    def _detail(session: requests.Session, row: dict) -> bool:
        response = session.get(row["url"], timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        content = soup.select_one(".post-content") or soup.select_one("article .entry-content")
        if content:
            description = _text(content)
            if description:
                row["descripcion"] = description
        meta = soup.select_one(".fusion-meta-info")
        if meta:
            published = _iso_date(_text(meta.select_one(".updated"))) or _iso_date(_text(meta))
            if published:
                row["fecha_publicacion"] = published
            category = _text(meta.select_one('a[rel~="category"]'))
            if category:
                row["categoria"] = category
        attachments = {}
        for link in (content or soup).select("a[href]"):
            target = urljoin(response.url, link["href"])
            parsed = urlparse(target)
            if parsed.scheme not in {"http", "https"} or not _FILE_EXT.search(parsed.path + ("?" + parsed.query if parsed.query else "")):
                continue
            attachments.setdefault(target, {"titulo": _text(link) or target.rsplit("/", 1)[-1], "url": target})
        row["adjuntos"] = list(attachments.values())
        row["url"] = response.url
        return True

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = self._session()
        # This Diputación-hosted portal is an official municipal board; it currently
        # confirms an empty list. Its Atom feed is also checked as a public archive.
        legacy_empty = _legacy_board_is_publicly_empty(session, board_url)
        atom_response = session.get(ATOM, timeout=30)
        atom_response.raise_for_status()
        atom_root = ElementTree.fromstring(atom_response.text)
        atom_entries = atom_root.findall("{http://www.w3.org/2005/Atom}entry")

        records: dict[str, dict] = {}
        truncated = False
        gaps: list[str] = []
        # This is the municipality-scoped BOP archive linked by the official
        # municipal homepage (not the general provincial gazette index).
        bop_response = session.get(BOP_ARCHIVE, timeout=30)
        bop_response.raise_for_status()
        bop_rows = parse_bop_page(bop_response.text, bop_response.url)
        if not bop_rows:
            truncated = True
        else:
            # The municipal list and its links are complete, but repeated public
            # reads of linked BOP details were denied with HTTP 403 after six
            # requests. Preserve every listed notice and its source URL while
            # reporting this missing detail-page metadata as partial coverage.
            truncated = True
            gaps.append("BOP detail URLs: HTTP 403 after six repeated public reads; list entries and canonical URLs captured")
        for row in bop_rows:
            records.setdefault(row["id"], row)
        visited: set[str] = set()
        current: str | None = NOTICES
        pages = 0
        while current:
            if current in visited:
                truncated = True
                break
            visited.add(current)
            try:
                response = session.get(current, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                gaps.append(f"archive:{current}")
                break
            page_rows, next_page = parse_notice_page(response.text, response.url)
            pages += 1
            if not page_rows:
                # The first page may be empty only if the archive explicitly says so.
                soup = BeautifulSoup(response.text, "html.parser")
                if pages == 1 and not soup.select_one(".no-posts, .fusion-posts-container"):
                    truncated = True
                    break
            for row in page_rows:
                records.setdefault(row["id"], row)
            current = next_page
        if current:
            truncated = True

        # Read each municipal archive post for full descriptions and attachments.
        # A failed post detail is a coverage gap, but its list entry is retained.
        for row in records.values():
            if row.get("fuente") == "bop_municipal":
                # The municipal BOP index already publishes the complete entry
                # title, date, and canonical official detail URL. Following many
                # BOP detail links in one run triggers an HTTP 403 rate limit;
                # keep these public links and do not claim their body as captured.
                continue
            try:
                self._detail(session, row)
            except requests.RequestException:
                truncated = True
                gaps.append(f"detail:{row['url']}")

        # Atom entries, if any, are preserved as additional records. At the observed
        # capture the feed is valid and empty; there is no invented empty notice.
        for entry in atom_entries:
            atom_title = entry.find("{http://www.w3.org/2005/Atom}title")
            atom_link = entry.find("{http://www.w3.org/2005/Atom}link")
            atom_updated = entry.find("{http://www.w3.org/2005/Atom}updated")
            atom_published = entry.find("{http://www.w3.org/2005/Atom}published")
            atom_summary = entry.find("{http://www.w3.org/2005/Atom}summary")
            title = (atom_title.text if atom_title is not None else None) or "(sin título)"
            target = urljoin(ATOM, atom_link.get("href")) if atom_link is not None and atom_link.get("href") else ATOM
            key = "valle-santa-ana-atom-" + hashlib.sha256(target.encode()).hexdigest()[:20]
            records.setdefault(key, {
                "id": key, "fuente": "atom_tablon", "fuente_url": ATOM,
                "url": target, "titulo": title,
                "fecha_publicacion": _iso_date((atom_updated.text if atom_updated is not None else None) or (atom_published.text if atom_published is not None else None)),
                "descripcion": (atom_summary.text if atom_summary is not None else None),
                "adjuntos": [],
            })

        # Empty is complete only because both public sources explicitly served an
        # empty result. The WordPress archive should normally provide current rows.
        if not records and (not legacy_empty or atom_entries):
            truncated = True
        self.last_coverage = {
            "archive_pages": pages,
            "bop_rows": len(bop_rows),
            "wordpress_rows": sum(row.get("fuente") == "web_municipal" for row in records.values()),
            "bop_detail_partial": bool(bop_rows),
            "legacy_board_empty_confirmed": legacy_empty,
            "atom_entries": len(atom_entries),
            "gaps": gaps,
        }
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
