"""Public municipal notice-board capture for Bellcaire d'Urgell.

The municipality links to the AOC e-TAULER. Its public API is paginated and
provides a dedicated detail endpoint. The newer eadministracio home page is
also checked because its public index exposes notices not present in the
currently reachable e-TAULER archive.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import date
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "2504790004"
ETAULER = "https://tauler.seu-e.cat"
DEFAULT_BOARD = f"{ETAULER}/inici?idEns={ENS_ID}"
ADMIN_BOARD = "https://bellcairedurgell.eadministracio.cat/info.0"
USER_AGENT = "homes-municipio-anuncios/1.0"
PAGE_SIZE = 25
MAX_PAGES = 400
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            return None
    match = _DMY.fullmatch(text)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _get(url: str, *, data: bytes | None = None, timeout: int = 30) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json,text/html,*/*"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    with urlopen(Request(url, data=data, headers=headers), timeout=timeout) as response:
        return response.read(4_000_001)


class _AdminPage(HTMLParser):
    """Extract links and visible text from the municipality's home/board page."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.text: list[str] = []
        self._in_script = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "a" and values.get("href"):
            self.links.append(str(values["href"]))
        if tag == "script":
            self._in_script = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self._in_script = False

    def handle_data(self, data: str) -> None:
        if not self._in_script and data.strip():
            self.text.append(" ".join(data.split()))


class BellcaireDUrgellAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://bellcairedurgell.eadministracio.cat")

    @staticmethod
    def parse_listing(payload: dict[str, Any], detail_by_id: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        """Normalize one unfiltered e-TAULER result page."""
        details = detail_by_id or {}
        output: list[dict[str, Any]] = []
        for item in payload.get("edictes", []):
            eid = str(item.get("id_edicte") or "").strip()
            if not eid:
                continue
            detail = details.get(eid, {})
            record = {**item, **detail}
            classes = record.get("classificacions") or []
            category = "; ".join(
                ": ".join(str(x) for x in (c.get("concepte"), c.get("categoria"), c.get("subcategoria")) if x)
                for c in classes
            )
            attachments = []
            for doc in record.get("documents") or []:
                file_url = doc.get("url")
                if file_url:
                    attachments.append({"url": file_url, "uuid": doc.get("uuidEdicte")})
            for attachment in record.get("adjunts") or []:
                if attachment.get("url"):
                    attachments.append({"url": attachment["url"], "title": attachment.get("descripcio")})
            output.append({
                "id": f"bellcaire-urgell-etauler-{eid}",
                "fuente": "aoc-e-tauler-bellcaire-d-urgell",
                "sede": "tauler.seu-e.cat",
                "documento_id": eid,
                "url": f"{ETAULER}/detall?idEns={ENS_ID}&idEdicte={eid}",
                "titulo": record.get("titol") or "",
                "descripcion": record.get("descripcio") or "",
                "fecha_publicacion": _iso(record.get("data_publicacio")),
                "fecha_fin": _iso(record.get("data_retirada")),
                "categoria": category or None,
                "categorias_originales": classes,
                "procedimiento": None,
                "expediente": record.get("expediente"),
                "adjuntos": attachments,
                "tags_originales": record.get("tags") or [],
                "referencias": record.get("referencies") or [],
            })
        return output

    def read_anuncios(
        self,
        board_url: str,
        *,
        get: Callable[..., bytes] = _get,
        delay_s: float = 0.0,
        sleep: Callable[[float], None] = time.sleep,
        max_pages: int = MAX_PAGES,
    ) -> BoardResult:
        # The official e-TAULER API is the municipal dedicated mirror. Fetch all
        # list pages, then each record's published metadata and attachment links.
        api = f"{ETAULER}/api/edictes"
        page = 0
        pages = 0
        page_count: int | None = None
        rows: dict[str, dict[str, Any]] = {}
        detail_failures = False
        truncated = False
        while page_count is None or page < page_count:
            if pages >= max_pages:
                truncated = True
                break
            query = urlencode({"page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca"})
            payload = json.loads(get(f"{api}?{query}").decode("utf-8"))
            pages += 1
            reported = int(payload.get("totalPages") or 0)
            page_count = reported
            records = payload.get("edictes")
            if not isinstance(records, list):
                truncated = True
                break
            details: dict[str, dict[str, Any]] = {}
            for item in records:
                eid = str(item.get("id_edicte") or "")
                if not eid:
                    continue
                try:
                    detail_url = f"{api}/{eid}?" + urlencode({"ens": ENS_ID, "locale": "ca"})
                    details[eid] = json.loads(get(detail_url).decode("utf-8"))
                    for document in details[eid].get("documents") or []:
                        uuid = document.get("uuidEdicte")
                        if not uuid:
                            continue
                        try:
                            doc_url = f"{ETAULER}/api/documents/{uuid}/info?ens={ENS_ID}"
                            document["url"] = json.loads(get(doc_url).decode("utf-8")).get("url")
                        except Exception:
                            detail_failures = True
                except Exception:
                    detail_failures = True
            for row in self.parse_listing({"edictes": records}, details):
                rows.setdefault(row["id"], row)
            if delay_s:
                sleep(delay_s)
            if page_count == 0:
                break
            page += 1
        if page_count is None or pages < page_count or detail_failures:
            truncated = True

        # Check the municipality's current eadministracio board too. It is an
        # official primary listing, but currently redirects back to itself in
        # this environment. Do not pretend the mirror's old archive is current.
        try:
            raw = get(board_url)
            html = raw.decode("utf-8", "replace")
            parser = _AdminPage()
            parser.feed(html)
            text = " ".join(parser.text)
            if "Tauler d'anuncis" not in text and "Tauler d’Anuncis" not in text:
                truncated = True
            # The normal public page yields an index, not a fully enumerated
            # record API. Until that is available, retain the gap explicitly.
            if parser.links or text:
                truncated = True
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No separate public granted-licence feed verified"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "The municipal transparency page links to RPUC/MUC search portals but no reliable machine-readable municipality-specific project feed was verified"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
