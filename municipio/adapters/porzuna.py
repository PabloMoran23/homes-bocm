"""Official Porzuna notices plus its published municipal planning instrument."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://porzuna.sedelectronica.es/board/"
ARCHIVE_URL = "https://porzuna.es/tablon-de-anuncios/"
PLANNING_URL = "https://porzuna.es/servicios-porzuna/obras-y-urbanismo/"
POM_URL = "https://porzuna.sedelectronica.es/transparency/206263be-ea20-4d52-859b-847e69108f9e/"
MAX_ARCHIVE_PAGES = 200
MAX_POSTS = 2000


def _stable(prefix: str, value: str) -> str:
    return prefix + hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def _jsonld_dates(soup: BeautifulSoup) -> tuple[str | None, str | None]:
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or script.get_text())
        except (TypeError, json.JSONDecodeError):
            continue
        graph = data.get("@graph", []) if isinstance(data, dict) else []
        for item in graph:
            published = item.get("datePublished")
            modified = item.get("dateModified")
            if published:
                try:
                    return date.fromisoformat(published[:10]).isoformat(), (
                        date.fromisoformat(modified[:10]).isoformat() if modified else None
                    )
                except ValueError:
                    return None, None
    return None, None


def parse_archive_page(source_url: str, body: str) -> tuple[list[dict], str | None]:
    """Return all post links on a municipal archive page and its next page."""
    soup = BeautifulSoup(body, "html.parser")
    posts: dict[str, dict] = {}
    for article in soup.select("article"):
        for link in article.select("a[href]"):
            url = urljoin(source_url, link.get("href", "")).split("#", 1)[0]
            parsed = urlparse(url)
            if parsed.hostname != "porzuna.es" or not parsed.path.startswith("/tablon-de-anuncios/"):
                continue
            if re.fullmatch(r"/tablon-de-anuncios/(?:page/\d+/)?", parsed.path):
                continue
            title = link.get_text(" ", strip=True)
            if title:
                posts.setdefault(url, {"url": url, "titulo": title})
    next_url = None
    for link in soup.select('a[href]'):
        url = urljoin(source_url, link.get("href", "")).split("#", 1)[0]
        path = urlparse(url).path
        if re.fullmatch(r"/tablon-de-anuncios/page/\d+/?", path) and (
            "siguiente" in link.get_text(" ", strip=True).lower()
            or link.get("rel") == ["next"]
        ):
            next_url = url
            break
    if not next_url:
        for link in soup.select('a[href]'):
            if "siguiente" in link.get_text(" ", strip=True).lower():
                candidate = urljoin(source_url, link.get("href", "")).split("#", 1)[0]
                if urlparse(candidate).hostname == "porzuna.es":
                    next_url = candidate
                    break
    return list(posts.values()), next_url


def parse_archive_post(url: str, body: str, listing_title: str = "") -> dict:
    soup = BeautifulSoup(body, "html.parser")
    root = soup.select_one(".elementor-location-single")
    if root is None:
        raise ValueError(f"Post municipal sin contenido reconocible: {url}")
    title_node = root.select_one("h1, h2")
    title = title_node.get_text(" ", strip=True) if title_node else listing_title
    if not title:
        raise ValueError(f"Post municipal sin título: {url}")
    date_published, date_modified = _jsonld_dates(soup)
    descriptions = []
    for node in root.select(".elementor-widget-text-editor"):
        value = node.get_text(" ", strip=True)
        if value and value != title and value not in descriptions:
            descriptions.append(value)
    attachments: dict[str, dict] = {}
    for link in root.select("a[href]"):
        href = urljoin(url, link.get("href", "")).split("#", 1)[0]
        parsed = urlparse(href)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"porzuna.es", "porzuna.sedelectronica.es"}:
            continue
        path = parsed.path.lower()
        if path.endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".zip")):
            attachments.setdefault(href, {"titulo": link.get_text(" ", strip=True), "url": href})
    root_classes = " ".join(root.get("class", []))
    category = next((part.removeprefix("categorias-") for part in root_classes.split() if part.startswith("categorias-")), None)
    return {
        "id": _stable("porzuna-web-", url),
        "fuente": "web_municipal",
        "fuente_id": urlparse(url).hostname,
        "url": url,
        "titulo": title,
        "fecha_publicacion": date_published,
        "fecha_modificacion": date_modified,
        "fecha_fin": None,
        "expediente": None,
        "categoria": category,
        "descripcion": "\n".join(descriptions),
        "procedimiento": None,
        "adjuntos": list(attachments.values()),
    }


class PorzunaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://porzuna.sedelectronica.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-porzuna/1.0")})

    def _fetch(self, url: str) -> str:
        response = self.session.get(url, timeout=40)
        response.raise_for_status()
        if len(response.content) > 5_000_000:
            raise ValueError(f"Respuesta oficial superior a 5 MB: {url}")
        return response.text

    def _save_evidence(self, name: str, body: str) -> None:
        evidence = self.config.get("evidence_dir")
        if not evidence:
            return
        directory = Path(evidence) / "porzuna-source"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / name).write_text(body, encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union of the Gestiona board and every page/post in the municipal archive."""
        result = read_board(board_url, delay_s=0.1)
        rows: dict[str, dict] = {
            row["id"]: {**row, "fuente_origen": row.get("fuente", "gestiona")}
            for row in result.anuncios
        }
        visited: set[str] = set()
        post_links: dict[str, dict] = {}
        current: str | None = self.config.get("archive_url", ARCHIVE_URL)
        archive_pages = 0
        truncated = result.truncated
        while current:
            if current in visited or archive_pages >= MAX_ARCHIVE_PAGES:
                truncated = True
                break
            visited.add(current)
            archive_pages += 1
            try:
                body = self._fetch(current)
                self._save_evidence(f"archive-page-{archive_pages:03}.html", body)
                links, following = parse_archive_page(current, body)
            except Exception:
                truncated = True
                break
            for post in links:
                post_links.setdefault(post["url"], post)
            current = following
        if len(post_links) > MAX_POSTS:
            truncated = True
        for index, post in enumerate(list(post_links.values())[:MAX_POSTS], start=1):
            try:
                body = self._fetch(post["url"])
                self._save_evidence(f"post-{hashlib.sha256(post['url'].encode()).hexdigest()[:20]}.html", body)
                row = parse_archive_post(post["url"], body, post["titulo"])
            except Exception:
                truncated = True
                continue
            row["fuente_origen"] = row.get("fuente", "web_municipal")
            rows.setdefault(row["id"], row)
        # Merge a notice mirrored by both official surfaces while retaining the
        # separate source URLs in its raw record. Repeated titles within one
        # source remain separate rows.
        by_attachment: dict[str, dict] = {}
        by_title_date: dict[tuple[str, str], dict] = {}
        deduped: list[dict] = []
        for row in rows.values():
            attachment_urls = {a.get("url") for a in row.get("adjuntos", []) if a.get("url")}
            duplicate = next(
                (by_attachment[u] for u in attachment_urls if u in by_attachment
                 and by_attachment[u].get("fuente_origen") != row.get("fuente_origen")),
                None,
            )
            title_date = (
                re.sub(r"\W+", " ", str(row.get("titulo", "")).casefold()).strip(),
                str(row.get("fecha_publicacion") or ""),
            )
            candidate = by_title_date.get(title_date) if title_date[0] and title_date[1] else None
            if candidate and candidate.get("fuente_origen") != row.get("fuente_origen"):
                duplicate = duplicate or candidate
            if duplicate is not None:
                duplicate.setdefault("fuentes_relacionadas", []).append(row.get("url"))
                continue
            deduped.append(row)
            if title_date[0] and title_date[1]:
                by_title_date[title_date] = row
            for attachment_url in attachment_urls:
                by_attachment.setdefault(attachment_url, row)
        return BoardResult(
            board_url=board_url,
            anuncios=deduped,
            clicks=result.clicks + archive_pages,
            truncated=truncated,
        )

    def _write(self, path: Path, rows: list[dict]) -> dict:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        """Expose the official POM documentation as the verified planning record."""
        municipal_page = self._fetch(self.config.get("planning_url", PLANNING_URL))
        muni_soup = BeautifulSoup(municipal_page, "html.parser")
        source = self.config.get("pom_url", POM_URL)
        if not any(urlparse(urljoin(self.config.get("planning_url", PLANNING_URL), a.get("href", ""))).path.startswith("/transparency/") for a in muni_soup.select("a[href]")):
            raise ValueError("La página municipal ya no enlaza al portal de transparencia")
        page = self._fetch(source)
        soup = BeautifulSoup(page, "html.parser")
        text = soup.get_text(" ", strip=True)
        if "PLAN DE ORDENACIÓN MUNICIPAL" not in text.upper():
            raise ValueError("El portal municipal de transparencia ya no acredita el POM")
        docs = []
        for link in soup.select('a[href*="/preview-document/"]'):
            href = urljoin(source, link.get("href", ""))
            title = link.get_text(" ", strip=True)
            if title:
                docs.append({"titulo": title, "url": href})
        if len(docs) < 2:
            raise ValueError("La página de transparencia no expone documentos del POM")
        row = {
            "id": "porzuna-pom-2018",
            "municipio": "Porzuna",
            "codigo_ine": "13065",
            "titulo": "Plan de Ordenación Municipal de Porzuna (POM 2018)",
            "tipo": "planeamiento_urbanistico",
            "fase": "aprobación definitiva",
            "fecha": None,
            "fecha_publicacion": "2018-10-03",
            "fecha_aprob": "2018-04-17",
            "url": source,
            "url_documento": docs[0]["url"],
            "documentos": docs,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal_vigente",
            "descripcion": "POM aprobado definitivamente; normativa publicada en el BOP de Ciudad Real el 3 de octubre de 2018. Sin geometría de expediente verificada.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se dispone de geometría georreferenciada del instrumento en la página municipal.",
        }
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
