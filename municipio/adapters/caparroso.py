"""Public municipal notice board and its official legacy mirror for Caparroso."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sedeelectronica.caparroso.es/tablondeanuncios/"
RSS = "https://sedeelectronica.caparroso.es/tablondeanuncios/tablon_rss.aspx"
LEGACY_ARCHIVE = "https://caparroso.animsa.es/anuncios/"
USER_AGENT = "homes-municipio-caparroso/1.0"
MAX_PAGES = 100
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_DASH_DATE = re.compile(r"(?<!\d)(\d{1,2})-(\d{1,2})-(\d{4})(?!\d)")


def _iso(text: str) -> str | None:
    match = _DMY.search(text) or _DASH_DATE.search(text)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    for link in soup.select('a[rel="next"][href], a.next[href], .next a[href], a.page-numbers.next[href]'):
        target = urljoin(current_url, link["href"])
        if urlparse(target).hostname in {"sedeelectronica.caparroso.es", "caparroso.animsa.es"}:
            return target
    return None


def archive_page_values(page: str) -> list[str]:
    """Values exposed by the official expired-notices archive selector."""
    soup = BeautifulSoup(page, "html.parser")
    select = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
    return [option.get("value", "") for option in select.select("option")] if select else []


def parse_board_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one Sedipualba public list page, preserving every listed category."""
    soup = BeautifulSoup(page, "html.parser")
    panel = soup.select_one("#ctl00_ctl00_cphM_cph_pnlAnuncios")
    if panel is None:
        raise ValueError(f"Not a Caparroso notice list: {page_url}")
    rows = []
    for row in panel.select("tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if link is None:
            continue
        title = row.get_text(" ", strip=True)
        title = re.sub(r"^\s*\d{1,2}/\d{1,2}/\d{4}\s*-\s*\d{1,2}/\d{1,2}/\d{4}\s*", "", title)
        title = re.sub(r"^\s*\d{1,2}/\d{1,2}/\d{4}\s*", "", title).strip()
        if not title:
            title = link.select_one("img").get("alt", "").strip() if link.select_one("img") else ""
        url = urljoin(page_url, link["href"])
        match = re.search(r"[?&]id=(\d+)", url)
        if not match or not title:
            continue
        date_text = row.get_text(" ", strip=True)
        # Parse only the two dates explicitly displayed in the date cell.
        iso_dates = []
        for day, month, year in _DMY.findall(date_text):
            try:
                iso_dates.append(datetime(int(year), int(month), int(day)).date().isoformat())
            except ValueError:
                pass
        rec = {
            "id": f"caparroso-sedipualba-{match.group(1)}",
            "fuente": "sedipualba",
            "fuente_url": page_url,
            "url": url,
            "titulo": title,
            "documento_id": match.group(1),
        }
        if iso_dates:
            rec["fecha_publicacion"] = iso_dates[0]
        if len(iso_dates) > 1:
            rec["fecha_fin"] = iso_dates[1]
        rows.append(rec)
    return rows, _next_page(soup, page_url)


def parse_detail(page: str, url: str, rec: dict) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text(" ", strip=True)
    code = re.search(r"C[oó]digo de anuncio:\s*(\d+)", text, re.I)
    if code:
        rec["codigo_anuncio"] = code.group(1)
    published = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if published:
        rec["fecha_publicacion"] = _iso(published.group(1))
    # Keep the originating document names and public download links as provided.
    attachments = []
    for link in soup.select('a[href*="documento.aspx"]'):
        parent = link.find_parent(class_="adjunto")
        title_node = parent.select_one(".adjunto-titulo") if parent else None
        title = title_node.get_text(" ", strip=True) if title_node else link.get_text(" ", strip=True)
        attachments.append({"titulo": title, "url": urljoin(url, link["href"])})
    if attachments:
        rec["adjuntos"] = attachments
    return rec


def parse_legacy_archive(page: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for node in soup.select("main .entry-content, main article, main .post"):
        link = node.select_one('a[href*="/anuncios/"]')
        if link is None:
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        url = urljoin(page_url, link["href"])
        rows.append({
            "id": "caparroso-animsa-" + hashlib.sha256(url.encode()).hexdigest()[:20],
            "fuente": "animsa_sede_archivo",
            "fuente_url": page_url,
            "url": url,
            "titulo": title,
        })
    if not rows:
        # WordPress archives sometimes put the entry title outside the content node.
        main = soup.select_one("main")
        if main:
            for link in main.select('a[href*="/anuncios/"]'):
                title = link.get_text(" ", strip=True)
                url = urljoin(page_url, link["href"])
                if title and url.rstrip("/") != page_url.rstrip("/"):
                    rows.append({"id": "caparroso-animsa-" + hashlib.sha256(url.encode()).hexdigest()[:20],
                                 "fuente": "animsa_sede_archivo", "fuente_url": page_url,
                                 "url": url, "titulo": title})
    return rows, _next_page(soup, page_url)


class CaparrosoAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads active announcements plus the public archive exposed by the legacy seat."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        visited: set[str] = set()
        records: dict[str, dict] = {}
        clicks = 0
        truncated = False

        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(url).hostname:
                raise ValueError(f"Unexpected redirect: {url} -> {response.url}")
            return response.text

        def fetch_archive_page(page_value: str, initial_html: str) -> str:
            soup = BeautifulSoup(initial_html, "html.parser")
            form = soup.select_one('form[name="aspnetForm"]') or soup.select_one("form")
            if form is None:
                raise ValueError("Missing archive pagination form")
            data = {field.get("name"): field.get("value", "")
                    for field in form.select('input[type="hidden"][name]')}
            for select in form.select("select[name]"):
                selected = select.select_one("option[selected]")
                data[select["name"]] = selected.get("value", "") if selected else ""
            target = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
            data["__EVENTTARGET"] = target
            data["__EVENTARGUMENT"] = ""
            data[target] = page_value
            response = session.post("https://sedeelectronica.caparroso.es/tablondeanuncios/default.aspx?pub=false",
                                    data=data, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != "sedeelectronica.caparroso.es":
                raise ValueError(f"Unexpected archive redirect: {response.url}")
            return response.text

        # List pages expose all public active notices independent of their subject/category.
        next_url: str | None = board_url
        while next_url:
            if next_url in visited or len(visited) >= MAX_PAGES:
                truncated = True
                break
            visited.add(next_url)
            try:
                rows, next_page = parse_board_page(fetch(next_url), next_url)
            except Exception:
                if next_url == board_url:
                    raise
                truncated = True
                break
            clicks += 1
            for rec in rows:
                try:
                    rec = parse_detail(fetch(rec["url"]), rec["url"], rec)
                    clicks += 1
                except Exception:
                    truncated = True
                records.setdefault(rec["id"], rec)
            next_url = next_page

        # The public archive of expired notices exposes 16 pages through an
        # ASP.NET select postback rather than stable page-number links.
        archive_url = "https://sedeelectronica.caparroso.es/tablondeanuncios/default.aspx?pub=false"
        try:
            archive_html = fetch(archive_url)
            clicks += 1
            values = archive_page_values(archive_html)
            if not values:
                raise ValueError("Expired-notice archive has no public page selector")
        except Exception:
            values = []
            truncated = True
        if values:
            if len(values) > MAX_PAGES:
                values = values[:MAX_PAGES]
                truncated = True
            for value in values:
                try:
                    page = archive_html if value == "0" else fetch_archive_page(value, archive_html)
                    if value != "0":
                        clicks += 1
                    page_url = f"{archive_url}#page={value}"
                    rows, _ = parse_board_page(page, page_url)
                except Exception:
                    truncated = True
                    continue
                for rec in rows:
                    if rec["id"] in records:
                        continue
                    try:
                        rec = parse_detail(fetch(rec["url"]), rec["url"], rec)
                        clicks += 1
                    except Exception:
                        truncated = True
                    records.setdefault(rec["id"], rec)

        # The former official municipal seat retains a separate public announcement archive.
        next_url = LEGACY_ARCHIVE
        legacy_seen: set[str] = set()
        while next_url:
            if next_url in legacy_seen or len(legacy_seen) >= MAX_PAGES:
                truncated = True
                break
            legacy_seen.add(next_url)
            try:
                rows, next_page = parse_legacy_archive(fetch(next_url), next_url)
            except Exception:
                truncated = True
                break
            clicks += 1
            for rec in rows:
                try:
                    page = fetch(rec["url"])
                    clicks += 1
                    soup = BeautifulSoup(page, "html.parser")
                    main = soup.select_one("main") or soup
                    text = main.get_text(" ", strip=True)
                    rec["descripcion"] = text
                    rec["fecha_publicacion"] = _iso(text)
                    categories = [a.get_text(" ", strip=True) for a in main.select('a[href*="/anuncios-type/"]')]
                    categories.extend(node.get_text(" ", strip=True) for node in main.select(".cat-anuncio"))
                    if categories:
                        rec["categoria"] = categories[0]
                    attachments = [{"titulo": a.get_text(" ", strip=True), "url": urljoin(rec["url"], a["href"])}
                                   for a in main.select("a[href]") if urlparse(urljoin(rec["url"], a["href"])).scheme in {"http", "https"}]
                    if attachments:
                        rec["adjuntos"] = attachments
                except Exception:
                    truncated = True
                records.setdefault(rec["id"], rec)
            next_url = next_page
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write_empty(out_jsonl):
        from pathlib import Path
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No reliable municipal planning feed verified"}

    def backfill_licencias(self, out_jsonl): return self._write_empty(out_jsonl)
    def update_licencias(self, out_jsonl, state_path): return self._write_empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl): return self._write_empty(out_jsonl)
    def update_proyectos(self, out_jsonl, state_path): return self._write_empty(out_jsonl)
