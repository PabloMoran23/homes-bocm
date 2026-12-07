"""Municipal planning inventory for Petra.

Public notices use the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


SOURCE = "https://ajpetra.net/ca/urbanisme"
ALLOWED_HOSTS = {"ajpetra.net", "www.ajpetra.net"}


def parse_inventory(page: str, url: str = SOURCE) -> list[dict]:
    """Parse all linked entries in the official Urbanisme inventory."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".prose")
    if content is None:
        raise ValueError("Official Urbanisme inventory content not found")
    records: dict[str, dict] = {}
    for anchor in content.select("a[href]"):
        title = anchor.get_text(" ", strip=True).lstrip("- ").strip()
        target = urljoin(url, anchor["href"])
        parsed = urlparse(target)
        if not title or parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
            continue
        key = "petra-plan-" + hashlib.sha256(target.split("#", 1)[0].encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "municipio": "Petra",
            "codigo_ine": "07041",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "url": target,
            "inventory_url": url,
            "source": "ayuntamiento",
            "origen": "inventario_urbanisme_municipal",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not records:
        raise ValueError("No planning entries found in the official inventory")
    return list(records.values())


class PetraAyuntamientoAdapter(AyuntamientoAdapter):
    def _fetch(self, url: str) -> str:
        response = requests.get(
            url, timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-petra/1.0")},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname not in ALLOWED_HOSTS:
            raise ValueError(f"Unexpected redirect outside official Petra domain: {response.url}")
        return response.text

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        page = self._fetch(SOURCE)
        rows = parse_inventory(page, SOURCE)
        # Detail pages expose official PDF attachments. Direct file links already
        # appear as the inventory URL and need no second request.
        for row in rows:
            if "/sites/" in urlparse(row["url"]).path:
                row["documentos"] = [{"titulo": row["titulo"], "url": row["url"]}]
                continue
            detail = BeautifulSoup(self._fetch(row["url"]), "html.parser")
            attachments = {}
            for anchor in detail.select("a[href]"):
                href = urljoin(row["url"], anchor["href"])
                parsed = urlparse(href)
                if (parsed.scheme == "https" and parsed.hostname in ALLOWED_HOSTS
                        and parsed.path.lower().endswith((".pdf", ".zip"))):
                    attachments.setdefault(href.split("#", 1)[0], {
                        "titulo": anchor.get_text(" ", strip=True) or row["titulo"],
                        "url": href,
                    })
            if attachments:
                row["documentos"] = list(attachments.values())
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_urbanisme_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps({"source": SOURCE, "rows": result["count"]}, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
