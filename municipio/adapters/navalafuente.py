"""Public municipal notice archives and planning documents for Navalafuente."""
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


SITE = "https://www.navalafuente.org"
TABLON = SITE + "/ciudadanos/tablon-municipal/"
BANDOS = SITE + "/bandos/"
BOLETINES = SITE + "/tu-ayuntamiento/publicaciones-en-boletines-oficiales/"
SEDE = "https://sedenavalafuente.eadministracion.es/"
SEDE_TABLON = "https://sedenavalafuente.eadministracion.es/PortalCiudadano/Tablon/wfrTablon.aspx"
URBANISMO = SITE + "/ciudadanos/tramites-personales/urbanismo/"
API = SITE + "/wp-json/wp/v2"
USER_AGENT = "homes-municipio-navalafuente/1.0 (public read-only)"
MAX_PAGES = 100


def _plain(value: str) -> str:
    return BeautifulSoup(value or "", "html.parser").get_text(" ", strip=True)


def _safe_url(url: str, origin: str = SITE) -> str | None:
    target = urljoin(origin, url)
    parsed = urlparse(target)
    if parsed.scheme not in {"http", "https"}:
        return None
    return target


def _post_record(post: dict, categories: dict[int, str], archive_slug: str) -> dict:
    post_id = str(post["id"])
    title = _plain((post.get("title") or {}).get("rendered", ""))
    link = _safe_url(post.get("link", ""))
    if not title or not link or urlparse(link).hostname != "www.navalafuente.org":
        raise ValueError(f"Invalid municipal WordPress notice {post_id}")
    content_html = (post.get("content") or {}).get("rendered", "")
    desc = _plain(content_html) or _plain((post.get("excerpt") or {}).get("rendered", ""))
    category_names = [categories[c] for c in post.get("categories", []) if c in categories]
    attachments = []
    soup = BeautifulSoup(content_html, "html.parser")
    for anchor in soup.select("a[href]"):
        target = _safe_url(anchor["href"], link)
        if target and target not in {link, *[x["url"] for x in attachments]}:
            attachments.append({"titulo": anchor.get_text(" ", strip=True) or target, "url": target})
    date = str(post.get("date", ""))[:10] or None
    if date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        date = None
    rec = {
        "id": f"navalafuente-wp-{post_id}", "fuente": "web_municipal",
        "documento_id": post_id, "url": link, "titulo": title,
        "fecha_publicacion": date, "categoria": category_names,
        "descripcion": desc or None, "adjuntos": attachments,
        "url_lista": SITE + "/category/" + archive_slug + "/",
        "origen": "archivo_categoria_" + archive_slug,
    }
    expediente = re.search(r"\b(?:expediente|expte\.?|n[uú]m(?:ero)?\.?\s+de\s+expediente)\s*[:#n.º-]*\s*([\w./-]+)", desc, re.I)
    if expediente:
        rec["expediente"] = expediente.group(1)
    return rec


def _archive_records(html: str, page_url: str) -> list[dict]:
    """Extract each explicitly listed document in the municipal BOCM archive."""
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("main") or soup
    rows = {}
    for anchor in main.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = _safe_url(anchor["href"], page_url)
        if not title or not target or "/download/" not in urlparse(target).path:
            continue
        if urlparse(target).hostname != "www.navalafuente.org":
            continue
        if "publicaciones-en-boletines-oficiales-" in target:
            continue
        parent = anchor
        year = None
        for _ in range(5):
            if not getattr(parent, "parent", None):
                break
            parent = parent.parent
            match = re.search(r"\b(20\d{2})\b", parent.get_text(" ", strip=True))
            if match:
                year = match.group(1)
                break
        key = "navalafuente-bocm-" + hashlib.sha256(target.split("?", 1)[0].encode()).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key, "fuente": "archivo_boletines_municipal", "url": target,
            "url_lista": page_url, "titulo": title,
            "categoria": "Publicaciones en Boletines Oficiales",
            "origen": "archivo_publicaciones_boletines_oficiales",
            "fecha_publicacion": None, "anio_archivo": year,
            "adjuntos": [{"titulo": title, "url": target}],
        })
    return list(rows.values())


class NavalafuenteAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads municipal notice archives, the active electronic board, and planning page."""

    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or SITE)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def _get_json(self, url: str, params=None):
        response = self.session.get(url, params=params, timeout=30)
        response.raise_for_status()
        return response.json(), response

    def _wp_categories(self) -> dict[int, str]:
        data, _ = self._get_json(API + "/categories", {"per_page": 100, "hide_empty": "false"})
        return {int(c["id"]): str(c["name"]) for c in data}

    def _category_posts(self, slug: str, categories: dict[int, str]):
        cat_data, _ = self._get_json(API + "/categories", {"slug": slug})
        if not cat_data:
            raise ValueError(f"Municipal archive category not found: {slug}")
        category_id = int(cat_data[0]["id"])
        records = {}
        page = 1
        seen_pages = set()
        truncated = False
        while page <= MAX_PAGES:
            try:
                data, response = self._get_json(API + "/posts", {
                    "categories": category_id, "per_page": 100, "page": page,
                    "_fields": "id,date,link,title,content,excerpt,categories",
                })
            except (requests.RequestException, ValueError):
                truncated = True
                break
            if not isinstance(data, list):
                raise ValueError(f"Unexpected WordPress response for {slug}")
            signature = tuple(str(row.get("id")) for row in data)
            if signature in seen_pages and data:
                truncated = True
                break
            seen_pages.add(signature)
            for post in data:
                row = _post_record(post, categories, slug)
                records.setdefault(row["id"], row)
            total_pages = int(response.headers.get("X-WP-TotalPages", page if len(data) < 100 else page + 1))
            if not data or page >= total_pages:
                break
            page += 1
        else:
            truncated = True
        return list(records.values()), page, truncated

    def _read_sede(self):
        """Read the public active board in its ASP.NET session; detect explicit empty grid."""
        home = self.session.get(SEDE, timeout=30)
        home.raise_for_status()
        page = self.session.get(urljoin(home.url, "../Tablon/wfrTablon.aspx"), timeout=30)
        page.raise_for_status()
        if "Tablón de anuncios" not in page.text:
            raise ValueError("Electronic office response is not its notice board")
        soup = BeautifulSoup(page.text, "html.parser")
        grid = soup.find(id=re.compile(r"gdvPublicacion"))
        if (grid and grid.select_one('[class*="dxgvEmptyDataRow"]')
                and "Sin datos para mostrar" in grid.get_text(" ", strip=True)):
            return [], False
        data_rows = grid.select('tr[class*="dxgvDataRow"]') if grid else []
        if data_rows:
            records = {}
            for row in data_rows:
                cells = row.find_all("td", recursive=False)
                values = [cell.get_text(" ", strip=True) for cell in cells]
                title = values[1] if len(values) > 1 else ""
                if not title:
                    return list(records.values()), True
                links = []
                for anchor in row.select("a[href]"):
                    target = _safe_url(anchor["href"], page.url)
                    if target:
                        links.append({"titulo": anchor.get_text(" ", strip=True) or target, "url": target})
                identity = row.get("data-key") or "|".join(link["url"] for link in links) or "|".join(values)
                key = "navalafuente-sede-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
                date_match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", " ".join(values))
                published = None
                if date_match:
                    day, month, year = (int(value) for value in date_match.groups())
                    try:
                        published = date(year, month, day).isoformat()
                    except ValueError:
                        pass
                records[key] = {
                    "id": key, "fuente": "sede_electronica", "documento_id": row.get("data-key"),
                    "url": links[0]["url"] if links else SEDE_TABLON, "url_lista": SEDE_TABLON,
                    "titulo": title, "descripcion": values[2] if len(values) > 2 else None,
                    "fecha_publicacion": published, "categoria": None, "adjuntos": links,
                    "celdas": values,
                }
            return list(records.values()), False
        raise ValueError("Electronic office board did not confirm an empty list or expose rows")

    def read_anuncios(self, board_url: str) -> BoardResult:
        truncated = False
        try:
            categories = self._wp_categories()
        except (requests.RequestException, ValueError):
            categories = {}
            truncated = True
        records = {}
        pages = 0
        for slug in ("tablon-municipal", "bandos"):
            try:
                rows, visited, gap = self._category_posts(slug, categories)
            except (requests.RequestException, ValueError):
                truncated = True
                continue
            pages += visited
            truncated |= gap
            for row in rows:
                records.setdefault(row["id"], row)

        for url in (TABLON, BANDOS):
            try:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                pages += 1
            except requests.RequestException:
                truncated = True
        try:
            archive = self.session.get(BOLETINES, timeout=30)
            archive.raise_for_status()
            pages += 1
            for row in _archive_records(archive.text, BOLETINES):
                records.setdefault(row["id"], row)
        except requests.RequestException:
            truncated = True

        try:
            sede_rows, sede_gap = self._read_sede()
            pages += 2
            truncated |= sede_gap
            for row in sede_rows:
                records.setdefault(row["id"], row)
        except (requests.RequestException, ValueError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=pages, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"rows": len(rows), "status": "ok"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = self.session.get(URBANISMO, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        rows = []
        for anchor in soup.select("a[href]"):
            title = anchor.get_text(" ", strip=True)
            if "AVANCE PGOU" not in title.upper():
                continue
            target = _safe_url(anchor["href"], URBANISMO)
            if not target:
                continue
            rows.append({
                "id": "navalafuente-avance-pgou-2023", "municipio": "Navalafuente",
                "codigo_ine": "28094", "titulo": title,
                "tipo": "planeamiento_urbanistico", "url": target,
                "inventory_url": URBANISMO, "source": "ayuntamiento",
                "origen": "documentacion_avance_pgou", "publication_ready": False,
                "geometry_status": "unavailable",
            })
        if not rows:
            raise ValueError("Official urbanism page no longer exposes the PGOU advance")
        result = self._write(out_jsonl, rows)
        return {**result, "publication_ready": False, "coverage": "municipal_planning_page"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
