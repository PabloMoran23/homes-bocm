"""Public Almenar e-Administration notice board (esPublico Gestiona UI)."""
from __future__ import annotations

import html
import hashlib
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, parse_rows

BOARD_URL = "https://almenar.eadministracio.cat/board/"
ARCHIVE_URL = "https://almenar.cat/ajuntament/anuncis-1"
_MORE = re.compile(r'<div class="more_results"[^>]*>.*?wicketAjaxGet\(\s*[\'\"]([^\'\"]+)', re.I | re.S)
_COMPONENT = re.compile(r'<component\b[^>]*><!\[CDATA\[(.*?)\]\]></component>', re.I | re.S)
MAX_PAGES = 60
_ARCHIVE_PATH = "/ajuntament/anuncis-1/"
_EXPEDIENTE = re.compile(r"\bExpedient(?:\s+n[uú]m\.)?\s*:?\s*([A-Z0-9.-]+/\d{4})", re.I)
_SIGNED_DATE = re.compile(r"\bData\s+Signatura\s*:?\s*(\d{1,2}/\d{1,2}/\d{4})", re.I)
_PROCEDURE = re.compile(r"\bProcediment\s*:?\s*([^\r\n]+)", re.I)


def _details_from_pdf_text(source: str) -> dict[str, str]:
    text = re.sub(r"[ \t]+", " ", source)
    details: dict[str, str] = {}
    expediente = _EXPEDIENTE.search(text)
    if expediente:
        details["expediente"] = expediente.group(1)
    signed = _SIGNED_DATE.search(text)
    if signed:
        day, month, year = (int(value) for value in signed.group(1).split("/"))
        try:
            details["fecha_documento"] = f"{year:04d}-{month:02d}-{day:02d}"
        except ValueError:
            pass
    procedure = _PROCEDURE.search(text)
    if procedure:
        details["procedimiento"] = procedure.group(1).strip(" \t-–")
    return details


