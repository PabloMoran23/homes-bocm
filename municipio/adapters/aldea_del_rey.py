"""Aldea del Rey notices from the municipal site and Diputación e-tablón."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


MUNICIPAL_BASE = "https://www.aldeadelrey.es/"
NOTICE_CATEGORIES = (
    "https://www.aldeadelrey.es/category/anuncios/",
    "https://www.aldeadelrey.es/category/avisos-generales/",
)
ETABLON_URL = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=055"
MIRROR_URL = "https://sedescr.dipucr.es/aldea-del-rey/"
DOCUMENT_BASE = "https://sedescr.dipucr.es/contenido/general/etablon/repositorio/055/"
MAX_PAGES = 100
USER_AGENT = "homes-municipio-aldea-del-rey/1.0"
_MONTHS = {
    name.lower(): number
    for number, names in enumerate(
        ("jan enero", "feb febrero", "mar marzo", "apr abril", "may mayo", "jun junio",
         "jul julio", "aug agosto", "sep septiembre setiembre", "oct octubre", "nov noviembre",
         "dec diciembre"), 1)
    for name in names.split()
}


def _iso_date(value: str | None) -> str | None:
    """Convert only dates explicitly present in source text to ISO form."""
    if not value:
        return None
    value = " ".join(value.replace("→", " ").split())
    iso_match = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", value)
    if iso_match:
        try:
            return date(int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3))).isoformat()
        except ValueError:
            return None
    match = re.search(r"\b(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})\b", value)
    if match:
        month = _MONTHS.get(match.group(2).lower().rstrip("."))
        if month:
            try:
                return date(int(match.group(3)), month, int(match.group(1))).isoformat()
            except ValueError:
                return None
    match = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", value)
    if match:
        try:
            return date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
        except ValueError:
            return None
    return None


def _clean(value: str) -> str:
    return " ".join(value.split())


def parse_etablon_page(page: str) -> list[dict[str, Any]]:
    """Parse all rows in one rendered e-tablón page without subject filters."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for tr in soup.select("#j_id20\\:tabla_publicaciones tr.rich-table-row"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        title_link = tr.select_one("a.publicacion")
        title = _clean(title_link.get_text(" ", strip=True)) if title_link else ""
        if not title:
            continue
        onclick = title_link.get("onclick", "") if title_link else ""
        file_match = re.search(r"nombreArchivo['\"]\s*:\s*['\"]([^'\"]+)['\"]", onclick)
        filename = file_match.group(1) if file_match else None
        if filename and not re.fullmatch(r"[A-Za-z0-9._-]+", filename):
            filename = None
        seal = tr.select_one("a.sello-tiempo[onclick]")
        publication_id_match = re.search(r"['\"]idPub['\"]\s*:\s*['\"]?(\d+)", seal.get("onclick", "") if seal else "")
        document_id = filename or (publication_id_match.group(1) if publication_id_match else None)
        description = _clean(cells[1].get_text(" ", strip=True))
        origin = _clean(cells[2].get_text(" ", strip=True))
        category = _clean(cells[3].get_text(" ", strip=True))
        validity = _clean(cells[4].get_text(" ", strip=True))
        dates = re.findall(r"\d{1,2}\s+[A-Za-zÁÉÍÓÚáéíóú]+\s+\d{4}", validity)
        source_id = document_id or hashlib.sha256(
            f"{title}|{description}|{origin}|{category}|{validity}".encode("utf-8")
        ).hexdigest()[:20]
        rows.append({
            "id": f"aldea-del-rey-etablon-055-{source_id}",
            "feed_id": "dipucr-etablon",
            "fuente": "Diputación de Ciudad Real e-tablón municipal",
            "url": urljoin(DOCUMENT_BASE, filename) if filename else ETABLON_URL,
            "fuente_url": ETABLON_URL,
            "documento_id": document_id,
            "archivo": filename,
            "titulo": title,
            "descripcion": description or None,
            "procedimiento": origin or None,
            "categoria": category or None,
            "fecha_publicacion": _iso_date(dates[0]) if dates else None,
            "fecha_fin": _iso_date(dates[1]) if len(dates) > 1 else None,
        })
    return rows


