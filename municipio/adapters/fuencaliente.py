"""Fuencaliente notices: live Gestiona board plus its public archive groups."""
from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

INE = "13042"
DEFAULT_BOARD = "https://fuencaliente.sedelectronica.es/board/"
DEFAULT_TRANSPARENCY = (
    "https://fuencaliente.sedelectronica.es/transparency/"
    "fb91ae1c-7a22-4e99-b8db-e1e509982d70/"
)
DEFAULT_LEGACY_ARCHIVE = (
    "https://fuencaliente.es/component/content/article/tablon-de-anuncios"
    "?Itemid=101&catid=26%3Atablon"
)
_EXPAND = re.compile(r"wicketAjaxGet\(\s*['\"]([^'\"]+)['\"]")
_UUID = re.compile(r"/preview-document/([0-9a-f-]{36})", re.I)
_COUNT = re.compile(r"\s*\(\s*\d+\s*\)\s*$")
_EXPEDIENTE = re.compile(r"^\s*(\d{1,5}/\d{4})\b")


def _absolute_http(url: str, base: str) -> str | None:
    target = urljoin(base, html.unescape(url.strip()))
    return target if urlparse(target).scheme in {"http", "https"} else None


def _title(value: str) -> str:
    return re.sub(r"\s+", " ", _COUNT.sub("", value)).strip()


def _record_id(url: str, title: str) -> str:
    doc = _UUID.search(url)
    if doc:
        # Match the shared Gestiona reader's ID so a document present in both
        # the live board and transparency archive is one union record.
        identity = f"fuencaliente.sedelectronica.es|{doc.group(1).lower()}"
        return "gestiona-" + hashlib.sha1(identity.encode("utf-8")).hexdigest()[:20]
    identity = url or title
    return "fuencaliente-archivo-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


