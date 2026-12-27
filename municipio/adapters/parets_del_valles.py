"""Official current planning inventory, without inferred dates or geometry."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.onboarding_snapshot import reviewed_records

SETTINGS = {
    "slug": "parets-del-valles",
    "nombre": "Parets del Vallès",
    "ine": "08159",
    "province": "Barcelona",
    "region": "catalunya",
    "cls": "ParetsDelVallesAyuntamientoAdapter",
    "url": "https://www.parets.cat/ajuntament/informacio-oficial/urbanisme/planejament-urbanistic-derivat.html",
    "content": ".ddbbtext",
    "title": "#title0",
    "mode": "sections",
    "document_paths": ["/media/repository/"],
}

MUNICIPIO = SETTINGS["nombre"]
INE_MUN = SETTINGS["ine"]
RPUC_SEARCH = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
RPUC_DETAIL = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/"
USER_AGENT = "Mozilla/5.0 (compatible; municipal-inventory/1.0)"


def parse_inventory(html, url):
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(SETTINGS["content"])
    if content is None:
        raise ValueError("Planning inventory content selector missing")
    documents, groups = [], []

    def doc(anchor):
        target = urljoin(url, anchor.get("href", ""))
        if urlparse(target).hostname != urlparse(url).hostname:
            return None
        if not any(part in urlparse(target).path.lower() for part in SETTINGS["document_paths"]):
            return None
        return {"titulo": anchor.get_text(" ", strip=True), "url": target}

    if SETTINGS["mode"] == "sections":
        current = None
        for node in content.find_all(["h2", "h3", "a"]):
            if node.name in ("h2", "h3"):
                text = node.get_text(" ", strip=True)
                if not text:
                    continue
                if node.name == "h2" and text in ("Plans de millora", "Plans especials", "Pla parcial"):
                    current = None
                elif text == "Projecte":
                    continue
                else:
                    current = [text, []]
                    groups.append(current)
            elif current is not None:
                item = doc(node)
                if item:
                    current[1].append(item)
    else:
        title = soup.select_one(SETTINGS["title"])
        if title is None:
            raise ValueError("Plan title missing")
        groups = [
            (
                title.get_text(" ", strip=True),
                [item for anchor in content.select("a[href]") if (item := doc(anchor))],
            )
        ]
    rows = []
    for title, documents in groups:
        unique = {item["url"]: item for item in documents}
        if not title or not unique:
            continue
        rows.append(
            {
                "id": SETTINGS["slug"] + "-plan-" + hashlib.sha256(title.encode()).hexdigest()[:16],
                "municipio": SETTINGS["nombre"],
                "codigo_ine": SETTINGS["ine"],
                "titulo": title,
                "tipo": "instrumento de planeamiento",
                "url": url,
                "source": "ayuntamiento",
                "origen": "inventario_planeamiento",
                "documentos": list(unique.values()),
                "publication_ready": False,
                "geometry_status": "unavailable",
            }
        )
    if not rows:
        raise ValueError("No named plans with supporting documents found")
    return rows


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(raw[:10]).date().isoformat()
    except ValueError:
        return None


def parse_rpuc_planning(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get("llistat")
    if not isinstance(rows, list) or not isinstance(payload.get("totals"), int):
        raise ValueError("respuesta RPUC sin llistat municipal")
    if len(rows) < int(payload["totals"]):
        raise ValueError("la página RPUC retornada está incompleta")
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("codi"):
            continue
        if str(row.get("municipi") or "").strip() != MUNICIPIO:
            continue
        code = str(row["codi"])
        title = str(row.get("tema") or row.get("instrumentca") or "Instrument de planejament urbanístic")
        out.append(
            {
                "id": f"{SETTINGS['slug']}-rpuc-{code}",
                "municipio": MUNICIPIO,
                "codigo_ine": INE_MUN,
                "titulo": title[:500],
                "tipo": row.get("instrumentca") or "instrumento de planeamiento",
                "fecha": _iso_date(row.get("data")),
                "fecha_aprob": _iso_date(row.get("dataAprovacio")),
                "fecha_publicacion": _iso_date(row.get("dataPublicacio")),
                "expediente": row.get("nomComplet"),
                "url": RPUC_DETAIL + code,
                "url_documento": RPUC_DETAIL + code,
                "source": "RPUC - Generalitat de Catalunya",
                "origen": "planejament_municipal",
                "estado_vigencia": row.get("vigencia"),
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
            }
        )
    if not out:
        raise ValueError("RPUC no devolvió instrumentos de Parets del Vallès")
    return out


def _municipal_unreachable(exc: BaseException) -> bool:
    if isinstance(exc, requests.HTTPError):
        return False
    if isinstance(exc, (requests.Timeout, requests.ConnectionError, requests.exceptions.SSLError)):
        return True
    text = str(exc).lower()
    return any(
        marker in text
        for marker in (
            "timed out",
            "timeout",
            "unexpected_eof",
            "eof occurred",
            "connection reset",
            "connection aborted",
            "connection refused",
            "network is unreachable",
            "name or service not known",
            "temporary failure in name resolution",
        )
    )


class ParetsDelVallesAyuntamientoAdapter(AyuntamientoAdapter):
    def _fetch_municipal(self) -> tuple[str, str]:
        response = requests.get(
            SETTINGS["url"],
            timeout=30,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(SETTINGS["url"]).hostname:
            raise ValueError("Unexpected inventory redirect")
        return response.text, response.url

    def _fetch_rpuc(self) -> dict[str, Any]:
        params = urlencode(
            {
                "municipi": INE_MUN,
                "idioma": "ca",
                "firstRecord": 0,
                "rpp": 1000,
                "sortDirection": "desc",
            }
        )
        response = requests.get(
            f"{RPUC_SEARCH}?{params}",
            timeout=45,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        )
        response.raise_for_status()
        raw = response.content
        if len(raw) > 2_000_000:
            raise ValueError("respuesta RPUC demasiado grande")
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("respuesta RPUC inesperada")
        return payload

    def _rpuc_rows(self) -> list[dict[str, Any]]:
        return parse_rpuc_planning(self._fetch_rpuc())

    def _write_jsonl(self, path: Path, rows: list[dict[str, Any]]) -> int:
        rows = reviewed_records(path, rows)
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return len(rows)

    def backfill_proyectos(self, out_jsonl: Path):
        meta: dict[str, Any] = {
            "publication_ready": False,
            "coverage": "current_document_inventory",
            "source": SETTINGS["url"],
        }
        try:
            html, final_url = self._fetch_municipal()
            rows = parse_inventory(html, final_url)
        except Exception as exc:
            if not _municipal_unreachable(exc):
                raise
            rows = self._rpuc_rows()
            meta = {
                "publication_ready": False,
                "source": RPUC_SEARCH,
                "fallback": "municipal_tls",
                "municipal_error": f"{type(exc).__name__}: {exc}"[:300],
                "coverage": (
                    "registro RPUC de planeamiento (INE 08159); "
                    "el ayuntamiento no completó TLS"
                ),
            }
        written = self._write_jsonl(Path(out_jsonl), rows)
        return {"count": written, "written": written, "rows": written, **meta}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "rows": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