def parse_municipal_archive(page: str, page_url: str) -> list[dict[str, Any]]:
    """Read every post exposed by an official municipal notice category page."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for article in soup.select("article.post"):
        heading = article.select_one("h1 a[href], h2 a[href], h3 a[href]")
        if not heading:
            continue
        title = _clean(heading.get_text(" ", strip=True))
        url = urljoin(page_url, heading.get("href", ""))
        if not title or urlparse(url).hostname not in {"www.aldeadelrey.es", "aldeadelrey.es"}:
            continue
        classes = " ".join(article.get("class", []))
        post_match = re.search(r"\bpost-(\d+)\b", classes)
        if not post_match:
            post_match = re.search(r"/(?:[^/]*-)?(\d+)/?$", urlparse(url).path)
        if not post_match:
            # Stable URL identity remains deterministic if the theme changes its classes.
            post_id = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        else:
            post_id = post_match.group(1)
        time_tag = article.select_one("time[datetime]")
        published = (time_tag.get("datetime", "")[:10] if time_tag else None)
        if published and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
            published = None
        category_links = article.select(".cat-links a, a[rel='category tag']")
        categories = list(dict.fromkeys(_clean(a.get_text(" ", strip=True)) for a in category_links if _clean(a.get_text(" ", strip=True))))
        summary = article.select_one(".entry-summary, .entry-content, .post-content")
        description = _clean(summary.get_text(" ", strip=True)) if summary else None
        attachments = []
        if summary:
            for link in summary.select("a[href]"):
                attachment = urljoin(url, link.get("href", ""))
                if urlparse(attachment).scheme in {"http", "https"}:
                    attachments.append({"titulo": _clean(link.get_text(" ", strip=True)) or None, "url": attachment})
        records.append({
            "id": f"aldea-del-rey-web-{post_id}",
            "feed_id": "municipal-web-archive",
            "fuente": "web municipal",
            "url": url,
            "fuente_url": page_url,
            "titulo": title,
            "fecha_publicacion": published,
            "categoria": ", ".join(categories) or None,
            "descripcion": description,
            "adjuntos": attachments,
        })
    return records


def parse_dipu_mirror(page: str) -> list[dict[str, Any]]:
    """Parse the all-publications expansion of the Diputación municipal mirror."""
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for heading in soup.select("h3"):
        link = heading.select_one("a[href]")
        if not link:
            continue
        target = urljoin(MIRROR_URL, link.get("href", ""))
        if urlparse(target).hostname != "sedescr.dipucr.es":
            continue
        title = _clean(link.get_text(" ", strip=True))
        if not title:
            continue
        published_text = heading.find_next_sibling("p")
        description_node = published_text.find_next_sibling("p") if published_text else None
        document_id_match = re.search(r"/(\d+)\.pdf(?:$|[?#])", target)
        records.append({
            "id": f"aldea-del-rey-etablon-mirror-{document_id_match.group(1) if document_id_match else hashlib.sha256(target.encode()).hexdigest()[:20]}",
            "feed_id": "dipucr-municipal-mirror",
            "fuente": "Diputación de Ciudad Real, espejo municipal",
            "url": target,
            "fuente_url": MIRROR_URL,
            "documento_id": document_id_match.group(1) if document_id_match else None,
            "titulo": title,
            "fecha_publicacion": _iso_date(published_text.get_text(" ", strip=True) if published_text else None),
            "descripcion": _clean(description_node.get_text(" ", strip=True)) if description_node else None,
            "categoria": None,
            "procedimiento": None,
        })
    return records


def enrich_municipal_post(row: dict[str, Any], page: str) -> dict[str, Any]:
    """Add full post text and attachments when the municipal post exposes them."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".post-content, .entry-content, .elementor-widget-theme-post-content")
    if not content:
        return row
    description = _clean(content.get_text(" ", strip=True))
    if description:
        row["descripcion"] = description
    links = []
    for link in content.select("a[href]"):
        target = urljoin(row["url"], link.get("href", ""))
        if urlparse(target).scheme in {"http", "https"} and urlparse(target).hostname in {"www.aldeadelrey.es", "aldeadelrey.es"}:
            links.append({"titulo": _clean(link.get_text(" ", strip=True)) or None, "url": target})
    row["adjuntos"] = list({item["url"]: item for item in links}.values())
    return row


