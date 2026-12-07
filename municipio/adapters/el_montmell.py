"""Public e-TAULER reader for Ajuntament del Montmell."""
from __future__ import annotations

import json
import hashlib
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


ENS_ID = "4309010007"
BOARD_URL = "https://tauler.seu.cat/inici.do?idens=4309010007"
TRANSPARENCY_ARCHIVE_URL = "https://seu-e.cat/ca/web/elmontmell/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
API_BASE = "https://tauler.seu-e.cat/api"
RPUC_BASE = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_LIST_URL = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=43090&reqCode=cerca"
PAGE_SIZE = 25
MAX_PAGES = 100


def _classification(edict: dict[str, Any], concept: str) -> list[dict[str, Any]]:
    return [c for c in edict.get("classificacions", []) if c.get("concepte") == concept]


def _record(edict: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail = detail or {}
    edict_id = str(edict.get("id_edicte") or "")
    if not edict_id:
        raise ValueError("e-TAULER notice missing id_edicte")
    detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={edict_id}"
    documents: list[dict[str, Any]] = []
    for kind in ("documents", "adjunts"):
        for item in detail.get(kind) or []:
            uuid = item.get("uuidEdicte") or item.get("uuidDiligencia") or item.get("uuid")
            if uuid:
                documents.append({
                    "tipo": kind,
                    "id": str(uuid),
                    "url": f"{API_BASE}/documents/{uuid}/info?ens={ENS_ID}",
                })
    unique_docs = {doc["url"]: doc for doc in documents}
    topics = _classification(edict, "Matèries") or _classification(detail, "Matèries")
    procedures = _classification(edict, "Procedència") or _classification(detail, "Procedència")
    doc_types = _classification(edict, "Tipus de documents") or _classification(detail, "Tipus de documents")
    return {
        "id": f"etauler-{ENS_ID}-{edict_id}",
        "fuente": "etauler_aoc",
                "fuente_original": "etauler_aoc",
        "sede": ENS_ID,
        "documento_id": edict_id,
        "url": detail_url,
        "source_url": detail_url,
        "titulo": edict.get("titol") or detail.get("titol") or "",
        "descripcion": edict.get("descripcio") or detail.get("descripcio") or "",
        "fecha_publicacion": edict.get("data_publicacio") or None,
        "fecha_fin": edict.get("data_retirada") or None,
        "categoria": [{"categoria": x.get("categoria"), "subcategoria": x.get("subcategoria")}
                      for x in topics],
        "procedimiento": [{"categoria": x.get("categoria"), "subcategoria": x.get("subcategoria")}
                          for x in procedures],
        "tipo_documento": [{"categoria": x.get("categoria"), "subcategoria": x.get("subcategoria")}
                           for x in doc_types],
        "estado_original": list(edict.get("tags") or detail.get("tags") or []),
        "referencias": detail.get("referencias") or [],
        "documentos": list(unique_docs.values()),
    }


def _get_json(session: Any, url: str, *, timeout: float) -> dict[str, Any]:
    response = session.get(url, timeout=timeout, headers={"User-Agent": "homes-municipio-el-montmell/1.0"})
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return data


class _DownloadLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self._current: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self._current = {"href": href, "text": ""}

    def handle_data(self, data: str) -> None:
        if self._current is not None:
            self._current["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._current is not None:
            self.links.append(self._current)
            self._current = None


def parse_transparency_archive(page: str, source_url: str = TRANSPARENCY_ARCHIVE_URL) -> list[dict[str, Any]]:
    """Capture public notice attachments surfaced by the municipality's archive page."""
    parser = _DownloadLinks()
    parser.feed(page)
    records: dict[str, dict[str, Any]] = {}
    for link in parser.links:
        target = urljoin(source_url, link["href"])
        parsed = urlparse(target)
        title = " ".join(link["text"].split())
        if parsed.hostname not in {"seu-e.cat", "www.seu-e.cat"} or not parsed.path.startswith("/documents/") or not title:
            continue
        key = hashlib.sha256(target.split("?")[0].encode()).hexdigest()[:20]
        records.setdefault(f"seue-4309010007-{key}", {
            "id": f"seue-4309010007-{key}",
            "fuente": "transparencia_municipal",
            "fuente_original": "transparencia_municipal",
            "sede": "4309010007",
            "url": source_url,
            "source_url": source_url,
            "titulo": title,
            "documentos": [{"tipo": "documento", "titulo": title, "url": target}],
        })
    return list(records.values())


def read_board(
    board_url: str = BOARD_URL,
    *,
    session: Any | None = None,
    timeout: float = 30,
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Read every page in AOC e-TAULER, including historical public notices."""
    if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
        raise ValueError(f"Unexpected Montmell board URL: {board_url}")
    client = session or requests.Session()
    records: dict[str, dict[str, Any]] = {}
    page_count = 0
    truncated = False
    total_pages: int | None = None
    for page in range(max_pages):
        query = urlencode({"ens": ENS_ID, "locale": "ca", "page": page, "size": page_size,
                           "sort": "dataPublicacioEfectiva,desc"})
        listing = _get_json(client, f"{API_BASE}/edictes?{query}", timeout=timeout)
        if not isinstance(listing.get("edictes"), list) or not isinstance(listing.get("totalPages"), int):
            raise ValueError("Malformed e-TAULER listing response")
        if listing.get("totalEdictes", 0) < 0:
            raise ValueError("Invalid e-TAULER totalEdictes")
        total_pages = listing["totalPages"]
        if page >= total_pages:
            break
        page_count += 1
        for edict in listing["edictes"]:
            edict_id = str(edict.get("id_edicte") or "")
            if not edict_id:
                truncated = True
                continue
            detail_url = f"{API_BASE}/edictes/{edict_id}?ens={ENS_ID}&locale=ca"
            try:
                detail = _get_json(client, detail_url, timeout=timeout)
            except Exception:
                detail = {}
                truncated = True
            rec = _record(edict, detail)
            records.setdefault(rec["id"], rec)
        if page + 1 >= total_pages:
            break
    else:
        truncated = True
    if total_pages is None or page_count != total_pages:
        truncated = True
    try:
        archive_response = client.get(TRANSPARENCY_ARCHIVE_URL, timeout=timeout,
                                     headers={"User-Agent": "homes-municipio-el-montmell/1.0"})
        archive_response.raise_for_status()
        archive_rows = parse_transparency_archive(archive_response.text)
        existing_titles = {" ".join(str(row.get("titulo") or "").casefold().split()) for row in records.values()}
        for row in archive_rows:
            title_key = " ".join(row["titulo"].casefold().split())
            if title_key not in existing_titles:
                records.setdefault(row["id"], row)
                existing_titles.add(title_key)
    except Exception:
        truncated = True
    return BoardResult(board_url=BOARD_URL, anuncios=list(records.values()), clicks=page_count + 1, truncated=truncated)


class ElMontmellAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        client = requests.Session()
        params = {"municipi": "43090", "idioma": "ca", "firstRecord": 0, "rpp": 100,
                  "sortDirection": "desc"}
        response = client.get(f"{RPUC_BASE}/basica", params=params, timeout=30)
        response.raise_for_status()
        listing = response.json()
        total = listing.get("totals")
        if not isinstance(total, int) or not isinstance(listing.get("llistat"), list):
            raise ValueError("Malformed RPUC planning inventory response")
        inventory = list(listing["llistat"])
        while len(inventory) < total:
            params["firstRecord"] = len(inventory)
            page = client.get(f"{RPUC_BASE}/basica", params=params, timeout=30)
            page.raise_for_status()
            batch = page.json().get("llistat")
            if not isinstance(batch, list) or not batch:
                raise ValueError("RPUC planning inventory stopped before its reported total")
            inventory.extend(batch)
        items = [item for item in inventory[:total] if item.get("municipi") == "El Montmell"]
        rows = []
        for item in items:
            code = str(item.get("codi") or "")
            if not code:
                raise ValueError("RPUC inventory record missing codi")
            detail_response = client.get(
                f"{RPUC_BASE}/detall",
                params={"codiExpedient": code, "idioma": "ca", "cercaPublic": "false"},
                timeout=30,
            )
            detail_response.raise_for_status()
            detail = detail_response.json()
            tree_response = client.get(
                f"{RPUC_BASE}/arbre",
                params={"codiExpedient": code, "idioma": "ca", "cercaPublic": "false"},
                timeout=30,
            )
            tree_response.raise_for_status()
            documents = []
            def collect(nodes):
                for node in nodes if isinstance(nodes, list) else []:
                    for document in node.get("data") or []:
                        document_id = document.get("idDocument")
                        if document_id:
                            documents.append({
                                "titulo": document.get("nomDocument"),
                                "url": f"{RPUC_BASE}/documents?documentId={document_id}&downloadType=inline&idioma=ca",
                            })
                    collect(node.get("children"))
            collect(tree_response.json())
            rows.append({
                "id": f"rpuc-43090-{code}",
                "municipio": "El Montmell",
                "codigo_ine": "43090",
                "titulo": detail.get("tema") or item.get("tema") or detail.get("tipologiaCA") or "",
                "tipo": detail.get("tipologiaCA") or item.get("instrumentca"),
                "fecha_publicacion": detail.get("dataPublicacio") or None,
                "fecha_acuerdo": detail.get("dataAprovacio") or None,
                "expediente": detail.get("numComplet") or item.get("nomComplet"),
                "vigencia": item.get("vigencia"),
                "url": f"{RPUC_BASE}/detall?codiExpedient={code}&idioma=ca&cercaPublic=false",
                "source_url": RPUC_LIST_URL,
                "source": "rpuc_generalitat",
                "origen": "inventario_planeamiento_vigente",
                "documentos": documents,
                "publication_ready": False,
                "geometry_status": "unavailable",
            })
        return {**self._write(out_jsonl, rows), "source": RPUC_LIST_URL,
                "coverage": "RPUC current local records", "inventory_records": total}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True,
                "reason": "No se verificó un registro público fiable de licencias municipales concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
