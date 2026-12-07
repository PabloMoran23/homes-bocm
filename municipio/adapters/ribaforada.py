"""Read Ribaforada's Sedipualb@ municipal notice board and publication archive."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
import urllib.parse
from xml.etree import ElementTree
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://sedeelectronica.ribaforada.es/tablondeanuncios/"
LIST = BASE + "default.aspx"
ARCHIVE = LIST + "?pub=false"
RSS = BASE + "tablon_rss.aspx"
DATE = re.compile(r"\d{1,2}/\d{1,2}/\d{4}")


def _iso(value):
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except (ValueError, TypeError):
        return None


class RibaforadaAyuntamientoAdapter(AyuntamientoAdapter):
    _opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
    @staticmethod
    def _fetch(url):
        req = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-ribaforada/1.0"})
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.read().decode(response.headers.get_content_charset() or "utf-8", "replace")

    @classmethod
    def _postback(cls, page, target, argument=""):
        soup = BeautifulSoup(page, "html.parser")
        form = soup.find("form")
        if not form:
            raise ValueError("El listado de anuncios no contiene el formulario de paginación")
        data = {x.get("name"): x.get("value", "") for x in form.select('input[type="hidden"][name]')}
        for select in form.select("select[name]"):
            options = select.select("option")
            data[select["name"]] = options[0].get("value", "") if options else ""
        if target:
            data[target] = argument
        data.update({"__EVENTTARGET": target, "__EVENTARGUMENT": ""})
        req = urllib.request.Request(ARCHIVE, data=urllib.parse.urlencode(data).encode(), headers={
            "User-Agent": "homes-municipio-ribaforada/1.0", "Content-Type": "application/x-www-form-urlencoded",
            "Referer": ARCHIVE})
        with cls._opener.open(req, timeout=30) as response:
            return response.read().decode(response.headers.get_content_charset() or "utf-8", "replace")

    @classmethod
    def _archive_pages(cls, initial):
        """Follow every exposed archive page/year through the site's WebForms selectors."""
        soup = BeautifulSoup(initial, "html.parser")
        year_select = soup.select_one('select[name$="$ddlAño"]')
        years = [o.get("value") for o in year_select.select("option") if o.get("value")] if year_select else []
        if not years:
            return [initial], False
        pages = []
        truncated = False
        for year in years:
            try:
                page = cls._postback(initial, "ctl00$ctl00$cphM$cph$ddlAño", year)
                # The year selector itself posts back using its value as EVENTARGUMENT.
                selectors = BeautifulSoup(page, "html.parser").select_one('select[name$="$ddlPaginaAnuncios"]')
                page_values = [o.get("value") for o in selectors.select("option")] if selectors else ["0"]
                for value in page_values:
                    if value != "0":
                        page = cls._postback(page, "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios", value)
                    pages.append(page)
            except Exception:
                truncated = True
                break
        return pages, truncated

    @classmethod
    def parse_list(cls, page, source=LIST):
        soup = BeautifulSoup(page, "html.parser")
        out = []
        for row in soup.select('tr:has(a[href*="anuncio.aspx?id="])'):
            a = row.select_one('a[href*="anuncio.aspx?id="]')
            cells = row.find_all("td", recursive=False)
            if not a or len(cells) < 3:
                continue
            detail = urljoin(source, a.get("href"))
            title = cells[-1].get_text(" ", strip=True)
            date_text = cells[1].get_text(" ", strip=True)
            dates = DATE.findall(date_text)
            doc_id = (re.search(r"[?&]id=(\d+)", detail) or [None, ""])[1]
            out.append({"id": "ribaforada-sedipualba-" + doc_id,
                        "fuente": "sedipualba-ribaforada", "documento_id": doc_id,
                        "url": detail, "titulo": title,
                        "fecha_publicacion": _iso(dates[0]) if dates else None,
                        "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None})
        return out

    @staticmethod
    def parse_detail(page, detail_url):
        soup = BeautifulSoup(page, "html.parser")
        attachments = []
        for a in soup.select('a[href]'):
            href = urljoin(detail_url, a.get("href", ""))
            if "/documento.aspx" in urlparse(href).path.lower():
                attachments.append({"titulo": a.get_text(" ", strip=True) or "Documento del anuncio", "url": href})
        text = soup.get_text(" ", strip=True)
        code = re.search(r"Código de anuncio:\s*(\w+)", text, re.I)
        stamp = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
        return {"documento_id": code.group(1) if code else None,
                "fecha_publicacion": _iso(stamp.group(1)) if stamp else None,
                "documentos": attachments}

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Current notices list and the publisher's public certificate/archive view.
        # RSS is an additional official mirror for the newest items; union by stable notice ID.
        pages = [LIST]
        rows = {}
        clicks = 0
        truncated = False
        current = self._fetch(LIST)
        archive = self._fetch(ARCHIVE)
        archive_pages, archive_truncated = self._archive_pages(archive)
        truncated |= archive_truncated
        for page_url, page in [(LIST, current)] + [(ARCHIVE, p) for p in archive_pages]:
            parsed = self.parse_list(page, page_url)
            if not parsed and page_url == LIST and "No hay anuncios" not in page and "No se han encontrado" not in page:
                raise ValueError(f"La respuesta no contiene el listado esperado: {page_url}")
            for row in parsed: rows.setdefault(row["id"], row)
            clicks += 1
        rss = self._fetch(RSS)
        root = ElementTree.fromstring(rss)
        for item in root.findall(".//item"):
            fields = {child.tag: child.text or "" for child in item}
            link = fields.get("link", "").strip()
            match = re.search(r"[?&]id=(\d+)", link)
            if not match or urlparse(link).hostname != urlparse(BASE).hostname:
                continue
            doc_id = match.group(1)
            title = fields.get("title", "").strip()
            pubdate = fields.get("pubDate", "").strip()
            try:
                date = datetime.strptime(pubdate, "%a, %d %b %Y %H:%M:%S GMT").date().isoformat()
            except ValueError:
                date = None
            row = {"id": "ribaforada-sedipualba-" + doc_id, "fuente": "sedipualba-ribaforada",
                   "documento_id": doc_id, "url": link, "titulo": title,
                   "fecha_publicacion": date, "fecha_fin": None}
            rows.setdefault(row["id"], row)
        for row in rows.values():
            try:
                detail = self._fetch(row["url"])
                metadata = self.parse_detail(detail, row["url"])
                if metadata.get("documentos"):
                    row["documentos"] = metadata["documentos"]
                if metadata.get("documento_id"):
                    row["documento_id"] = metadata["documento_id"]
                if metadata.get("fecha_publicacion"):
                    row["fecha_publicacion"] = metadata["fecha_publicacion"]
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _empty(path):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_proyectos(self, out_jsonl): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl, state_path): return self._empty(out_jsonl)
    def backfill_licencias(self, out_jsonl): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl, state_path): return self._empty(out_jsonl)
