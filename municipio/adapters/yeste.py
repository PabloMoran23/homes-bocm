"""Public notice capture for Yeste's Sedipualba board and municipal archive."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://yeste.sedipualba.es/tablondeanuncios/"
ACTIVE = urljoin(BOARD, "default.aspx")
ARCHIVE = urljoin(BOARD, "default.aspx?pub=false")
MUNICIPAL_ARCHIVE = "https://yeste.es/category/anuncio/"
PAU_REGISTER = "https://urbanismo.castillalamancha.es/registros/pau-ab"
PAU_DETAIL_BASE = "https://urbanismo.castillalamancha.es"
USER_AGENT = "homes-municipio-yeste/1.0 (public notice capture)"
MAX_ARCHIVE_PAGES = 100


def _iso(value: str | None) -> str | None:
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"yeste|{source}|{identity}".encode()).hexdigest()[:24]
    return f"yeste-{source}-{digest}"


def _published_date(raw_html: str) -> str | None:
    # The current WordPress theme wraps its <time> element in an HTML comment.
    match = re.search(r'<time[^>]+datetime=["\']([^"\']+)', raw_html, re.I)
    if match:
        candidate = match[1][:10]
        try:
            return date.fromisoformat(candidate).isoformat()
        except ValueError:
            pass
    return None


def parse_board_list(page: str, listing_url: str) -> list[dict[str, Any]]:
    """Parse all rows in a Sedipualba active or expired announcements list."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for row in soup.select("table.gridview tbody tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        cells = row.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        target = urljoin(listing_url, link["href"])
        if urlparse(target).hostname != "yeste.sedipualba.es":
            continue
        title = link.select_one("img").get("alt", "").strip() if link.select_one("img") else ""
        if not title:
            title = cells[-1].get_text(" ", strip=True)
        date_text = cells[1].get_text(" ", strip=True)
        dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", date_text)
        notice_id = re.search(r"[?&]id=(\d+)", target)
        if not notice_id or not title:
            continue
        rows.append({
            "id": _id("sedipualba", notice_id[1]), "fuente": "sedipualba",
            "fuente_publicacion": "tablón electrónico Sedipualba",
            "documento_id": notice_id[1], "url": target, "url_listado": listing_url,
            "titulo": title, "fecha_publicacion": _iso(dates[0] if dates else None),
            "fecha_fin": _iso(dates[1] if len(dates) > 1 else None),
            "categoria": None, "procedimiento": None,
        })
    return rows


def board_page_count(page: str) -> int:
    soup = BeautifulSoup(page, "html.parser")
    selector = soup.select_one('select[name$="$ddlPaginaAnuncios"]')
    if not selector:
        return 1
    counts = [int(m[1]) for option in selector.select("option")
              if (m := re.search(r"P[aá]gina\s+\d+\s+de\s+(\d+)", option.get_text(" ", strip=True), re.I))]
    return max(counts, default=1)


def post_board_page(session: requests.Session, listing_url: str, html: str, index: int) -> requests.Response:
    """Use Sedipualba's public ASP.NET dropdown pager with its anonymous session."""
    soup = BeautifulSoup(html, "html.parser")
    form = soup.select_one("form#aspnetForm")
    if not form:
        raise ValueError("Sedipualba archive form missing")
    data = {field["name"]: field.get("value", "")
            for field in form.select('input[type="hidden"][name]')}
    for selector in form.select("select[name]"):
        selected = selector.select_one("option[selected]")
        data[selector["name"]] = selected.get("value", "") if selected else ""
    name = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
    if name not in data:
        raise ValueError("Sedipualba archive page selector missing")
    data[name] = str(index)
    data["__EVENTTARGET"] = name
    data["__EVENTARGUMENT"] = ""
    return session.post(listing_url, data=data, headers={"Referer": listing_url}, timeout=40)


def enrich_board_notice(record: dict[str, Any], page: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text(" ", strip=True)
    title_match = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    if not title_match or title_match[1] != record.get("documento_id"):
        raise ValueError(f"Sedipualba notice detail did not match {record.get('documento_id')}")
    exposed = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    seal = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+(\d{1,2}:\d{2}))?", text, re.I)
    attachments = []
    for link in soup.select('a[href*="documento.aspx"]'):
        href = urljoin(detail_url, link["href"])
        if urlparse(href).hostname == "yeste.sedipualba.es":
            attachments.append({"url": href, "titulo": link.get_text(" ", strip=True) or link.get("title")})
    described = re.sub(r"\s+", " ", text).strip()
    return {**record,
            "fecha_publicacion": _iso(exposed[1] if exposed else (seal[1] if seal else None)),
            "descripcion": described, "adjuntos": attachments,
            "sello_tiempo": (seal[1] + (" " + seal[2] if seal[2] else "")) if seal else None}


