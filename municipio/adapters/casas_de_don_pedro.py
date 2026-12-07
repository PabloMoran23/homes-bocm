"""Municipal notice archive and verified planning record for Casas de Don Pedro."""
from __future__ import annotations

import json
import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_HOST = "accede.dip-badajoz.es"
MUNICIPAL_BOARD = "https://casasdedonpedro.es/tablon.php"
MUNICIPAL_ATOM = "https://casasdedonpedro.es/atomtablon.php"
ANNOUNCEMENTS_PAGE = "https://casasdedonpedro.es/plantilla.php?enlace=residuos2023"
SITEX_PAGE = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39027"
USER_AGENT = "homes-municipio-casas-de-don-pedro/1.0"
MAX_LISTING_PAGES = 100
MAX_EXPEDIENTES = 1000
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})")


def iso_date(value: str | None) -> str | None:
    value = (value or "").strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}", value):
        try:
            return datetime.fromisoformat(value[:10]).date().isoformat()
        except ValueError:
            return None
    match = _DMY.match(value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_expedientes(page: str, page_url: str) -> list[dict[str, str]]:
    """Parse all archive expediente rows without category or date filters."""
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for row in soup.select('tr[id^="exp_"]'):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
        link = row.select_one('a[href*="expId="]')
        if not link or len(cells) < 7:
            continue
        href = urljoin(page_url, link["href"])
        query = dict(item.split("=", 1) for item in urlparse(href).query.split("&") if "=" in item)
        exp_id = query.get("expId") or row.get("id", "").removeprefix("exp_")
        if not exp_id.isdigit():
            continue
        records.append({
            "expediente_id": exp_id,
            "anio": cells[0],
            "codigo": cells[1],
            "categoria": cells[2],
            "titulo_expediente": link.get_text(" ", strip=True),
            "fecha_creacion": iso_date(cells[4]),
            "fecha_publicacion": iso_date(cells[5]),
            "estado": cells[6],
            "url": href,
        })
    return records


def next_listing_url(page: str, page_url: str) -> str | None:
    """Find explicit next-page controls if the archive is ever paginated."""
    soup = BeautifulSoup(page, "html.parser")
    for anchor in soup.select('a[href]'):
        label = " ".join((anchor.get_text(" ", strip=True), anchor.get("title", ""), anchor.get("aria-label", ""))).strip().lower()
        if label in {"siguiente", "next", "siguiente página", "página siguiente", "›", "»", ">"}:
            target = urljoin(page_url, anchor["href"])
            if urlparse(target).hostname == BOARD_HOST:
                return target
    return None


def _walk_listing_pages(start_url: str, fetch) -> tuple[list[dict[str, str]], int, bool]:
    """Collect every archive page, stopping safely on loops, failures, or caps."""
    url = start_url
    seen_urls: set[str] = set()
    by_id: dict[str, dict[str, str]] = {}
    pages = 0
    truncated = False
    while url:
        if url in seen_urls or pages >= MAX_LISTING_PAGES:
            truncated = True
            break
        seen_urls.add(url)
        try:
            response = fetch(url)
        except Exception:  # noqa: BLE001 - preserve partial archive reads
            truncated = True
            break
        if response.status_code != 200 or urlparse(response.url).hostname != BOARD_HOST:
            truncated = True
            break
        page = response.text
        pages += 1
        rows = parse_expedientes(page, response.url)
        for row in rows:
            by_id.setdefault(row["expediente_id"], row)
        if len(by_id) > MAX_EXPEDIENTES:
            truncated = True
            break
        url = next_listing_url(page, response.url)
    return list(by_id.values()), pages, truncated


def parse_detail(page: str, expediente: dict[str, str], detail_url: str) -> list[dict[str, str | None]]:
    """Return every published document in an expediente, preserving source metadata."""
    soup = BeautifulSoup(page, "html.parser")
    docs: list[dict[str, str | None]] = []
    for row in soup.select('tr[id^="doc_"]'):
        link = row.select_one('a[href*="documento="]')
        if not link:
            continue
        doc_id = row.get("id", "").removeprefix("doc_")
        if not doc_id.isdigit():
            continue
        cells = row.find_all("td", recursive=False)
        publication = cells[1].get_text(" ", strip=True) if len(cells) > 1 else ""
        doc_url = urljoin(detail_url, link["href"])
        evidence = row.select_one('a[href*="verificarDocumentos.do"]')
        docs.append({
            "id": f"casas-de-don-pedro-sede-doc-{doc_id}",
            "fuente": "sede_dip_badajoz",
            "documento_id": doc_id,
            "expediente_id": expediente["expediente_id"],
            "expediente": f'{expediente["anio"]}/{expediente["codigo"]}',
            "titulo": link.get_text(" ", strip=True),
            "categoria": expediente["categoria"],
            "procedimiento": expediente["categoria"],
            "fecha_publicacion": iso_date(publication),
            "fecha_publicacion_expediente": expediente["fecha_publicacion"],
            "fecha_creacion_expediente": expediente["fecha_creacion"],
            "estado_expediente": expediente["estado"],
            "url": doc_url,
            "url_expediente": detail_url,
            "url_evidencia": urljoin(detail_url, evidence["href"]) if evidence else None,
        })
    if docs:
        return docs
    # Some published expediente entries have no separate document row.
    return [{
        "id": f'casas-de-don-pedro-sede-exp-{expediente["expediente_id"]}',
        "fuente": "sede_dip_badajoz",
        "documento_id": None,
        "expediente_id": expediente["expediente_id"],
        "expediente": f'{expediente["anio"]}/{expediente["codigo"]}',
        "titulo": expediente["titulo_expediente"],
        "categoria": expediente["categoria"],
        "procedimiento": expediente["categoria"],
        "fecha_publicacion": expediente["fecha_publicacion"],
        "fecha_publicacion_expediente": expediente["fecha_publicacion"],
        "fecha_creacion_expediente": expediente["fecha_creacion"],
        "estado_expediente": expediente["estado"],
        "url": detail_url,
        "url_expediente": detail_url,
        "url_evidencia": None,
    }]


def parse_atom_feed(feed: str, feed_url: str) -> list[dict]:
    """Parse all entries exposed by the municipality's dedicated Atom board feed."""
    root = ElementTree.fromstring(feed)
    namespace = "{http://www.w3.org/2005/Atom}"
    rows = []
    for entry in root.findall(f"{namespace}entry"):
        title_node = entry.find(f"{namespace}title")
        title = " ".join("".join(title_node.itertext()).split()) if title_node is not None else ""
        if not title:
            continue
        link = entry.find(f"{namespace}link")
        url = urljoin(feed_url, link.get("href")) if link is not None and link.get("href") else feed_url
        id_node = entry.find(f"{namespace}id")
        source_id = "".join(id_node.itertext()).strip() if id_node is not None else url
        date_node = entry.find(f"{namespace}published")
        if date_node is None:
            date_node = entry.find(f"{namespace}updated")
        published = "".join(date_node.itertext()).strip() if date_node is not None else ""
        category = entry.find(f"{namespace}category")
        summary = entry.find(f"{namespace}summary")
        if summary is None:
            summary = entry.find(f"{namespace}content")
        identity = hashlib.sha256(source_id.encode()).hexdigest()[:20]
        rows.append({
            "id": f"casas-de-don-pedro-web-atom-{identity}",
            "fuente": "web_municipal_atom",
            "titulo": title,
            "categoria": category.get("term") if category is not None else "Tablón de Anuncios",
            "procedimiento": category.get("term") if category is not None else None,
            "descripcion": " ".join("".join(summary.itertext()).split()) if summary is not None else None,
            "fecha_publicacion": iso_date(published[:10]),
            "url": url,
            "url_fuente": feed_url,
        })
    return rows


def parse_static_announcements(page: str, page_url: str) -> list[dict]:
    """Read published documents from the municipal website's Anuncios section."""
    soup = BeautifulSoup(page, "html.parser")
    main = next((node for node in soup.select(".contenidop") if "Ordenanza Municipal Reguladora" in node.get_text(" ", strip=True)), None)
    if main is None:
        return []
    rows = []
    for anchor in main.select('a[href]'):
        target = urljoin(page_url, anchor["href"])
        if urlparse(target).hostname not in {"casasdedonpedro.es", "www.casasdedonpedro.es"}:
            continue
        if "/repositorio/" not in urlparse(target).path:
            continue
        title = anchor.get_text(" ", strip=True)
        identity = hashlib.sha256(target.split("#", 1)[0].encode()).hexdigest()[:20]
        rows.append({
            "id": f"casas-de-don-pedro-web-anuncio-{identity}",
            "fuente": "web_municipal_anuncios",
            "titulo": title,
            "categoria": "Anuncios",
            "procedimiento": "Ordenanza Recogida de Residuos",
            "descripcion": "Documentación municipal sobre la Ordenanza Municipal Reguladora del servicio de recogida de residuos.",
            "url": target,
            "url_fuente": page_url,
        })
    return rows


def _write_jsonl(path: Path, rows: list[dict]) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return {"status": "ok", "rows": len(rows)}


class CasasDeDonPedroAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != BOARD_HOST:
            raise ValueError(f"URL de tablón no oficial: {board_url}")
        headers = {"User-Agent": self.config.get("user_agent", USER_AGENT)}
        fetch = lambda url: requests.get(url, timeout=35, headers=headers)
        expedientes, pages, truncated = _walk_listing_pages(board_url, fetch)
        by_id: dict[str, dict] = {}
        clicks = max(0, pages - 1)

        def read_expediente(expediente):
            try:
                response = fetch(expediente["url"])
                if response.status_code != 200 or urlparse(response.url).hostname != BOARD_HOST:
                    return expediente["expediente_id"], [], True
                return expediente["expediente_id"], parse_detail(response.text, expediente, response.url), False
            except Exception:  # noqa: BLE001 - keep all successfully captured pages
                return expediente["expediente_id"], [], True

        # A small fixed pool keeps the several-year public archive practical to
        # read while preserving deterministic output order via executor.map.
        with ThreadPoolExecutor(max_workers=6) as pool:
            for _, rows, failed in pool.map(read_expediente, expedientes):
                truncated = truncated or failed
                clicks += 1
                for row in rows:
                    by_id.setdefault(row["id"], row)
        # The town's standalone CMS notice board and its dedicated Atom channel
        # are additional official sources. The present empty board is explicit;
        # future unrecognized non-empty content is treated as a coverage gap.
        for source_url, parser in (
            (MUNICIPAL_BOARD, None),
            (MUNICIPAL_ATOM, lambda value, url: parse_atom_feed(value, url)),
            (ANNOUNCEMENTS_PAGE, lambda value, url: parse_static_announcements(value, url)),
        ):
            try:
                response = fetch(source_url)
                if response.status_code != 200 or urlparse(response.url).hostname not in {"casasdedonpedro.es", "www.casasdedonpedro.es"}:
                    truncated = True
                    continue
                if parser:
                    rows = parser(response.text, response.url)
                else:
                    page_text = BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True)
                    if "No hay información" in page_text:
                        rows = []
                    else:
                        # The CMS page has no stable exposed listing selector in
                        # the empty state, so do not mark unseen entries complete.
                        rows = []
                        truncated = True
                for row in rows:
                    by_id.setdefault(row["id"], row)
            except Exception:  # noqa: BLE001 - any unavailable source is partial coverage
                truncated = True
        if not expedientes:
            # Only the platform's explicit empty-result state proves completeness.
            try:
                response = fetch(board_url)
                if "No se han encontrado expedientes" not in response.text:
                    truncated = True
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(SITEX_PAGE, timeout=35, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "sitex.juntaex.es":
            raise ValueError("Redirección inesperada en SITEX")
        soup = BeautifulSoup(response.text, "html.parser")
        text = soup.get_text(" ", strip=True)
        if "Casas de Don Pedro" not in text or "NNSS.M-005" not in text or "Modificación puntual nº 1/2014" not in text:
            raise ValueError("La ficha de planeamiento SITEX NNSS.M-005 ya no coincide con la ficha verificada")
        title = "Modificación puntual nº 1/2014 de las Normas Subsidiarias de Planeamiento Municipal (NNSS.M-005)"
        row = {
            "id": "casas-de-don-pedro-sitex-nnss-m-005",
            "municipio": "Casas de Don Pedro",
            "codigo_ine": "06033",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "estado": "Vigente",
            "fecha_acuerdo": "2015-06-25",
            "fecha_publicacion": "2015-09-14",
            "url": SITEX_PAGE,
            "source": "SITEX Junta de Extremadura",
            "origen": "registro_autonomico_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        return _write_jsonl(Path(out_jsonl), [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return _write_jsonl(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
