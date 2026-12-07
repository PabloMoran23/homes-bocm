"""Read the public Sedipualb@ notice board of Algímia d'Alfara."""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD = "https://algimiadealfara.sede.dival.es/tablondeanuncios/default.aspx"
RSS = "https://algimiadealfara.sede.dival.es/tablondeanuncios/tablon_rss.aspx"
HOST = "algimiadealfara.sede.dival.es"
DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def _iso(value: str) -> str | None:
    match = DATE.search(value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_listing(html: str, page_url: str = BOARD) -> tuple[list[dict], list[str]]:
    """Parse one result page and its available page-selector values."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.select("table.gridview tr"):
        link = tr.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        href = urljoin(page_url, link["href"])
        if urlparse(href).hostname != HOST:
            continue
        notice_id = re.search(r"(?:^|&)id=(\d+)(?:&|$)", urlparse(href).query)
        if not notice_id:
            continue
        text = " ".join(tr.stripped_strings)
        cells = tr.find_all("td")
        date_text = next((cell.get_text(" ", strip=True) for cell in cells if DATE.search(cell.get_text(" ", strip=True))), text)
        dates = DATE.findall(date_text)
        dates_iso = [_iso("/".join(parts)) for parts in dates]
        row_title = next((" ".join(cell.stripped_strings) for cell in reversed(cells)
                          if cell.get_text(" ", strip=True) and not DATE.search(cell.get_text(" ", strip=True))), "")
        rows.append({
            "id": "sedipualba-46030-anuncio-" + notice_id.group(1),
            "fuente": "sedipualba",
            "sede": HOST,
            "documento_id": notice_id.group(1),
            "url": href,
            "titulo": row_title or " ".join(link.stripped_strings),
            "fecha_publicacion": dates_iso[0] if dates_iso else None,
            "fecha_fin": dates_iso[1] if len(dates_iso) > 1 else None,
        })
    selector = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
    page_values = [option.get("value", "") for option in selector.select("option")] if selector else []
    return rows, page_values


def parse_rss(xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text)
    rows = []
    for item in root.findall("./channel/item"):
        link = (item.findtext("link") or "").strip()
        parsed = urlparse(link)
        match = re.search(r"(?:^|&)id=(\d+)(?:&|$)", parsed.query)
        if parsed.hostname != HOST or not parsed.path.endswith("/anuncio.aspx") or not match:
            continue
        try:
            pubdate = datetime.strptime(item.findtext("pubDate", ""), "%a, %d %b %Y %H:%M:%S GMT").date().isoformat()
        except ValueError:
            pubdate = None
        rows.append({"id": f"sedipualba-46030-anuncio-{match.group(1)}", "fuente": "sedipualba",
                     "sede": HOST, "documento_id": match.group(1), "url": link,
                     "titulo": " ".join((item.findtext("title") or "").split()), "fecha_publicacion": pubdate})
    return rows


def parse_detail(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one("#contenido #leer")
    if content is None:
        raise ValueError(f"Not a public notice detail: {url}")
    heading = content.find("h2")
    code = content.find(id=re.compile("lblCodigo$"))
    description = content.select_one("div[style*='background']")
    exposure = content.select_one(".fechas-exposicion")
    dates = DATE.findall(exposure.get_text(" ", strip=True) if exposure else "")
    attachments = []
    for box in content.select(".adjunto"):
        anchor = box.select_one('a[href]')
        if not anchor:
            continue
        attachments.append({"titulo": " ".join(box.select_one(".adjunto-titulo").stripped_strings)
                            if box.select_one(".adjunto-titulo") else "",
                            "url": urljoin(url, anchor["href"])})
    timestamp = content.find(id=re.compile("lblFechaHoraSello$"))
    result = {
        "titulo": " ".join(heading.stripped_strings) if heading else "",
        "expediente": re.sub(r"^Código de anuncio:\s*", "", code.get_text(" ", strip=True), flags=re.I) if code else None,
        "descripcion": " ".join(description.stripped_strings) if description else None,
        "fecha_publicacion": _iso("/".join(dates[0])) if dates else None,
        "fecha_sello": _iso(timestamp.get_text(" ", strip=True)) if timestamp else None,
        "adjuntos": attachments,
    }
    return result


def _form_data(soup: BeautifulSoup, target: str, value: str) -> dict[str, str]:
    data = {field.get("name"): field.get("value", "") for field in soup.select('input[type="hidden"][name]')}
    data["__EVENTTARGET"] = target
    data["__EVENTARGUMENT"] = ""
    data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] = value
    return data


class AlgimiaDAlfaraAdapter(AyuntamientoAdapter):
    """Capture the official board listing, RSS mirror and public notice details."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST:
            raise ValueError(f"Unexpected Algímia notice-board host: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-algimia-d-alfara/1.0"})
        rows: dict[str, dict] = {}
        truncated = False
        clicks = 0
        visited_values: set[str] | None = None
        try:
            response = session.get(board_url, timeout=30)
            response.raise_for_status()
            page = response.text
            visited: set[str] = set()
            while True:
                if page in visited:
                    truncated = True
                    break
                visited.add(page)
                found, page_values = parse_listing(page, response.url)
                if not found and not rows:
                    raise ValueError("Board response contained no announcement rows")
                for row in found:
                    rows.setdefault(row["id"], row)
                soup = BeautifulSoup(page, "html.parser")
                selector = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
                current = selector.select_one("option[selected]") if selector else None
                current_value = current.get("value", "0") if current else "0"
                if visited_values is None:
                    visited_values = {current_value}
                next_values = [value for value in page_values if value not in visited_values]
                if not next_values:
                    break
                if clicks >= 20:
                    truncated = True
                    break
                value = next_values[0]
                post = session.post(response.url, data=_form_data(soup, "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios", value), timeout=30)
                post.raise_for_status()
                if post.text == page:
                    truncated = True
                    break
                next_rows, _ = parse_listing(post.text, post.url)
                if not next_rows or not any(row["id"] not in rows for row in next_rows):
                    truncated = True
                    break
                page, response = post.text, post
                clicks += 1
                visited_values.add(value)
        except requests.RequestException:
            raise

        # RSS is an official mirror that can expose notices omitted by a page.
        try:
            rss_response = session.get(RSS, timeout=30)
            rss_response.raise_for_status()
            for row in parse_rss(rss_response.content.decode("iso-8859-1")):
                if row["id"] in rows:
                    for key, value in row.items():
                        if value and not rows[row["id"]].get(key):
                            rows[row["id"]][key] = value
                else:
                    rows[row["id"]] = row
        except (requests.RequestException, ET.ParseError, UnicodeError):
            truncated = True

        for rec in rows.values():
            try:
                detail_response = session.get(rec["url"], timeout=30)
                detail_response.raise_for_status()
                detail = parse_detail(detail_response.text, detail_response.url)
                for key, value in detail.items():
                    if value and (key != "titulo" or not rec.get(key) or rec[key] == "Haga clic aquí para ver el anuncio"):
                        rec[key] = value
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(__import__("json").dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
