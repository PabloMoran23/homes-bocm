"""Public municipal notice archives and planning register for Feria."""
from __future__ import annotations

import hashlib
import html
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_BOARD = "https://feria.es/tablon.php?ini=0"
MUNICIPAL_BOP = "https://feria.es/bop.php"
MUNICIPAL_ATOM = "https://feria.es/atomtablon.php"
GESTIONA_BOARD = "https://feria.sedelectronica.es/board/"
PLANNING_DETAIL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/34703"
PLANNING_REGISTER = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
USER_AGENT = "homes-municipio-feria/1.0"
_DATE = re.compile(r"^(\d{1,2})-(\d{1,2})-(\d{4})\s*\.\s*(.+)$", re.S)
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_PAGE_ID = re.compile(r"(?:^|/)ver\.php\?pag=(\d+)")
MAX_ARCHIVE_PAGES = 1000
MAX_DETAIL_PAGES = 2000


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value or "")).strip()


def _iso_dmy(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _stable_id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]
    return f"feria-anuncio-{source}-{digest}"


def parse_municipal_archive_page(page: str, page_url: str) -> list[dict[str, Any]]:
    """Parse one official feria.es Tablón page without filtering its contents."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="ver.php?pag="]'):
        parsed_url = urljoin(page_url, anchor.get("href", ""))
        if urlparse(parsed_url).hostname != "feria.es":
            continue
        match = _PAGE_ID.search(parsed_url)
        text = _clean(anchor.get_text(" ", strip=True))
        date_title = _DATE.match(text)
        if not match or not date_title:
            continue
        page_id = match.group(1)
        try:
            day, month, year = (int(value) for value in date_title.group(1, 2, 3))
            publication = date(year, month, day).isoformat()
        except ValueError:
            continue
        title = _clean(date_title.group(4))
        if not title:
            continue
        records.setdefault(page_id, {
            "id": _stable_id("web", page_id),
            "fuente": "tablon_municipal",
            "sede": "feria.es",
            "documento_id": page_id,
            "url": parsed_url,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": publication,
        })
    return list(records.values())


def _archive_page_status(page: str) -> tuple[bool, bool]:
    soup = BeautifulSoup(page, "html.parser")
    official_heading = any("tablón de anuncios" in _clean(node.get_text(" ", strip=True)).casefold()
                           for node in soup.select("h1, h2, #titulo"))
    pagination = soup.select_one('nav[aria-label="paginacion"]')
    if not official_heading or pagination is None:
        return False, False
    next_item = next((li for li in pagination.select("li")
                      if "siguientes" in _clean(li.get_text(" ", strip=True)).casefold()), None)
    return True, bool(next_item and "disabled" in (next_item.get("class") or []))


def parse_municipal_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    """Add description and source links published on the notice detail page."""
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.select_one("h3")
    if heading:
        record["titulo"] = _clean(heading.get_text(" ", strip=True)) or record["titulo"]
    content = soup.select_one("#agrandar") or soup.select_one(".contenidop") or soup.select_one("#contenido") or soup.body or soup
    paragraphs = [_clean(node.get_text(" ", strip=True)) for node in content.select("p")]
    paragraphs = [value for value in paragraphs if value and value != record.get("titulo")]
    if paragraphs:
        record["descripcion"] = "\n".join(dict.fromkeys(paragraphs))
    links: dict[str, str] = {}
    for anchor in content.select("a[href]"):
        href = urljoin(record["url"], anchor.get("href", ""))
        label = _clean(anchor.get_text(" ", strip=True))
        if urlparse(href).scheme in ("http", "https") and href != record["url"]:
            links.setdefault(href, label)
    if links:
        record["enlaces"] = [
            {"titulo": label, "url": href} for href, label in links.items()
        ]
        attachments = {
            href: label for href, label in links.items()
            if re.search(r"\.(?:pdf|docx?|xlsx?|odt)(?:$|[?#])", href, re.I)
            or "/admin/admin_pag.php" in href
            or "download" in urlparse(href).path.lower()
        }
        if attachments:
            record["enlaces_adjuntos"] = [
                {"titulo": label, "url": href} for href, label in attachments.items()
            ]
    return record


def parse_municipal_atom(page: str) -> list[dict[str, Any]]:
    """Parse the municipality's public Atom view of the notice board."""
    root = ET.fromstring(page)
    namespace = {"a": "http://www.w3.org/2005/Atom"}
    if root.tag != "{http://www.w3.org/2005/Atom}feed":
        raise ValueError("feria.es Atom endpoint did not return an Atom feed")
    records = []
    for entry in root.findall("a:entry", namespace):
        entry_id = (entry.findtext("a:id", default="", namespaces=namespace)).strip()
        title = _clean(entry.findtext("a:title", default="", namespaces=namespace))
        link = next((node.get("href") for node in entry.findall("a:link", namespace)
                     if node.get("rel") == "alternate" and node.get("href")), None)
        match = re.search(r"(?:^|:)\d+$", entry_id)
        doc_id = match.group(0).lstrip(":") if match else None
        if not title or not link or not doc_id:
            raise ValueError("feria.es Atom entry is missing its stable notice ID, title or link")
        records.append({
            "id": _stable_id("atom", entry_id), "fuente": "tablon_atom",
            "sede": "feria.es", "documento_id": doc_id,
            "url": urljoin("https://feria.es/", link), "titulo": title,
            "id_atom": entry_id,
        })
    return records


