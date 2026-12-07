"""Public Recas announcement archive and municipal planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://recas.sedipualba.es/tablondeanuncios/default.aspx?pub=false"
CURRENT = "https://recas.sedipualba.es/tablondeanuncios/default.aspx"
PLANNING = "https://www.recas.es/urbanismo"
CMS_BOARD = "https://www.recas.es/tablon-de-anuncios"
HOST = "recas.sedipualba.es"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_WRITTEN_DATE = re.compile(r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})\b", re.I)
_PAGES = re.compile(r"Página\s+(\d+)\s+de\s+(\d+)", re.I)
_MONTHS = {name: n for n, names in enumerate(("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre setiembre", "octubre", "noviembre", "diciembre"), 1) for name in names.split()}


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _dates_in(value: str) -> list[str]:
    dates = []
    for day, month, year in _DATE.findall(value):
        candidate = _iso(f"{day}/{month}/{year}")
        if candidate and candidate not in dates:
            dates.append(candidate)
    for day, month, year in _WRITTEN_DATE.findall(value):
        try:
            candidate = date(int(year), _MONTHS[month.lower()], int(day)).isoformat()
        except ValueError:
            continue
        if candidate not in dates:
            dates.append(candidate)
    return dates


def parse_notice_list(page: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], int]:
    """Parse one official archive page, preserving published dates and titles."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.gridview")
    if table is None:
        raise ValueError("La respuesta no contiene el listado oficial de anuncios")
    rows: dict[str, dict[str, Any]] = {}
    for tr in table.select("tbody tr"):
        link = tr.select_one('a[href*="/tablondeanuncios/anuncio.aspx?id="]')
        if not link:
            continue
        notice_url = urljoin(page_url, link["href"])
        parsed = urlparse(notice_url)
        if parsed.hostname != HOST:
            continue
        id_match = re.search(r"(?:^|&)id=(\d+)", parsed.query)
        if not id_match:
            continue
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        title = " ".join(cells[2].get_text(" ", strip=True).split())
        date_text = " ".join(cells[1].get_text(" ", strip=True).split())
        # Parse only dates explicitly shown in the source row.
        date_values = []
        for day, month, year in _DATE.findall(date_text):
            date_values.append(_iso(f"{day}/{month}/{year}"))
        if not title:
            continue
        doc_id = id_match.group(1)
        rows[doc_id] = {
            "id": f"recas-sedipualba-anuncio-{doc_id}",
            "origen_fuente": "sedipualba_tablon_recas",
            "documento_id": doc_id,
            "url": notice_url,
            "titulo": title,
            "fecha_publicacion": date_values[0] if date_values else None,
            "fecha_fin": date_values[1] if len(date_values) > 1 else None,
            "fecha_exposicion_texto": date_text,
        }
    page_count = 1
    for option in soup.select(f'select[name="{PAGE_SELECT}"] option'):
        match = _PAGES.search(option.get_text(" ", strip=True))
        if match:
            page_count = max(page_count, int(match.group(2)))
    return list(rows.values()), page_count


