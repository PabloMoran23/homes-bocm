"""Municipal planning document inventory for Mondéjar."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://mondejar.sedelectronica.es/transparency/e3eac57b-6c2d-4f39-a25b-358a8011b9cd/"
CATEGORY_LABELS = (
    "01. ORDENANZAS",
    "02. PLANOS POR CUADRANTES",
    "03. FICHAS DE LOS SECTORES Y UNIDADES DE ACTUACION",
    "04. CATÁLOGO DE BIENES PROTEGIDOS",
)
_AJAX = re.compile(r"wicketAjaxGet\(['\"]([^'\"]+)['\"]")


def parse_documents(page: str, page_url: str, category: str) -> list[dict]:
    """Parse named municipal planning documents from a transparency category."""
    soup = BeautifulSoup(page, "html.parser")
    records = {}
    for link in soup.select('a[href*="/preview-document/"]'):
        title = link.get_text(" ", strip=True)
        url = urljoin(page_url, link.get("href", ""))
        match = re.search(r"/preview-document/([0-9a-f-]{36})", url, re.I)
        if not title or not match or not url.startswith("https://mondejar.sedelectronica.es/"):
            continue
        document_id = match.group(1).lower()
        records[document_id] = {
            "id": "mondejar-plan-" + hashlib.sha256(document_id.encode()).hexdigest()[:20],
            "municipio": "Mondéjar",
            "codigo_ine": "19192",
            "titulo": title,
            "tipo": "documentación urbanística",
            "source_entity_type": "document",
            "categoria": category,
            "url": url,
            "source": "ayuntamiento",
            "origen": "portal_transparencia_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
    return list(records.values())


class MondejarAyuntamientoAdapter(AyuntamientoAdapter):
    def _planning_records(self) -> list[dict]:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-mondejar/1.0"}
        response = session.get(PLANNING_URL, timeout=30, headers=headers)
        response.raise_for_status()
        if response.url.split("/transparency/")[0] != "https://mondejar.sedelectronica.es":
            raise ValueError("Unexpected planning inventory redirect")
        soup = BeautifulSoup(response.text, "html.parser")
        categories = [a for a in soup.select("a.exp") if any(a.get_text(" ", strip=True).startswith(x) for x in CATEGORY_LABELS)]
        if len(categories) != len(CATEGORY_LABELS):
            raise ValueError("Planning transparency categories changed; review coverage")
        records: dict[str, dict] = {}
        for category_link in categories:
            label = category_link.get_text(" ", strip=True)
            match = _AJAX.search(category_link.get("onclick", ""))
            if not match:
                raise ValueError(f"Missing public category action: {label}")
            ajax_url = urljoin(response.url, match.group(1))
            ajax = session.get(ajax_url, headers={**headers, "Wicket-Ajax": "true", "Accept": "text/xml", "Referer": response.url}, timeout=30)
            ajax.raise_for_status()
            location = ajax.headers.get("Ajax-Location")
            if not location:
                raise ValueError(f"Could not open public planning category: {label}")
            page_url = urljoin(response.url, location)
            page = session.get(page_url, headers=headers, timeout=30)
            page.raise_for_status()
            page_html = page.text
            found = parse_documents(page_html, page_url, label)
            if not found:
                raise ValueError(f"No documents exposed in public planning category: {label}")
            category_ids = {record["id"] for record in found}
            for record in found:
                records.setdefault(record["id"], record)
            seen_actions: set[str] = set()
            while True:
                page_soup = BeautifulSoup(page_html, "html.parser")
                button = page_soup.select_one(".more_results button[onclick]")
                if button is None:
                    break
                action = _AJAX.search(button.get("onclick", ""))
                if not action:
                    raise ValueError(f"Unreadable planning pagination control: {label}")
                action_url = urljoin(page_url, action.group(1))
                if action_url in seen_actions:
                    raise ValueError(f"Planning pagination loop: {label}")
                seen_actions.add(action_url)
                ajax = session.get(
                    action_url,
                    headers={**headers, "Wicket-Ajax": "true", "Accept": "text/xml", "Referer": page_url},
                    timeout=30,
                )
                ajax.raise_for_status()
                try:
                    root = ET.fromstring(ajax.text)
                except ET.ParseError as exc:
                    raise ValueError(f"Malformed planning page response: {label}") from exc
                if root.tag != "ajax-response":
                    raise ValueError(f"Unexpected planning page response: {label}")
                fragments = [node.text or "" for node in root.findall("component")]
                added = 0
                for fragment in fragments:
                    for record in parse_documents(fragment, page_url, label):
                        category_ids.add(record["id"])
                        if record["id"] not in records:
                            records[record["id"]] = record
                            added += 1
                pager_html = "".join(fragments)
                more = BeautifulSoup(pager_html, "html.parser").select_one(".more_results button[onclick]")
                if not added:
                    if more:
                        raise ValueError(f"Planning pagination repeated without new documents: {label}")
                    break
                page_html = pager_html
                # If Wicket confirms the pager was hidden, the inventory is complete.
                pager_component = next((f for f in fragments if "more_results" in f), "")
                if not more and 'style="display:none"' in pager_component.replace(" ", ""):
                    break
            expected = re.search(r"\((\d+)\)", label)
            if expected and len(category_ids) != int(expected.group(1)):
                raise ValueError(f"Planning category count mismatch for {label}: {len(category_ids)}")
        if not records:
            raise ValueError("No planning documents found")
        return list(records.values())

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "current_document_inventory"}

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
