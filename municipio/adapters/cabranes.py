"""Public notices from both generations of Cabranes' official notice board."""
from __future__ import annotations

import json
import re
import time
from email.utils import parsedate_to_datetime
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

CURRENT_BOARD = "https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/"
LEGACY_BOARD = "https://cabranes.sede.e-ayuntamiento.es/action/infopublica?method=enter"
PLANNING_PAGE = "https://www.cabranes.es/en/normativaurbanistica"
RSS_URL = "https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx"
ACCESSIBLE_MIRROR = "https://eadmin--dipualba--es.accesible.inclusite.com/tablondeanuncios/anuncio.aspx?entidad=33009&id={}"
USER_AGENT = "homes-municipio-cabranes/1.0"
DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
ANNOUNCEMENT_ID = re.compile(r"(?:anuncio\.aspx\?id=|[?&]id=)(\d+)", re.I)
POSTBACK = re.compile(r"__doPostBack\(['\"]([^'\"]+)['\"],\s*['\"]([^'\"]+)['\"]\)")
SESSION_ID = re.compile(r";jsessionid=[A-Za-z0-9._-]+", re.I)


def _clean_url(url: str) -> str:
    parts = urlparse(url)
    params = "" if parts.params.lower().startswith("jsessionid=") else parts.params
    return urlunparse((parts.scheme, parts.netloc, SESSION_ID.sub("", parts.path), params, parts.query, ""))


def _iso(value: str | None) -> str | None:
    match = DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _dates(value: str) -> tuple[str | None, str | None]:
    found = [_iso(match.group(0)) for match in DATE.finditer(value or "")]
    return (found[0] if found else None, found[1] if len(found) > 1 else None)


def parse_sedipualba_list(page: str, page_url: str, *, retired: bool = False) -> list[dict]:
    """Parse one official current/retired Sedipualba board list page."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for row in soup.select("table.gridview tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        match = ANNOUNCEMENT_ID.search(link.get("href", ""))
        if not match:
            continue
        doc_id = match.group(1)
        title = ""
        image = link.select_one("img[alt]")
        if image:
            title = image.get("alt", "").strip()
        if not title:
            cells = row.select("td")
            title = cells[-1].get_text(" ", strip=True) if cells else ""
        cells = row.select("td")
        date_text = cells[1].get_text(" ", strip=True) if len(cells) > 1 else ""
        published, end = _dates(date_text)
        source_url = _clean_url(urljoin(page_url, link["href"]))
        rows.append({
            "id": f"cabranes-sedipualba-{doc_id}",
            "fuente": "sedipualba_cabranes",
            "sede": "cabranes.sedelectronica.e-ayuntamiento.es",
            "documento_id": doc_id,
            "url": source_url,
            "titulo": title,
            **({"fecha_publicacion": published} if published else {}),
            **({"fecha_fin": end} if end else {}),
            "historico": retired,
        })
    return rows


def parse_legacy_list(page: str, page_url: str) -> list[dict]:
    """Parse all notice sections shown by Cabranes' previous official board."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for table in soup.select("table.listaPublicaciones"):
        summary = table.get("summary", "")
        category_match = re.search(r"Grupo\s+(.+)$", summary)
        category = category_match.group(1).strip() if category_match else None
        for row in table.select("tr"):
            link = row.select_one('a[href*="infopublica_ver.action"]')
            if not link:
                continue
            match = ANNOUNCEMENT_ID.search(link.get("href", ""))
            if not match:
                continue
            doc_id = match.group(1)
            cells = row.select("td")
            if not cells:
                continue
            title = cells[0].get_text(" ", strip=True)
            published = _iso(cells[1].get_text(" ", strip=True)) if len(cells) > 1 else None
            end = _iso(cells[2].get_text(" ", strip=True)) if len(cells) > 2 else None
            source_url = _clean_url(urljoin(page_url, link["href"]))
            rows.append({
                "id": f"cabranes-sedee-ayuntamiento-{doc_id}",
                "fuente": "archivo_sedee_cabranes",
                "sede": "cabranes.sede.e-ayuntamiento.es",
                "documento_id": doc_id,
                "url": source_url,
                "titulo": title,
                **({"categoria": category} if category else {}),
                **({"fecha_publicacion": published} if published else {}),
                **({"fecha_fin": end} if end else {}),
            })
    return rows


