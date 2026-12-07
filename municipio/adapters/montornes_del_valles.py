"""Public AOC e-Tauler reader for Montornès del Vallès."""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse, parse_qs
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "813630008"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=813630008"
API_URL = "https://tauler.seu-e.cat/api/edictes"
PAGE_LIMIT = 1000
PROJECTS_URL = "https://www.montornes.cat/ajuntament/accions-de-govern/projectes-municipals?lang=ca"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_notice(item: dict[str, Any]) -> dict[str, Any]:
    """Normalize one unfiltered e-Tauler list record."""
    source_id = str(item.get("id_edicte") or "").strip()
    title = str(item.get("titol") or "").strip()
    if not source_id or not title:
        raise ValueError("e-Tauler record lacks id_edicte or titol")
    identity = hashlib.sha256(f"aoc-etau|{ENS_ID}|{source_id}".encode()).hexdigest()[:24]
    classifications = item.get("classificacions") or []
    categories = [
        {key: value for key, value in row.items() if value not in (None, "")}
        for row in classifications if isinstance(row, dict)
    ]
    subjects = [row for row in categories if row.get("concepte", "").casefold() == "matèries"]
    procedure = [row for row in categories if row.get("concepte", "").casefold() in ("procediment", "procedimiento")]
    tags = item.get("tags") or []
    detail_url = "https://tauler.seu-e.cat/detall?" + urlencode(
        {"idEns": ENS_ID, "idEdicte": source_id}
    )
    return {
        "id": f"aoc-etau-{identity}",
        "fuente": "aoc_etau",
        "sede": "tauler.seu-e.cat",
        "documento_id": source_id,
        "url": detail_url,
        "url_tablero": BOARD_URL,
        "titulo": title,
        "descripcion": str(item.get("descripcio") or "").strip() or None,
        "fecha_publicacion": _iso(item.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada")),
        "categoria": subjects[0].get("categoria") if subjects else None,
        "procedimiento": (procedure[0].get("subcategoria") or procedure[0].get("categoria")) if procedure else None,
        "categorias_originales": categories,
        "estado_original": tags,
        "referencias": [],
        "adjuntos": [],
    }


class MontornesDelVallesAdapter(AyuntamientoAdapter):
    """Adapter contract plus the complete, paginated municipal notice archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.montornes.cat")
        self.ens_id = str(self.config.get("ens_id") or ENS_ID)
        self.user_agent = str(self.config.get("user_agent") or "homes-municipio-montornes-del-valles/1.0")

    def _fetch_page(self, page: int) -> dict[str, Any]:
        query = urlencode({"page": page, "ens": self.ens_id, "locale": "ca"})
        request = Request(
            f"{API_URL}?{query}",
            headers={"User-Agent": self.user_agent, "Accept": "application/json"},
        )
        with urlopen(request, timeout=45) as response:
            payload = response.read(4_000_001)
        if len(payload) > 4_000_000:
            raise ValueError(f"e-Tauler page {page} exceeded response size limit")
        data = json.loads(payload.decode("utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("edictes"), list):
            raise ValueError(f"unexpected e-Tauler response on page {page}")
        return data

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        expected_pages: int | None = None
        for page in range(PAGE_LIMIT):
            try:
                result = self._fetch_page(page)
            except Exception:
                truncated = True
                break
            pages += 1
            page_rows = result["edictes"]
            if expected_pages is None:
                try:
                    expected_pages = int(result["totalPages"])
                except (KeyError, TypeError, ValueError):
                    truncated = True
                    break
                if expected_pages < 1:
                    if int(result.get("totalEdictes") or 0) == 0:
                        expected_pages = 1
                    else:
                        truncated = True
                        break
            for item in page_rows:
                if not isinstance(item, dict):
                    truncated = True
                    continue
                try:
                    row = parse_notice(item)
                except (TypeError, ValueError):
                    truncated = True
                    continue
                rows.setdefault(row["id"], row)
            if page + 1 >= expected_pages:
                break
            if not page_rows:
                truncated = True
                break
        else:
            truncated = True
        if expected_pages is not None and pages < expected_pages:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    def _project_page(self, page: int) -> tuple[str, str]:
        url = PROJECTS_URL if page == 1 else f"{PROJECTS_URL}&pag={page}"
        request = Request(url, headers={"User-Agent": self.user_agent, "Accept": "text/html"})
        with urlopen(request, timeout=45) as response:
            body = response.read(4_000_001)
            charset = response.headers.get_content_charset() or "utf-8"
        if len(body) > 4_000_000:
            raise ValueError(f"project page {page} exceeded response size limit")
        return body.decode(charset, "replace"), url

    @staticmethod
    def parse_projects(html: str, page_url: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        base_path = "/ajuntament/accions-de-govern/projectes-municipals/"
        rows: dict[str, dict[str, Any]] = {}
        for link in soup.select("a[href]"):
            href = urljoin(page_url, link.get("href", ""))
            title = " ".join(link.get_text(" ", strip=True).split())
            if not title or not urlparse(href).path.startswith(base_path) or not href.endswith(".html"):
                continue
            row_id = "montornes-proyecto-" + hashlib.sha256(href.encode()).hexdigest()[:20]
            rows.setdefault(row_id, {
                "id": row_id, "municipio": "Montornès del Vallès", "codigo_ine": "08136",
                "titulo": title, "tipo": "proyecto_municipal", "fase": None,
                "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
                "url": page_url, "url_documento": href, "source": "ayuntamiento",
                "origen": "projectes_municipals", "lat": None, "lon": None,
                "geometry": None, "publication_ready": False,
                "geometry_status": "No verified project geometry available from this listing",
            })
        return list(rows.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        first_html, first_url = self._project_page(1)
        soup = BeautifulSoup(first_html, "html.parser")
        page_numbers = {1}
        for link in soup.select("a[href]"):
            query = parse_qs(urlparse(urljoin(first_url, link.get("href", ""))).query)
            for value in query.get("pag", []):
                if value.isdigit():
                    page_numbers.add(int(value))
        last_page = max(page_numbers)
        rows: dict[str, dict[str, Any]] = {}
        for page in range(1, last_page + 1):
            page_html, page_url = (first_html, first_url) if page == 1 else self._project_page(page)
            for row in self.parse_projects(page_html, page_url):
                rows.setdefault(row["id"], row)
        if not rows:
            raise ValueError("municipal project archive returned no project records")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "pages": last_page, "source": PROJECTS_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    # No public register of granted licences was verified.
    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

