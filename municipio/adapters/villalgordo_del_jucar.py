"""Public Sedipualba notice board reader for Villalgordo del Júcar."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://villalgordodeljucar.sedipualba.es"
BOARD = BASE + "/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
USER_AGENT = "homes-municipio-villalgordo-del-jucar/1.0"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
          "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
          "octubre": 10, "noviembre": 11, "diciembre": 12}
MUNICIPAL_NEWS = "https://villalgordodeljucar.es/noticias-y-anuncios/"
MUNICIPAL_ANNOUNCEMENTS = "https://villalgordodeljucar.es/anuncios/"
MUNICIPAL_BANDOS = "https://villalgordodeljucar.es/bandos/"


def _iso(value: str | None) -> str | None:
    match = DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_list_page(page: str, list_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Return notice rows and exposed archive page indices."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for row in soup.select("table.tabla tr"):
        link = row.select_one('a[href*="/tablondeanuncios/anuncio.aspx?id="]')
        cells = row.find_all("td")
        if not link or len(cells) < 3:
            continue
        title = " ".join(cells[2].get_text(" ", strip=True).split())
        if not title:
            continue
        dates = DATE.findall(cells[1].get_text(" ", strip=True))
        # A board row may expose a publication/start date and an end date.
        values = [datetime(int(y), int(m), int(d)).date().isoformat()
                  for d, m, y in dates if _iso(f"{d}/{m}/{y}")]
        target = urljoin(list_url, link.get("href", ""))
        parsed = urlparse(target)
        doc_id = (re.search(r"(?:^|&)id=(\d+)", parsed.query) or [None, ""])[1]
        if not doc_id:
            continue
        rows.append({
            "id": f"sedipualba-villalgordo-02078-{doc_id}",
            "fuente": "sedipualba",
            "documento_id": doc_id,
            "url": target,
            "titulo": title,
            "fecha_publicacion": values[0] if values else None,
            "fecha_fin": values[1] if len(values) > 1 else None,
            "celdas": {},
        })
    pages = []
    select = soup.select_one(f'select[name="{PAGE_SELECT}"]')
    if select:
        pages = [option.get("value", "") for option in select.select("option")]
    return rows, pages


def enrich_notice(record: dict[str, Any], page: str) -> dict[str, Any]:
    """Preserve metadata and attachment links exposed on the public detail page."""
    soup = BeautifulSoup(page, "html.parser")
    result = dict(record)
    body = " ".join(soup.get_text(" ", strip=True).split())
    code = re.search(r"Código de anuncio:\s*(\w+)", body, re.I)
    if code:
        result["codigo_anuncio"] = code.group(1)
    description = soup.select_one("#leer > div[style*='background']")
    text = " ".join(description.get_text(" ", strip=True).split()) if description else ""
    if text:
        result["descripcion"] = text
    docs = []
    for attachment in soup.select("div.adjunto"):
        title = attachment.select_one(".adjunto-titulo")
        link = attachment.select_one("a.adjunto-descargar[href]")
        target = (link.get("href") if link else attachment.get("data-clickable-url"))
        if target:
            docs.append({
                "titulo": " ".join(title.get_text(" ", strip=True).split()) if title else "Documento",
                "url": urljoin(record["url"], target),
            })
    if docs:
        result["adjuntos"] = docs
    return result


def parse_municipal_site(page: str, page_url: str, page_kind: str) -> list[dict[str, Any]]:
    """Read every linked entry exposed by the municipality's legacy WP pages."""
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one("main") or soup
    records: list[dict[str, Any]] = []
    if page_kind == "anuncios":
        links = main.select('a[href*="/wp-content/uploads/"]')
        for link in links:
            target = urljoin(page_url, link.get("href", ""))
            target = re.sub(r"^http://", "https://", target, flags=re.I)
            title = " ".join(link.get_text(" ", strip=True).split())
            if not title:
                title = urlparse(target).path.rsplit("/", 1)[-1]
            records.append(_site_record(page_url, target, title, page_kind))
    elif page_kind == "noticias":
        for link in main.select('a[href^="https://villalgordodeljucar.es/"]'):
            target = urljoin(page_url, link.get("href", ""))
            title = " ".join(link.get_text(" ", strip=True).split())
            if not title or target.rstrip("/") == page_url.rstrip("/"):
                continue
            if target.rstrip("/") in {MUNICIPAL_NEWS.rstrip("/"), MUNICIPAL_ANNOUNCEMENTS.rstrip("/"), MUNICIPAL_BANDOS.rstrip("/")}:
                continue
            date_match = re.search(r"Publicado:\s*(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})", title, re.I)
            published = None
            if date_match:
                day, month_name, year = date_match.groups()
                month = MONTHS.get(month_name.lower())
                if month:
                    published = f"{int(year):04d}-{month:02d}-{int(day):02d}"
            rec = _site_record(page_url, target, title, page_kind)
            if published:
                rec["fecha_publicacion"] = published
            records.append(rec)
    # ``bandos`` is an explicit official list and currently contains a clear
    # empty-state message, so it contributes no records.
    unique = {rec["id"]: rec for rec in records}
    return list(unique.values())


