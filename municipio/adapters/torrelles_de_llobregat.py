"""Public AOC e-Tauler reader for Torrelles de Llobregat."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=828960009"
API_ROOT = "https://tauler.seu-e.cat/api"
ENS_ID = "828960009"
RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_QUERY_URL = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&municipiSel=08289"
PAGE_SIZE = 25
MAX_PAGES = 1000
MUNICIPAL_LISTS = {
    "https://www.torrelles.cat/ajuntament/oferta-publica-docupacio/convocatories-de-seleccio": "Convocatòries de selecció",
    "https://www.torrelles.cat/ajuntament/oferta-publica-docupacio/anuncis-de-loferta-publica-docupacio": "Anuncis de l'Oferta Pública d'Ocupació",
}
CATALAN_MONTHS = {
    "gener": 1, "febrer": 2, "març": 3, "abril": 4, "maig": 5,
    "juny": 6, "juliol": 7, "agost": 8, "setembre": 9,
    "octubre": 10, "novembre": 11, "desembre": 12,
}


def _detail_url(edicte_id: str) -> str:
    return "https://tauler.seu-e.cat/detall?" + urlencode(
        {"idEns": ENS_ID, "idEdicte": edicte_id}
    )


def _classifications(values: Any) -> tuple[str | None, str | None]:
    if not isinstance(values, list):
        return None, None
    categories, procedures = [], []
    for item in values:
        if not isinstance(item, dict):
            continue
        concept = str(item.get("concepte") or "")
        category = str(item.get("categoria") or "")
        subcategory = str(item.get("subcategoria") or "")
        if concept == "Matèries" and category:
            categories.append(category + (f" / {subcategory}" if subcategory else ""))
        elif concept == "Tipus de Document" and (category or subcategory):
            procedures.append(" / ".join(x for x in (category, subcategory) if x))
    return "; ".join(dict.fromkeys(categories)) or None, "; ".join(dict.fromkeys(procedures)) or None


def _mentioned_dates(text: str | None) -> list[str]:
    """Normalize dates explicitly written in municipal article descriptions."""
    from datetime import date

    value = text or ""
    dates: set[str] = set()
    for match in re.finditer(r"\b(\d{1,2})\s+de\s+(gener|febrer|març|abril|maig|juny|juliol|agost|setembre|octubre|novembre|desembre)\s+de\s+(\d{4})\b", value, re.I):
        try:
            dates.add(date(int(match[3]), CATALAN_MONTHS[match[2].lower()], int(match[1])).isoformat())
        except ValueError:
            pass
    for match in re.finditer(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b", value):
        try:
            dates.add(date(int(match[3]), int(match[2]), int(match[1])).isoformat())
        except ValueError:
            pass
    return sorted(dates)


class TorrellesDeLlobregatAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture every active and archived item exposed by the official e-Tauler API."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.torrelles.cat")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-torrelles/1.0")})

    @staticmethod
    def parse_item(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
        edicte_id = str(item.get("id_edicte") or item.get("documento_id") or (detail or {}).get("id_edicte") or "").strip()
        if not edicte_id:
            raise ValueError("e-Tauler record has no id_edicte")
        detail = detail or {}
        classifications = item.get("classificacions") or detail.get("classificacions") or []
        category, procedure = _classifications(classifications)
        documents = detail.get("documents") or []
        attachments = []
        for doc in documents:
            if not isinstance(doc, dict):
                continue
            for key, label in (("uuidEdicte", "Document publicat"), ("uuidDiligencia", "Diligència")):
                uuid = doc.get(key)
                if uuid:
                    attachments.append({
                        "titulo": label,
                        "uuid": str(uuid),
                        "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
                    })
        row = {
            "id": f"etauler-{edicte_id}",
            "fuente": "etauler_aoc",
            "sede": "tauler.seu-e.cat",
            "ens_id": ENS_ID,
            "documento_id": edicte_id,
            "url": _detail_url(edicte_id),
            "url_fuente": BOARD_URL,
            "titulo": item.get("titol") or detail.get("titol"),
            "descripcion": item.get("descripcio") or detail.get("descripcio"),
            "fecha_publicacion": item.get("data_publicacio"),
            "fecha_fin": item.get("data_retirada"),
            "categoria": category,
            "procedimiento": procedure,
            "clasificaciones": classifications,
            "tags": item.get("tags") or detail.get("tags") or [],
            "adjunts": attachments,
        }
        return {key: value for key, value in row.items() if value is not None}

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read paginated API listings, including the public historical archive."""
        if board_url.rstrip("/") not in {BOARD_URL.rstrip("/"), "https://tauler.seu-e.cat/inici"}:
            # The municipality's official page redirects to this AOC board; don't
            # silently accept an unrelated URL passed by a changed manifest.
            if "tauler.seu-e.cat" not in board_url:
                raise ValueError(f"Unexpected Torrelles notice board URL: {board_url}")
        by_id: dict[str, dict[str, Any]] = {}
        page = 0
        total_pages: int | None = None
        truncated = False
        page_keys: set[tuple[str, ...]] = set()
        while page < MAX_PAGES:
            params = {"page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca"}
            try:
                response = self.session.get(f"{API_ROOT}/edictes", params=params, timeout=30)
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
                    raise ValueError("Malformed e-Tauler listing response")
            except Exception:
                truncated = True
                break
            items = payload["edictes"]
            reported_page = payload.get("currentPage")
            if reported_page is not None and int(reported_page) != page:
                truncated = True
                break
            if total_pages is None:
                total_pages = int(payload.get("totalPages") or 0)
            if page == 0 and not items and int(payload.get("totalEdictes") or 0) > 0:
                truncated = True
                break
            keys = tuple(str(item.get("id_edicte") or "") for item in items)
            if keys and keys in page_keys:
                truncated = True
                break
            page_keys.add(keys)
            for item in items:
                try:
                    row = self.parse_item(item)
                except (TypeError, ValueError):
                    truncated = True
                    continue
                by_id.setdefault(row["id"], row)
            if total_pages is None or page + 1 >= total_pages:
                break
            if not items:
                truncated = True
                break
            page += 1
        else:
            truncated = True

        # Fetch detail metadata for documents/references. Listing records remain
        # usable if an individual detail endpoint fails, but the result is partial.
        def fetch_detail(row: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
            detail_url = f"{API_ROOT}/edictes/{row['documento_id']}"
            try:
                response = self.session.get(
                    detail_url,
                    params={"ens": ENS_ID, "locale": "ca"},
                    timeout=12,
                )
                response.raise_for_status()
                return row["id"], response.json()
            except Exception:
                return row["id"], None

        rows_by_id = {row["id"]: row for row in by_id.values()}
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(fetch_detail, row) for row in rows_by_id.values()]
            for future in as_completed(futures):
                row_id, detail = future.result()
                if detail is None:
                    truncated = True
                    continue
                row = rows_by_id[row_id]
                enriched = self.parse_item(row, detail)
                row.update({key: value for key, value in enriched.items() if key not in row or not row[key]})

        # The town's own site exposes two additional official employment
        # announcement inventories outside e-Tauler: a paginated selection
        # archive and a public-employment gazette document list.
        auxiliary, auxiliary_truncated = self._read_municipal_lists(by_id.values())
        for row in auxiliary:
            by_id.setdefault(row["id"], row)
        truncated = truncated or auxiliary_truncated
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, page), truncated=truncated)

    def _read_municipal_lists(self, existing: Any) -> tuple[list[dict[str, Any]], bool]:
        existing_titles = {re.sub(r"\W+", " ", str(row.get("titulo") or "").lower()).strip() for row in existing}
        found: dict[str, dict[str, Any]] = {}
        truncated = False
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-torrelles/1.0")}

        def get_soup(url: str) -> BeautifulSoup:
            response = self.session.get(url, timeout=30, headers=headers)
            response.raise_for_status()
            return BeautifulSoup(response.text, "html.parser")

        index_url, category = next(iter(MUNICIPAL_LISTS.items()))
        page_urls = [index_url]
        seen_pages: set[str] = set()
        pages_visited = 0
        while page_urls and pages_visited < MAX_PAGES:
            current = page_urls.pop(0)
            if current in seen_pages:
                truncated = True
                break
            seen_pages.add(current)
            pages_visited += 1
            try:
                soup = get_soup(current)
            except Exception:
                truncated = True
                break
            for link in soup.select(".pager a[href]"):
                absolute = urljoin(index_url, link["href"])
                if absolute.startswith(index_url) and absolute not in seen_pages and absolute not in page_urls:
                    page_urls.append(absolute)
            for link in soup.select('main a[href$=".html"]'):
                absolute = urljoin(index_url, link["href"])
                path = urlparse(absolute).path
                if "/convocatories-de-seleccio/" not in path:
                    continue
                title = link.get_text(" ", strip=True)
                if not title:
                    title = link.get("title") or ""
                if not title:
                    continue
                detail_links: list[dict[str, str]] = []
                description = None
                try:
                    detail_soup = get_soup(absolute)
                    main = detail_soup.select_one("main") or detail_soup
                    paragraphs = [p.get_text(" ", strip=True) for p in main.select("p") if p.get_text(" ", strip=True)]
                    description = "\n".join(paragraphs) or None
                    for attachment in main.select("a[href]"):
                        target = urljoin(absolute, attachment["href"])
                        if urlparse(target).hostname == "www.torrelles.cat" and "/media/" in urlparse(target).path:
                            detail_links.append({"titulo": attachment.get_text(" ", strip=True), "url": target})
                except Exception:
                    truncated = True
                normalized = re.sub(r"\W+", " ", title.lower()).strip()
                if normalized in existing_titles:
                    continue
                key = absolute.split("?", 1)[0]
                found.setdefault("webtorrelles-" + hashlib.sha256(key.encode()).hexdigest()[:20], {
                    "id": "webtorrelles-" + hashlib.sha256(key.encode()).hexdigest()[:20],
                    "fuente": "web_municipal",
                    "sede": "www.torrelles.cat",
                    "documento_id": key.rsplit("/", 1)[-1],
                    "url": key,
                    "url_fuente": index_url,
                    "titulo": title,
                    "descripcion": description,
                    "fechas_mencionadas": _mentioned_dates(description),
                    "categoria": category,
                    "procedimiento": None,
                    "adjunts": detail_links,
                })

        # The linked OPO archive is another explicit municipal list of issued
        # public-employment notices. Its published PDFs are individual records.
        archive_url, archive_category = list(MUNICIPAL_LISTS.items())[1]
        try:
            soup = get_soup(archive_url)
            for link in soup.select('main a[href*="/media/"]'):
                url = urljoin(archive_url, link["href"])
                title = re.sub(r"\s*\([^)]*\)\s*$", "", link.get_text(" ", strip=True)).strip()
                if not title:
                    title = url.rsplit("/", 1)[-1]
                normalized = re.sub(r"\W+", " ", title.lower()).strip()
                if normalized in existing_titles:
                    continue
                key = url.split("?", 1)[0]
                record_id = "webtorrelles-" + hashlib.sha256(key.encode()).hexdigest()[:20]
                found.setdefault(record_id, {
                    "id": record_id,
                    "fuente": "web_municipal",
                    "sede": "www.torrelles.cat",
                    "documento_id": key.rsplit("/", 1)[-1],
                    "url": key,
                    "url_fuente": archive_url,
                    "titulo": title,
                    "categoria": archive_category,
                    "adjunts": [{"titulo": title, "url": key}],
                })
        except Exception:
            truncated = True
        if page_urls:
            truncated = True
        return list(found.values()), truncated

    @staticmethod
    def parse_project(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
        detail = detail or {}
        code = str(item.get("codintExp") or detail.get("codintExp") or item.get("codi") or "").strip()
        if not code:
            raise ValueError("RPUC item lacks an expediente identifier")
        title = item.get("tema") or detail.get("tema") or item.get("nomComplet") or detail.get("nomComplet")
        doc_code = str(item.get("codi") or code)
        documents = detail.get("documents") or item.get("documents") or []
        project_docs = [
            {
                "titulo": doc.get("nomDocument"),
                "id_documento": doc.get("idDocument"),
                "url": f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/detallExpedient/{code}/documents",
            }
            for doc in documents if isinstance(doc, dict)
        ]
        return {
            "id": f"rpuc-torrelles-{code}",
            "municipio": detail.get("municipi") or item.get("municipi") or "Torrelles de Llobregat",
            "codigo_ine": "08289",
            "titulo": title,
            "tipo": detail.get("instrumentca") or item.get("instrumentca") or detail.get("tipologiaCA") or item.get("tipologiaCA"),
            "fase": detail.get("rang") or item.get("rang"),
            "fecha": (detail.get("data") or item.get("data") or None),
            "fecha_aprob": detail.get("dataAprovacio") or item.get("dataAprovacio"),
            "fecha_publicacion": detail.get("dataPublicacio") or item.get("dataPublicacio"),
            "url": RPUC_QUERY_URL,
            "url_documento": f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/detallExpedient/{code}",
            "source": "rpuc",
            "origen": "planejament_urbanistic_municipal",
            "rpuc_id": code,
            "expediente": detail.get("numComplet") or item.get("numComplet"),
            "descripcion": title,
            "documentos": project_docs,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "RPUC exposes the instrument record but no verified geometry in this capture",
        }

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        import json

        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        rows: dict[str, dict[str, Any]] = {}
        total: int | None = None
        page = 1
        page_size = 10
        truncated = False
        while page <= MAX_PAGES:
            try:
                response = requests.get(
                    f"{RPUC_API}/basica",
                    params={"municipi": "08289", "idioma": "ca", "firstRecord": page, "rpp": page_size, "sortDirection": "desc"},
                    timeout=30,
                    headers={"User-Agent": self.config.get("user_agent", "homes-municipio-torrelles/1.0")},
                )
                response.raise_for_status()
                payload = response.json()
                items = payload.get("llistat")
                if not isinstance(items, list):
                    raise ValueError("Malformed RPUC listing response")
                total = int(payload.get("totals") or 0) if total is None else total
            except Exception as exc:
                raise RuntimeError(f"RPUC listing page {page} failed: {exc}") from exc
            if not items:
                if page <= ((total or 0) + page_size - 1) // page_size:
                    truncated = True
                break
            for item in items:
                try:
                    base = self.parse_project(item)
                except (TypeError, ValueError):
                    truncated = True
                    continue
                rows.setdefault(base["id"], base)
            if total is None or page >= (total + page_size - 1) // page_size:
                break
            page += 1
        else:
            truncated = True

        # RPUC list rows omit approval/publication dates and document inventory.
        from concurrent.futures import ThreadPoolExecutor, as_completed

        def fetch_detail(row: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
            try:
                response = requests.get(
                    f"{RPUC_API}/detall",
                    params={"codiExpedient": row["rpuc_id"], "idioma": "ca", "cercaPublic": "true"},
                    timeout=20,
                    headers={"User-Agent": self.config.get("user_agent", "homes-municipio-torrelles/1.0")},
                )
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict) or not payload.get("codintExp"):
                    return row["id"], None
                return row["id"], payload
            except Exception:
                return row["id"], None

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(fetch_detail, row) for row in rows.values()]
            for future in as_completed(futures):
                row_id, detail = future.result()
                if detail is None:
                    truncated = True
                    continue
                current = rows[row_id]
                enriched = self.parse_project(current, detail)
                current.update(enriched)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_QUERY_URL, "truncated": truncated, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