class FuencalienteAyuntamientoAdapter(AyuntamientoAdapter):
    """Use Gestiona's shared board parser and traverse public transparency archives."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://fuencaliente.sedelectronica.es")

    @staticmethod
    def _archive_record(
        title: str, category: str, detail_url: str, soup: BeautifulSoup
    ) -> dict[str, Any] | None:
        attachments: dict[str, dict[str, str]] = {}
        for anchor in soup.select("a[href]"):
            href = _absolute_http(anchor.get("href", ""), detail_url)
            if not href:
                continue
            parsed = urlparse(href)
            if "/preview-document/" not in parsed.path and "/documents/" not in parsed.path:
                continue
            label = anchor.get_text(" ", strip=True)
            attachments.setdefault(href, {"titulo": label or "Documento", "url": href})
        if not attachments:
            return None
        clean_title = _title(title)
        match = _EXPEDIENTE.match(clean_title)
        return {
            "id": _record_id(next(iter(attachments)), clean_title),
            "fuente": "gestiona_transparencia_archivo",
            "sede": "fuencaliente.sedelectronica.es",
            "url": detail_url,
            "titulo": clean_title,
            "categoria": category,
            "expediente": match.group(1) if match else None,
            "fecha_publicacion": None,
            "adjuntos": list(attachments.values()),
        }

    @staticmethod
    def parse_legacy_archive(page: str, archive_url: str) -> list[dict[str, Any]]:
        """Parse all document links in the explicitly retired municipal board."""
        soup = BeautifulSoup(page, "html.parser")
        body = soup.select_one('section.article-content[itemprop="articleBody"]')
        if body is None or "DEJA DE ACTUALIZARSE" not in body.get_text(" ", strip=True).upper():
            raise ValueError("El archivo antiguo no contiene el aviso oficial de cierre esperado")
        rows: dict[str, dict[str, Any]] = {}
        category = "Tablón municipal histórico"
        for element in body.find_all(["p", "tr"]):
            heading = element.find(["strong", "b"])
            anchors = element.select("a[href]")
            if heading and not any("/images/" in anchor.get("href", "") for anchor in anchors):
                heading_text = re.sub(r"\s+", " ", heading.get_text(" ", strip=True)).strip()
                if heading_text and "DEJA DE ACTUALIZARSE" not in heading_text.upper():
                    category = heading_text
            for anchor in anchors:
                target = _absolute_http(anchor.get("href", ""), archive_url)
                label = _title(anchor.get_text(" ", strip=True))
                if not target or not label:
                    continue
                path = urlparse(target).path.lower()
                if not path.startswith("/images/") or not re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods)$", path):
                    continue
                row_id = _record_id(target, label)
                rows.setdefault(row_id, {
                    "id": row_id,
                    "fuente": "archivo_web_municipal",
                    "sede": "fuencaliente.es",
                    "url": archive_url,
                    "titulo": label,
                    "categoria": category,
                    "expediente": (_EXPEDIENTE.match(label).group(1)
                                   if _EXPEDIENTE.match(label) else None),
                    "fecha_publicacion": None,
                    "adjuntos": [{"titulo": label, "url": target}],
                })
        if not rows:
            raise ValueError("El archivo antiguo no expone documentos de tablón")
        return list(rows.values())

    @staticmethod
    def _label_and_request(anchor) -> tuple[str, str] | None:
        match = _EXPAND.search(anchor.get("onclick", ""))
        if not match:
            return None
        return _title(anchor.get_text(" ", strip=True)), html.unescape(match.group(1))

    def _read_archive(self, archive_url: str) -> tuple[list[dict[str, Any]], int, bool]:
        """Open all public bandos/announcement groups and their attached records."""
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-fuencaliente/1.0")})
        rows: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        pages = 0
        truncated = False
        max_pages = 250

        def fetch(url: str):
            nonlocal pages, truncated
            if url in visited:
                truncated = True
                return None
            if pages >= max_pages:
                truncated = True
                return None
            visited.add(url)
            pages += 1
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                return response
            except requests.RequestException:
                truncated = True
                return None

        root_response = fetch(archive_url)
        if root_response is None:
            return [], pages, True
        root = BeautifulSoup(root_response.text, "html.parser")

        # The authority exposes annual bando archives and two all-purpose edict
        # lists. The separate culture/contest collection is also a publication
        # list, so include it alongside those explicit 8.6 board categories.
        roots: list[tuple[str, str]] = []
        for anchor in root.select("a.exp[onclick]"):
            label_request = self._label_and_request(anchor)
            if not label_request:
                continue
            label, request_url = label_request
            if label.startswith("BANDOS AÑO ") or label.startswith("8.6.1 ") or label.startswith("8.6.2 "):
                roots.append((label, request_url))
        for anchor in root.select("a.extUrl[href]"):
            label = _title(anchor.get_text(" ", strip=True))
            if "BASES Y CONVOCATORIAS" in label.upper():
                href = _absolute_http(anchor["href"], archive_url)
                if href:
                    roots.append((label, href))
        if not roots:
            return [], pages, True

        def open_expand(request_path: str, ref_url: str) -> str | None:
            nonlocal truncated, pages
            request_url = urljoin(ref_url, request_path)
            try:
                response = session.get(
                    request_url,
                    headers={
                        "Wicket-Ajax": "true",
                        "Wicket-Ajax-BaseURL": urlparse(ref_url).path.lstrip("/"),
                        "Accept": "text/xml",
                        "Referer": ref_url,
                    },
                    timeout=30,
                )
                if response.status_code >= 400:
                    truncated = True
                    return None
                location = response.headers.get("Ajax-Location")
                if not location:
                    truncated = True
                    return None
                return _absolute_http(location, ref_url)
            except requests.RequestException:
                truncated = True
                return None

        def crawl_page(page_url: str, category: str, parent_title: str = "") -> None:
            nonlocal truncated
            response = fetch(page_url)
            if response is None:
                return
            soup = BeautifulSoup(response.text, "html.parser")
            children = []
            for anchor in soup.select("a.exp[onclick]"):
                child = self._label_and_request(anchor)
                if child:
                    children.append(child)
            if children:
                for child_title, request_path in children:
                    target = open_expand(request_path, page_url)
                    if target:
                        crawl_page(target, category, child_title)
                return
            if parent_title:
                row = self._archive_record(parent_title, category, page_url, soup)
                if row:
                    rows.setdefault(row["id"], row)
                else:
                    # A published archive leaf without its linked document is a
                    # source gap; do not silently claim complete coverage.
                    truncated = True
                return
            # Some transparency collections expose their document rows directly
            # (notably the 2025/2026 annual bando lists and electoral notices).
            for anchor in soup.select("a[href]"):
                href = _absolute_http(anchor.get("href", ""), page_url)
                if not href or ("/preview-document/" not in urlparse(href).path
                                and "/documents/" not in urlparse(href).path):
                    continue
                title = _title(anchor.get_text(" ", strip=True)) or "Documento publicado"
                doc_id = _record_id(href, title)
                rows.setdefault(doc_id, {
                    "id": doc_id,
                    "fuente": "gestiona_transparencia_archivo",
                    "sede": "fuencaliente.sedelectronica.es",
                    "url": page_url,
                    "titulo": title,
                    "categoria": category,
                    "expediente": (_EXPEDIENTE.match(title).group(1)
                                   if _EXPEDIENTE.match(title) else None),
                    "fecha_publicacion": None,
                    "adjuntos": [{"titulo": title, "url": href}],
                })

        for category, request_path in roots:
            if request_path.startswith("http"):
                page_url = request_path
            else:
                page_url = open_expand(request_path, archive_url)
            if page_url:
                crawl_page(page_url, category)
        return list(rows.values()), pages, truncated

    @staticmethod
    def _read_legacy_archive(archive_url: str) -> tuple[list[dict[str, Any]], int, bool]:
        try:
            response = requests.get(
                archive_url,
                timeout=30,
                headers={"User-Agent": "homes-municipio-fuencaliente/1.0"},
            )
            response.raise_for_status()
            return FuencalienteAyuntamientoAdapter.parse_legacy_archive(response.text, archive_url), 1, False
        except (requests.RequestException, ValueError):
            return [], 1, True

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        archive_url = str(self.config.get("transparency_url") or DEFAULT_TRANSPARENCY)
        archived, archive_pages, archive_truncated = self._read_archive(archive_url)
        legacy_url = str(self.config.get("legacy_archive_url") or DEFAULT_LEGACY_ARCHIVE)
        legacy, legacy_pages, legacy_truncated = self._read_legacy_archive(legacy_url)
        for row in board.anuncios:
            row.setdefault("origen_fuente", "gestiona")
        for row in archived:
            row["origen_fuente"] = "gestiona_transparencia_archivo"
        for row in legacy:
            row["origen_fuente"] = "archivo_web_municipal"
        combined: dict[str, dict[str, Any]] = {row["id"]: row for row in board.anuncios}
        for row in [*archived, *legacy]:
            combined.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(combined.values()),
            clicks=board.clicks + archive_pages + legacy_pages,
            truncated=board.truncated or archive_truncated or legacy_truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal project feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public grant register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
