"""Public notice board reader for the Irura municipal website."""
from __future__ import annotations

import hashlib
import re
from collections import OrderedDict
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://www.irura.eus/es/iragarki-taula"
BOARD_EU_URL = "https://www.irura.eus/eu/iragarki-taula"
EMPLOYMENT_URL = "https://udal.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/046?idioma=es"
MAX_PAGES = 100
_DATE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b")


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _dates_as_iso(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        value = _iso_date(match.group(0))
        return value or match.group(0)
    return _DATE.sub(replace, text)


def parse_board_page(page: str, page_url: str = BOARD_URL) -> tuple[list[dict], list[str]]:
    """Parse all notice sections and any visible next-page links."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one("#content") or soup
    notices: list[dict] = []
    headings = content.select("h1")
    for heading in headings:
        title = heading.get_text(" ", strip=True)
        if not title:
            continue
        attachments: list[dict[str, str]] = []
        categories: list[str] = []
        # Liferay renders each notice as an h1 followed by its list of linked
        # documents. Stop at the next h1 so each item remains independent.
        section_nodes = []
        for sibling in heading.next_siblings:
            if getattr(sibling, "name", None) == "h1":
                break
            section_nodes.append(sibling)
            for anchor in getattr(sibling, "select", lambda *_: [])("a[href]"):
                href = urljoin(page_url, anchor["href"])
                if "/documents/" in urlparse(href).path:
                    label = anchor.get_text(" ", strip=True)
                    attachment = {"titulo": label, "url": href}
                    if attachment not in attachments:
                        attachments.append(attachment)
                    if label and label not in categories:
                        categories.append(label)
        # Skip the page title if it is rendered as h1 but has no notice links;
        # genuine notice records without attachments are retained when their
        # section explicitly contains text or dates.
        section_text = " ".join(node.get_text(" ", strip=True) if hasattr(node, "get_text") else str(node).strip() for node in section_nodes).strip()
        if not attachments and section_text == title:
            continue
        dates = [_iso_date(section_text)]
        dates = [value for value in dates if value]
        identity = "|".join(sorted(a["url"].split("?", 1)[0] for a in attachments)) or title.casefold()
        stable_id = "irura-aviso-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        notices.append({
            "id": stable_id,
            "fuente": "irura.eus",
            "sede": "www.irura.eus",
            "url": page_url,
            "titulo": title,
            "fecha_publicacion": dates[0] if dates else None,
            "fecha_fin": None,
            "expediente": None,
            "categoria": "; ".join(categories) if categories else None,
            "descripcion": None,
            "procedimiento": None,
            "adjuntos": attachments,
        })

    next_urls: list[str] = []
    for anchor in content.select("a[href]"):
        label = " ".join((anchor.get_text(" ", strip=True), str(anchor.get("aria-label") or ""), str(anchor.get("rel") or ""))).casefold()
        classes = " ".join(anchor.get("class", [])).casefold()
        if anchor.get("rel") == ["next"] or re.search(r"siguiente|next|hurrengo|older|pager-next", label + " " + classes):
            target = urljoin(page_url, anchor["href"])
            if urlparse(target).netloc == urlparse(page_url).netloc and target != page_url:
                next_urls.append(target)
    return notices, next_urls


def parse_employment_list(page: str, page_url: str = EMPLOYMENT_URL) -> list[dict[str, str]]:
    """Return every Irura OPE/convocatoria linked by the official Gipuzkoa mirror."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for anchor in soup.select('a[href*="/concursosAytos/"][href$="/ver"]'):
        href = urljoin(page_url, anchor["href"])
        if "/concursosAytos/" not in urlparse(href).path:
            continue
        title = anchor.get_text(" ", strip=True)
        if title:
            rows.append({"url": href, "titulo": re.sub(r"\s+", " ", title)})
    return rows


def parse_employment_detail(page: str, detail_url: str, title: str) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one("#content") or soup
    plain = _dates_as_iso(re.sub(r"\s+", " ", content.get_text(" ", strip=True)))
    links = []
    for anchor in content.select("a[href]"):
        href = urljoin(detail_url, anchor["href"])
        path = urlparse(href).path.casefold()
        if href == detail_url or path.endswith("/ver") or "concursosaytos" in path:
            continue
        host = urlparse(href).hostname or ""
        is_document = bool(re.search(r"\.(?:pdf|docx?|odt|xlsx?|zip)$", path))
        is_process_link = host.endswith("gipuzkoa.eus") and "convosel=" in urlparse(href).query.casefold()
        if anchor.get_text(" ", strip=True) and (is_document or is_process_link):
            links.append({"titulo": anchor.get_text(" ", strip=True), "url": href})
    # Dates are kept in source descriptions and attachments. A generic date in
    # the detail page may refer to a BOletín or an individual stage, so don't
    # mislabel it as the notice publication date.
    code = re.search(r"\(?(OP\d{2}/\d{4})\)?", title, re.I)
    stable_id = re.search(r"/concursosAytos/(\d+)/", urlparse(detail_url).path)
    identity = stable_id.group(1) if stable_id else detail_url
    return {
        "id": "irura-ope-" + identity,
        "fuente": "egoitza.gipuzkoa.eus",
        "sede": "udal.egoitza.gipuzkoa.eus",
        "url": detail_url,
        "titulo": re.sub(r"\s+", " ", title),
        "fecha_publicacion": None,
        "fecha_fin": None,
        "expediente": code.group(1).upper() if code else None,
        "categoria": "Ofertas de empleo público",
        "descripcion": plain,
        "procedimiento": None,
        "adjuntos": links,
    }


class IruraAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads the complete, public municipal announcement list without filters."""

    def read_anuncios(self, board_url: str, *, fetch=None) -> BoardResult:
        fetch = fetch or self._fetch
        pending = [board_url]
        seen: set[str] = set()
        records: OrderedDict[str, dict] = OrderedDict()
        pages = 0
        truncated = False
        while pending:
            url = pending.pop(0)
            if url in seen:
                truncated = True
                continue
            if pages >= MAX_PAGES:
                truncated = True
                break
            seen.add(url)
            try:
                body = fetch(url)
            except Exception:
                if pages == 0:
                    raise
                truncated = True
                break
            pages += 1
            rows, next_urls = parse_board_page(body, url)
            if not rows and pages == 1:
                # Empty is complete only when the page positively presents an
                # empty-board message. This site currently lists notices.
                text = BeautifulSoup(body, "html.parser").get_text(" ", strip=True).casefold()
                if not any(marker in text for marker in ("no hay anuncios", "ez dago iragarkirik", "no se han encontrado")):
                    raise ValueError(f"{url}: respuesta sin elementos reconocibles del tablón")
            for row in rows:
                records.setdefault(row["id"], row)
            # Gipuzkoa's municipal e-office exposes a dedicated, public archive
            # of Irura employment offers. It is an official municipal mirror,
            # unlike the general provincial gazette or procurement platform.
            if url == board_url:
                try:
                    # The Basque page is the same board in the other official
                    # language. Merge its localized categories and attachments
                    # by list position, preserving the Spanish record IDs.
                    eu_html = fetch(BOARD_EU_URL)
                    pages += 1
                    eu_rows, _ = parse_board_page(eu_html, BOARD_EU_URL)
                    if len(eu_rows) != len(rows):
                        truncated = True
                        for row in eu_rows:
                            records.setdefault(row["id"], row)
                    else:
                        for es_row, eu_row in zip(rows, eu_rows):
                            es_row["categoria_eu"] = eu_row.get("categoria")
                            have = {a["url"].split("?", 1)[0] for a in es_row["adjuntos"]}
                            es_row["adjuntos"].extend(
                                a for a in eu_row["adjuntos"] if a["url"].split("?", 1)[0] not in have
                            )
                except Exception:
                    truncated = True
                try:
                    employment_html = fetch(EMPLOYMENT_URL)
                    pages += 1
                    for job in parse_employment_list(employment_html, EMPLOYMENT_URL):
                        if job["url"] in seen:
                            truncated = True
                            continue
                        seen.add(job["url"])
                        if pages >= MAX_PAGES:
                            truncated = True
                            break
                        detail = fetch(job["url"])
                        pages += 1
                        record = parse_employment_detail(detail, job["url"], job["titulo"])
                        records.setdefault(record["id"], record)
                except Exception:
                    truncated = True
            for target in next_urls:
                if target in seen or target in pending:
                    truncated = True
                else:
                    pending.append(target)
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _fetch(url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
        response.raise_for_status()
        if urlparse(response.url).netloc != urlparse(url).netloc:
            raise ValueError(f"unexpected redirect from {url} to {response.url}")
        return response.text

    def backfill_licencias(self, out_jsonl):
        return {"count": 0, "disabled": True, "reason": "No reliable public licence register verified"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"count": 0, "disabled": True, "reason": "No continuous, reliable planning feed verified; the public notice board is captured separately"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
