"""Public announcement capture for Selaya's ABSIS board and municipal archive."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_SOURCE = "https://sedeselaya.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/Externos/ASP/enlacesPortada/EnlacesPortadaSede.asp?enlacePortada=tablon"
NEWS_API = "https://aytoselaya.org/wp-json/wp/v2/posts"
NEWS_ARCHIVE = "https://aytoselaya.org/noticias/"
SITE_HOST = "aytoselaya.org"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}):(\d{2}))?")
_NUMINT = re.compile(r"numint=([0-9A-F]{32})", re.I)


def _iso_date(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups()[:3])
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _text(markup: str) -> str:
    return " ".join(BeautifulSoup(markup or "", "html.parser").get_text(" ", strip=True).split())


def _evidence(path: Path | None, filename: str, data: bytes | str) -> None:
    if path is None:
        return
    path.mkdir(parents=True, exist_ok=True)
    payload = data if isinstance(data, bytes) else data.encode("utf-8")
    (path / filename).write_bytes(payload)


def parse_board_page(page: str, board_url: str) -> tuple[list[dict[str, Any]], int | None, bool]:
    """Parse one ABSIS page; return rows, advertised total, and pager presence."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table#GridView")
    if table is None:
        raise ValueError("ABSIS response did not contain the public notice list")
    rows: list[dict[str, Any]] = []
    for tr in table.select("tr[onclick]"):
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all("td")]
        if len(cells) < 4:
            continue
        click = unescape(tr.get("onclick", ""))
        num = _NUMINT.search(click)
        if not num:
            continue
        internal_id = num.group(1).upper()
        details_path = re.search(r"dlgVerDetalleAnuncio\.aspx\?[^']+", click, re.I)
        detail_url = urljoin(board_url, unescape(details_path.group(0))) if details_path else board_url
        rows.append({
            "id": f"selaya-absis-{internal_id.lower()}",
            "fuente": "tablon_edictos_complementario",
            "fuente_original": "tablon_edictos_complementario",
            "documento_id": internal_id,
            "titulo": cells[1],
            "fecha_publicacion": _iso_date(cells[0]),
            "procedencia": cells[2] or None,
            "categoria": cells[3] or None,
            "url": BOARD_SOURCE,
            "url_detalle": detail_url,
        })
    total_match = re.search(r"Se han obtenido:\s*(\d+)\s*resultados?", _text(page), re.I)
    if not total_match:
        total_match = re.search(r"Se han obtenido\s+(\d+)\s+resultados?", _text(page), re.I)
    advertised_total = int(total_match.group(1)) if total_match else None
    pager = bool(soup.select("#GridView a[href], #GridView input[type=submit], .pager a[href]"))
    return rows, advertised_total, pager


