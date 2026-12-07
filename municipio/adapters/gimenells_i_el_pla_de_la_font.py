"""Official Gimenells notices, including the AOC e-TAULER public archive."""
from __future__ import annotations

import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ETAULER_BASE = "https://tauler.seu-e.cat"
ETAULER_ENS = "2591230008"
ETAULER_API = f"{ETAULER_BASE}/api/edictes"
EBANDO_URL = "https://webservice.eagora.app/v2/agora/gimenells/simple-feed/official/1"
RPUC_BASE = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_MUNICIPAL_URL = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=25912&reqCode=cerca"
RPUC_APP = "https://planejamenturbanisme.territori.gencat.cat/rpucportal"
DEFAULT_PAGE_SIZE = 100
DEFAULT_MAX_PAGES = 100


class GimenellsIElPlaDeLaFontAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://gimenellsielpladelafont.eadministracio.cat")

    @staticmethod
    def _empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows = self.read_proyectos()
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_MUNICIPAL_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def parse_project(item: dict[str, Any], detail: dict[str, Any]) -> dict[str, Any]:
        code = str(detail.get("codintExp") or item.get("codi") or "")
        if not code:
            raise ValueError("RPUC record has no stable expediente identifier")

        def date_only(value: Any) -> str | None:
            match = re.match(r"^(\d{4}-\d{2}-\d{2})", str(value or ""))
            return match.group(1) if match else None

        documents = detail.get("documents") or []
        document_links = [
            {
                "titulo": document.get("nomDocument"),
                "url": f"{RPUC_BASE}/documents?{urlencode({'documentId': document['idDocument'], 'downloadType': 'inline', 'idioma': 'ca'})}",
            }
            for document in documents if document.get("idDocument")
        ]
        title = detail.get("tema") or item.get("tema") or detail.get("instrumentca") or item.get("instrumentca") or detail.get("numComplet") or item.get("nomComplet")
        return {
            "id": f"rpuc-25912-{code}",
            "municipio": "Gimenells i el Pla de la Font",
            "codigo_ine": "25912",
            "provincia": "Lleida",
            "comunidad_autonoma": "catalunya",
            "titulo": title,
            "tipo": detail.get("tipologiaCA") or item.get("instrumentca"),
            "fase": None,
            "fecha": date_only(detail.get("data")) or date_only(item.get("data")),
            "fecha_aprob": date_only(detail.get("dataAprovacio")),
            "fecha_publicacion": date_only(detail.get("dataPublicacio")),
            "url": f"{RPUC_APP}/consulta/detallExpedient/{code}",
            "url_documento": document_links[0]["url"] if document_links else None,
            "documentos": document_links,
            "source": "ayuntamiento",
            "origen": "RPUC",
            "expediente": detail.get("numComplet") or item.get("nomComplet"),
            "vigencia": detail.get("vigencia") or item.get("vigencia"),
            "registrado": detail.get("registrat") or item.get("registrat"),
            "descripcion": title,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registre publicat no vincula geometría verificada a este expediente.",
        }

    def read_proyectos(self, *, fetch: Callable[[str], dict] | None = None) -> list[dict[str, Any]]:
        """Read the public RPUC register and its complete municipality result set."""
        get_json = fetch or self._json
        page_size = 100
        page = 0
        total: int | None = None
        rows: dict[str, dict[str, Any]] = {}
        while total is None or page * page_size < total:
            query = urlencode({
                "municipi": "25912", "idioma": "ca", "firstRecord": page * page_size,
                "rpp": page_size, "sortDirection": "desc",
            })
            listing = get_json(f"{RPUC_BASE}/basica?{query}")
            entries = listing.get("llistat")
            if not isinstance(entries, list):
                raise ValueError("RPUC listing omitted llistat")
            total = int(listing.get("totals", 0))
            for item in entries:
                if item.get("municipi") != "Gimenells i el Pla de la Font":
                    continue
                code = str(item.get("codintExp") or item.get("codi") or "")
                if not code:
                    continue
                detail_query = urlencode({"codiExpedient": code, "idioma": "ca", "cercaPublic": "true"})
                detail = get_json(f"{RPUC_BASE}/detall?{detail_query}")
                row = self.parse_project(item, detail)
                rows.setdefault(row["id"], row)
            if not entries and page * page_size < total:
                raise ValueError("RPUC returned an empty page before the declared result total")
            if not entries:
                break
            page += 1
        return list(rows.values())

    @staticmethod
    def _json(url: str, *, data: dict | None = None, timeout: float = 30) -> dict:
        body = json.dumps(data).encode("utf-8") if data is not None else None
        headers = {"User-Agent": "homes-municipio-gimenells/1.0", "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(url, data=body, headers=headers)
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError(f"AOC e-TAULER response too large: {url}")
            parsed = json.loads(raw.decode(response.headers.get_content_charset() or "utf-8"))
            if not isinstance(parsed, dict):
                raise ValueError(f"Unexpected AOC e-TAULER response: {url}")
            return parsed

    @staticmethod
    def _normalized(value: str) -> str:
        value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
        return re.sub(r"\s+", " ", value).strip()

    @staticmethod
    def _classification_values(classifications: list[dict[str, Any]]) -> tuple[str | None, str | None]:
        category = next((x for x in classifications if x.get("concepte") == "Matèries"), None)
        procedure = next((x for x in classifications if x.get("concepte") == "Tipus de documents"), None)

        def display(item: dict[str, Any] | None) -> str | None:
            if not item:
                return None
            values = [item.get("categoria"), item.get("subcategoria")]
            return " / ".join(str(v) for v in values if v)

        return display(category), display(procedure)

    @classmethod
    def parse_etauler_record(cls, item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
        """Convert one public e-TAULER list/detail record to the board contract."""
        detail = detail or {}
        identity = str(item.get("id_edicte") or detail.get("id_edicte") or "")
        if not identity:
            raise ValueError("AOC e-TAULER record has no edicte ID")
        classifications = detail.get("classificacions") or item.get("classificacions") or []
        category, procedure = cls._classification_values(classifications)
        date_published = item.get("data_publicacio") or detail.get("data_publicacio")
        date_end = item.get("data_retirada") or detail.get("data_retirada")
        # List API dates are ISO; details currently use DD/MM/YYYY.
        for key, value in (("fecha_publicacion", date_published), ("fecha_fin", date_end)):
            if value and re.fullmatch(r"\d{2}/\d{2}/\d{4}", value):
                d, m, y = value.split("/")
                if key == "fecha_publicacion":
                    date_published = f"{y}-{m}-{d}"
                else:
                    date_end = f"{y}-{m}-{d}"
        attachments = []
        for document in detail.get("documents", []):
            uuid = document.get("uuidEdicte")
            if uuid:
                attachments.append({
                    "id": uuid,
                    "url": f"{ETAULER_BASE}/api/documents/{uuid}/info?ens={ETAULER_ENS}",
                    "tipo": "documento",
                })
        for attachment in detail.get("adjunts", []):
            uuid = attachment.get("uuid")
            attachments.append({
                "id": uuid,
                "titulo": attachment.get("descripcio"),
                "url": attachment.get("url"),
            })
        return {
            "id": f"etauler-{ETAULER_ENS}-{identity}",
            "fuente": "etauler_aoc",
            "fuente_original": "etauler_aoc",
            "documento_id": identity,
            "url": f"{ETAULER_BASE}/detall?idEns={ETAULER_ENS}&idEdicte={identity}",
            "titulo": item.get("titol") or detail.get("titol") or "",
            "descripcion": item.get("descripcio") or detail.get("descripcio"),
            "fecha_publicacion": date_published,
            "fecha_fin": date_end,
            "categoria": category,
            "procedimiento": procedure,
            "clasificaciones_originales": classifications,
            "expediente": None,
            "adjuntos": attachments,
            "estado_publicacion": item.get("tags") or detail.get("tags") or [],
        }

    def read_anuncios(
        self,
        board_url: str,
        *,
        gestion_reader: Callable[..., BoardResult] = read_board,
        api_fetch: Callable[..., dict] | None = None,
        channel_fetch: Callable[[str], bytes | None] | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
        max_pages: int = DEFAULT_MAX_PAGES,
    ) -> BoardResult:
        """Union the complete Gestiona board and AOC's current + historic archive."""
        primary = gestion_reader(board_url, insecure_ssl=self.config.get("insecure_ssl") is True)
        fetch = api_fetch or self._json
        by_id: dict[str, dict[str, Any]] = {row["id"]: {**row, "fuente_original": "gestiona"} for row in primary.anuncios}
        truncated = primary.truncated
        page = 0
        pages = 0
        total_pages: int | None = None
        seen_page_ids: set[tuple[int, tuple[str, ...]]] = set()

        while pages < max_pages:
            query = urlencode({
                "page": page, "size": page_size,
                "sort": "dataPublicacioEfectiva,desc", "ens": ETAULER_ENS, "locale": "ca",
            })
            url = f"{ETAULER_API}?{query}"
            try:
                # state=0 explicitly requests both active and historic notices.
                listing = fetch(url, data={"conceptes": [], "cerca": "", "destacat": None, "state": "0"})
                pages += 1
                records = listing.get("edictes")
                if not isinstance(records, list):
                    raise ValueError("AOC e-TAULER listing omitted edictes")
                if total_pages is None:
                    total = int(listing.get("totalEdictes", 0))
                    total_pages = (total + page_size - 1) // page_size
                page_ids = tuple(str(row.get("id_edicte") or "") for row in records)
                marker = (page, page_ids)
                if marker in seen_page_ids:
                    truncated = True
                    break
                seen_page_ids.add(marker)
                if not records and page < total_pages:
                    truncated = True
                    break
                def get_detail(item: dict[str, Any]) -> tuple[dict[str, Any] | None, bool]:
                    notice_id = str(item.get("id_edicte") or "")
                    if not notice_id:
                        return None, True
                    detail_url = f"{ETAULER_API}/{notice_id}?{urlencode({'ens': ETAULER_ENS, 'locale': 'ca'})}"
                    try:
                        return fetch(detail_url), False
                    except (OSError, HTTPError, URLError, ValueError, json.JSONDecodeError):
                        return None, True

                with ThreadPoolExecutor(max_workers=12) as pool:
                    details = list(pool.map(get_detail, records))
                for item, (detail, detail_failed) in zip(records, details):
                    notice_id = str(item.get("id_edicte") or "")
                    if not notice_id:
                        truncated = True
                        continue
                    truncated = truncated or detail_failed
                    row = self.parse_etauler_record(item, detail)
                    # The Gestiona board may contain the same publication. Keep
                    # one row when both public sources agree on title/date.
                    duplicate = next((key for key, current in by_id.items()
                        if self._normalized(str(current.get("titulo") or "")) == self._normalized(row["titulo"])
                        and row.get("fecha_publicacion")
                        and current.get("fecha_publicacion") == row.get("fecha_publicacion")
                        and self._normalized(str(current.get("descripcion") or "")) == self._normalized(str(row.get("descripcion") or ""))
                    ), None)
                    if duplicate is None:
                        by_id.setdefault(row["id"], row)
                    else:
                        current = by_id[duplicate]
                        sources = current.setdefault("fuentes_adicionales", [])
                        if row["url"] not in sources and current.get("url") != row["url"]:
                            sources.append(row["url"])
                        for attachment in row.get("adjuntos", []):
                            attached = current.setdefault("adjuntos", [])
                            if attachment not in attached:
                                attached.append(attachment)
                page += 1
                if page >= (total_pages or 0):
                    break
            except (OSError, HTTPError, URLError, ValueError, json.JSONDecodeError, TypeError):
                truncated = True
                break
        if total_pages is not None and pages < total_pages:
            truncated = True
        # The municipal site links its "Avisos / Pregons" collection to the
        # official eAgora channel. That channel's anonymous feed is separate
        # from Gestiona/e-TAULER and must not silently disappear from coverage.
        try:
            fetch_channel = channel_fetch or self._fetch_public_channel
            channel_payload = fetch_channel(EBANDO_URL)
            if channel_payload:
                # Until a stable public payload schema is available, retrieved
                # channel bytes are evidence of an unparsed supplemental feed.
                truncated = True
        except (OSError, HTTPError, URLError, ValueError):
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=primary.clicks + pages,
            truncated=truncated,
        )

    @staticmethod
    def _fetch_public_channel(url: str) -> bytes:
        request = Request(url, headers={"User-Agent": "homes-municipio-gimenells/1.0", "Accept": "application/json"})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError(f"eAgora response too large: {url}")
            return body
