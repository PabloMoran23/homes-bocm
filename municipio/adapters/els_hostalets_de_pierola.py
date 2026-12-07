"""Capture the official municipal notice archive and dedicated e-TAULER RSS."""
from __future__ import annotations

import hashlib
import html
import json
import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

RSS_URL = "https://tauler.seu-e.cat/api/rss?ens=816290004&locale=ca"
ARCHIVE_URL = "https://elshostaletsdepierola.cat/temes/anuncis-oficials/"
PROJECTS_URL = "https://elshostaletsdepierola.cat/urbanisme/"
OFFICIAL_HOST = "elshostaletsdepierola.cat"
MONTHS = dict(zip("gener febrer març abril maig juny juliol agost setembre octubre novembre desembre".split(), range(1, 13)))
MAX_ARCHIVE_PAGES = 100
WP_API = "https://elshostaletsdepierola.cat/wp-json/wp/v2"


def _clean(value: str | None) -> str:
    return " ".join((value or "").split())


def _iso_date(value: str | None) -> str | None:
    value = _clean(value)
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        pass
    match = re.search(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", value.lower())
    if not match or match[2] not in MONTHS:
        return None
    try:
        return date(int(match[3]), MONTHS[match[2]], int(match[1])).isoformat()
    except ValueError:
        return None


class _ArchiveParser(HTMLParser):
    """Extract posts, displayed dates, archive pagination, and article links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.posts: list[dict[str, Any]] = []
        self.next_url: str | None = None
        self._in_card = False
        self._card: dict[str, Any] | None = None
        self._capture_title = False
        self._capture_date = False
        self._text: list[str] = []
        self._card_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())
        if tag == "link" and attrs.get("rel") == "next":
            self.next_url = attrs.get("href")
        if tag == "div" and "td_module_wrap" in classes:
            self._in_card, self._card = True, {"attachments": []}
            self._card_depth = 1
        elif tag == "div" and self._in_card:
            self._card_depth += 1
        if not self._in_card or self._card is None:
            return
        if tag == "h3" and "entry-title" in classes:
            self._capture_title, self._text = True, []
        if tag == "time" and ("entry-date" in classes or attrs.get("datetime")):
            self._capture_date = True
            self._card["fecha_publicacion"] = _iso_date(attrs.get("datetime"))
            self._text = []
        if tag == "a" and attrs.get("href"):
            href = attrs["href"]
            if self._capture_title:
                self._card["url"] = href
            elif any(ext in urlparse(href).path.lower() for ext in (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".odt")):
                self._card["attachments"].append({"url": href})
            if attrs.get("rel") == "bookmark" and not self._card.get("url"):
                self._card["url"] = href
        if tag == "img" and attrs.get("src"):
            # Thumbnails are not notice attachments.
            pass

    def handle_data(self, data: str) -> None:
        if self._capture_title or self._capture_date:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "h3" and self._capture_title and self._card is not None:
            self._card["titulo"] = _clean(" ".join(self._text))
            self._capture_title = False
        if tag == "time" and self._capture_date and self._card is not None:
            self._card["fecha_publicacion"] = self._card.get("fecha_publicacion") or _iso_date(" ".join(self._text))
            self._capture_date = False
        if tag == "div" and self._in_card and self._card is not None:
            self._card_depth -= 1
            if self._card_depth == 0:
                if self._card.get("titulo"):
                    self.posts.append(self._card)
                self._in_card, self._card = False, None


class _ArticleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.attachments: list[dict[str, str]] = []
        self.date_value: str | None = None
        self._title = False
        self._active_attachment: int | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = set((a.get("class") or "").split())
        if tag in ("h1", "h2") and "entry-title" in classes:
            self._title = True
        if tag == "time" and a.get("datetime"):
            self.date_value = _iso_date(a["datetime"])
        href = a.get("href")
        if tag == "a" and href and any(ext in urlparse(href).path.lower() for ext in (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".odt")):
            self.attachments.append({"url": href, "titulo": ""})
            self._active_attachment = len(self.attachments) - 1

    def handle_data(self, data: str) -> None:
        if self._title:
            self.title_parts.append(data)
        if self._active_attachment is not None:
            self.attachments[self._active_attachment]["titulo"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag in ("h1", "h2"):
            self._title = False
        if tag == "a":
            self._active_attachment = None


class HostaletsDePierolaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://elshostaletsdepierola.cat")

    @staticmethod
    def _fetch(url: str) -> bytes:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; homes-municipio/1.0)"})
        with urllib.request.urlopen(request, timeout=40) as response:
            data = response.read(5_000_001)
            if len(data) > 5_000_000:
                raise ValueError(f"Resposta excedeix 5 MB: {url}")
            return data

    @staticmethod
    def _parse_rss(body: bytes, source_url: str = RSS_URL) -> tuple[list[dict[str, Any]], int | None]:
        root = ET.fromstring(body)
        channel = root.find("channel")
        if channel is None:
            raise ValueError("RSS e-TAULER sense channel")
        total_el = channel.find("{http://a9.com/-/spec/opensearch/1.1/}totalResults")
        total = int(total_el.text) if total_el is not None and total_el.text and total_el.text.isdigit() else None
        rows: dict[str, dict[str, Any]] = {}
        for item in channel.findall("item"):
            title = _clean(item.findtext("title"))
            link = _clean(item.findtext("link")) or _clean(item.findtext("guid"))
            if not title or not link:
                continue
            parsed = urlparse(link)
            if parsed.scheme != "https" or parsed.hostname != "tauler.seu-e.cat":
                continue
            query = dict(__import__("urllib.parse", fromlist=["parse_qsl"]).parse_qsl(parsed.query))
            notice_id = query.get("idEdicte") or _clean(item.findtext("guid"))
            if not notice_id:
                continue
            # RSS endpoint emits UTF-8 bytes but incorrectly labels text in some clients.
            date_value = item.findtext("{http://purl.org/dc/elements/1.1/}date") or item.findtext("pubDate")
            if date_value and "T" in date_value:
                date_value = date_value[:10]
            row = {
                "id": f"hostalets-et-{notice_id}", "fuente": "e-tauler",
                "documento_id": notice_id, "url": link,
                "titulo": title, "categoria": _clean(item.findtext("description")) or None,
                "fecha_publicacion": _iso_date(date_value),
                "fuente_lista": source_url,
            }
            rows[row["id"]] = row
        return list(rows.values()), total

    @staticmethod
    def _parse_archive(html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
        parser = _ArchiveParser()
        parser.feed(html)
        posts: dict[str, dict[str, Any]] = {}
        for post in parser.posts:
            url = post.get("url")
            if not url:
                continue
            url = urljoin(page_url, url).split("#", 1)[0]
            if urlparse(url).hostname != OFFICIAL_HOST:
                continue
            post["url"] = url
            post["titulo"] = _clean(post.get("titulo"))
            post["categoria"] = "Anuncis oficials"
            post["fuente_lista"] = page_url
            post["id"] = "hostalets-web-" + hashlib.sha256(url.encode()).hexdigest()[:20]
            posts[post["id"]] = post
        next_url = urljoin(page_url, parser.next_url) if parser.next_url else None
        return list(posts.values()), next_url

    @staticmethod
    def _parse_article(html: str, article_url: str) -> dict[str, Any]:
        parser = _ArticleParser()
        parser.feed(html)
        attachments = []
        for item in parser.attachments:
            url = urljoin(article_url, item["url"])
            if urlparse(url).scheme == "https":
                attachment = {"url": url}
                if _clean(item.get("titulo")):
                    attachment["titulo"] = _clean(item["titulo"])
                attachments.append(attachment)
        return {"attachments": attachments, "fecha_publicacion": parser.date_value}

    def _read_wp_archive(self) -> tuple[list[dict[str, Any]], int, bool]:
        """Use the municipality's public WordPress archive API in bounded pages."""
        category_request = urllib.request.Request(
            f"{WP_API}/categories?slug=anuncis-oficials",
            headers={"User-Agent": "Mozilla/5.0 (compatible; homes-municipio/1.0)"},
        )
        with urllib.request.urlopen(category_request, timeout=40) as response:
            categories = json.loads(response.read(500_001))
        if not categories:
            raise ValueError("No es troba la categoria municipal d'anuncis oficials")
        category_id = int(categories[0]["id"])
        rows: dict[str, dict[str, Any]] = {}
        category_ids: set[int] = set()
        page = 1
        total_pages = 1
        truncated = False
        while page <= min(total_pages, MAX_ARCHIVE_PAGES):
            url = f"{WP_API}/posts?categories={category_id}&per_page=100&page={page}&_fields=id,date,link,title,content,categories"
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; homes-municipio/1.0)"})
            with urllib.request.urlopen(request, timeout=40) as response:
                raw = response.read(10_000_001)
                if len(raw) > 10_000_000:
                    raise ValueError(f"Pàgina d'arxiu supera 10 MB: {url}")
                total_pages = int(response.headers.get("X-WP-TotalPages", "1"))
            posts = json.loads(raw)
            if not isinstance(posts, list) or not posts:
                truncated = True
                break
            for post in posts:
                link = post.get("link", "")
                title = _clean((post.get("title") or {}).get("rendered"))
                if not title or urlparse(link).hostname != OFFICIAL_HOST:
                    continue
                identity = str(post.get("id") or link)
                category_ids.update(int(value) for value in post.get("categories", []))
                content = (post.get("content") or {}).get("rendered", "")
                details = self._parse_article(content, link)
                rows[f"hostalets-web-{identity}"] = {
                    "id": f"hostalets-web-{identity}", "fuente": "web-municipal",
                    "documento_id": identity, "url": link, "titulo": html.unescape(title),
                    "categoria": "Anuncis oficials", "fecha_publicacion": _iso_date(post.get("date")),
                    "attachments": details["attachments"], "fuente_lista": ARCHIVE_URL,
                    "_categoria_ids": [int(value) for value in post.get("categories", [])],
                }
            page += 1
        if total_pages > MAX_ARCHIVE_PAGES:
            truncated = True
        if category_ids:
            ids = ",".join(str(value) for value in sorted(category_ids))
            category_url = f"{WP_API}/categories?include={ids}&per_page=100&_fields=id,name"
            request = urllib.request.Request(category_url, headers={"User-Agent": "Mozilla/5.0 (compatible; homes-municipio/1.0)"})
            with urllib.request.urlopen(request, timeout=40) as response:
                terms = json.loads(response.read(1_000_001))
            names = {int(term["id"]): html.unescape(term["name"]) for term in terms}
            for row in rows.values():
                # Preserve the source taxonomy labels; the archive label remains
                # explicit even when it is the only term assigned to the post.
                row["categorias_originales"] = list(dict.fromkeys(names[value] for value in row.pop("_categoria_ids", []) if value in names))
                if row["categorias_originales"]:
                    row["categoria"] = "; ".join(row["categorias_originales"])
        return list(rows.values()), total_pages, truncated

    @staticmethod
    def parse_projects(source_html: str) -> list[dict[str, Any]]:
        """Read the municipality's explicit project and planning inventories."""
        soup = BeautifulSoup(source_html, "html.parser")
        headings = {"PROJECTES", "PROJECTES ANTERIORS", "PLANEJAMENT", "PROJECTES AMBIENTALS"}
        section = ""
        rows: dict[str, dict[str, Any]] = {}
        for node in soup.find_all(["strong", "a"]):
            if node.name == "strong":
                text = _clean(node.get_text(" ", strip=True)).upper()
                if text in headings:
                    section = text
                continue
            title = _clean(node.get_text(" ", strip=True))
            href = urljoin(PROJECTS_URL, node.get("href", ""))
            if not title or not href.startswith("https://"):
                continue
            code = re.match(r"^((?:\d{4}CT\d{2}(?:_\d+)?|\d{4}_\d+|\d{4}CT\d+))\s+", title, re.I)
            is_plan = section == "PLANEJAMENT" and title.lower() != "registre planejament urbanístic de catalunya"
            if not code and not is_plan:
                continue
            if section not in headings or href == "https://dtes.gencat.cat/rpucportal/#/consulta/cerca":
                continue
            identity = code.group(1).lower() if code else re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", title.lower()).encode("ascii", "ignore").decode()).strip("-")
            rows[identity] = {
                "id": "hostalets-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
                "municipio": "Els Hostalets de Pierola", "codigo_ine": "08162",
                "titulo": title, "tipo": "planejament_urbanistic" if is_plan else "projecte_municipal", "fase": None,
                "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
                "url": PROJECTS_URL, "url_documento": href,
                "documentos": [{"titulo": title, "url": href}],
                "source": "ayuntamiento", "origen": "inventari_municipal_urbanisme",
                "expediente": code.group(1) if code else None,
                "descripcion": None, "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
                "geometry_status": "No verified project geometry available from this source",
            }
        if not rows:
            raise ValueError("La pàgina municipal ja no exposa l'inventari de projectes revisat")
        if len(rows) > 200:
            raise ValueError("Inventari de projectes supera el límit verificat de 200 registres")
        return list(rows.values())

    @staticmethod
    def _write_projects(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PROJECTS_URL, "publication_ready": False}

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict[str, Any]] = {}
        rss_body = self._fetch(board_url)
        rss_rows, rss_total = self._parse_rss(rss_body, board_url)
        rows.update((row["id"], row) for row in rss_rows)
        truncated = rss_total is not None and len(rss_rows) < rss_total

        wp_pages = 0
        try:
            archive_posts, wp_pages, archive_truncated = self._read_wp_archive()
            truncated = truncated or archive_truncated
        except Exception:
            # The public archive HTML remains the fallback if the official
            # read-only WordPress endpoint is unavailable.
            truncated = True
            archive_posts = []
            current = ARCHIVE_URL
            seen_pages: set[str] = set()
            while current and wp_pages < MAX_ARCHIVE_PAGES:
                canonical = current.split("#", 1)[0]
                if canonical in seen_pages:
                    truncated = True
                    break
                seen_pages.add(canonical)
                wp_pages += 1
                try:
                    body = self._fetch(canonical).decode("utf-8", errors="replace")
                except Exception:
                    truncated = True
                    break
                page_rows, next_url = self._parse_archive(body, canonical)
                if not page_rows:
                    truncated = True
                    break
                archive_posts.extend(page_rows)
                current = next_url
                if current and urlparse(current).hostname != OFFICIAL_HOST:
                    truncated = True
                    break
            if current:
                truncated = True
            for row in archive_posts:
                rows.setdefault(row["id"], row)
        else:
            for row in archive_posts:
                rows.setdefault(row["id"], row)

        # Stable page count uses the actual page count reported by WordPress
        # (or visited HTML pagination pages on fallback); RSS is a single feed.
        # e-TAULER and the municipal news archive can expose the same notice.
        # Keep one record for an exact title/date match and retain both list URLs.
        union: dict[tuple[str, str], dict[str, Any]] = {}
        for row in rows.values():
            title_key = unicodedata.normalize("NFKD", row.get("titulo", "")).encode("ascii", "ignore").decode().lower()
            key = (re.sub(r"\s+", " ", title_key).strip(), row.get("fecha_publicacion") or "")
            existing = union.get(key)
            if existing is None:
                row["fuentes_lista"] = [row.get("fuente_lista")] if row.get("fuente_lista") else []
                union[key] = row
            else:
                if row.get("fuente_lista") and row["fuente_lista"] not in existing["fuentes_lista"]:
                    existing["fuentes_lista"].append(row["fuente_lista"])
                known = {attachment.get("url") for attachment in existing.get("attachments", [])}
                existing.setdefault("attachments", []).extend(
                    attachment for attachment in row.get("attachments", []) if attachment.get("url") not in known
                )
        return BoardResult(board_url=board_url, anuncios=list(union.values()), clicks=max(0, wp_pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        source = self._fetch(PROJECTS_URL).decode("utf-8", errors="replace")
        return self._write_projects(out_jsonl, self.parse_projects(source))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
