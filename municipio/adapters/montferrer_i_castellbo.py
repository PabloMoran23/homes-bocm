"""Public e-TAULER reader for Montferrer i Castellbò."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "2514030008"
API = "https://tauler.seu-e.cat/api"


def _iso(value):
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_page(data, board_url):
    rows = []
    for item in data.get("edictes", []):
        eid = str(item.get("id_edicte", ""))
        if not eid:
            continue
        cats = item.get("classificacions") or []
        documents = item.get("documents") or []
        attachments = item.get("adjunts") or []
        category = "; ".join(dict.fromkeys(
            " / ".join(str(c.get(k)) for k in ("categoria", "subcategoria") if c.get(k))
            for c in cats if c.get("categoria") or c.get("subcategoria")
        ))
        detail = f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={eid}"
        row = {
            "id": "etauler-montferrer-i-castellbo-" + hashlib.sha256(f"{ENS}:{eid}".encode()).hexdigest()[:20],
            "fuente": "etauler", "documento_id": eid, "url": detail,
            "titulo": item.get("titol") or "", "descripcion": item.get("descripcio") or "",
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            "categoria": category or None, "procedimiento": None,
            "estado": "; ".join(item.get("tags") or []),
            "adjuntos": [], "referencias": [], "uuid_documentos": [],
        }
        # Detail endpoints expose document UUIDs and attachment metadata.
        row["uuid_documentos"] = [d["uuidEdicte"] for d in documents if d.get("uuidEdicte")]
        row["adjuntos"] = [a for a in attachments]
        rows.append(row)
    return rows


class MontferrerICastellboAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8"); return {"count": 0, "disabled": True}
    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path):
        url = "https://www.montferrercastellbo.cat/ajuntament/informacio-urbanistica/poum"
        response = requests.get(url, headers={"User-Agent": "homes-municipio-montferrer/1.0"}, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        rows = {}
        for a in soup.select("a[href]"):
            title = a.get_text(" ", strip=True)
            target = urljoin(response.url, a["href"])
            if not title or not any(token in (title + " " + target).lower() for token in
                                    ("poum", "modificació", "modificacion", "pla parcial", "urbanització", "urbanitzacio")):
                continue
            if not target.startswith("https://"):
                continue
            ident = "montferrer-planejament-" + hashlib.sha256(target.encode()).hexdigest()[:16]
            rows[ident] = {"id": ident, "municipio": "Montferrer i Castellbò", "codigo_ine": "25140",
                "titulo": title, "tipo": "planeamiento urbanístico", "url": target,
                "inventory_url": url, "source": "ayuntamiento", "origen": "inventario_planeamiento",
                "publication_ready": False, "geometry_status": "unavailable"}
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows.values()), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "current_planning_inventory"}
    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-anuncios/1.0"}
        params = {"ens": ENS, "locale": "ca"}
        first_url = f"{API}/edictes?{urlencode(params)}"
        first = session.get(first_url, headers=headers, timeout=30)
        first.raise_for_status()
        payload = first.json()
        total_pages = int(payload.get("totalPages", 1))
        rows = parse_page(payload, board_url)
        seen = {r["documento_id"] for r in rows}
        truncated = total_pages > 500
        pages = min(total_pages, 500)
        for page in range(1, pages):
            response = session.get(first_url + f"&page={page}", headers=headers, timeout=30)
            try:
                response.raise_for_status()
                data = response.json()
                batch = parse_page(data, board_url)
                if int(data.get("currentPage", page)) != page:
                    truncated = True
                    break
                for row in batch:
                    if row["documento_id"] not in seen:
                        seen.add(row["documento_id"]); rows.append(row)
            except (requests.RequestException, ValueError, json.JSONDecodeError):
                truncated = True
                break
        if len(rows) < int(payload.get("totalEdictes", len(rows))):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=rows, clicks=max(0, min(pages, total_pages)-1), truncated=truncated)
