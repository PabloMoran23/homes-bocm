"""Public notice capture from Mundaka's official SharePoint news archive."""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import date
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class MundakaAyuntamientoAdapter(AyuntamientoAdapter):
    SITEMAP = "https://www.mundaka.eus/sitemap.xml"
    NEWS_PATH = "/es-ES/Noticias/Paginas/"

    @staticmethod
    def parse_article(html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "html.parser")
        title = soup.find("title")
        heading = soup.select_one("h3.magenta") or soup.select_one("h1")
        title_text = (heading or title).get_text(" ", strip=True) if (heading or title) else ""
        if not title_text:
            raise ValueError(f"No se encontró título en {url}")
        content = soup.select_one("#main-content") or soup
        description = " ".join(content.get_text(" ", strip=True).split())
        description = description[:4000]
        dates = []
        for y, m, d in re.findall(r"(20\d{2})([01]\d)([0-3]\d)", url):
            try:
                dates.append(date(int(y), int(m), int(d)).isoformat())
            except ValueError:
                pass
        for value in (url, html):
            for y, m, d in re.findall(r"(20\d{2})[-/]([01]\d)[-/]([0-3]\d)", value):
                try:
                    dates.append(date(int(y), int(m), int(d)).isoformat())
                except ValueError:
                    pass
        published = None
        for attr in soup.select("time[datetime], meta[property='article:published_time'], meta[name='date']"):
            candidate = attr.get("datetime") or attr.get("content")
            if candidate:
                try:
                    published = date.fromisoformat(candidate[:10]).isoformat()
                    break
                except ValueError:
                    continue
        published = published or (dates[0] if dates else None)
        attachments = []
        for a in content.select("a[href]"):
            href = urljoin(url, a["href"])
            if urlparse(href).hostname == "www.mundaka.eus" and re.search(r"\.(pdf|docx?|xlsx?|odt)(?:$|\?)", href, re.I):
                attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
        key = urlparse(url)._replace(query="", fragment="").geturl()
        return {"id": "mundaka-" + hashlib.sha256(key.encode()).hexdigest()[:24],
                "fuente": "mundaka-web", "url": key, "titulo": title_text,
                "fecha_publicacion": published, "descripcion": description,
                "adjuntos": attachments}

    @classmethod
    def parse_sitemap(cls, xml: str) -> tuple[list[str], list[str]]:
        root = ET.fromstring(xml)
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        sitemap_urls = [e.text for e in root.findall("s:sitemap/s:loc", ns) if e.text]
        page_urls = [e.text for e in root.findall("s:url/s:loc", ns) if e.text]
        return sitemap_urls, [u for u in page_urls if urlparse(u).path.startswith(cls.NEWS_PATH)]

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers["User-Agent"] = "homes-municipio-mundaka/1.0"
        seen_sitemaps, pages, records = set(), [], {}
        pending = [board_url]
        truncated = False
        while pending:
            sitemap = pending.pop(0)
            if sitemap in seen_sitemaps:
                truncated = True
                continue
            seen_sitemaps.add(sitemap)
            response = session.get(sitemap, timeout=30)
            response.raise_for_status()
            children, news = self.parse_sitemap(response.content.decode("utf-8-sig"))
            pending.extend(u for u in children if u not in seen_sitemaps)
            pages.extend(news)
        if not pages:
            raise ValueError(f"El sitemap oficial no expone páginas del archivo de noticias: {board_url}")
        for url in dict.fromkeys(pages):
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != "www.mundaka.eus":
                    raise ValueError("redirección fuera del dominio municipal")
                row = self.parse_article(response.text, response.url)
                records.setdefault(row["id"], row)
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(seen_sitemaps)-1), truncated=truncated)

    def backfill_licencias(self, out_jsonl): return {"rows": 0, "status": "disabled"}
    def update_licencias(self, out_jsonl, state_path): return {"rows": 0, "status": "disabled"}
    def backfill_proyectos(self, out_jsonl): return {"rows": 0, "status": "disabled"}
    def update_proyectos(self, out_jsonl, state_path): return {"rows": 0, "status": "disabled"}
