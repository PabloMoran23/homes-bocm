"""Public Botarell notice capture from its official e-TAULER and web archive."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "4303320002"
ETAULER = "https://tauler.seu-e.cat"
BOARD = "https://tauler.seu.cat/inici.do?idens=4303320002"
API = ETAULER + "/api"
WEB_CATEGORY = "https://www.botarell.cat/categoria/edictes-anuncis/"
PAGE_SIZE = 25
MAX_PAGES = 1000


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _source_categories(items: list[dict[str, Any]]) -> list[str]:
    return [" / ".join(str(x) for x in (item.get("concepte"), item.get("categoria"), item.get("subcategoria")) if x)
            for item in items if item.get("concepte") or item.get("categoria") or item.get("subcategoria")]


class BotarellAyuntamientoAdapter(AyuntamientoAdapter):
    """Unfiltered e-TAULER history plus Botarell's dedicated Edictes archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.botarell.cat")
        self.timeout = float(self.config.get("timeout", 35))
        self.user_agent = str(self.config.get("user_agent", "homes-municipio-botarell/1.0"))

    def _get_json(self, url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        request = requests.post if payload is not None else requests.get
        response = request(url, json=payload, timeout=self.timeout, headers={"User-Agent": self.user_agent})
        response.raise_for_status()
        return response.json()

    def _get_html(self, url: str) -> str:
        response = requests.get(url, timeout=self.timeout, headers={"User-Agent": self.user_agent})
        response.raise_for_status()
        return response.text

    @staticmethod
    def parse_list_payload(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
        records = payload.get("edictes")
        if not isinstance(records, list) or not isinstance(payload.get("totalPages"), int):
            raise ValueError("e-TAULER response lacks edictes/totalPages")
        return records, payload["totalPages"]

    @staticmethod
    def parse_detail(item: dict[str, Any], detail: dict[str, Any], base_url: str = ETAULER) -> dict[str, Any]:
        eid = str(item.get("id_edicte") or detail.get("id_edicte") or "").strip()
        if not eid:
            raise ValueError("e-TAULER record lacks id_edicte")
        classifications = detail.get("classificacions") or item.get("classificacions") or []
        docs: list[dict[str, str]] = []
        for doc in (detail.get("documents") or []) + (detail.get("adjunts") or []):
            uuid = doc.get("uuidEdicte") or doc.get("uuidDocument") or doc.get("uuid")
            url = doc.get("url")
            if not url and uuid:
                url = f"{base_url}/api/documents/{uuid}/info?ens={ENS}"
            if url:
                docs.append({"titulo": str(doc.get("nom") or doc.get("titol") or "Documento adjunto"), "url": str(url)})
        return {
            "id": f"etauler-{ENS}-{eid}",
            "fuente_origen": "etauler_botarell",
            "documento_id": eid,
            "url": f"{base_url}/detall?idEns={ENS}&idEdicte={eid}",
            "url_fuente": BOARD,
            "titulo": str(item.get("titol") or detail.get("titol") or "").strip(),
            "descripcion": str(item.get("descripcio") or detail.get("descripcio") or "").strip() or None,
            "fecha_publicacion": _iso(item.get("data_publicacio") or detail.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada") or detail.get("data_retirada")),
            "expediente": None,
            "categoria": _source_categories(classifications),
            "clasificaciones_originales": classifications,
            "procedimiento": None,
            "estado_original": item.get("tags") or detail.get("tags") or [],
            "adjuntos": docs,
        }

    @staticmethod
    def parse_archive_page(source_url: str, html: str) -> tuple[list[dict[str, Any]], str | None]:
        soup = BeautifulSoup(html, "html.parser")
        records = []
        months = {"gen.": 1, "febr.": 2, "març": 3, "abr.": 4, "maig": 5, "juny": 6,
                  "jul.": 7, "ag.": 8, "set.": 9, "oct.": 10, "nov.": 11, "des.": 12}
        for article in soup.select("article"):
            anchor = article.select_one("h2 a[href], h3 a[href]")
            if not anchor:
                continue
            url = urljoin(source_url, anchor["href"])
            title = anchor.get_text(" ", strip=True)
            date_text = article.select_one(".updated")
            date_value = None
            if date_text:
                match = re.search(r"([a-zà-ÿ.]+)\s+(\d{1,2}),?\s+(\d{4})", date_text.get_text(" ", strip=True).lower())
                if match and match.group(1) in months:
                    try:
                        date_value = datetime(int(match.group(3)), months[match.group(1)], int(match.group(2))).date().isoformat()
                    except ValueError:
                        pass
            excerpt = article.select_one(".entry-summary")
            categories = [a.get_text(" ", strip=True) for a in article.select('a[rel="tag"]') if a.get_text(strip=True)]
            key = hashlib.sha256(url.encode()).hexdigest()[:20]
            records.append({
                "id": f"botarell-web-{key}", "fuente_origen": "botarell_web_edicte",
                "documento_id": key, "url": url, "url_fuente": source_url,
                "titulo": title, "descripcion": excerpt.get_text(" ", strip=True) if excerpt else None,
                "fecha_publicacion": date_value, "fecha_fin": None,
                "expediente": None, "categoria": categories, "procedimiento": None,
                "adjuntos": [],
            })
        next_anchor = soup.select_one('link[rel="next"][href]')
        return records, urljoin(source_url, next_anchor["href"]) if next_anchor else None

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read every e-TAULER state without category/date filters and the web archive."""
        parsed_board = urlparse(board_url)
        if parsed_board.hostname not in {"tauler.seu.cat", "tauler.seu-e.cat"}:
            raise ValueError(f"Unexpected Botarell e-TAULER board URL: {board_url}")
        page = 0
        total_pages: int | None = None
        clicks = 0
        truncated = False
        items: dict[str, dict[str, Any]] = {}
        details: dict[str, Any] = {}
        while total_pages is None or page < total_pages:
            if page >= MAX_PAGES:
                truncated = True
                break
            params = {"page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc", "ens": ENS, "locale": "ca"}
            list_url = f"{API}/edictes?{urlencode(params)}"
            all_states = {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}
            try:
                payload = self._get_json(list_url, all_states)
            except Exception:
                if page == 0:
                    raise
                truncated = True
                break
            batch, returned_pages = self.parse_list_payload(payload)
            if total_pages is None:
                total_pages = returned_pages
            elif returned_pages != total_pages:
                truncated = True
                total_pages = min(total_pages, returned_pages)
            if not batch and page < (total_pages or 0):
                truncated = True
                break
            for item in batch:
                eid = str(item.get("id_edicte") or "")
                if eid:
                    items.setdefault(eid, item)
            clicks += 1
            page += 1

        rows: dict[str, dict[str, Any]] = {}
        def fetch_detail(eid: str) -> tuple[str, dict[str, Any] | None]:
            try:
                return eid, self._get_json(f"{API}/edictes/{eid}?ens={ENS}&locale=ca")
            except Exception:
                return eid, None

        # Details supply attachment identifiers. Bounded concurrent reads keep
        # a several-hundred-record public archive capture practical.
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(fetch_detail, eid) for eid in items]
            detail_results = {eid: payload for future in as_completed(futures)
                              for eid, payload in (future.result(),)}
        for eid, item in items.items():
            detail = detail_results.get(eid)
            if detail is None:
                # Preserve the list record and expose the detail failure as partial coverage.
                truncated = True
                detail = {}
            else:
                details[eid] = detail
            rows[f"etauler-{ENS}-{eid}"] = self.parse_detail(item, detail)

        # A second official municipal publication list. The public WordPress
        # archive has a known repeating pagination bug; detect repeated pages.
        archive_url = WEB_CATEGORY
        seen_pages: set[str] = set()
        seen_content: set[tuple[str, ...]] = set()
        while archive_url:
            if archive_url in seen_pages:
                truncated = True
                break
            seen_pages.add(archive_url)
            try:
                html = self._get_html(archive_url)
            except Exception:
                truncated = True
                break
            archived, next_url = self.parse_archive_page(archive_url, html)
            clicks += 1
            signature = tuple(sorted(row["url"] for row in archived))
            if signature and signature in seen_content:
                truncated = True
                break
            seen_content.add(signature)
            for row in archived:
                rows.setdefault(row["id"], row)
            archive_url = next_url

        # The municipal archive articles expose additional body text and files
        # beyond their index cards; retain those source links when accessible.
        for row in [rec for rec in rows.values() if rec.get("fuente_origen") == "botarell_web_edicte"]:
            try:
                post = BeautifulSoup(self._get_html(row["url"]), "html.parser")
                body = post.select_one(".entry-content") or post.select_one(".post-content")
                if body:
                    description = body.get_text(" ", strip=True)
                    if description:
                        row["descripcion"] = description
                attachments = []
                for anchor in (body or post).select("a[href]"):
                    href = urljoin(row["url"], anchor["href"])
                    path = urlparse(href).path.lower()
                    if ("/wp-content/uploads/" in path or
                            re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|pptx?|zip)$", path)):
                        attachments.append({"titulo": anchor.get_text(" ", strip=True) or "Documento adjunto", "url": href})
                row["adjuntos"] = list({doc["url"]: doc for doc in attachments}.values())
            except Exception:
                truncated = True

        # Keep a raw, reproducible snapshot when the caller provides a capture path.
        evidence_dir = Path(str(self.config.get("evidence_dir") or "")) if self.config.get("evidence_dir") else None
        if evidence_dir:
            evidence_dir.mkdir(parents=True, exist_ok=True)
            (evidence_dir / "botarell_etauler_records.json").write_text(
                json.dumps({"board_url": BOARD, "list_records": list(items.values()), "details": details},
                           ensure_ascii=False, indent=2), encoding="utf-8")
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha encontrado un feed público fiable de planeamiento; la página de ordenanzas enlaza normativa estática, no expedientes de planeamiento"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