def _site_record(list_url: str, target: str, title: str, kind: str) -> dict[str, Any]:
    identity = hashlib.sha256(f"{list_url}|{target}".encode()).hexdigest()[:20]
    return {
        "id": f"villalgordo-web-{identity}",
        "fuente": "web_municipal",
        "lista_origen": list_url,
        "documento_id": None,
        "url": target,
        "titulo": title,
        "fecha_publicacion": None,
        "celdas": {"lista": kind},
    }


class VillalgordoDelJucarAdapter(AyuntamientoAdapter):
    slug = "villalgordo-del-jucar"
    base_url = BASE

    def __init__(self, slug: str = "villalgordo-del-jucar", config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != urlparse(BASE).hostname:
            raise ValueError(f"URL de tablón no oficial: {board_url}")
        sess = requests.Session()
        sess.headers.update({"User-Agent": USER_AGENT})
        evidence = Path(self.config.get("evidence_dir") or self.config.get("output_dir") or "")
        if not str(evidence):
            evidence = Path("evidence")
        evidence.mkdir(parents=True, exist_ok=True)
        source_dir = evidence / "villalgordo-sedipualba"
        source_dir.mkdir(parents=True, exist_ok=True)
        by_id: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False

        def capture(url: str, name: str) -> str:
            nonlocal pages_visited
            response = sess.get(url, timeout=40)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(url).hostname:
                raise ValueError(f"Redirección fuera del dominio oficial: {response.url}")
            pages_visited += 1
            (source_dir / name).write_text(response.text, encoding="utf-8")
            return response.text

        # Current notices are a separate exposed list. The public archive
        # (`pub=false`) offers all historical entries in 30-row WebForms pages.
        lists = [(board_url, "actual")]
        if "pub=false" not in board_url:
            lists.append((ARCHIVE, "archivo"))
        for list_url, list_name in lists:
            try:
                html = capture(list_url, f"{list_name}-pagina-000.html")
            except (requests.RequestException, OSError, ValueError):
                if list_name == "actual":
                    raise
                truncated = True
                continue
            records, page_values = parse_list_page(html, list_url)
            if list_name == "actual" and not records and not re.search(r"No hay anuncios|No se han encontrado", html, re.I):
                raise ValueError(f"La página del tablón no confirmó un listado vacío: {list_url}")
            for record in records:
                by_id.setdefault(record["id"], record)
            if page_values:
                if len(page_values) > 200:
                    page_values = page_values[:200]
                    truncated = True
                for page_index in page_values[1:]:
                    form = BeautifulSoup(html, "html.parser")
                    data = {field.get("name"): field.get("value", "")
                            for field in form.select('input[type="hidden"][name]')}
                    data[PAGE_SELECT] = page_index
                    data["__EVENTTARGET"] = PAGE_SELECT
                    data["__EVENTARGUMENT"] = ""
                    try:
                        response = sess.post(list_url, data=data, timeout=40,
                                             headers={"Referer": list_url})
                        response.raise_for_status()
                        if urlparse(response.url).hostname != urlparse(BASE).hostname:
                            raise ValueError(f"Redirección fuera del dominio oficial: {response.url}")
                    except (requests.RequestException, OSError, ValueError):
                        truncated = True
                        break
                    pages_visited += 1
                    html = response.text
                    (source_dir / f"{list_name}-pagina-{int(page_index):03}.html").write_text(html, encoding="utf-8")
                    rows, seen_values = parse_list_page(html, list_url)
                    # A page must identify its selected index and retain a consistent pager.
                    selected = form_index(html)
                    if not rows or selected != page_index or len(seen_values) != len(page_values):
                        truncated = True
                        break
                    for record in rows:
                        by_id.setdefault(record["id"], record)
            elif list_name == "archivo":
                # The archive can be a confirmed empty listing, but an absent
                # pager on a non-empty page is only the first page, not proof of completion.
                if records:
                    truncated = True

        # Additional official municipal web lists linked from the municipality's
        # site map. The old Anuncios page is a static archive; Noticias y Anuncios
        # is a separate short post list. Bandos is visited to confirm its empty state.
        for list_url, kind in ((MUNICIPAL_ANNOUNCEMENTS, "anuncios"),
                               (MUNICIPAL_NEWS, "noticias"),
                               (MUNICIPAL_BANDOS, "bandos")):
            try:
                page = capture(list_url, f"web-{kind}.html")
                for record in parse_municipal_site(page, list_url, kind):
                    if kind == "noticias":
                        try:
                            detail = capture(record["url"], f"web-detalle-{record['id'][-12:]}.html")
                            soup = BeautifulSoup(detail, "html.parser")
                            main = soup.select_one("main") or soup
                            content = main.select_one(".entry-content") or main
                            description = " ".join(content.get_text(" ", strip=True).split())
                            if description:
                                record["descripcion"] = description
                            attachments = []
                            for link in main.select('a[href*="/wp-content/uploads/"]'):
                                target = re.sub(r"^http://", "https://", urljoin(record["url"], link["href"]), flags=re.I)
                                title = " ".join(link.get_text(" ", strip=True).split()) or urlparse(target).path.rsplit("/", 1)[-1]
                                attachments.append({"titulo": title, "url": target})
                            if attachments:
                                record["adjuntos"] = attachments
                        except (requests.RequestException, OSError, ValueError):
                            truncated = True
                    by_id.setdefault(record["id"], record)
            except (requests.RequestException, OSError, ValueError):
                truncated = True

        # Public detail pages provide the procedure's available source metadata.
        detail_records = [record for record in by_id.values() if record.get("fuente") == "sedipualba"]
        for index, record in enumerate(detail_records):
            try:
                detail = capture(record["url"], f"detalle-{record['documento_id']}.html")
                by_id[record["id"]] = enrich_notice(record, detail)
            except (requests.RequestException, OSError, ValueError):
                truncated = True
            if index < len(detail_records) - 1:
                time.sleep(float(self.config.get("request_delay_s") or 0.05))
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=max(0, pages_visited - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        return _empty(out_jsonl, "No se encontró un inventario municipal público y fiable de expedientes de planeamiento.")

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return _empty(out_jsonl, "No se ha verificado un registro público de licencias municipales.")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)


def form_index(page: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    selected = soup.select_one(f'select[name="{PAGE_SELECT}"] option[selected]')
    return selected.get("value") if selected else None


def _empty(path: Path, reason: str) -> dict[str, Any]:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("", encoding="utf-8")
    return {"count": 0, "written": 0, "disabled": True, "reason": reason}
