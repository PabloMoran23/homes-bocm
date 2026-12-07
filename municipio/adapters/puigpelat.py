"""Puigpelat e-tauler and municipal transparency archive readers."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "4311910007"
API_ROOT = "https://tauler.seu-e.cat/api"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=4311910007"
ARCHIVE_URL = (
    "https://seu-e.cat/ca/web/puigpelat/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/"
    "tauler-d-edictes-i-anuncis"
)
PLANNING_URL = "https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/"
NNSS_URL = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=273128&downloadType=1&idioma=ca"
USER_AGENT = "homes-municipio-puigpelat/1.0 (public read-only)"
PAGE_SIZE = 100
MAX_PAGES = 60


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _notice_id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]
    return f"puigpelat-{source}-{digest}"


def _expediente(*values: Any) -> str | None:
    for value in values:
        if not value:
            continue
        text = str(value).strip()
        match = re.search(r"\b(?:exp(?:edient)?\.?|n[uú]m(?:ero)?\.?\s*d['’]?expedient)\s*[:#-]?\s*([A-Z0-9][A-Z0-9./_-]{2,})", text, re.I)
        if match:
            return match.group(1).rstrip(".,;)")
    return None


def _classifications(value: Any) -> tuple[list[dict[str, Any]], list[str]]:
    rows = value if isinstance(value, list) else []
    canonical = []
    labels = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        row = {k: item.get(k) for k in ("concepte", "categoria", "subcategoria", "tipus") if item.get(k) is not None}
        canonical.append(row)
        label = " / ".join(str(row[k]).strip() for k in ("concepte", "categoria", "subcategoria") if row.get(k))
        if label:
            labels.append(label)
    return canonical, labels


def parse_edictes(payload: dict[str, Any], details: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Convert one e-tauler API response to unfiltered municipal notices."""
    details = details or {}
    records: list[dict[str, Any]] = []
    for raw in payload.get("edictes", []):
        if not isinstance(raw, dict) or not raw.get("id_edicte"):
            continue
        edicte_id = str(raw["id_edicte"])
        detail = details.get(edicte_id, {})
        classifications, categories = _classifications(raw.get("classificacions") or detail.get("classificacions"))
        documents = []
        for doc in detail.get("documents", []) or []:
            if not isinstance(doc, dict):
                continue
            uuid = doc.get("uuidEdicte") or doc.get("uuidDocument")
            if uuid:
                documents.append({
                    "tipo": "documento publicado",
                    "url": f"{API_ROOT}/documents/{uuid}/info?ens={ENS_ID}",
                    "documento_id": str(uuid),
                })
        for attachment in detail.get("adjunts", []) or []:
            if isinstance(attachment, dict) and attachment.get("url"):
                documents.append({"titulo": attachment.get("descripcio"), "url": attachment["url"]})
        source_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={edicte_id}"
        records.append({
            "id": _notice_id("etauler", edicte_id),
            "fuente": "etauler_puigpelat",
            "documento_id": edicte_id,
            "url": source_url,
            "titulo": raw.get("titol") or detail.get("titol") or "",
            "descripcion": raw.get("descripcio") or detail.get("descripcio"),
            "fecha_publicacion": _iso(raw.get("data_publicacio") or detail.get("data_publicacio")),
            "fecha_fin": _iso(raw.get("data_retirada") or detail.get("data_retirada")),
            "categoria": categories,
            "clasificaciones_originales": classifications,
            "estado_publicacion": raw.get("tags") or detail.get("tags") or [],
            "referencias": detail.get("referencies") or [],
            "expediente": raw.get("numero_expedient") or detail.get("numero_expedient") or _expediente(raw.get("descripcio"), detail.get("descripcio")),
            "procedimiento": raw.get("procediment") or raw.get("procedure") or detail.get("procediment") or detail.get("procedure"),
            "adjuntos": documents,
        })
    return records