def enrich_board_record(record: dict[str, Any], detail_html: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(detail_html, "html.parser")
    text = _text(detail_html)
    for label, field in (("Anuncio válido desde:", "fecha_publicacion"), ("Fecha fin:", "fecha_fin")):
        match = re.search(re.escape(label) + r"\s*([^\n]+?)(?=\s+(?:Última modificación|Fecha fin:|Origen:|Procedencia:|Tipo de documento:|Descargar|Volver)|$)", text, re.I)
        if match:
            record[field] = _iso_date(match.group(1)) or record.get(field)
    origin = re.search(r"Origen:\s*(.*?)\s+Procedencia:", text, re.I)
    if origin:
        record["origen"] = origin.group(1).strip()
    for link in soup.select("a[href]"):
        label = link.get_text(" ", strip=True)
        if "Descargar documento" not in label:
            continue
        target = urljoin(detail_url, link["href"])
        if "PDF" in label.upper():
            record["adjuntos"] = [*record.get("adjuntos", []), {"titulo": label, "url": target, "tipo": "pdf"}]
        elif "XML" in label.upper():
            record["adjuntos"] = [*record.get("adjuntos", []), {"titulo": label, "url": target, "tipo": "xml"}]
    record["adjuntos"] = list({item["url"]: item for item in record.get("adjuntos", [])}.values())
    record["url_detalle"] = detail_url
    return record


def parse_wordpress_posts(posts: list[dict[str, Any]], categories: dict[int, str]) -> list[dict[str, Any]]:
    records = []
    for post in posts:
        post_id = int(post["id"])
        rendered = (post.get("content") or {}).get("rendered", "")
        soup = BeautifulSoup(rendered, "html.parser")
        attachments = []
        for a in soup.select("a[href]"):
            target = urljoin(post.get("link") or NEWS_ARCHIVE, a["href"])
            parsed = urlparse(target)
            if parsed.scheme in {"http", "https"} and "/wp-content/uploads/" in parsed.path:
                attachments.append({"titulo": a.get_text(" ", strip=True) or Path(parsed.path).name, "url": target})
        embedded_terms = (post.get("_embedded") or {}).get("wp:term") or []
        names = [term.get("name") for group in embedded_terms for term in group if term.get("taxonomy") == "category"]
        if not names:
            names = [categories[cid] for cid in post.get("categories", []) if cid in categories]
        excerpt = _text((post.get("excerpt") or {}).get("rendered", ""))
        description = _text(rendered)
        records.append({
            "id": f"selaya-wp-{post_id}",
            "fuente": "archivo_noticias_municipal",
            "fuente_original": "archivo_noticias_municipal",
            "documento_id": str(post_id),
            "titulo": _text((post.get("title") or {}).get("rendered", "")),
            "fecha_publicacion": (post.get("date") or "")[:10] or None,
            "fecha_modificacion": (post.get("modified") or "")[:10] or None,
            "categoria": names,
            "descripcion": description or excerpt,
            "resumen": excerpt or None,
            "url": post.get("link") or f"https://{SITE_HOST}/?p={post_id}",
            "adjuntos": attachments,
        })
    return records


def collect_wordpress_posts(
    fetch_json: Callable[[str], tuple[list[dict[str, Any]], int | None]],
    *,
    max_pages: int = 100,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Fetch every advertised page. ``fetch_json`` returns (posts, total pages)."""
    all_posts: dict[int, dict[str, Any]] = {}
    page = 1
    total_pages: int | None = None
    truncated = False
    while page <= max_pages:
        posts, advertised_pages = fetch_json(str(page))
        if total_pages is None:
            total_pages = advertised_pages
        if not posts:
            if total_pages is None or page <= total_pages:
                truncated = True
            break
        before = len(all_posts)
        for post in posts:
            all_posts.setdefault(int(post["id"]), post)
        if len(all_posts) == before:
            truncated = True
            break
        if total_pages is not None and page >= total_pages:
            break
        page += 1
    else:
        truncated = total_pages is None or page <= total_pages
    if total_pages is None:
        truncated = True
    elif page < total_pages:
        truncated = True
    return list(all_posts.values()), max(0, page - 1), truncated


class SelayaAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads all visible records from both official public announcement lists."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://aytoselaya.org")
        self.timeout = float(self.config.get("timeout", 30))
        self.max_pages = int(self.config.get("max_pages", 100))

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-selaya/1.0")}
        evidence_dir = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        errors: list[str] = []
        records: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        board_list_ok = False

        # ABSIS creates a public session through the official electronic-seat link.
        try:
            origin = f"{urlparse(board_url).scheme}://{urlparse(board_url).netloc}/"
            root = session.get(origin, headers=headers, timeout=self.timeout)
            root.raise_for_status()
            refresh = re.search(r"url=([^\"' >]+)", root.text, re.I)
            if not refresh:
                raise ValueError("ABSIS seat did not expose its public home page")
            home = session.get(urljoin(root.url, refresh.group(1)), headers=headers, timeout=self.timeout)
            home.raise_for_status()
            _evidence(evidence_dir, "selaya-absis-home.html", home.content)
            response = session.get(board_url, headers={**headers, "Referer": home.url}, timeout=self.timeout)
            response.raise_for_status()
            _evidence(evidence_dir, "selaya-absis-board.html", response.content)
            board_url_live = response.url
            rows, advertised_total, has_pager = parse_board_page(response.text, board_url_live)
            board_list_ok = True
            pages_visited += 1
            for record in rows:
                detail_url = record["url_detalle"]
                detail = session.get(detail_url, headers={**headers, "Referer": board_url_live}, timeout=self.timeout)
                detail.raise_for_status()
                _evidence(evidence_dir, f"selaya-absis-detail-{record['documento_id'].lower()}.html", detail.content)
                enrich_board_record(record, detail.text, detail.url)
                records[_normalized_publication(record)] = record
            if advertised_total is None and not has_pager and rows:
                # The current ABSIS list exposes the entire result table without
                # a count label or paging controls; the public list itself is the
                # complete current snapshot.
                advertised_total = len(rows)
            if advertised_total is None:
                truncated = True
                errors.append("ABSIS did not expose a total result count")
            elif advertised_total != len(rows):
                truncated = True
                errors.append(f"ABSIS advertised {advertised_total} notices; parsed {len(rows)}")
            # The live ABSIS listing currently has no pager. Do not invent a
            # page query: its detail states all current search results.
            if has_pager and advertised_total == len(rows):
                # Pager controls still need to be traversed if ABSIS changes;
                # an unhandled pager is explicitly reported as partial.
                truncated = True
                errors.append("ABSIS pager detected but its next-page control is unrecognized")

            # The official board also exposes Búsqueda avanzada as its public
            # archive/search view. Submit its unfiltered defaults so the archive
            # is checked without imposing a subject or date filter.
            list_soup = BeautifulSoup(response.text, "html.parser")
            advanced_link = next(
                (link for link in list_soup.select("a[href]") if "búsqueda avanzada" in link.get_text(" ", strip=True).casefold()),
                None,
            )
            target_match = re.search(r"__doPostBack\(['\"]([^'\"]+)['\"]", advanced_link.get("href", "") if advanced_link else "")
            if not target_match:
                raise ValueError("ABSIS board did not expose its advanced public archive")
            form = list_soup.find("form", id="frmTablon")
            if form is None:
                raise ValueError("ABSIS board form missing before advanced archive")
            form_data = {}
            for field in form.select("input[name]"):
                if field.get("type", "text").lower() in {"submit", "button", "image"}:
                    continue
                if field.get("type", "").lower() == "checkbox" and not field.has_attr("checked"):
                    continue
                form_data[field["name"]] = field.get("value", "")
            for select in form.select("select[name]"):
                selected = select.select_one("option[selected]") or select.select_one("option")
                form_data[select["name"]] = selected.get("value", "") if selected else ""
            form_data["__EVENTTARGET"] = target_match.group(1)
            form_data["__EVENTARGUMENT"] = ""
            action = urljoin(board_url_live, form.get("action") or board_url_live)
            archive = session.post(action, data=form_data, headers={**headers, "Referer": board_url_live}, timeout=self.timeout)
            archive.raise_for_status()
            _evidence(evidence_dir, "selaya-absis-advanced-search.html", archive.content)
            archive_rows, archive_total, archive_has_pager = parse_board_page(archive.text, archive.url)
            pages_visited += 1
            if archive_total is None and not archive_has_pager and archive_rows:
                archive_total = len(archive_rows)
            if archive_total is None or archive_total != len(archive_rows):
                truncated = True
                errors.append(f"ABSIS advanced archive count mismatch: {archive_total!r} advertised, {len(archive_rows)} parsed")
            if archive_has_pager:
                truncated = True
                errors.append("ABSIS advanced archive pager detected but its next-page control is unrecognized")
            for record in archive_rows:
                identity = _normalized_publication(record)
                if identity in records:
                    continue
                detail = session.get(record["url_detalle"], headers={**headers, "Referer": archive.url}, timeout=self.timeout)
                detail.raise_for_status()
                _evidence(evidence_dir, f"selaya-absis-detail-{record['documento_id'].lower()}.html", detail.content)
                enrich_board_record(record, detail.text, detail.url)
                records[identity] = record
        except Exception as exc:  # noqa: BLE001 - keep the independent official feed
            truncated = True
            scope = "ABSIS advanced archive" if board_list_ok else "ABSIS board"
            errors.append(f"{scope} {board_url}: {type(exc).__name__}: {exc}")

        categories: dict[int, str] = {}
        try:
            cat_response = session.get("https://aytoselaya.org/wp-json/wp/v2/categories?per_page=100", headers=headers, timeout=self.timeout)
            cat_response.raise_for_status()
            categories = {int(row["id"]): str(row["name"]) for row in cat_response.json()}
            _evidence(evidence_dir, "selaya-news-categories.json", cat_response.content)
        except Exception as exc:  # noqa: BLE001
            truncated = True
            errors.append(f"Municipal news categories: {type(exc).__name__}: {exc}")

        try:
            archive_response = session.get(NEWS_ARCHIVE, headers=headers, timeout=self.timeout)
            archive_response.raise_for_status()
            _evidence(evidence_dir, "selaya-news-archive.html", archive_response.content)
        except Exception as exc:  # noqa: BLE001
            truncated = True
            errors.append(f"Municipal news archive page {NEWS_ARCHIVE}: {type(exc).__name__}: {exc}")

        def fetch_page(page: str) -> tuple[list[dict[str, Any]], int | None]:
            response = session.get(
                NEWS_API,
                params={"per_page": 100, "page": int(page), "_embed": 1},
                headers=headers,
                timeout=self.timeout,
            )
            response.raise_for_status()
            _evidence(evidence_dir, f"selaya-news-page-{int(page):03d}.json", response.content)
            count = response.headers.get("X-WP-TotalPages")
            if count is None:
                raise ValueError("WordPress API omitted X-WP-TotalPages")
            return response.json(), int(count)

        post_pages = 0
        try:
            posts, post_pages, posts_truncated = collect_wordpress_posts(fetch_page, max_pages=self.max_pages)
            truncated = truncated or posts_truncated
            for record in parse_wordpress_posts(posts, categories):
                # Same publication in the board and news archive is retained once.
                key = _normalized_publication(record)
                records.setdefault(key, record)
        except Exception as exc:  # noqa: BLE001
            truncated = True
            errors.append(f"Municipal news archive {NEWS_ARCHIVE}: {type(exc).__name__}: {exc}")

        # Include operational coverage facts in each result for the runner's raw data.
        result = list(records.values())
        if errors:
            for record in result:
                record.setdefault("captura_cobertura", {})["partial_reasons"] = errors
        return BoardResult(board_url=board_url, anuncios=result, clicks=max(0, pages_visited - 1) + post_pages, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable active planning feed was verified; municipal NNSS/CESR reference documents are documented in RESEARCH.md."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)


def _normalized_publication(record: dict[str, Any]) -> str:
    title = re.sub(r"\W+", " ", str(record.get("titulo") or "").casefold()).strip()
    date = str(record.get("fecha_publicacion") or "")
    return "selaya-publication-" + hashlib.sha256(f"{title}|{date}".encode()).hexdigest()[:20]