def _next_page(page: str, current_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    link = soup.select_one("a.next.page-numbers[href], a[rel='next'][href], .nav-links a.next[href]")
    if not link:
        return None
    target = urljoin(current_url, link.get("href", ""))
    if urlparse(target).hostname not in {"www.aldeadelrey.es", "aldeadelrey.es"}:
        return None
    return target


def _rows_signature(rows: list[dict[str, Any]]) -> tuple[str, ...]:
    return tuple(row["id"] for row in rows)


class AldeaDelReyAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the complete current and archived municipal notice sources."""

    def __init__(self, slug: str, config=None, base_url=""):
        super().__init__(slug, config, base_url or MUNICIPAL_BASE)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})

    def _get(self, url: str) -> requests.Response:
        host = urlparse(url).hostname
        response = self.session.get(url, timeout=30, **({"verify": False} if host == "sedescr.dipucr.es" else {}))
        response.raise_for_status()
        if urlparse(response.url).hostname not in {
            "www.aldeadelrey.es", "aldeadelrey.es", "etablon.dipucr.es", "sedescr.dipucr.es"
        }:
            raise ValueError(f"Unexpected source redirect: {response.url}")
        return response

    def _dipu_mirror(self) -> tuple[list[dict[str, Any]], int, bool]:
        landing = self._get(MIRROR_URL)
        soup = BeautifulSoup(landing.text, "html.parser")
        container = soup.select_one("#tablon-contenedor[data-entidad]")
        if not container:
            raise ValueError("Diputación mirror publication container missing")
        entity = container.get("data-entidad", "")
        if entity != "055":
            raise ValueError(f"Unexpected mirror entity: {entity}")
        ajax_url = "https://sedescr.dipucr.es/wp-admin/admin-ajax.php"
        response = self.session.post(
            ajax_url,
            data={"action": "recupera_tablon_ajax", "entidad": entity, "pagina": "0", "mostrar_todo": "1"},
            timeout=30,
            verify=False,
            headers={"Referer": MIRROR_URL},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != "sedescr.dipucr.es":
            raise ValueError(f"Unexpected mirror AJAX redirect: {response.url}")
        rows = parse_dipu_mirror(response.text)
        if not rows:
            raise ValueError("Diputación mirror did not expose publication records")
        return rows, 2, False

    def _municipal_archives(self) -> tuple[list[dict[str, Any]], int, bool]:
        rows: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        for start_url in NOTICE_CATEGORIES:
            url = start_url
            seen: set[str] = set()
            while url:
                if url in seen or pages_visited >= MAX_PAGES:
                    truncated = True
                    break
                seen.add(url)
                try:
                    response = self._get(url)
                except Exception:  # noqa: BLE001 - keep records already read from this source
                    truncated = True
                    break
                pages_visited += 1
                parsed = parse_municipal_archive(response.text, response.url)
                for row in parsed:
                    rows.setdefault(row["id"], row)
                next_url = _next_page(response.text, response.url)
                if next_url and _rows_signature(parsed) == ():
                    truncated = True
                    break
                url = next_url
        # Archive cards can omit the attached notices. Read each linked official
        # post so its full description and published attachments are retained.
        for key, row in list(rows.items()):
            if pages_visited >= MAX_PAGES:
                truncated = True
                break
            try:
                response = self._get(row["url"])
            except Exception:  # noqa: BLE001 - keep archive-list record without post details
                truncated = True
                continue
            pages_visited += 1
            if not parse_municipal_archive(response.text, response.url):
                rows[key] = enrich_municipal_post(row, response.text)
            else:
                truncated = True
        return list(rows.values()), pages_visited, truncated

    @staticmethod
    def _form_data(soup: BeautifulSoup) -> tuple[str, dict[str, str]]:
        form = soup.select_one("form#j_id20") or soup.find("form")
        if not form:
            raise ValueError("e-tablón form missing")
        data = {field.get("name"): field.get("value", "") for field in form.select("input[name]")}
        view_state = form.select_one("input[name='javax.faces.ViewState']")
        if not view_state:
            raise ValueError("e-tablón ViewState missing")
        return form.get("action", ""), data

    def _etablon(self) -> tuple[list[dict[str, Any]], int, bool]:
        rows: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        initial = self._get(ETABLON_URL)
        pages_visited += 1
        for item in parse_etablon_page(initial.text):
            rows.setdefault(item["id"], item)

        # The e-tablón separates its current board from its public archive.
        soup = BeautifulSoup(initial.text, "html.parser")
        form_action, data = self._form_data(soup)
        if not soup.select_one("a.enlace_historico[onclick]"):
            return list(rows.values()), pages_visited, True
        data["j_id20:j_id47"] = "j_id20:j_id47"
        history_url = urljoin(initial.url, form_action)
        try:
            response = self.session.post(history_url, data=data, timeout=30, headers={"Referer": initial.url})
            response.raise_for_status()
            if urlparse(response.url).hostname != "etablon.dipucr.es":
                raise ValueError(f"Unexpected e-tablón history redirect: {response.url}")
        except Exception:  # noqa: BLE001 - preserve the current-list records
            return list(rows.values()), pages_visited, True
        pages_visited += 1
        current_html = response.text
        seen_signatures: set[tuple[str, ...]] = set()
        page_number = 1
        while True:
            page_rows = parse_etablon_page(current_html)
            signature = _rows_signature(page_rows)
            if not page_rows or signature in seen_signatures:
                truncated = True
                break
            seen_signatures.add(signature)
            for item in page_rows:
                rows.setdefault(item["id"], item)
            archive_soup = BeautifulSoup(current_html, "html.parser")
            page_numbers = [int(value) for value in re.findall(
                r"['\"]page['\"]\s*:\s*['\"](\d+)['\"]",
                str(archive_soup.select_one("#j_id20\\:scroll_table") or ""),
            )]
            max_page = max(page_numbers, default=page_number)
            if page_number >= max_page:
                break
            if pages_visited >= MAX_PAGES:
                truncated = True
                break
            page_number += 1
            action, page_data = self._form_data(archive_soup)
            page_data["j_id20:scroll"] = str(page_number)
            page_data["ajaxSingle"] = "j_id20:scroll"
            action_url = urljoin(response.url, action)
            try:
                response = self.session.post(
                    action_url,
                    data=page_data,
                    timeout=30,
                    headers={"Referer": ETABLON_URL, "Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"},
                )
                response.raise_for_status()
                if urlparse(response.url).hostname != "etablon.dipucr.es":
                    raise ValueError(f"Unexpected e-tablón page redirect: {response.url}")
            except Exception:  # noqa: BLE001 - retain rows from earlier pages
                truncated = True
                break
            pages_visited += 1
            current_html = response.text
        return list(rows.values()), pages_visited, truncated

    def read_anuncios(self, board_url: str):
        from municipio.gestiona_board import BoardResult

        collected: dict[str, dict[str, Any]] = {}
        pages = 0
        failures = []
        source_counts = {}
        for reader in (self._etablon, self._dipu_mirror, self._municipal_archives):
            try:
                rows, visited, source_truncated = reader()
                pages += visited
                source_counts[reader.__name__] = {"rows": len(rows), "pages": visited}
                for row in rows:
                    collected.setdefault(row["id"], row)
                if source_truncated:
                    failures.append("source reached a page limit or did not finish")
            except Exception as exc:  # retain data from every source that did respond
                failures.append(f"{type(exc).__name__}: {exc}")
        # A notice may have both a municipal web post and an e-tablón record.
        # Collapse exact title matches across feeds while retaining all useful
        # source and attachment links from both representations.
        by_title: dict[str, list[dict[str, Any]]] = {}
        for row in collected.values():
            title_key = " ".join(unicodedata.normalize("NFKD", row.get("titulo", "")).casefold().encode("ascii", "ignore").decode("ascii").split())
            group = by_title.setdefault(title_key, [])
            prior = next((candidate for candidate in group if candidate.get("feed_id") != row.get("feed_id")), None)
            if prior is None:
                group.append(dict(row))
                continue
            for field in ("descripcion", "procedimiento", "categoria", "fecha_publicacion", "fecha_fin"):
                if not prior.get(field) and row.get(field):
                    prior[field] = row[field]
            all_urls = list(prior.get("fuentes_url", [])) + [prior.get("fuente_url"), row.get("fuente_url")]
            prior["fuentes_url"] = list(dict.fromkeys(url for url in all_urls if url))
            attachments = list(prior.get("adjuntos", []))
            if row.get("url", "").lower().endswith((".pdf", ".doc", ".docx", ".odt")):
                attachments.append({"titulo": row.get("titulo"), "url": row["url"]})
            attachments.extend(row.get("adjuntos", []))
            prior["adjuntos"] = list({a["url"]: a for a in attachments if a.get("url")}.values())
        notices = [notice for group in by_title.values() for notice in group]
        result = BoardResult(
            board_url=board_url or ETABLON_URL,
            anuncios=notices,
            clicks=max(pages - 1, 0),
            truncated=bool(failures),
        )
        # Runner's BoardResult has only the shared four fields; retain richer
        # crawl evidence for an optional local diagnostic without changing it.
        self.last_capture = {"pages_visited": pages, "feeds": source_counts, "source_urls": [ETABLON_URL, MIRROR_URL, *NOTICE_CATEGORIES], "gaps": failures}
        return result

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning feed; official notice-board posts are captured as notices, but no authoritative planning inventory was found."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register."}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