def parse_municipal_bop_page(page: str, page_url: str = MUNICIPAL_BOP) -> list[dict[str, Any]]:
    """Parse Feria's dedicated BOP listing and its municipal announcement links."""
    soup = BeautifulSoup(page, "html.parser")
    if "boletín oficial de la provincia" not in _clean(soup.get_text(" ", strip=True)).casefold():
        raise ValueError("feria.es BOP page no longer identifies the provincial gazette listing")
    records: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="id_anuncio="]'):
        url = urljoin(page_url, anchor.get("href", ""))
        if urlparse(url).hostname != "www.dip-badajoz.es":
            continue
        query = parse_qs(urlparse(url).query)
        notice_id = query.get("id_anuncio", [""])[0]
        requested = query.get("FechaSolicitada", [""])[0]
        label = _clean(anchor.get_text(" ", strip=True))
        ref_title = re.match(r"\[(\d{1,5}/\d{4})\]\s*(.+)", label)
        if not notice_id.isdigit() or not re.fullmatch(r"\d{12}", requested) or not ref_title:
            continue
        try:
            publication = date(int(requested[:4]), int(requested[4:6]), int(requested[6:8])).isoformat()
        except ValueError:
            continue
        identity = f"dip-badajoz-bop:{notice_id}"
        records.setdefault(notice_id, {
            "id": _stable_id("bop", identity), "fuente": "tablon_bop_municipal",
            "sede": "dip-badajoz.es", "documento_id": ref_title.group(1),
            "expediente": ref_title.group(1), "url": url, "url_listado": page_url,
            "titulo": _clean(ref_title.group(2)), "fecha_publicacion": publication,
        })
    return list(records.values())


def parse_municipal_bop_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    title = soup.select_one("p.nivel4") or soup.select_one("h2") or soup.select_one("h3")
    if title:
        record["titulo"] = _clean(title.get_text(" ", strip=True)) or record["titulo"]
    category = [
        _clean(node.get_text(" ", strip=True))
        for node in soup.select("p.nivel1, p.nivel2, p.nivel3")
    ]
    if category:
        record["categoria"] = " / ".join(category)
    paragraphs = [_clean(node.get_text(" ", strip=True)) for node in soup.select("p")]
    ignored = set(category + [record["titulo"], "BOLETÍN OFICIAL DE LA PROVINCIA"])
    description = [value for value in paragraphs if value and value not in ignored]
    if description:
        record["descripcion"] = "\n".join(dict.fromkeys(description))
    return record


