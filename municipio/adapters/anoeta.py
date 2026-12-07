"""Anoeta municipal notices and official urban planning inventory."""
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
from municipio.gestiona_board import BoardResult

BASE = "https://www.anoeta.eus"
ARCHIVE = f"{BASE}/es/seccion/tablon-de-anuncios"
BOARD_HUB = f"{BASE}/es/pagina/tablon-de-anuncios-1"
GIPUZKOA_SEAT = "https://erakunde.egoitza.gipuzkoa.eus/?De=01015"
URBANISMO = f"{BASE}/es/pagina/urbanismo"
UA = "Mozilla/5.0 (compatible; homes-municipio-anoeta/1.0)"
DATE_RE = re.compile(r"(?<!\d)(\d{1,2})[./·-](\d{1,2})[./·-](\d{4})(?!\d)")
ISO_RE = re.compile(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)")
YMD_RE = re.compile(r"(?<!\d)(\d{4})[./·-](\d{1,2})[./·-](\d{1,2})(?!\d)")
SPANISH_MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
                  "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _date(value: str) -> str | None:
    value = _clean(value)
    match = ISO_RE.search(value)
    if match:
        try:
            return date.fromisoformat(match.group(1)).isoformat()
        except ValueError:
            return None
    match = YMD_RE.search(value)
    if match:
        try:
            return date(int(match.group(1)), int(match.group(2)), int(match.group(3))).isoformat()
        except ValueError:
            return None
    match = DATE_RE.search(value)
    if match:
        try:
            return date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
        except ValueError:
            return None
    spanish = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", value, re.I)
    if spanish:
        month = SPANISH_MONTHS.get(spanish.group(2).lower())
        try:
            return date(int(spanish.group(3)), month, int(spanish.group(1))).isoformat() if month else None
        except ValueError:
            return None
    return None


def _stable_id(source: str, url: str) -> str:
    canonical = url.split("#", 1)[0]
    return f"anoeta-{source}-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(query="", fragment="").geturl()


def _page_key(url: str) -> str:
    return urlparse(url)._replace(fragment="").geturl()


def _in_main(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and parsed.hostname in {"www.anoeta.eus", "anoeta.eus"}


def _page_links(markup: str, page_url: str) -> list[tuple[str, str]]:
    soup = BeautifulSoup(markup, "html.parser")
    results = []
    for heading in soup.select(".page-block h3 a[href], h3 a[href]"):
        title = _clean(heading.get_text(" ", strip=True))
        target = urljoin(page_url, heading.get("href", ""))
        if title and _in_main(target):
            results.append((title, target))
    # The current archive uses h3 cards. Keep an all-page fallback for CMS
    # template changes, but only within the central content container.
    if not results:
        content = soup.select_one(".page-block") or soup.select_one("main")
        if content:
            for heading in content.select("h2 a[href], h3 a[href], h4 a[href]"):
                title = _clean(heading.get_text(" ", strip=True))
                target = urljoin(page_url, heading.get("href", ""))
                if title and _in_main(target):
                    results.append((title, target))
    return list(dict.fromkeys(results))


def parse_notice_page(markup: str, url: str, title_hint: str = "") -> dict:
    soup = BeautifulSoup(markup, "html.parser")
    heading = soup.select_one(".page-block h1, main h1, h1")
    title = _clean(heading.get_text(" ", strip=True)) if heading else title_hint
    if not title:
        raise ValueError(f"notice page has no title: {url}")
    main = soup.select_one(".post-block .post-content") or soup.select_one(".post-block") or soup.select_one(".main-block .post-content") or soup.select_one(".main-block") or soup.select_one(".page-block .page-content") or soup.select_one(".page-block") or soup.select_one("main")
    if main is None:
        raise ValueError(f"notice page has no content container: {url}")
    description = _clean(main.get_text(" ", strip=True))
    attachments = []
    for anchor in main.select("a[href]"):
        target = urljoin(url, anchor["href"])
        if _in_main(target) and ("/files/" in urlparse(target).path or urlparse(target).path.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".xlsx", ".zip"))):
            attachments.append({"titulo": _clean(anchor.get_text(" ", strip=True)) or title, "url": target})
    dates: list[str] = []
    for meta in soup.select('meta[property="article:published_time"], meta[name="datePublished"], time[datetime], .fecha, .date'):
        value = meta.get("content") or meta.get("datetime") or meta.get_text(" ", strip=True)
        parsed = _date(value)
        if parsed:
            dates.append(parsed)
    row = {
        "id": _stable_id("notice", _canonical(url)),
        "fuente": "web_municipal_anoeta",
        "sede": "www.anoeta.eus",
        "url": _canonical(url),
        "titulo": title,
        "descripcion": description,
        "adjuntos": list({item["url"]: item for item in attachments}.values()),
    }
    if dates:
        row["fecha_publicacion"] = dates[0]
    return row