def parse_rss(page: str, feed_url: str = RSS_URL) -> list[dict]:
    """Parse the board's official RSS stream as another deduplicated listing."""
    root = ElementTree.fromstring(page)
    channel = root.find("channel") if root.tag.lower().endswith("rss") else root
    rows = []
    for item in channel.findall("item") if channel is not None else []:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        match = ANNOUNCEMENT_ID.search(link)
        if not title or not match:
            continue
        published = None
        pub_date = item.findtext("pubDate")
        if pub_date:
            try:
                published = parsedate_to_datetime(pub_date).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                published = None
        doc_id = match.group(1)
        rows.append({
            "id": f"cabranes-sedipualba-{doc_id}",
            "fuente": "sedipualba_cabranes_rss",
            "sede": "cabranes.sedelectronica.e-ayuntamiento.es",
            "documento_id": doc_id,
            "url": _clean_url(urljoin(feed_url, link)),
            "titulo": title,
            **({"fecha_publicacion": published} if published else {}),
            "historico": False,
        })
    return rows


def parse_planning_inventory(page: str, page_url: str = PLANNING_PAGE) -> list[dict]:
    """Return named planning instruments and documents on the municipal page."""
    soup = BeautifulSoup(page, "html.parser")
    article = soup.select_one(".journal-content-article") or soup
    links = article.select("a[href]")
    study_docs = []
    for link in links:
        label = link.get_text(" ", strip=True)
        href = urljoin(page_url, link["href"])
        if "estudio de detalle" in label.lower() and "/documents/" in urlparse(href).path:
            study_docs.append({"titulo": label, "url": href})
    pgo_link = next((a for a in links if "plan general de ordenación (pgo)" in a.get_text(" ", strip=True).lower()), None)
    cau_link = next((a for a in links if "catálago urbanístico" in a.get_text(" ", strip=True).lower() or "catálogo urbanístico" in a.get_text(" ", strip=True).lower()), None)
    prior_link = next((a for a in links if "anteriores normas urbanísticas" in a.get_text(" ", strip=True).lower()), None)
    rows = []
    if study_docs:
        rows.append({
            "id": "cabranes-plan-estudio-detalle-ue-ps-4",
            "municipio": "Cabranes",
            "codigo_ine": "33009",
            "titulo": 'Estudio de Detalle UE-Ps 4 “Parque Santolaya, Cabranes”',
            "tipo": "estudio_detalle",
            "url": page_url,
            "inventory_url": page_url,
            "documentos": study_docs,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    for link, label, slug, kind in (
        (pgo_link, "Plan General de Ordenación (PGO)", "pgo-1882", "plan_general"),
        (cau_link, "Catálogo Urbanístico (CAU)", "cau-2926", "catalogo_urbanistico"),
    ):
        if link:
            target = urljoin(page_url, link["href"])
            rows.append({
                "id": f"cabranes-plan-{slug}",
                "municipio": "Cabranes",
                "codigo_ine": "33009",
                "titulo": label,
                "tipo": kind,
                "url": target,
                "inventory_url": page_url,
                "source": "ayuntamiento",
                "origen": "inventario_planeamiento",
                "publication_ready": False,
                "geometry_status": "unavailable",
            })
    if prior_link:
        target = urljoin(page_url, prior_link["href"])
        rows.append({
            "id": "cabranes-plan-normas-urbanisticas-anteriores",
            "municipio": "Cabranes",
            "codigo_ine": "33009",
            "titulo": "Anteriores Normas Urbanísticas del Ayuntamiento de Cabranes",
            "tipo": "normativa_urbanistica_previa",
            "url": target,
            "inventory_url": page_url,
            "documentos": [{"titulo": prior_link.get_text(" ", strip=True), "url": target}],
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("Municipal planning inventory returned no named instruments")
    return rows


def enrich_registry_record(record: dict, page: str, page_url: str) -> dict:
    """Keep the regional register's explicit planning metadata and BOPA links."""
    soup = BeautifulSoup(page, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    if "Registro de planeamiento y gestión urbanística" not in text:
        raise ValueError(f"Not a regional planning record: {page_url}")
    record = dict(record)
    fields = {}
    milestones = []
    for row in soup.select(".item_row"):
        label_node = row.select_one(".item_25")
        value_node = row.select_one(".item_75")
        if not label_node or not value_node:
            continue
        label = label_node.get_text(" ", strip=True).rstrip(" :")
        value = value_node.get_text(" ", strip=True)
        if not value:
            continue
        fields[label.lower()] = value
        milestone_date = _iso(value)
        if milestone_date and any(word in label.lower() for word in ("acuerdo", "publicación")):
            milestones.append({"hito": label, "fecha": milestone_date})
    for label, key in (("expediente", "expediente"), ("otros expte.", "otros_expedientes"), ("estado", "estado"), ("redactor", "redactor"), ("notas", "descripcion")):
        if fields.get(label):
            record[key] = fields[label]
    if fields.get("denominación"):
        record["titulo"] = fields["denominación"]
    if fields.get("acuerdo aprobación definitiva") and _iso(fields["acuerdo aprobación definitiva"]):
        record["fecha_aprobacion"] = _iso(fields["acuerdo aprobación definitiva"])
    if fields.get("publicación bopa aprobación definitiva") and _iso(fields["publicación bopa aprobación definitiva"]):
        record["fecha_publicacion"] = _iso(fields["publicación bopa aprobación definitiva"])
    if milestones:
        record["hitos"] = milestones
    documents = []
    for link in soup.select('a[href]'):
        href = urljoin(page_url, link["href"])
        if urlparse(href).hostname == "sede.asturias.es" and "/bopa/" in urlparse(href).path:
            documents.append({"titulo": link.get_text(" ", strip=True), "url": href})
    if documents:
        record["documentos"] = documents
    record["url"] = _clean_url(page_url)
    return record


def _postback_form(soup: BeautifulSoup, href: str, page_url: str) -> tuple[str, dict] | None:
    match = POSTBACK.search(href)
    form = soup.select_one("form")
    if not match or not form:
        return None
    data = {field.get("name"): field.get("value", "") for field in form.select("input[name]")}
    data["__EVENTTARGET"], data["__EVENTARGUMENT"] = match.groups()
    return urljoin(page_url, form.get("action") or page_url), data


def _next_page(soup: BeautifulSoup, page_url: str) -> tuple[str, dict | None] | None:
    # Follow explicit same-host next links and ASP.NET GridView page postbacks.
    host = urlparse(page_url).hostname
    for link in soup.select("a[href]"):
        label = link.get_text(" ", strip=True).lower()
        href = link.get("href", "")
        if link.get("rel") == ["next"] or label in {"siguiente", "next", "›", "»", ">"}:
            if href.lower().startswith("javascript:"):
                form = _postback_form(soup, href, page_url)
                if form:
                    return form[0], form[1]
                continue
            target = _clean_url(urljoin(page_url, href))
            if urlparse(target).hostname == host and target != _clean_url(page_url):
                return target, None
        if "javascript:" in href and re.search(r"Page\$\d+", href, re.I):
            form = _postback_form(soup, href, page_url)
            if form:
                return form[0], form[1]
    return None


def _confirms_empty_board(page: str) -> bool:
    text = BeautifulSoup(page, "html.parser").get_text(" ", strip=True)
    return bool(re.search(
        r"no\s+(?:se\s+han\s+encontrado|hay|existen)\s+(?:anuncios|publicaciones|resultados|elementos)|sin\s+anuncios",
        text,
        re.I,
    ))


class CabranesAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the live board, its retired notices, and its public legacy archive."""

    def backfill_licencias(self, out_jsonl: Path):
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(PLANNING_PAGE, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.cabranes.es":
            raise ValueError("Unexpected redirect from municipal planning inventory")
        rows = parse_planning_inventory(response.text, response.url)
        for row in rows:
            parsed = urlparse(row["url"])
            if parsed.hostname == "www54.asturias.es" and "/rpgur/action/publico/gestionConsulta" in parsed.path:
                registry_response = requests.get(row["url"], timeout=40, headers={"User-Agent": USER_AGENT})
                registry_response.raise_for_status()
                if urlparse(registry_response.url).hostname != "www54.asturias.es":
                    raise ValueError("Unexpected redirect from official planning register")
                row.update(enrich_registry_record(row, registry_response.text, registry_response.url))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "municipal_planning_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path, reason: str):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def _get(self, session: requests.Session, url: str) -> str:
        response = session.get(url, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        return response.text

    def _read_list_pages(self, session: requests.Session, first_url: str, parser, *, retired=False):
        rows: dict[str, dict] = {}
        truncated = False
        url = first_url
        data = None
        seen: set[str] = set()
        clicks = 0
        while url:
            key = _clean_url(url)
            if key in seen:
                truncated = True
                break
            seen.add(key)
            try:
                if data is None:
                    page = self._get(session, url)
                else:
                    response = session.post(url, data=data, timeout=40, headers={"User-Agent": USER_AGENT})
                    response.raise_for_status()
                    page = response.text
            except requests.RequestException:
                truncated = True
                break
            clicks += 1
            found = parser(page, url, retired=retired) if parser is parse_sedipualba_list else parser(page, url)
            if not found and not _confirms_empty_board(page):
                truncated = True
                break
            for record in found:
                rows.setdefault(record["id"], record)
            soup = BeautifulSoup(page, "html.parser")
            next_page = _next_page(soup, url)
            if not next_page:
                url = ""
            else:
                url, data = next_page
                time.sleep(0.1)
        return list(rows.values()), truncated, clicks

    @staticmethod
    def _detail_record(record: dict, page: str, page_url: str) -> dict:
        soup = BeautifulSoup(page, "html.parser")
        content = soup.select_one("#contenido") or soup.select_one("main")
        if content is None:
            raise ValueError(f"Detalle sin contenido: {page_url}")
        text = content.get_text(" ", strip=True)
        record = dict(record)
        if record["fuente"] == "sedipualba_cabranes":
            # The detail itself documents its dates and numeric announcement code.
            date_match = re.search(r"Expuesto anteriormente desde el día\s+([^ ]+)\s+al\s+([^ ]+)", text, re.I)
            if date_match:
                published, end = _iso(date_match.group(1)), _iso(date_match.group(2))
                if published:
                    record["fecha_publicacion"] = published
                if end:
                    record["fecha_fin"] = end
            code_match = re.search(r"Código de anuncio\s*:\s*([^ ]+)", text, re.I)
            if code_match:
                record["codigo_anuncio"] = code_match.group(1)
            attachments = []
            for link in content.select('a[href*="documento.aspx"]'):
                href = _clean_url(urljoin(page_url, link["href"]))
                title = link.get_text(" ", strip=True) or (link.select_one("img[alt]").get("alt", "") if link.select_one("img[alt]") else "")
                attachments.append({"titulo": title, "url": href})
            if attachments:
                record["adjuntos"] = attachments
        else:
            # Legacy detail labels contain source description and downloadable files.
            for row in content.select("tr"):
                cells = row.select("th,td")
                if len(cells) >= 2:
                    label = cells[0].get_text(" ", strip=True).lower().rstrip(":")
                    value = cells[1].get_text(" ", strip=True)
                    if label in {"descripción", "descripcion"} and value:
                        record["descripcion"] = value
                header_row = row.find_previous("tr")
                if cells and header_row:
                    headers = [cell.get_text(" ", strip=True).lower() for cell in header_row.select("th,td")]
                    for index, header in enumerate(headers):
                        if header == "descripción" and index < len(cells):
                            value = cells[index].get_text(" ", strip=True)
                            if value:
                                record["descripcion"] = value
            attachments = []
            for row in content.select("tr"):
                cells = row.select("th,td")
                if not cells:
                    continue
                description = cells[1].get_text(" ", strip=True) if len(cells) > 1 else ""
                for index, cell in enumerate(cells):
                    for link in cell.select('a[href*="infopublica_descargar.action"]'):
                        headers = []
                        header_row = row.find_previous("tr")
                        if header_row:
                            headers = header_row.select("th,td")
                        label = headers[index].get_text(" ", strip=True) if index < len(headers) else ""
                        if label.lower() == "fichero" and description:
                            label = description
                        attachments.append({"titulo": label or link.get_text(" ", strip=True), "url": _clean_url(urljoin(page_url, link["href"]))})
            if attachments:
                record["adjuntos"] = attachments
        return record

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).scheme not in {"http", "https"} or urlparse(board_url).hostname != urlparse(CURRENT_BOARD).hostname:
            raise ValueError("board_url must be the official Cabranes Sedipualba board")
        current_url = urljoin(board_url.rstrip("/") + "/", "default.aspx")
        retired_url = current_url + "?pub=false"
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        all_rows: dict[str, dict] = {}
        truncated = False
        clicks = 0

        for list_url, parser, retired in (
            (current_url, parse_sedipualba_list, False),
            (retired_url, parse_sedipualba_list, True),
        ):
            rows, partial, pages = self._read_list_pages(session, list_url, parser, retired=retired)
            all_rows.update({row["id"]: row for row in rows})
            truncated = truncated or partial
            clicks += pages
            if pages == 0:
                truncated = True

        try:
            rss_page = self._get(session, RSS_URL)
            rss_rows = parse_rss(rss_page, RSS_URL)
            if not rss_rows:
                truncated = True
            for row in rss_rows:
                all_rows.setdefault(row["id"], row)
            clicks += 1
        except (requests.RequestException, ElementTree.ParseError):
            truncated = True

        # The canonical detail pages link to this Sedipualba accessibility mirror.
        # It is a duplicate rendering, but check it as an official exposed source.
        mirror_sample = next((row for row in all_rows.values() if row.get("sede") == "cabranes.sedelectronica.e-ayuntamiento.es"), None)
        if mirror_sample:
            try:
                self._get(session, ACCESSIBLE_MIRROR.format(mirror_sample["documento_id"]))
            except requests.RequestException:
                truncated = True

        legacy_session = requests.Session()
        legacy_rows, partial, pages = self._read_list_pages(legacy_session, LEGACY_BOARD, parse_legacy_list)
        all_rows.update({row["id"]: row for row in legacy_rows})
        truncated = truncated or partial
        clicks += pages
        if pages == 0:
            truncated = True

        # Detail pages expose stable document links and additional dates/description.
        detailed: dict[str, dict] = {}
        for record in all_rows.values():
            session_for_source = legacy_session if record["fuente"] == "archivo_sedee_cabranes" else session
            try:
                detail = self._get(session_for_source, record["url"])
                detailed[record["id"]] = self._detail_record(record, detail, record["url"])
            except (requests.RequestException, ValueError):
                # The list record is still useful, but a failed detail is visible as a coverage gap.
                detailed[record["id"]] = record
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(detailed.values()), clicks=clicks, truncated=truncated)