def parse_notice_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    """Add details and official document links exposed by a notice page."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())
    label = "Expuesto anteriormente desde el día "
    pos = text.find(label)
    if pos >= 0:
        date_text = text[pos + len(label):].split(" ", 1)[0]
        published = _iso(date_text)
        if published:
            record["fecha_publicacion"] = published
    docs = []
    for block in soup.select(".adjunto"):
        anchor = block.select_one('a[href*="documento.aspx"]')
        if not anchor:
            continue
        href = urljoin(record["url"], unescape(anchor.get("href", "")))
        if urlparse(href).hostname != HOST:
            continue
        title_node = block.select_one(".adjunto-titulo")
        title = " ".join((title_node or anchor).get_text(" ", strip=True).split())
        docs.append({"titulo": title or None, "url": href})
    if docs:
        record["adjuntos"] = docs
    heading = soup.find("h2")
    if heading:
        content = heading.find_next("div")
        description = " ".join(content.get_text(" ", strip=True).split()) if content else ""
        if description:
            record["descripcion"] = description
    # Keep source labels where Sedipualba exposes structured detail rows.
    metadata = {}
    for row in soup.select("tr"):
        cells = row.find_all(["th", "td"], recursive=False)
        if len(cells) >= 2:
            key = " ".join(cells[0].get_text(" ", strip=True).split()).rstrip(":")
            value = " ".join(cells[1].get_text(" ", strip=True).split())
            if key and value:
                metadata[key] = value
    if metadata:
        record["metadatos_fuente"] = metadata
    return record


def parse_cms_notices(page: str, page_url: str = CMS_BOARD) -> list[dict[str, Any]]:
    """Parse every linked notice/document in the municipal website's archive page."""
    soup = BeautifulSoup(page, "html.parser")
    content = next((node for node in soup.select(".field--name-body")
                    if "TABLÓN DE ANUNCIOS" in node.get_text(" ", strip=True).upper()), None)
    if content is None:
        raise ValueError("La página municipal no contiene el archivo de tablón esperado")
    records: dict[str, dict[str, Any]] = {}
    for anchor in content.select("li a[href]"):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if not title:
            continue
        target = urljoin(page_url, unescape(anchor["href"]))
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            continue
        date_values = _dates_in(title)
        valid_target = (parsed.scheme in {"http", "https"} and bool(parsed.hostname)
                        and not re.search(r"\s", target))
        if not valid_target:
            target = page_url
        identity = hashlib.sha256(f"{title}|{anchor['href']}".encode("utf-8")).hexdigest()[:20]
        rec = {
            "id": f"recas-web-tablon-{identity}",
            "origen_fuente": "web_municipal_tablon_recas",
            "documento_id": identity,
            "url": target,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": next((d for d in date_values if re.search(r"\d{1,2}/\d{1,2}/\d{4}", title)), None),
        }
        if date_values:
            rec["fechas_mencionadas"] = date_values
        if valid_target:
            rec["adjuntos"] = [{"titulo": title, "url": target}]
        else:
            rec["url_enlace_disponible"] = False
        records.setdefault(rec["id"], rec)
    if not records:
        raise ValueError("El archivo municipal no devolvió enlaces de avisos verificables")
    return list(records.values())


def parse_cms_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".field--name-body") or soup.select_one("main")
    if not content:
        return record
    description = " ".join(content.get_text(" ", strip=True).split())
    if description:
        record["descripcion"] = description
    attachments = list(record.get("adjuntos", []))
    known_urls = {item["url"] for item in attachments}
    for anchor in content.select("a[href]"):
        target = urljoin(record["url"], unescape(anchor["href"]))
        parsed = urlparse(target)
        if parsed.hostname not in {"www.recas.es", "recas.es"} or target == record["url"]:
            continue
        if not re.search(r"\.(pdf|docx?|png|jpe?g)(?:$|\?)", parsed.path, re.I):
            continue
        if target not in known_urls:
            attachments.append({"titulo": " ".join(anchor.get_text(" ", strip=True).split()) or None, "url": target})
            known_urls.add(target)
    if attachments:
        record["adjuntos"] = attachments
    return record


class RecasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://recas.sedipualba.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-recas/1.0")})

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname not in {HOST, "www.recas.es", "recas.es"}:
            raise ValueError(f"Redirección fuera de los dominios oficiales: {response.url}")
        return response.text

    def _archive_pages(self, first: str, first_url: str) -> tuple[list[str], bool]:
        soup = BeautifulSoup(first, "html.parser")
        select = soup.select_one(f'select[name="{PAGE_SELECT}"]')
        if select is None:
            return [first], False
        options = [o.get("value", "") for o in select.select("option")]
        if not options:
            return [first], False
        pages = [first]
        truncated = False
        action = urljoin(first_url, soup.select_one("form").get("action", first_url)) if soup.select_one("form") else first_url
        seen_signatures = {frozenset(x["documento_id"] for x in parse_notice_list(first, first_url)[0])}
        current_soup = soup
        for value in options[1:]:
            form = current_soup.select_one("form")
            if not form:
                truncated = True
                break
            data = {x.get("name"): x.get("value", "") for x in form.select('input[name]')}
            data["__EVENTTARGET"] = PAGE_SELECT
            data["__EVENTARGUMENT"] = ""
            data[PAGE_SELECT] = value
            try:
                response = self.session.post(action, data=data, timeout=30, headers={"Referer": first_url})
                response.raise_for_status()
                body = response.text
                parsed, _ = parse_notice_list(body, first_url)
                signature = frozenset(x["documento_id"] for x in parsed)
                # ASP.NET may silently return page one when the archive pager rejects a postback.
                if not signature or signature in seen_signatures:
                    truncated = True
                    break
                pages.append(body)
                seen_signatures.add(signature)
                current_soup = BeautifulSoup(body, "html.parser")
            except Exception:
                truncated = True
                break
        return pages, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Capture the exposed archive plus linked detail documents without filtering."""
        first = self._get(board_url)
        pages, truncated = self._archive_pages(first, board_url)
        records: dict[str, dict[str, Any]] = {}
        for page in pages:
            rows, _ = parse_notice_list(page, board_url)
            for row in rows:
                records.setdefault(row["id"], row)
        # The active list is also official and may be fresher than the archive copy.
        try:
            current = self._get(CURRENT)
            current_rows, _ = parse_notice_list(current, CURRENT)
            for row in current_rows:
                records.setdefault(row["id"], row)
        except Exception:
            truncated = True
        try:
            cms_rows = parse_cms_notices(self._get(self.config.get("cms_board_url", CMS_BOARD)),
                                         self.config.get("cms_board_url", CMS_BOARD))
            for row in cms_rows:
                records.setdefault(row["id"], row)
        except Exception:
            truncated = True
        if not records:
            raise ValueError("El tablón oficial no devolvió anuncios públicos verificables")
        # Detail pages carry document links and publication timestamps absent in the list.
        failed_details = False
        for row in list(records.values()):
            try:
                if row.get("origen_fuente") == "sedipualba_tablon_recas":
                    parse_notice_detail(self._get(row["url"]), row)
                elif row.get("origen_fuente") == "web_municipal_tablon_recas" and row.get("url_enlace_disponible") is not False and not re.search(
                    r"\.(pdf|docx?|png|jpe?g)(?:$|\?)", urlparse(row["url"]).path, re.I
                ):
                    parse_cms_detail(self._get(row["url"]), row)
            except Exception:
                failed_details = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=len(pages), truncated=truncated or failed_details)

    @staticmethod
    def parse_planning(page: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page, "html.parser")
        docs = []
        for anchor in soup.select("a[href]"):
            title = " ".join(anchor.get_text(" ", strip=True).split())
            url = urljoin(PLANNING, anchor["href"])
            parsed = urlparse(url)
            if parsed.hostname not in {"www.recas.es", "recas.es"} or not re.search(r"\.(pdf|docx?)(?:$|\?)", parsed.path, re.I):
                continue
            docs.append({"titulo": title or None, "url": url})
        if not docs or "Plan de Ordenación Municipal" not in soup.get_text(" ", strip=True):
            raise ValueError("No se encontró el inventario municipal del POM")
        key = "recas-pom-" + hashlib.sha256(PLANNING.encode()).hexdigest()[:14]
        return [{
            "id": key, "municipio": "Recas", "codigo_ine": "45145",
            "titulo": "Plan de Ordenación Municipal de Recas",
            "tipo": "planeamiento_urbanistico", "fecha": None,
            "fecha_publicacion": None, "url": PLANNING,
            "url_documentos": [d["url"] for d in docs], "documentos": docs,
            "source": "ayuntamiento", "origen": "inventario_municipal_POM",
            "publication_ready": False, "geometry_status": "El inventario no publica geometría verificable",
            "lat": None, "lon": None, "geometry": None,
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self.parse_planning(self._get(self.config.get("planning_url", PLANNING)))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