def _pdf_details(content: bytes) -> dict[str, str]:
    """Read explicit PDF metadata when the local pdftotext utility is available."""
    executable = shutil.which("pdftotext")
    if not executable:
        return {}
    try:
        result = subprocess.run(
            [executable, "-layout", "-", "-"],
            input=content,
            capture_output=True,
            check=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    return _details_from_pdf_text(result.stdout.decode("utf-8", errors="replace"))


def _next_url(page: str, base_url: str) -> str | None:
    match = _MORE.search(page)
    return urljoin(base_url, html.unescape(match.group(1))) if match else None


def _ajax_rows(body: str, board_url: str) -> tuple[list[dict], str | None]:
    """Extract Wicket's returned row fragments and continuation button."""
    fragments = _COMPONENT.findall(body)
    rows = []
    for fragment in fragments:
        rows.extend(parse_rows(fragment, board_url))
    # Wicket replaces the "more" div with an empty, hidden component at EOF.
    more_fragment = next((f for f in fragments if "more_results" in f), "")
    return rows, _next_url(more_fragment, board_url)


def _read_archive(session: requests.Session, headers: dict[str, str]) -> tuple[list[dict], int, bool]:
    """Capture the official municipal website's dedicated Anuncis archive."""
    rows: dict[str, dict] = {}
    queue = [ARCHIVE_URL]
    parent_by_url: dict[str, str] = {}
    attachment_by_url: dict[str, dict] = {}
    seen: set[str] = set()
    truncated = False
    root_path = _ARCHIVE_PATH.rstrip("/")
    while queue:
        if len(seen) >= MAX_PAGES:
            truncated = True
            break
        page_url = queue.pop(0)
        if page_url in seen:
            truncated = True
            continue
        seen.add(page_url)
        try:
            response = session.get(page_url, timeout=30, headers=headers)
            response.raise_for_status()
        except requests.RequestException:
            truncated = True
            continue
        if urlparse(response.url).hostname not in {"almenar.cat", "www.almenar.cat"}:
            truncated = True
            continue
        if "html" not in response.headers.get("Content-Type", "text/html").lower():
            details = _pdf_details(response.content)
            attachment = attachment_by_url.get(page_url)
            if attachment and details:
                attachment["metadatos"] = details
            else:
                parent_id = parent_by_url.get(page_url)
                if parent_id in rows:
                    rows[parent_id].update(details)
            continue
        soup = BeautifulSoup(response.text, "html.parser")
        # Only the main content area is an archive listing. The site header,
        # breadcrumbs and footer repeat links to other announcements.
        content = soup.select_one("#content")
        if content is None:
            truncated = True
            continue
        current_path = urlparse(response.url).path.rstrip("/") or root_path
        current_record = rows.get("almenar-web-" + hashlib.sha256(page_url.split("#", 1)[0].encode()).hexdigest()[:20])
        for anchor in content.select("a[href]"):
            title = " ".join(anchor.get_text(" ", strip=True).split())
            target = urljoin(response.url, anchor.get("href", ""))
            parsed = urlparse(target)
            if parsed.hostname not in {"almenar.cat", "www.almenar.cat"} or not parsed.path.startswith(_ARCHIVE_PATH):
                continue
            target_path = parsed.path.rstrip("/")
            if target_path == root_path or target_path == current_path:
                continue
            # A child page beneath an already listed notice exposes the
            # notice's documents. Keep them attached to the parent instead of
            # manufacturing extra announcement rows from navigation links.
            if current_record and target_path.startswith(current_path + "/"):
                attachment = {"titulo": title or target_path.rsplit("/", 1)[-1], "url": target}
                if attachment not in current_record.setdefault("adjuntos", []):
                    current_record["adjuntos"].append(attachment)
                if target not in seen and target not in queue:
                    queue.append(target)
                    parent_by_url[target] = current_record["id"]
                    attachment_by_url[target] = attachment
                continue
            # Only direct entries from the archive index are announcements.
            if current_path == root_path and target_path.startswith(root_path + "/") and title:
                key = "almenar-web-" + hashlib.sha256(target.split("#", 1)[0].encode()).hexdigest()[:20]
                rows.setdefault(key, {
                    "id": key,
                    "fuente": "web_municipal_anuncis",
                    "sede": "www.almenar.cat",
                    "documento_id": None,
                    "url": target,
                    "url_fuente": response.url,
                    "titulo": title,
                    "categoria": "Anuncis",
                    "adjuntos": [{"titulo": title, "url": target}],
                })
                if target not in seen and target not in queue:
                    queue.append(target)
                    parent_by_url[target] = key
        # Follow explicitly exposed next-page links if this list gains pagination.
        for anchor in soup.select('a[rel="next"], .pagination a[href], a.next[href]'):
            target = urljoin(response.url, anchor.get("href", ""))
            parsed = urlparse(target)
            if parsed.hostname in {"almenar.cat", "www.almenar.cat"} and parsed.path.startswith(_ARCHIVE_PATH) and target not in seen:
                queue.append(target)
    return list(rows.values()), len(seen), truncated


def _read_board_attachments(
    session: requests.Session, rows: list[dict], headers: dict[str, str]
) -> bool:
    """Follow each public preview to retain its exposed download link."""
    truncated = False
    for row in rows:
        preview = row.get("url")
        if not preview or "/preview-document/" not in preview:
            continue
        try:
            response = session.get(preview, timeout=30, headers=headers)
            response.raise_for_status()
        except requests.RequestException:
            truncated = True
            continue
        if urlparse(response.url).hostname != "almenar.eadministracio.cat":
            truncated = True
            continue
        soup = BeautifulSoup(response.text, "html.parser")
        links = []
        for anchor in soup.select("a.gIconLink[href]"):
            title = " ".join(anchor.get_text(" ", strip=True).split())
            if title.lower() != "descarregar una còpia":
                continue
            target = urljoin(response.url, anchor["href"])
            if urlparse(target).hostname == "almenar.eadministracio.cat":
                links.append({"titulo": title, "url": target})
        if links:
            row["adjuntos"] = links
    return truncated


class AlmenarAyuntamientoAdapter(AyuntamientoAdapter):
    """Read every public row exposed by the municipal notice board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != "almenar.eadministracio.cat":
            raise ValueError(f"Unexpected Almenar board host: {board_url}")
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-almenar/1.0")}
        response = session.get(board_url, timeout=30, headers=headers)
        response.raise_for_status()
        first = response.text
        if "class_name" not in first or "preview-document/" not in first:
            raise ValueError(f"Response is not the public Almenar board: {response.url}")
        by_id = {row["id"]: row for row in parse_rows(first, board_url)}
        continuation = _next_url(first, board_url)
        seen_urls: set[str] = set()
        clicks = 0
        truncated = False
        while continuation:
            if continuation in seen_urls or clicks >= MAX_PAGES:
                truncated = True
                break
            seen_urls.add(continuation)
            try:
                page = session.get(
                    continuation,
                    timeout=30,
                    headers={
                        **headers,
                        "Wicket-Ajax": "true",
                        "Wicket-Ajax-BaseURL": urlparse(board_url).path.lstrip("/") or "board/",
                        "Accept": "text/xml",
                    },
                )
                page.raise_for_status()
            except requests.RequestException:
                # Keep the rows already obtained; an incomplete snapshot must not
                # retire announcements from the preceding successful capture.
                truncated = True
                break
            clicks += 1
            rows, next_page = _ajax_rows(page.text, board_url)
            if not rows:
                # Empty AJAX response is not proof that the public board ended.
                truncated = True
                break
            for row in rows:
                by_id.setdefault(row["id"], row)
            continuation = next_page
        attachment_truncated = _read_board_attachments(session, list(by_id.values()), headers)
        archive, archive_pages, archive_truncated = _read_archive(session, headers)
        # Exact title overlaps in the website archive and active board are the
        # same publications; keep the board's richer metadata and retain the
        # official archival link as an attachment/reference.
        by_title = {" ".join(row.get("titulo", "").casefold().split()): row for row in by_id.values()}
        for archived in archive:
            title_key = " ".join(archived["titulo"].casefold().split())
            existing = by_title.get(title_key)
            if existing:
                existing.setdefault("adjuntos", []).extend(archived["adjuntos"])
                existing.setdefault("fuentes_adicionales", []).append(archived["url"])
            else:
                by_id[archived["id"]] = archived
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=clicks + max(0, archive_pages - 1),
            truncated=truncated or attachment_truncated or archive_truncated,
        )

    # This municipality's project and licence feeds are deliberately disabled.
    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl, "No reliable municipal planning feed verified")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str) -> dict:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
