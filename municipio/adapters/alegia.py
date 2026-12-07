"""Public municipal notice board and employment notices for Alegia."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class AlegiaAyuntamientoAdapter(AyuntamientoAdapter):
    BASE = "https://www.alegia.eus"
    BOARD = BASE + "/es/udal-iragarki-taula"
    EMPLOYMENT = BASE + "/es/ofertas-empleo"
    USER_AGENT = "homes-municipio-alegia/1.0"

    @staticmethod
    def _iso(text: str | None) -> str | None:
        m = re.search(r"(?<!\d)(\d{1,2})[·/.](\d{1,2})[·/.](\d{4})(?!\d)", text or "")
        if not m:
            return None
        day, month, year = map(int, m.groups())
        try:
            from datetime import date
            return date(year, month, day).isoformat()
        except ValueError:
            return None

    @classmethod
    def _record(cls, *, source: str, url: str, title: str, description: str = "",
                category: str | None = None, procedure: str | None = None,
                published: str | None = None, attachments: list[dict] | None = None,
                expediente: str | None = None) -> dict:
        identity = (urlparse(url).path + "|" + title) if source == "tablon" else urlparse(url).path or title
        ident = hashlib.sha256(f"alegia|{source}|{identity}".encode()).hexdigest()[:24]
        row = {"id": f"alegia-{source}-{ident}", "fuente": "ayuntamiento",
               "source_url": url, "url": url, "titulo": title,
               "descripcion": description or None, "categoria": category,
               "procedimiento": procedure, "fecha_publicacion": published,
               "expediente": expediente, "adjuntos": attachments or []}
        return {k: v for k, v in row.items() if v is not None}

    @classmethod
    def parse_board(cls, page: str) -> list[dict]:
        soup = BeautifulSoup(page, "html.parser")
        content = soup.select_one("#content")
        if not content or not content.select(".portlet"):
            raise ValueError("Alegia notice board structure missing")
        rows = []
        for portlet in content.select(".portlet"):
            article = portlet.select_one(".journal-content-article")
            heading = portlet.select_one(".portlet-title-text")
            if article is None or heading is None:
                continue
            title = heading.get_text(" ", strip=True)
            if not title:
                continue
            paragraphs = [p.get_text(" ", strip=True) for p in article.select("p")]
            procedure = paragraphs[0] if paragraphs else None
            fields = {}
            for label in article.select("strong"):
                key = label.get_text(" ", strip=True).rstrip(":").lower()
                nxt = label.parent.get_text(" ", strip=True)
                fields[key] = re.sub(r"^.*?:\s*", "", nxt)
            attachments = []
            for a in article.select("a[href]"):
                href = urljoin(cls.BASE, a["href"])
                if urlparse(href).hostname == "www.alegia.eus":
                    attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
            rows.append(cls._record(source="tablon", url=cls.BOARD, title=title,
                description=" ".join(p for p in paragraphs if p),
                procedure=procedure, category=fields.get("tema"),
                attachments=attachments))
        if not rows:
            # This site uses a page-level content block; empty may only be accepted
            # when the official page explicitly says there are no notices.
            text = content.get_text(" ", strip=True).lower()
            if any(s in text for s in ("no hay anuncios", "ez dago iragarkirik")):
                return []
            raise ValueError("Alegia notice board has no parseable entries or explicit empty state")
        return rows

    @classmethod
    def parse_employment(cls, page: str, page_url: str | None = None) -> tuple[list[dict], str | None]:
        soup = BeautifulSoup(page, "html.parser")
        content = soup.select_one("#content")
        if not content:
            raise ValueError("Alegia employment list structure missing")
        rows = []
        for item in content.select(".grupos_documentales .documento_padre"):
            link = item.select_one(".titulo_fecha .titulo a[href]")
            if not link:
                continue
            url = urljoin(cls.BASE, link["href"])
            if urlparse(url).hostname != "www.alegia.eus":
                continue
            title = link.get_text(" ", strip=True)
            if not title:
                continue
            date_el = item.select_one(".titulo_fecha .fecha")
            desc = item.select_one(".descripcion")
            rows.append(cls._record(source="empleo", url=url, title=title,
                description=desc.get_text(" ", strip=True) if desc else "",
                category="Empleo público", procedure="Oferta de empleo",
                published=cls._iso(date_el.get_text(" ", strip=True) if date_el else None)))
        # Liferay publisher's next-page control: if it appears, coverage is partial.
        next_url = None
        for a in content.select("a[href]"):
            label = a.get_text(" ", strip=True).lower()
            if label in {"siguiente", "next", "hurrengoa", "»", "›"} or a.get("rel") == ["next"]:
                next_url = urljoin(page_url or cls.EMPLOYMENT, a["href"])
                break
        if not rows and not any(x in content.get_text(" ", strip=True).lower()
                                for x in ("no hay ofertas", "ez dago lan-eskaintzarik")):
            raise ValueError("Alegia employment list has no parseable entries")
        return rows, next_url

    @classmethod
    def parse_detail_attachments(cls, page: str, page_url: str) -> list[dict]:
        soup = BeautifulSoup(page, "html.parser")
        content = soup.select_one("#content")
        if content is None:
            raise ValueError("Alegia employment detail structure missing")
        found = {}
        for a in content.select("a[href]"):
            href = urljoin(page_url, a["href"])
            if urlparse(href).hostname == "www.alegia.eus" and "/documents/" in urlparse(href).path:
                found.setdefault(href, {"titulo": a.get_text(" ", strip=True), "url": href})
        return list(found.values())

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != self.BOARD.rstrip("/"):
            raise ValueError(f"Unexpected Alegia municipal board URL: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": self.USER_AGENT})
        rows: dict[str, dict] = {}
        clicks = 0
        truncated = False
        try:
            response = session.get(self.BOARD, timeout=30)
            response.raise_for_status()
            for row in self.parse_board(response.text):
                rows.setdefault(row["id"], row)
            clicks += 1
        except (requests.RequestException, ValueError):
            truncated = True
        next_url = self.EMPLOYMENT
        visited: set[str] = set()
        while next_url and clicks < 61:
            if next_url in visited:
                truncated = True
                break
            visited.add(next_url)
            try:
                response = session.get(next_url, timeout=30)
                response.raise_for_status()
                page_rows, discovered_next = self.parse_employment(response.text, next_url)
                for row in page_rows:
                    try:
                        detail = session.get(row["url"], timeout=30)
                        detail.raise_for_status()
                        row["adjuntos"] = self.parse_detail_attachments(detail.text, row["url"])
                        clicks += 1
                    except (requests.RequestException, ValueError):
                        truncated = True
                    rows.setdefault(row["id"], row)
                clicks += 1
                next_url = discovered_next
            except (requests.RequestException, ValueError):
                truncated = True
                break
        if next_url:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()),
                           clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        import json
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