def parse_archive(markup: str, page_url: str) -> tuple[list[tuple[str, str]], list[str]]:
    soup = BeautifulSoup(markup, "html.parser")
    rows = _page_links(markup, page_url)
    next_pages = []
    for anchor in soup.select('a[href*="page="]'):
        href = urljoin(page_url, anchor["href"])
        if urlparse(href).hostname == "www.anoeta.eus" and "/es/seccion/tablon-de-anuncios" in urlparse(href).path:
            if _clean(anchor.get_text(" ", strip=True)) in {"›", "Siguiente", "Next", "Hurrengoa"}:
                next_pages.append(href)
    return rows, next_pages


def parse_gipuzkoa_exposure(markup: str, page_url: str) -> list[dict]:
    """Parse the public, active-only exposure board when the seat has rows."""
    soup = BeautifulSoup(markup, "html.parser")
    title = _clean((soup.select_one(".contenidoExpediente h1") or soup.select_one("h1") or soup).get_text(" ", strip=True))
    if "caducada" in title.lower() or "sesión caducada" in soup.get_text(" ", strip=True).lower():
        raise ValueError("Gipuzkoa public exposure board returned an expired session")
    container = soup.select_one(".contenidoExpediente")
    if container is None:
        raise ValueError("Gipuzkoa exposure board structure not recognized")
    if re.search(r"no se han encontrado expedientes|ez da espedienterik aurkitu", container.get_text(" ", strip=True), re.I):
        return []
    rows = []
    for node in container.select("tr, .expediente, .filaExpediente"):
        text = _clean(node.get_text(" ", strip=True))
        anchors = node.select("a[href]")
        if not text or not anchors:
            continue
        link = urljoin(page_url, anchors[0]["href"])
        record = {
            "id": _stable_id("gipuzkoa-exposure", link),
            "fuente": "sede_gipuzkoa_anoeta",
            "sede": "erakunde.egoitza.gipuzkoa.eus",
            "url": link,
            "titulo": _clean(anchors[0].get_text(" ", strip=True)) or text,
            "descripcion": text,
            "adjuntos": [{"titulo": _clean(a.get_text(" ", strip=True)), "url": urljoin(page_url, a["href"])} for a in anchors],
        }
        published = _date(text)
        if published:
            record["fecha_publicacion"] = published
        rows.append(record)
    if not rows and "Los expedientes que se muestran en esta relación" not in container.get_text(" ", strip=True):
        raise ValueError("Gipuzkoa exposure board changed; unable to establish completeness")
    return rows


class AnoetaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": UA})

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=35)
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"www.anoeta.eus", "anoeta.eus", "erakunde.egoitza.gipuzkoa.eus", "udal.egoitza.gipuzkoa.eus"}:
            raise ValueError(f"unexpected redirect from official source: {url}")
        response.encoding = response.apparent_encoding or response.encoding
        evidence_dir = self.config.get("evidence_dir")
        if evidence_dir:
            path = Path(evidence_dir)
            path.mkdir(parents=True, exist_ok=True)
            key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
            (path / f"{key}.html").write_text(response.text, encoding="utf-8")
            index_path = path / "sources.jsonl"
            with index_path.open("a", encoding="utf-8") as evidence:
                evidence.write(json.dumps({"url": url, "final_url": response.url, "status": response.status_code,
                                           "content_type": response.headers.get("Content-Type"), "file": f"{key}.html"},
                                          ensure_ascii=False) + "\n")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        by_url: dict[str, dict] = {}
        visited: set[str] = set()
        pending = [ARCHIVE]
        truncated = False
        # Follow the full archive's own next-page links. A seen-page set guards
        # malformed pagination while preserving all successfully parsed pages.
        while pending:
            page_url = _page_key(pending.pop(0))
            if page_url in visited:
                truncated = True
                continue
            visited.add(page_url)
            try:
                markup = self._get(page_url)
                links, next_pages = parse_archive(markup, page_url)
                if not links:
                    raise ValueError(f"municipal notices archive has no notice cards: {page_url}")
            except Exception:
                truncated = True
                break
            for next_url in next_pages:
                if _page_key(next_url) not in visited and len(visited) + len(pending) < 30:
                    pending.append(next_url)
                elif len(visited) + len(pending) >= 30:
                    truncated = True
            for title, detail_url in links:
                key = _canonical(detail_url)
                if key in by_url:
                    continue
                try:
                    row = parse_notice_page(self._get(detail_url), detail_url, title)
                    by_url[key] = row
                except Exception:
                    truncated = True
        # The hub links dedicated notice lists, which include historic bando
        # years and notices absent from the archive cards. Traverse these pages
        # as well as direct documents, without topic or date filters.
        try:
            categories = [BOARD_HUB]
            seen_categories: set[str] = set()
            while categories:
                category_url = _page_key(categories.pop(0))
                if category_url in seen_categories:
                    continue
                seen_categories.add(category_url)
                category_html = self._get(category_url)
                category_soup = BeautifulSoup(category_html, "html.parser")
                container = category_soup.select_one(".page-block .page-content") or category_soup.select_one(".page-block") or category_soup.select_one(".main-block")
                if container is None:
                    raise ValueError(f"municipal notices list structure not recognized: {category_url}")
                page_title_node = category_soup.select_one(".page-block h1, .main-block h1, h1")
                page_title = _clean(page_title_node.get_text(" ", strip=True)) if page_title_node else _clean(category_soup.title.get_text(" ", strip=True).split("|", 1)[0]) if category_soup.title else ""
                page_attachments = []
                for a in container.select("a[href]"):
                    target = urljoin(category_url, a["href"])
                    label = _clean(a.get_text(" ", strip=True))
                    parsed = urlparse(target)
                    if not label or not _in_main(target):
                        continue
                    if "/files/" in parsed.path or "/documents/" in parsed.path or parsed.path.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".xlsx", ".zip")):
                        page_attachments.append({"titulo": label, "url": target})
                        if category_url == BOARD_HUB:
                            key = _canonical(target)
                            by_url.setdefault(key, {"id": _stable_id("notice", key), "fuente": "web_municipal_anoeta",
                                                    "sede": "www.anoeta.eus", "url": key, "titulo": label,
                                                    "descripcion": label, "categoria": "Tablón de anuncios",
                                                    "adjuntos": [{"titulo": label, "url": target}]})
                        # The annual bando indexes enumerate each publication
                        # separately; retain that native item-level structure.
                        if re.search(r"bandos?-\d{4}", parsed.path, re.I) or re.search(r"bandos?-\d{4}", urlparse(category_url).path, re.I):
                            key = _canonical(target)
                            row = {"id": _stable_id("notice", key), "fuente": "web_municipal_anoeta", "sede": "www.anoeta.eus",
                                   "url": key, "titulo": label, "descripcion": label,
                                   "adjuntos": [{"titulo": label, "url": target}]}
                            published = _date(label + " " + _clean(a.parent.get_text(" ", strip=True)))
                            if published:
                                row["fecha_publicacion"] = published
                            if re.search(r"bandos?-\d{4}", urlparse(category_url).path, re.I):
                                row["categoria"] = "Bandos municipales"
                            by_url.setdefault(key, row)
                    elif parsed.path.startswith("/es/pagina/"):
                        categories.append(target)
                    elif parsed.path.startswith("/es/") and "/seccion/" not in parsed.path and target != category_url:
                        key = _canonical(target)
                        if key not in by_url:
                            try:
                                by_url[key] = parse_notice_page(self._get(target), target, label)
                            except Exception:
                                # Preserve the official listing's title and
                                # destination while exposing the unavailable
                                # detail page as an explicit coverage gap.
                                truncated = True
                                by_url[key] = {"id": _stable_id("notice", key), "fuente": "web_municipal_anoeta",
                                               "sede": "www.anoeta.eus", "url": key, "titulo": label,
                                               "adjuntos": []}
                # Dedicated notice landing pages such as Huertas publish one
                # application/award packet; keep it as one notice with its
                # full official attachment list instead of dropping those files.
                if category_url != BOARD_HUB and page_attachments and not re.search(r"bandos?-\d{4}", urlparse(category_url).path, re.I):
                    key = _canonical(category_url)
                    if key not in by_url:
                        by_url[key] = {"id": _stable_id("notice", key), "fuente": "web_municipal_anoeta", "sede": "www.anoeta.eus",
                                       "url": key, "titulo": page_title or "Publicación municipal", "descripcion": _clean(container.get_text(" ", strip=True)),
                                       "categoria": page_title or None,
                                       "adjuntos": list({a["url"]: a for a in page_attachments}.values())}
        except Exception:
            truncated = True
        # Dedicated Gipuzkoa municipal seat mirror. Its tablonPublico is an
        # active-exposure list, separate from the municipality's long archive.
        try:
            self._get("https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/home.do?De=CA010")
            mirror_html = self._get(GIPUZKOA_SEAT)
            for row in parse_gipuzkoa_exposure(mirror_html, GIPUZKOA_SEAT):
                by_url.setdefault(row["url"], row)
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_url.values()), clicks=max(0, len(visited) - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        markup = self._get(URBANISMO)
        soup = BeautifulSoup(markup, "html.parser")
        container = soup.select_one(".page-block")
        if container is None or "PLAN GENERAL DE ORDENACIÓN URBANA DE ANOETA" not in container.get_text(" ", strip=True).upper():
            raise ValueError("official Urbanismo page no longer exposes the verified PGOU inventory")
        rows = []
        for anchor in container.select("a[href]"):
            title = _clean(anchor.get_text(" ", strip=True))
            target = urljoin(URBANISMO, anchor["href"])
            if not title or not _in_main(target):
                continue
            if title.lower() not in {"texto refundido", "plan especial del ámbito a1 centro"}:
                continue
            rows.append({
                "id": _stable_id("proyecto", target), "municipio": "Anoeta", "codigo_ine": "20010",
                "titulo": title, "tipo": "planeamiento_urbanistico", "url": _canonical(target),
                "inventory_url": URBANISMO, "source": "ayuntamiento", "origen": "inventario_planeamiento",
                "publication_ready": False, "geometry_status": "unavailable",
            })
        if not rows:
            raise ValueError("no named planning instruments found in official Urbanismo page")
        return {**self._write(Path(out_jsonl), rows), "publication_ready": False, "coverage": "official_current_plan_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