def parse_wp_archive(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse a page of the official municipal Anuncio category archive."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for article in soup.select("article"):
        title_link = article.select_one("h1 a[href], h2 a[href], h3 a[href], .entry-title a[href]")
        if not title_link:
            continue
        target = urljoin(page_url, title_link["href"])
        if urlparse(target).hostname not in ("yeste.es", "www.yeste.es"):
            continue
        title = title_link.get_text(" ", strip=True)
        date_node = article.select_one("time[datetime]")
        if date_node:
            published = (date_node.get("datetime") or "")[:10]
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
                published = None
        else:
            date_node = article.select_one(".entry-date, .posted-on")
            match = re.search(r"(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})", date_node.get_text(" ", strip=True) if date_node else "", re.I)
            months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
                      "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
            try:
                published = date(int(match[3]), months[match[2].lower()], int(match[1])).isoformat() if match else None
            except (ValueError, KeyError):
                published = None
        description = article.get_text(" ", strip=True)
        rows.append({"id": _id("yeste-web", target), "fuente": "yeste_web_anuncios",
                     "fuente_publicacion": "archivo municipal de Anuncios",
                     "documento_id": article.get("id"), "url": target, "url_listado": page_url,
                     "titulo": title, "fecha_publicacion": published or _published_date(page), "descripcion": description,
                     "categoria": "Anuncio", "procedimiento": None})
    next_link = soup.select_one('a.next.page-numbers[href], a[rel="next"][href], .nav-links a.next[href]')
    if not next_link:
        next_link = next((a for a in soup.select("a[href]") if "siguiente" in a.get_text(" ", strip=True).lower() or "entradas anteriores" in a.get_text(" ", strip=True).lower()), None)
    return rows, urljoin(page_url, next_link["href"]) if next_link else None


def enrich_wp_notice(record: dict[str, Any], page: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".entry-content, .post-content, article") or soup
    description = content.get_text(" ", strip=True)
    date_node = soup.select_one("time[datetime]")
    published = _published_date(page) or ((date_node.get("datetime") or "")[:10] if date_node else record.get("fecha_publicacion"))
    category = [x.get_text(" ", strip=True) for x in soup.select(".cat-links a, .entry-categories a")]
    attachments = []
    for link in content.select("a[href]"):
        href = urljoin(detail_url, link["href"])
        if urlparse(href).hostname in ("yeste.es", "www.yeste.es") and ("/wp-content/uploads/" in href or re.search(r"\.(pdf|docx?|xlsx?|odt|zip)(?:$|\?)", href, re.I)):
            attachments.append({"url": href, "titulo": link.get_text(" ", strip=True) or href.rsplit("/", 1)[-1]})
    return {**record, "fecha_publicacion": published, "descripcion": description,
            "categoria": ", ".join(category) if category else record.get("categoria"), "adjuntos": attachments}


def parse_pau_register(page: str, page_url: str = PAU_REGISTER) -> list[dict[str, Any]]:
    """Return all Yeste rows in the Castilla-La Mancha official PAU register."""
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for row in soup.select("table.views-table tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 3 or cells[1].get_text(" ", strip=True).casefold() != "yeste":
            continue
        link = cells[0].select_one("a[href]")
        title = cells[0].get_text(" ", strip=True)
        if not link or not title:
            continue
        detail_url = urljoin(page_url, link["href"])
        if urlparse(detail_url).hostname != "urbanismo.castillalamancha.es":
            continue
        date_text = cells[2].get_text(" ", strip=True)
        records.append({"id": _id("pau-clm", detail_url), "titulo": title,
                        "fecha_aprob": _iso(date_text), "url": detail_url,
                        "url_listado": page_url, "municipio": "Yeste",
                        "codigo_ine": "02086", "tipo": "PAU",
                        "source": "comunidad_autonoma"})
    return records


def enrich_pau(record: dict[str, Any], page: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    labels = {}
    for row in soup.select(".field, .field--name-field-municipio, .field--name-field-fecha-aprobacion"):
        label = row.select_one(".field__label")
        value = row.select_one(".field__item")
        if label and value:
            labels[label.get_text(" ", strip=True).casefold()] = value.get_text(" ", strip=True)
    text = soup.get_text(" ", strip=True)
    municipality = re.search(r"Municipio\s+ALBACETE\s+Yeste", text, re.I)
    approved = re.search(r"Fecha de aprobación\s+\w+,\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    registration = re.search(r"Datos de la inscripción\s+(.*?)\s+Superficie", text, re.I)
    surface = re.search(r"Superficie\s+([\d.,]+)\s*Metros cuadrados", text, re.I)
    use = re.search(r"Uso\s+(.*?)\s+Pie de página", text, re.I)
    if not municipality or not approved:
        raise ValueError(f"Regional PAU detail could not be verified as Yeste: {record['url']}")
    return {**record, "fecha_aprob": _iso(approved[1]),
            "descripcion": text, "inscripcion": registration[1].strip() if registration else None,
            "superficie_m2": surface[1] if surface else None,
            "uso": use[1].strip() if use else None,
            "publication_ready": False, "geometry": None,
            "geometry_status": "No parcel or project geometry exposed in the registry"}


class YesteAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.yeste.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        collected: dict[str, dict[str, Any]] = {}
        pages_visited: set[str] = set()
        requests_count = 0
        truncated = False

        # Current notices and the board's exposed expired-notice archive.
        for listing in (ACTIVE, ARCHIVE):
            try:
                response = session.get(listing, timeout=40)
                requests_count += 1
                response.raise_for_status()
                pages_visited.add(response.url)
                page_count = board_page_count(response.text)
                if page_count > MAX_ARCHIVE_PAGES:
                    page_count = MAX_ARCHIVE_PAGES
                    truncated = True
                current_html = response.text
                for page_index in range(page_count):
                    if page_index:
                        response = post_board_page(session, listing, current_html, page_index)
                        requests_count += 1
                        response.raise_for_status()
                        selected = BeautifulSoup(response.text, "html.parser").select_one(
                            '#ctl00_ctl00_cphM_cph_ddlPaginaAnuncios option[selected]')
                        if not selected or not re.search(rf"P[aá]gina\s+{page_index + 1}\s+de\s+", selected.get_text(" ", strip=True), re.I):
                            truncated = True
                            break
                        current_html = response.text
                    records = parse_board_list(current_html, listing)
                    if not records:
                        raise ValueError("Sedipualba list markup changed or returned no verifiable list")
                    for rec in records:
                        detail = session.get(rec["url"], timeout=40)
                        requests_count += 1
                        detail.raise_for_status()
                        pages_visited.add(detail.url)
                        collected.setdefault(rec["id"], enrich_board_notice(rec, detail.text, detail.url))
                if page_count > 1 and page_index + 1 < page_count:
                    truncated = True
                if page_count <= 0:
                    raise ValueError("Sedipualba list markup changed or returned no verifiable list")
            except Exception:
                truncated = True

        # Municipal website archive is paginated independently; crawl every linked page.
        page_url: str | None = MUNICIPAL_ARCHIVE
        seen: set[str] = set()
        while page_url and len(seen) < MAX_ARCHIVE_PAGES:
            if page_url in seen:
                truncated = True
                break
            seen.add(page_url)
            try:
                response = session.get(page_url, timeout=40)
                requests_count += 1
                response.raise_for_status()
                pages_visited.add(response.url)
                records, next_page = parse_wp_archive(response.text, response.url)
                if not records:
                    raise ValueError("Municipal Anuncio archive returned no verifiable entries")
                for rec in records:
                    detail = session.get(rec["url"], timeout=40)
                    requests_count += 1
                    detail.raise_for_status()
                    pages_visited.add(detail.url)
                    collected.setdefault(rec["id"], enrich_wp_notice(rec, detail.text, detail.url))
                page_url = next_page
            except Exception:
                truncated = True
                break
        if page_url and len(seen) >= MAX_ARCHIVE_PAGES:
            truncated = True
        # Count actual public HTTP pages fetched (list, detail and archive pages)
        # for the capture log; failed requests are still counted.
        deduplicated: dict[tuple[str, str], dict[str, Any]] = {}
        for rec in collected.values():
            title_key = unicodedata.normalize("NFKD", rec.get("titulo", "")).casefold()
            title_key = re.sub(r"[^a-z0-9]+", " ", title_key.encode("ascii", "ignore").decode()).strip()
            published = rec.get("fecha_publicacion")
            key = (title_key, published) if title_key and published else (rec["id"], "")
            existing = deduplicated.get(key)
            if existing is None:
                deduplicated[key] = rec
                continue
            extra_urls = existing.setdefault("fuentes_adicionales", [])
            if rec.get("url") != existing.get("url") and rec.get("url") not in extra_urls:
                extra_urls.append(rec["url"])
            sources = existing.setdefault("fuentes_publicacion_adicionales", [])
            source_name = rec.get("fuente_publicacion")
            if source_name and source_name != existing.get("fuente_publicacion") and source_name not in sources:
                sources.append(source_name)
            for field in ("categoria", "procedimiento", "expediente", "descripcion"):
                if not existing.get(field) and rec.get(field):
                    existing[field] = rec[field]
            attachments = existing.setdefault("adjuntos", [])
            known = {item.get("url") for item in attachments if isinstance(item, dict)}
            attachments.extend(item for item in rec.get("adjuntos", [])
                               if isinstance(item, dict) and item.get("url") not in known)
        return BoardResult(board_url=board_url, anuncios=list(deduplicated.values()),
                           clicks=requests_count, truncated=truncated)

    def _disabled(self, out_jsonl: Path, reason: str) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        response = session.get(PAU_REGISTER, timeout=40)
        response.raise_for_status()
        rows = parse_pau_register(response.text, response.url)
        if not rows:
            raise ValueError("Regional PAU register no longer exposes a Yeste record")
        complete_rows = []
        for row in rows:
            detail = session.get(row["url"], timeout=40)
            detail.raise_for_status()
            complete_rows.append(enrich_pau(row, detail.text))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in complete_rows), encoding="utf-8")
        return {"status": "ok", "rows": len(complete_rows), "source": PAU_REGISTER,
                "publication_ready": False, "coverage": "Yeste records in the official regional PAU register"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