def parse_sitex_planning(page: str, source_url: str = PLANNING_DETAIL) -> list[dict[str, Any]]:
    """Parse the municipal instrument register entry maintained by SITEX."""
    soup = BeautifulSoup(page, "html.parser")
    values: dict[str, str] = {}
    for table in soup.find_all("table"):
        for tr in table.select("tr"):
            cells = [_clean(cell.get_text(" ", strip=True)) for cell in tr.select("th, td")]
            if len(cells) >= 2:
                values[cells[0]] = cells[1]
    title = values.get("Figura urbanística")
    area = values.get("Ámbito territorial")
    if not title or not area or "Feria" not in area:
        raise ValueError("SITEX response did not identify a Feria planning instrument")
    identity = "SITEX:" + values.get("Referencia", "")
    if identity == "SITEX:":
        raise ValueError("SITEX planning entry has no stable reference")
    steps = []
    table = soup.find(id="tablaCalificacionplaneamientostramit")
    if table:
        for tr in table.select("tr"):
            cells = [_clean(cell.get_text(" ", strip=True)) for cell in tr.select("th, td")]
            if len(cells) >= 2 and _iso_dmy(cells[0]):
                steps.append({"fecha": _iso_dmy(cells[0]), "procedimiento": cells[1]})
    return [{
        "id": "feria-sitex-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
        "municipio": "Feria", "codigo_ine": "06049", "titulo": title,
        "tipo": "instrumento de planeamiento", "fase": values.get("Estado"),
        "url": source_url, "source": "ayuntamiento", "origen": "SITEX",
        "referencia": identity.split(":", 1)[-1], "ambito": area,
        "equipo_redactor": values.get("Equipo redactor"), "tramites": steps,
        "publication_ready": False, "geometry_status": "unavailable",
        "lat": None, "lon": None,
    }]