def parse_archive(html: str, archive_url: str = ARCHIVE_URL) -> list[dict[str, Any]]:
    """Parse the municipality's own Seu-e.cat edict archive page."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for table in soup.select("table"):
        headers = [th.get_text(" ", strip=True).lower() for th in table.select("thead th")]
        if not any("títol" in h or "titulo" in h for h in headers):
            continue
        for tr in table.select("tbody tr"):
            cells = tr.find_all("td", recursive=False)
            if len(cells) < 2:
                continue
            title = cells[1].get_text(" ", strip=True)
            if not title:
                continue
            links = [{"titulo": a.get_text(" ", strip=True), "url": a.get("href", "") if a.get("href", "").startswith("http") else "https://seu-e.cat" + a.get("href", "")}
                     for a in tr.select("a[href]")]
            published = _iso(cells[0].get_text(" ", strip=True)) if cells else None
            href = links[0]["url"] if links else archive_url
            identity = href or title
            records[identity] = {
                "id": _notice_id("seue-archive", identity), "fuente": "seue_puigpelat_archive",
                "documento_id": None, "url": href, "titulo": title,
                "descripcion": cells[2].get_text(" ", strip=True) if len(cells) > 2 else None,
                "fecha_publicacion": published,
                "fecha_fin": _iso(cells[5].get_text(" ", strip=True)) if len(cells) > 5 else None,
                "expediente": cells[6].get_text(" ", strip=True) if len(cells) > 6 and cells[6].get_text(" ", strip=True) else None,
                "categoria": [], "adjuntos": links,
            }
    # The Seu-e.cat page also exposes an official static archive article outside its table.
    for article in soup.select(".journal-content-article"):
        links = [{"titulo": a.get_text(" ", strip=True), "url": "https://seu-e.cat" + a.get("href", "")}
                 for a in article.select("a[href]") if a.get("href", "").startswith("/documents/")]
        if not links:
            continue
        title_node = article.find(["h1", "h2", "h3", "h4"])
        title = title_node.get_text(" ", strip=True) if title_node else article.get_text(" ", strip=True)
        title = re.split(r"\s+(?:Descarrega\b|Actualitzaci[oó]:)", title, maxsplit=1, flags=re.I)[0].strip()
        identity = links[0]["url"]
        records.setdefault(identity, {
            "id": _notice_id("seue-archive", identity), "fuente": "seue_puigpelat_archive",
            "documento_id": None, "url": identity, "titulo": title,
            "descripcion": None, "fecha_publicacion": None, "fecha_fin": None,
            "expediente": None, "categoria": [], "adjuntos": links,
        })
    return list(records.values())


class PuigpelatAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.puigpelat.altanet.org")

    def _request_json(self, url: str, *, data: dict[str, Any] | None = None) -> dict[str, Any]:
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        body = None
        if data is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(data).encode("utf-8")
        with urlopen(Request(url, data=body, headers=headers), timeout=45) as response:
            return json.loads(response.read(5_000_001).decode("utf-8"))

    def _request_text(self, url: str) -> str:
        with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=45) as response:
            return response.read(5_000_001).decode(response.headers.get_content_charset() or "utf-8", "replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        base = API_ROOT + "/edictes"
        size = PAGE_SIZE
        page = 0
        clicks = 0
        truncated = False
        seen: dict[str, dict[str, Any]] = {}
        while page < MAX_PAGES:
            query = urlencode({"ens": ENS_ID, "locale": "ca", "page": page, "size": size, "sort": "dataPublicacioEfectiva,desc"})
            payload = self._request_json(f"{base}?{query}", data={"conceptes": [], "cerca": "", "destacat": None, "state": "0"})
            rows = payload.get("edictes") or []
            if not isinstance(rows, list):
                truncated = True
                break
            if page == 0 and not isinstance(payload.get("totalEdictes"), int):
                truncated = True
                break
            # Details expose the published documents and cross references.
            details: dict[str, dict[str, Any]] = {}
            for row in rows:
                if not isinstance(row, dict) or not row.get("id_edicte"):
                    continue
                did = str(row["id_edicte"])
                detail_url = f"{base}/{did}?" + urlencode({"ens": ENS_ID, "locale": "ca"})
                try:
                    details[did] = self._request_json(detail_url)
                except Exception:
                    truncated = True
            for rec in parse_edictes(payload, details):
                seen.setdefault(rec["id"], rec)
            total = payload["totalEdictes"]
            if not rows or len(seen) >= total:
                break
            page += 1
            clicks += 1
        else:
            truncated = True
        if page < MAX_PAGES and len(seen) < payload.get("totalEdictes", 0) and payload.get("edictes"):
            truncated = True

        # This is a separate, official municipal transparency mirror/archive.
        try:
            archive = parse_archive(self._request_text(ARCHIVE_URL))
            for rec in archive:
                # Normalize titles to deduplicate notices repeated in the public e-tauler.
                key = re.sub(r"\W+", " ", rec["titulo"]).strip().casefold()
                api_match = next((x for x in seen.values() if re.sub(r"\W+", " ", x["titulo"]).strip().casefold() == key), None)
                if api_match:
                    api_match["adjuntos"] = list({a.get("url"): a for a in [*api_match.get("adjuntos", []), *rec.get("adjuntos", [])]}.values())
                else:
                    seen.setdefault(rec["id"], rec)
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(seen.values()), clicks=clicks, truncated=truncated)

    def _write(self, output: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The RPUC is the Generalitat's authoritative, searchable register of
        # current municipal planning instruments and their complete documents.
        row = {
            "id": "puigpelat-rpuc-nnss-current", "municipio": "Puigpelat", "codigo_ine": ENS_ID[:5],
            "titulo": "Text refós de la 2a revisió de les Normes Subsidiàries de Planejament de Puigpelat",
            "tipo": "planeamiento urbanístico vigente", "url": PLANNING_URL,
            "url_documento": NNSS_URL, "source": "Generalitat de Catalunya - RPUC",
            "origen": "registre_planejament_urbanistic", "fecha": None,
            "fecha_aprob": "2002-03-20", "fecha_publicacion": "2006-11-20",
            "publication_ready": False, "geometry": None,
            "geometry_status": "El registre publica documents urbanístics; no s'ha verificat geometria vinculada a un projecte.",
        }
        return self._write(Path(out_jsonl), [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), []) | {"status": "disabled", "reason": "No s'ha verificat un registre públic de llicències concedides."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
