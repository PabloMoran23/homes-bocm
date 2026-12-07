"""Complete public notice capture from Galar's Sedipualb@ electronic board."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_PATH = "/tablondeanuncios/default.aspx"
RSS_PATH = "/tablondeanuncios/tablon_rss.aspx"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_ANNOUNCEMENT_ID = re.compile(r"[?&]id=(\d+)")
_DETAIL_ALLOW = {"sedeelectronica.cendeadegalar.es"}


def _iso_date(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    try:
        day, month, year = (int(part) for part in match.groups())
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _absolute(base: str, href: str) -> str | None:
    if not href:
        return None
    url = urljoin(base, href)
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in _DETAIL_ALLOW:
        return None
    return url


def parse_listing(html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str], dict[str, str]]:
    """Return listing rows, all page selector options, and WebForms form state."""
    soup = BeautifulSoup(html, "html.parser")
    form = soup.find("form", id="aspnetForm")
    if form is None:
        raise ValueError(f"No se encontró el formulario del tablón: {page_url}")

    form_state: dict[str, str] = {}
    for field in form.select("input[name]"):
        if (field.get("type") or "").lower() in {"hidden", "text"}:
            form_state[field["name"]] = field.get("value", "")
    page_values: list[str] = []
    for select in form.select("select[name]"):
        selected = select.select_one("option[selected]") or select.select_one("option")
        form_state[select["name"]] = selected.get("value", "") if selected else ""
        if select.get("name", "").endswith("$ddlPaginaAnuncios"):
            page_values = [option.get("value", "") for option in select.select("option")]

    rows: list[dict[str, Any]] = []
    for row in soup.select("tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        detail_url = _absolute(page_url, link.get("href", ""))
        match = _ANNOUNCEMENT_ID.search(detail_url or "")
        cells = row.find_all("td", recursive=False)
        if not detail_url or not match or len(cells) < 3:
            continue
        date_text = cells[1].get_text(" ", strip=True)
        dates = _DATE.findall(date_text)
        published = _iso_date(date_text)
        end = None
        if len(dates) > 1:
            end = _iso_date("/".join(dates[1]))
        title = cells[-1].get_text(" ", strip=True)
        if not title:
            continue
        rows.append({
            "id": f"galar-sedipualba-{match.group(1)}",
            "fuente": "sedipualba_galar",
            "sede": urlparse(page_url).hostname,
            "documento_id": match.group(1),
            "url": detail_url,
            "titulo": title,
            "fecha_publicacion": published,
            "fecha_fin": end,
            "categoria": None,
            "descripcion": None,
            "procedimiento": None,
            "adjuntos": [],
        })
    return rows, page_values, form_state


def parse_detail(html: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one("#contenido")
    if content is None:
        raise ValueError(f"No se encontró el detalle del anuncio: {detail_url}")
    text = content.get_text(" ", strip=True)
    code = re.search(r"C[oó]digo de anuncio:\s*(\d+)", text, re.I)
    title = soup.select_one("#contenido h2")
    dates = soup.select_one("#contenido .fechas-exposicion")
    date_text = dates.get_text(" ", strip=True) if dates else ""
    date_values = _DATE.findall(date_text)
    attachments: list[dict[str, str]] = []
    for item in content.select(".adjunto"):
        label_node = item.select_one(".adjunto-titulo")
        label = label_node.get_text(" ", strip=True) if label_node else item.get_text(" ", strip=True)
        link = item if item.name == "a" else item.select_one('a[href]')
        if not link:
            # Sedipualb@ presents attachments as clickable containers with a
            # data URL, so keep that official download link when present.
            href = item.get("data-clickable-url") or item.get("data-url")
        else:
            href = link.get("href") or link.get("data-clickable-url")
        url = _absolute(detail_url, href or "")
        if url:
            attachments.append({"titulo": label, "url": url})
    for link in content.select('a[href*="documento.aspx"]'):
        url = _absolute(detail_url, link.get("href", ""))
        label = link.get_text(" ", strip=True)
        if url and not any(existing["url"] == url for existing in attachments):
            attachments.append({"titulo": label, "url": url})
    return {
        "codigo_anuncio": code.group(1) if code else None,
        "titulo_detalle": title.get_text(" ", strip=True) if title else None,
        "fecha_publicacion_detalle": _iso_date(date_text),
        "fecha_fin_detalle": _iso_date("/".join(date_values[1])) if len(date_values) > 1 else None,
        "adjuntos": attachments,
    }


def parse_rss(xml: str) -> list[dict[str, Any]]:
    root = ElementTree.fromstring(xml)
    rows = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        match = _ANNOUNCEMENT_ID.search(url)
        date_text = item.findtext("pubDate") or ""
        try:
            published = datetime.strptime(date_text, "%a, %d %b %Y %H:%M:%S %Z").date().isoformat()
        except ValueError:
            published = None
        absolute = _absolute(url, url)
        if title and match and absolute:
            rows.append({
                "id": f"galar-sedipualba-{match.group(1)}",
                "fuente": "sedipualba_galar",
                "sede": urlparse(absolute).hostname,
                "documento_id": match.group(1),
                "url": absolute,
                "titulo": title,
                "fecha_publicacion": published,
                "fecha_fin": None,
                "categoria": None,
                "descripcion": None,
                "procedimiento": None,
                "adjuntos": [],
            })
    return rows


class GalarAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sedeelectronica.cendeadegalar.es")

    @staticmethod
    def _write_empty(out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl):
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl, state_path):
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl, state_path):
        return self._write_empty(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        parsed = urlparse(board_url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in _DETAIL_ALLOW:
            raise ValueError(f"URL de tablón Galar no oficial: {board_url}")
        origin = f"{parsed.scheme}://{parsed.netloc}"
        active_url = urljoin(origin, BOARD_PATH)
        archive_url = active_url + "?pub=false"
        rss_url = urljoin(origin, RSS_PATH)
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-galar-anuncios/1.0"}
        by_id: dict[str, dict[str, Any]] = {}
        visited = 0
        truncated = False

        def get(url: str):
            nonlocal visited
            response = session.get(url, headers=headers, timeout=30)
            visited += 1
            response.raise_for_status()
            return response

        # Capture the official live board and RSS mirror as separate lists.
        for listing_url in (active_url, archive_url):
            try:
                response = get(listing_url)
                html = response.content.decode(response.encoding or "utf-8", errors="replace")
                rows, page_values, state = parse_listing(html, response.url)
                if not rows:
                    raise ValueError(f"La respuesta no contiene anuncios: {listing_url}")
                for row in rows:
                    by_id.setdefault(row["id"], row)
                page_select = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
                if listing_url == archive_url and page_values:
                    for page_value in page_values[1:]:
                        payload = dict(state)
                        payload.update({
                            "__EVENTTARGET": page_select,
                            "__EVENTARGUMENT": "",
                            page_select: page_value,
                        })
                        page_response = session.post(
                            response.url,
                            data=payload,
                            headers={**headers, "Referer": response.url},
                            timeout=30,
                        )
                        visited += 1
                        page_response.raise_for_status()
                        page_html = page_response.content.decode(
                            page_response.encoding or "utf-8", errors="replace"
                        )
                        page_rows, _, page_state = parse_listing(page_html, page_response.url)
                        if page_state.get(page_select) != page_value or not page_rows:
                            truncated = True
                            break
                        previous_count = len(by_id)
                        for row in page_rows:
                            by_id.setdefault(row["id"], row)
                        if len(by_id) == previous_count:
                            truncated = True
                            break
            except (requests.RequestException, ValueError, ElementTree.ParseError):
                truncated = True

        try:
            rss_response = get(rss_url)
            for row in parse_rss(rss_response.content.decode("iso-8859-1", errors="replace")):
                by_id.setdefault(row["id"], row)
        except (requests.RequestException, ValueError, ElementTree.ParseError):
            truncated = True

        # Read detail pages for the source's full exposure dates and attachments.
        for record in list(by_id.values()):
            try:
                response = get(record["url"])
                detail_html = response.content.decode(response.encoding or "utf-8", errors="replace")
                detail = parse_detail(detail_html, response.url)
                record.update({key: value for key, value in detail.items() if value is not None})
                if detail.get("titulo_detalle"):
                    record["titulo"] = detail["titulo_detalle"]
                record["fecha_publicacion"] = (
                    detail.get("fecha_publicacion_detalle") or record.get("fecha_publicacion")
                )
                record["fecha_fin"] = detail.get("fecha_fin_detalle") or record.get("fecha_fin")
            except (requests.RequestException, ValueError):
                truncated = True

        return BoardResult(
            board_url=active_url,
            anuncios=list(by_id.values()),
            clicks=visited,
            truncated=truncated,
        )