def parse_sitex_register(page: str, source_url: str = PLANNING_REGISTER) -> list[dict[str, str]]:
    """Return every Feria row from SITEX's complete public instrument register."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.find(id="registros")
    if table is None:
        raise ValueError("SITEX public instrument register table is missing")
    rows: dict[str, dict[str, str]] = {}
    for tr in table.select("tr"):
        cells = [_clean(cell.get_text(" ", strip=True)) for cell in tr.select("th, td")]
        if len(cells) < 5 or cells[3].casefold() != "feria":
            continue
        anchor = tr.select_one('a[href*="ptofigura="]')
        if not anchor:
            raise ValueError("SITEX Feria register row has no instrument detail link")
        detail_url = urljoin(source_url, anchor.get("href", ""))
        figure_id = parse_qs(urlparse(detail_url).query).get("ptofigura", [""])[0]
        if not figure_id.isdigit():
            raise ValueError("Unexpected SITEX instrument link")
        rows.setdefault(figure_id, {
            "id": figure_id, "url": f"https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/{figure_id}",
            "registro": cells[0], "fecha_registro": _iso_dmy(cells[1]),
            "referencia": cells[2], "estado": cells[4],
        })
    if not rows:
        raise ValueError("SITEX register contains no Feria instruments")
    return list(rows.values())


def _fetch(url: str, *, timeout: float = 35, user_agent: str = USER_AGENT) -> str:
    request = Request(url, headers={"User-Agent": user_agent})
    with urlopen(request, timeout=timeout) as response:
        body = response.read(4_000_001)
        if len(body) > 4_000_000:
            raise ValueError(f"Source page too large: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def _title_key(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", normalized).strip()


def _same_notice(left: dict[str, Any], right: dict[str, Any]) -> bool:
    if left.get("fecha_publicacion") != right.get("fecha_publicacion"):
        return False
    ignored = {"para", "del", "las", "los", "una", "uno", "por", "que", "de", "la", "el", "y", "a", "en"}
    a = {token[:5] for token in _title_key(str(left.get("titulo", ""))).split() if token not in ignored and len(token) > 2}
    b = {token[:5] for token in _title_key(str(right.get("titulo", ""))).split() if token not in ignored and len(token) > 2}
    smaller, larger = (a, b) if len(a) <= len(b) else (b, a)
    shared = len(smaller & larger)
    return bool(len(smaller) >= 3 and shared >= 4 and shared / len(smaller) >= 0.65)


def read_sources(
    board_url: str,
    *,
    fetch: Callable[[str], str] = _fetch,
    board_reader: Callable[..., BoardResult] = read_board,
    max_pages: int = MAX_ARCHIVE_PAGES,
    max_details: int = MAX_DETAIL_PAGES,
) -> BoardResult:
    """Return the deduplicated union of municipal Tablón, Atom, BOP and sede sources."""
    rows_by_id: dict[str, dict[str, Any]] = {}
    truncated = False
    visited_pages: set[str] = set()
    offset = 0
    pages = 0
    while pages < max_pages:
        page_url = f"https://feria.es/tablon.php?ini={offset}"
        if page_url in visited_pages:
            truncated = True
            break
        visited_pages.add(page_url)
        try:
            page = fetch(page_url)
        except Exception:
            truncated = True
            break
        valid_page, next_disabled = _archive_page_status(page)
        if not valid_page:
            truncated = True
            break
        page_rows = parse_municipal_archive_page(page, page_url)
        pages += 1
        if not page_rows:
            # An empty response after notices is terminal only if the official
            # archive page itself remains valid and disables its next control.
            if not rows_by_id or not next_disabled:
                truncated = True
            break
        for row in page_rows:
            rows_by_id.setdefault(row["id"], row)
        offset += 10
    else:
        truncated = True

    if pages and len(visited_pages) == pages and page_rows and pages >= max_pages:
        truncated = True

    detail_rows = list(rows_by_id.values())
    if len(detail_rows) > max_details:
        detail_rows = detail_rows[:max_details]
        truncated = True
    visited_details = 0
    for record in detail_rows:
        visited_details += 1
        try:
            detail = fetch(record["url"])
            parse_municipal_detail(detail, record)
        except Exception:
            truncated = True

    # The official Atom view exposes the latest board entries in a second
    # format. Merge by the municipal notice ID and keep any additional entries.
    try:
        atom_rows = parse_municipal_atom(fetch(MUNICIPAL_ATOM))
        by_document = {str(row.get("documento_id")): row for row in rows_by_id.values()}
        for row in atom_rows:
            original = by_document.get(str(row["documento_id"]))
            if original:
                original.setdefault("fuentes_alternativas", []).append({
                    "id": row["id"], "url": row["url"], "titulo": row["titulo"], "id_atom": row["id_atom"],
                })
            else:
                visited_details += 1
                try:
                    parse_municipal_detail(fetch(row["url"]), row)
                except Exception:
                    truncated = True
                rows_by_id.setdefault(row["id"], row)
    except Exception:
        truncated = True

    # feria.es hosts a dedicated page of municipal BOP notices. It is separate
    # from the general BOP search, which remains outside this adapter's scope.
    try:
        bop_rows = parse_municipal_bop_page(fetch(MUNICIPAL_BOP))
    except Exception:
        bop_rows = []
        truncated = True
    for record in bop_rows:
        visited_details += 1
        try:
            parse_municipal_bop_detail(fetch(record["url"]), record)
        except Exception:
            truncated = True
        match = next((candidate for candidate in rows_by_id.values() if _same_notice(candidate, record)), None)
        if match:
            match.setdefault("fuentes_alternativas", []).append({
                "id": record["id"], "url": record["url"], "titulo": record["titulo"],
                "fecha_publicacion": record["fecha_publicacion"], "expediente": record["expediente"],
                "categoria": record.get("categoria"), "descripcion": record.get("descripcion"),
            })
        else:
            rows_by_id.setdefault(record["id"], record)

    shared_clicks = 0
    try:
        configured_gestiona_url = board_url if urlparse(board_url).hostname == "feria.sedelectronica.es" else GESTIONA_BOARD
        gestiona = board_reader(configured_gestiona_url)
        shared_clicks = gestiona.clicks
        truncated = truncated or gestiona.truncated
        for row in gestiona.anuncios:
            match = next((candidate for candidate in rows_by_id.values() if _same_notice(candidate, row)), None)
            if match:
                match.setdefault("fuentes_alternativas", []).append({
                    "id": row.get("id"), "url": row.get("url"), "titulo": row.get("titulo"),
                    "fecha_publicacion": row.get("fecha_publicacion"),
                    "categoria": row.get("categoria"), "procedimiento": row.get("procedimiento"),
                    "expediente": row.get("expediente"), "descripcion": row.get("descripcion"),
                })
            else:
                record = dict(row)
                record["id"] = _stable_id("gestiona", str(row.get("id") or row.get("url") or row.get("titulo")))
                rows_by_id.setdefault(record["id"], record)
    except Exception:
        truncated = True

    # Keep source order stable; all IDs are source-specific and globally namespaced.
    return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()),
                       clicks=pages + visited_details + shared_clicks, truncated=truncated)


class FeriaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://feria.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_sources(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        register_url = str(self.config.get("planning_register_url") or PLANNING_REGISTER)
        user_agent = str(self.config.get("user_agent") or USER_AGENT)
        register = parse_sitex_register(_fetch(register_url, user_agent=user_agent), register_url)
        rows = []
        for entry in register:
            parsed = parse_sitex_planning(_fetch(entry["url"], user_agent=user_agent), entry["url"])
            parsed[0]["registro"] = entry["registro"]
            parsed[0]["fecha_registro"] = entry["fecha_registro"]
            rows.extend(parsed)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": register_url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
