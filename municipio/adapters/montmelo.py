"""Montmeló municipal projects and complete official notice-board capture."""

from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class MontmeloAyuntamientoAdapter(AyuntamientoAdapter):
    slug = "montmelo"
    BASE = "https://www.montmelo.cat"
    BOARD = "https://ajuntamentdemontmelo.eadministracio.cat/board"
    ARCHIVE = "https://tauler.seu-e.cat"
    ENS_ID = "813500000"
    PROJECT_PAGE = (
        "https://www.montmelo.cat/ajuntament/plans-i-projectes/"
        "plans/pla-dordenacio-urbanistica-municipal-de-montmelo-poum.html"
    )
    USER_AGENT = "homes-municipio-montmelo/1.0"
    PAGE_SIZE = 25
    MAX_ARCHIVE_PAGES = 200

    def __init__(self, slug: str = "montmelo", config: dict[str, Any] | None = None,
                 base_url: str = BASE):
        super().__init__(slug, config, base_url)
        self._session_factory: Callable[[], requests.Session] = requests.Session

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        tmp.replace(path)
        return {"status": "ok", "rows": len(rows)}

    @classmethod
    def _get_json(cls, session: requests.Session, url: str) -> dict[str, Any]:
        response = session.get(url, timeout=35, headers={"User-Agent": cls.USER_AGENT,
                                                          "Accept": "application/json"})
        response.raise_for_status()
        value = response.json()
        if not isinstance(value, dict):
            raise ValueError(f"Expected JSON object from {url}")
        return value

    @staticmethod
    def _iso(value: Any) -> str | None:
        if not value:
            return None
        raw = str(value).strip()
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(raw[:10], fmt).date().isoformat()
            except ValueError:
                pass
        return None

    @classmethod
    def _etauler_record(cls, item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
        eid = str(item.get("id_edicte") or (detail or {}).get("id_edicte") or "").strip()
        if not eid.isdigit():
            raise ValueError("e-Tauler record has no numeric id_edicte")
        detail_available = detail is not None
        detail = detail or {}
        title = str(item.get("titol") or detail.get("titol") or "").strip()
        categories = item.get("classificacions") or detail.get("classificacions") or []
        published = cls._iso(item.get("data_publicacio") or detail.get("data_publicacio"))
        end_date = cls._iso(item.get("data_retirada") or detail.get("data_retirada"))
        detail_url = f"{cls.ARCHIVE}/detall?idEns={cls.ENS_ID}&idEdicte={eid}"
        attachments = []
        for doc in detail.get("documents", []):
            uuid = doc.get("uuidEdicte")
            if uuid:
                attachments.append({"tipo": "documento", "titulo": "Edicte publicat",
                                    "url": f"{cls.ARCHIVE}/api/documents/{uuid}/info?ens={cls.ENS_ID}"})
        for doc in detail.get("adjunts", []):
            uuid = doc.get("uuid")
            if uuid:
                attachments.append({"tipo": "adjunto", "titulo": str(doc.get("descripcio") or "Adjunt"),
                                    "url": f"{cls.ARCHIVE}/api/documents/{uuid}/info?ens={cls.ENS_ID}"})
        return {
            "id": f"montmelo-etauler-{eid}",
            "fuente": "etauler_seu_e_cat",
            "fuente_original": "etauler_seu_e_cat",
            "fuente_url": detail_url,
            "documento_id": eid,
            "url": detail_url,
            "titulo": title,
            "descripcion": str(item.get("descripcio") or detail.get("descripcio") or "").strip() or None,
            "fecha_publicacion": published,
            "fecha_fin": end_date,
            "categoria": categories,
            "clasificaciones_originales": categories,
            "adjuntos": attachments,
            "detalle_api_disponible": detail_available,
            "tags_originales": item.get("tags") or detail.get("tags") or [],
        }

    @classmethod
    def read_archive(cls, *, session: requests.Session | None = None,
                     max_pages: int | None = None, detail_workers: int = 8,
                     pause_s: float = 0.0) -> BoardResult:
        """Read every page of the official archived e-Tauler API, without filters."""
        session = session or requests.Session()
        page_cap = max_pages or cls.MAX_ARCHIVE_PAGES
        base = f"{cls.ARCHIVE}/api/edictes"
        params = {"size": cls.PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc",
                  "ens": cls.ENS_ID, "locale": "ca"}
        items: dict[str, dict[str, Any]] = {}
        truncated = False
        total: int | None = None
        pages = 0
        for page in range(page_cap):
            try:
                response = session.get(base, params={**params, "page": page}, timeout=35,
                                       headers={"User-Agent": cls.USER_AGENT, "Accept": "application/json"})
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
                    raise ValueError(f"Unexpected e-Tauler archive response at page {page}")
            except Exception:
                if not items:
                    return BoardResult(board_url=f"{cls.ARCHIVE}/inici?idEns={cls.ENS_ID}",
                                       anuncios=[], clicks=pages, truncated=True)
                truncated = True
                break
            if total is None:
                total = int(payload.get("totalEdictes", 0))
            batch = payload["edictes"]
            pages += 1
            for item in batch:
                if isinstance(item, dict) and item.get("id_edicte") is not None:
                    items.setdefault(str(item["id_edicte"]), item)
            if len(items) >= total:
                break
            if not batch:
                truncated = True
                break
            if pause_s:
                time.sleep(pause_s)
        else:
            truncated = bool(total and len(items) < total)
        if total is not None and len(items) < total:
            truncated = True

        def fetch_detail(pair: tuple[str, dict[str, Any]]) -> tuple[str, dict[str, Any] | None]:
            eid, _ = pair
            for attempt in range(2):
                worker = requests.Session()
                try:
                    detail = cls._get_json(worker, f"{base}/{eid}?ens={cls.ENS_ID}&locale=ca")
                    return eid, detail
                except Exception:
                    if attempt == 0:
                        time.sleep(0.25)
                finally:
                    worker.close()
            return eid, None

        details: dict[str, dict[str, Any] | None] = {}
        with ThreadPoolExecutor(max_workers=max(1, detail_workers)) as pool:
            futures = [pool.submit(fetch_detail, (eid, item)) for eid, item in items.items()]
            for future in as_completed(futures):
                eid, detail = future.result()
                details[eid] = detail
                if detail is None:
                    truncated = True
        rows = [cls._etauler_record(item, details.get(eid)) for eid, item in items.items()]
        return BoardResult(board_url=f"{cls.ARCHIVE}/inici?idEns={cls.ENS_ID}",
                           anuncios=rows, clicks=max(0, pages - 1), truncated=truncated)

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.2),
                             insecure_ssl=self.config.get("insecure_ssl") is True)
        archive = self.read_archive(pause_s=float(self.config.get("archive_delay_s") or 0.0))
        merged: dict[str, dict[str, Any]] = {}
        for row in [*current.anuncios, *archive.anuncios]:
            row.setdefault("fuente_original", row.get("fuente") or "gestiona")
            row.setdefault("fuente_url", row.get("url") or board_url)
            merged.setdefault(str(row["id"]), row)
        return BoardResult(board_url=board_url, anuncios=list(merged.values()),
                           clicks=current.clicks + archive.clicks,
                           truncated=current.truncated or archive.truncated)

    @classmethod
    def parse_poum(cls, html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text(" ", strip=True)
        if "Pla d'Ordenació Urbanística Municipal" not in text and "Pla d’Ordenació Urbanística Municipal" not in text:
            raise ValueError("Official POUM heading missing")
        body = re.sub(r"\s+", " ", text)
        if "8 de març de 2012" not in body:
            raise ValueError("Definitive approval date not found on POUM page")
        docs = []
        for a in soup.select("a[href]"):
            href = urljoin(cls.PROJECT_PAGE, a["href"])
            label = a.get_text(" ", strip=True)
            if label and ("POUM" in label.upper() or "RPUC" in label.upper()):
                docs.append({"titulo": label, "url": href})
        if not docs:
            raise ValueError("POUM page has no linked official plan documents")
        return [{"id": "montmelo-poum-2012", "municipio": "Montmeló",
                 "titulo": "Pla d'Ordenació Urbanística Municipal de Montmeló (POUM)",
                 "tipo": "planeamiento_urbanistico", "fecha_acuerdo": "2012-03-08",
                 "fecha_publicacion": "2012-05-25", "url": cls.PROJECT_PAGE,
                 "documentos": docs, "source": "ayuntamiento",
                 "origen": "planejament_urbanistic_municipal", "publication_ready": False,
                 "geometry_status": "unavailable"}]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = self._session_factory()
        try:
            response = session.get(self.PROJECT_PAGE, timeout=35,
                                   headers={"User-Agent": self.USER_AGENT})
            response.raise_for_status()
            return self._write(out_jsonl, self.parse_poum(response.text))
        finally:
            session.close()

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
