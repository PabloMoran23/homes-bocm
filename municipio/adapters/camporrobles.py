"""Camporrobles municipal notice board and official planning inventory."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import read_board


PLANNING_ROOT = (
    "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/"
    "4%20VALENCIA/46080%20CAMPORROBLES/"
)
PLANNING_HOST = "mediambient.gva.es"
PLANNING_PREFIX = "/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46080%20CAMPORROBLES/"


class _IndexLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href", "")
            if href and not href.startswith(("?", "/", "#")) and href not in ("../",):
                self.links.append(href)


def parse_planning_index(html: str, url: str) -> list[dict[str, str]]:
    """Return same-origin file or directory links from a registry index page."""
    parser = _IndexLinks()
    parser.feed(html)
    base = urlparse(url)
    out = []
    for href in parser.links:
        target = urljoin(url, href)
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != PLANNING_HOST:
            continue
        if not parsed.path.startswith(PLANNING_PREFIX):
            continue
        out.append({"url": target, "name": unquote(href.rstrip("/")), "directory": href.endswith("/")})
    return out


class CamporroblesAyuntamientoAdapter(AyuntamientoAdapter):
    """Gestiona shared reader plus Generalitat's official REPLA archive."""

    def read_anuncios(self, board_url):
        return read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_ROOT}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        """Capture all named plan folders and their files from the GVA index."""
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-camporrobles/1.0")})
        pending = [(PLANNING_ROOT, "", None)]
        seen: set[str] = set()
        projects: dict[str, dict] = {}
        visited = 0
        while pending:
            index_url, category, active_plan = pending.pop(0)
            if index_url in seen:
                continue
            seen.add(index_url)
            visited += 1
            response = session.get(index_url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != PLANNING_HOST:
                raise ValueError("Unexpected redirect outside the Generalitat planning register")
            links = parse_planning_index(response.text, response.url)
            if not links:
                raise ValueError(f"Empty or changed official planning index: {index_url}")
            for item in links:
                name = item["name"]
                if item["directory"]:
                    next_category = category or name
                    next_plan = active_plan
                    if active_plan is None and name.startswith("46080-"):
                        plan_url = item["url"]
                        key = "camporrobles-plan-" + hashlib.sha256(plan_url.encode()).hexdigest()[:16]
                        projects[key] = {
                            "id": key,
                            "municipio": "Camporrobles",
                            "codigo_ine": "46080",
                            "provincia": "Valencia",
                            "titulo": name,
                            "tipo": "planeamiento_urbanistico",
                            "categoria_fuente": next_category,
                            "url": plan_url,
                            "source": "Generalitat Valenciana",
                            "origen": "registro_autonomico_planeamiento",
                            "fecha": None,
                            "fecha_publicacion": None,
                            "documentos": [],
                            "publication_ready": False,
                            "geometry_status": "El registro ofrece documentos, no geometría verificable",
                        }
                        next_plan = (key, plan_url)
                    pending.append((item["url"], next_category, next_plan))
                    continue
                if active_plan:
                    key, plan_url = active_plan
                    relative = unquote(urlparse(item["url"]).path[len(urlparse(plan_url).path):]).strip("/")
                    projects[key]["documentos"].append({"titulo": relative or name, "url": item["url"]})
            if visited > 100:
                raise ValueError("Official planning register exceeded 100 index pages")
        rows = sorted(projects.values(), key=lambda row: row["url"])
        for row in rows:
            row["documentos"].sort(key=lambda doc: doc["url"])
        return {**self._write(Path(out_jsonl), rows), "pages_visited": visited}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
