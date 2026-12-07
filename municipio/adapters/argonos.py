"""Adapter for Argoños' official municipal portal and Gestiona notice board."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import hashlib
import re
from datetime import date
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_WEB = "https://ayuntamientoargonos.es/"
MUNICIPAL_BOARD_SECTION = "https://ayuntamientoargonos.es/#tablon"
MUNICIPAL_NEWS_ARCHIVE = "https://ayuntamientoargonos.es/category/noticias-ayto/"
MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


class ArgonosAyuntamientoAdapter(AyuntamientoAdapter):
    """Union the Gestiona board with the municipal site's public Tablón section."""

    @staticmethod
    def parse_homepage_announcements(page: str, page_url: str = MUNICIPAL_WEB) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page, "html.parser")
        rows: dict[str, dict[str, Any]] = {}
        for slide in soup.select(".et_pb_post_slider .et_pb_slide"):
            link = slide.select_one(".et_pb_slide_title a[href]")
            if not link:
                continue
            url = link.get("href", "").strip()
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.hostname != "ayuntamientoargonos.es":
                continue
            title = link.get_text(" ", strip=True)
            if not title:
                continue
            slide_ids = [str(value) for value in (slide.get("class") or [])]
            post_id = next((value.removeprefix("et_pb_post_slide-") for value in slide_ids
                            if value.startswith("et_pb_post_slide-")), None)
            identity = post_id or url
            row_id = "argonos-web-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
            description = slide.select_one(".et_pb_slide_content")
            rows.setdefault(row_id, {
                "id": row_id,
                "fuente_registro": "web_municipal_tablon",
                "sede": "ayuntamientoargonos.es",
                "documento_id": post_id,
                "url": url,
                "listado_url": MUNICIPAL_BOARD_SECTION if page_url == MUNICIPAL_WEB else page_url,
                "titulo": title,
                **({"descripcion": description.get_text(" ", strip=True)} if description and description.get_text(" ", strip=True) else {}),
            })
        return list(rows.values())

    @staticmethod
    def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
        soup = BeautifulSoup(page, "html.parser")
        rows: dict[str, dict[str, Any]] = {}
        for article in soup.select("article.et_pb_post"):
            link = article.select_one(".entry-title a[href]")
            if not link:
                continue
            url = link.get("href", "").strip()
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.hostname != "ayuntamientoargonos.es":
                continue
            title = link.get_text(" ", strip=True)
            if not title:
                continue
            classes = article.get("class") or []
            post_id = next((str(value).removeprefix("post-") for value in classes
                            if re.fullmatch(r"post-\d+", str(value))), None)
            row_id = "argonos-web-" + hashlib.sha256((post_id or url).encode()).hexdigest()[:20]
            row: dict[str, Any] = {
                "id": row_id,
                "fuente_registro": "web_municipal_tablon",
                "sede": "ayuntamientoargonos.es",
                "documento_id": post_id,
                "url": url,
                "listado_url": page_url,
                "titulo": title,
            }
            meta = article.select_one(".post-meta .published")
            if meta:
                date_match = re.search(r"\b([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{1,2}),?\s+(\d{4})\b", meta.get_text(" ", strip=True))
                if date_match:
                    month = MONTHS.get(date_match.group(1).lower()[:3]) or MONTHS.get(date_match.group(1).lower())
                    if month:
                        try:
                            row["fecha_publicacion"] = date(int(date_match.group(3)), month, int(date_match.group(2))).isoformat()
                        except ValueError:
                            pass
            excerpt = article.select_one(".post-content, .entry-content")
            if excerpt and excerpt.get_text(" ", strip=True):
                row["descripcion"] = excerpt.get_text(" ", strip=True)
            category = next((str(value).removeprefix("category-") for value in classes
                             if str(value).startswith("category-")), None)
            if category:
                row["categoria"] = category
            rows.setdefault(url, row)
        links = soup.select('.pagination a[rel="next"], .pagination a[href]')
        next_link = next((link for link in links if "next" in (link.get("rel") or [])), None)
        if next_link is None:
            next_link = next((link for link in links if re.search(
                r"antigu|older|oldest|previous archive", link.get_text(" ", strip=True), re.I
            )), None)
        next_url = next_link.get("href") if next_link else None
        if next_url and urlparse(next_url).hostname != "ayuntamientoargonos.es":
            next_url = None
        return list(rows.values()), next_url

    @staticmethod
    def parse_article(page: str) -> dict[str, Any]:
        soup = BeautifulSoup(page, "html.parser")
        article = soup.select_one("article.et_pb_post")
        if article is None:
            raise ValueError("Municipal notice article markup not found")
        out: dict[str, Any] = {}
        date_text = article.select_one(".post-meta .published")
        if date_text:
            match = re.search(r"\b([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{1,2}),?\s+(\d{4})\b", date_text.get_text(" ", strip=True))
            if match:
                month = MONTHS.get(match.group(1).lower()[:3]) or MONTHS.get(match.group(1).lower())
                if month:
                    try:
                        out["fecha_publicacion"] = date(int(match.group(3)), month, int(match.group(2))).isoformat()
                    except ValueError:
                        pass
        content = article.select_one(".entry-content")
        if content:
            description = content.get_text(" ", strip=True)
            if description:
                out["descripcion"] = description
            attachments = []
            for link in content.select("a[href]"):
                url = link.get("href", "").strip()
                parsed = urlparse(url)
                if parsed.scheme != "https" or parsed.hostname != "ayuntamientoargonos.es":
                    continue
                if re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|jpg|jpeg|png|gif|zip)(?:$|\?)", parsed.path, re.I):
                    attachments.append({"url": url, "titulo": link.get_text(" ", strip=True) or url.rsplit("/", 1)[-1]})
            if attachments:
                out["adjuntos"] = attachments
        article_classes = article.get("class") or []
        category = next((value.removeprefix("category-") for value in article_classes if value.startswith("category-")), None)
        if category:
            out["categoria"] = category
        return out

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Keep Gestiona on the shared, cookie-aware, paginating reader.
        board = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        board_rows = [
            {**row, "fuente_registro": "sede_electronica_gestiona"}
            for row in board.anuncios
        ]
        try:
            request = Request(MUNICIPAL_WEB, headers={"User-Agent": "homes-municipio-argonos/1.0"})
            with urlopen(request, timeout=30) as response:
                final_url = response.geturl()
                if urlparse(final_url).hostname != "ayuntamientoargonos.es":
                    raise ValueError(f"Unexpected municipal website redirect: {final_url}")
                page = response.read(3_000_001)
                if len(page) > 3_000_000:
                    raise ValueError("Municipal homepage exceeds response limit")
                charset = response.headers.get_content_charset() or "utf-8"
            web_rows = self.parse_homepage_announcements(page.decode(charset, "replace"), final_url)
            if not web_rows:
                return BoardResult(board.board_url, board_rows, board.clicks, True)
            website_truncated = False
            records = {row["url"]: row for row in web_rows}
            archive_url = MUNICIPAL_NEWS_ARCHIVE
            seen_archive_pages: set[str] = set()
            while archive_url:
                if archive_url in seen_archive_pages or len(seen_archive_pages) >= 1000:
                    website_truncated = True
                    break
                seen_archive_pages.add(archive_url)
                try:
                    request = Request(archive_url, headers={"User-Agent": "homes-municipio-argonos/1.0"})
                    with urlopen(request, timeout=30) as response:
                        if urlparse(response.geturl()).hostname != "ayuntamientoargonos.es":
                            raise ValueError("Unexpected municipal archive redirect")
                        archive_page = response.read(3_000_001)
                        if len(archive_page) > 3_000_000:
                            raise ValueError("Municipal archive page exceeds response limit")
                        archive_charset = response.headers.get_content_charset() or "utf-8"
                    archive_rows, next_archive = self.parse_archive_page(archive_page.decode(archive_charset, "replace"), archive_url)
                    if not archive_rows:
                        website_truncated = True
                        break
                    for archive_row in archive_rows:
                        previous = records.get(archive_row["url"], {})
                        records[archive_row["url"]] = {**archive_row, **previous, **{
                            key: value for key, value in archive_row.items() if key not in previous
                        }}
                    archive_url = next_archive
                except Exception:
                    website_truncated = True
                    break
            detailed_rows = []
            for row in records.values():
                try:
                    request = Request(row["url"], headers={"User-Agent": "homes-municipio-argonos/1.0"})
                    with urlopen(request, timeout=30) as response:
                        if urlparse(response.geturl()).hostname != "ayuntamientoargonos.es":
                            raise ValueError("Unexpected notice article redirect")
                        article_page = response.read(3_000_001)
                        if len(article_page) > 3_000_000:
                            raise ValueError("Municipal notice article exceeds response limit")
                        article_charset = response.headers.get_content_charset() or "utf-8"
                    row.update(self.parse_article(article_page.decode(article_charset, "replace")))
                except Exception:
                    website_truncated = True
                detailed_rows.append(row)
            return BoardResult(
                board.board_url,
                board_rows + detailed_rows,
                board.clicks,
                board.truncated or website_truncated,
            )
        except Exception:
            # Retain successful Gestiona rows while making the secondary source gap visible.
            return BoardResult(board.board_url, board_rows, board.clicks, True)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified reliable municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
