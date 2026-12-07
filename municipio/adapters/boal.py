"""Boal's official notice boards and planning registry."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

REGISTRY_HOME = "https://www54.asturias.es/rpgur/action/publico/welcome"
REGISTRY_SEARCH = "https://www54.asturias.es/rpgur/action/publico/busquedaConsulta?method=listPublico"
REGISTRY_DETAIL = "https://www54.asturias.es/rpgur/action/publico/gestionConsulta?method=retrieve&idInstrumento={}"
OLD_BOARD_URL = "https://www.sedeelectronica.boal.es/action/infopublica?method=enter#l2071"
USER_AGENT = "homes-municipio-boal/1.0"


def _stable_id(source: str, identity: str) -> str:
    return "boal-" + hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]


def parse_registry_list(page: bytes | str, page_url: str) -> list[dict]:
    """Parse all Boal instruments and their official record links from the registry."""
    soup = BeautifulSoup(page, "html.parser")
    base = soup.find("base", href=True)
    link_base = urljoin(page_url, base["href"]) if base else page_url
    records = []
    for row in soup.select("table tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all(["td", "th"])]
        if len(cells) < 6 or not any("BOAL" == c.upper() for c in cells):
            continue
        link = row.find("a", href=re.compile(r"gestionConsulta\?method=retrieve&idInstrumento="))
        if not link:
            continue
        detail_url = urljoin(link_base, link["href"])
        instrument_id = re.search(r"idInstrumento=(\d+)", detail_url)
        if not instrument_id:
            continue
        # Observed columns: Acceder, ámbito, concejo, clasificación, denominación,
        # expediente, estado. Preserve the source's unmodified category/status.
        name_index = next((i for i, value in enumerate(cells) if value == "BOAL"), None)
        if name_index is None or len(cells) < name_index + 5:
            continue
        records.append({
            "registry_id": instrument_id.group(1),
            "ambito": cells[name_index - 1] if name_index else "",
            "municipio": cells[name_index],
            "categoria_original": cells[name_index + 1],
            "titulo": cells[name_index + 2],
            "expediente": cells[name_index + 3],
            "estado_original": cells[name_index + 4],
            "url": detail_url,
            "fuente_url": page_url,
        })
    return records


def parse_registry_detail(page: bytes | str, page_url: str) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text("\n", strip=True)
    labels = ("Denominación", "Expediente", "Estado", "Clasificación", "publicación BOPA Texto Refundido",
              "publicación BOPA aprobación definitiva", "publicación BOPA aprobación inicial")
    values = {}
    lines = [line.strip().rstrip(":").strip() for line in text.splitlines() if line.strip()]
    for label in labels:
        for i, line in enumerate(lines[:-1]):
            if line.casefold() == label.casefold():
                values[label] = lines[i + 1]
                break
    attachments = []
    for link in soup.find_all("a", href=True):
        href = urljoin(page_url, link["href"])
        if "/bopa/" in href or "pdf" in href.lower():
            attachments.append({"titulo": link.get_text(" ", strip=True) or "Documento oficial", "url": href})
    unique = {item["url"]: item for item in attachments}
    return {"metadata": values, "adjuntos": list(unique.values())}


def parse_old_board(page: bytes | str, page_url: str) -> list[dict]:
    """Extract notice rows from the legacy public board when it is available."""
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for row in soup.select("table tr"):
        links = row.find_all("a", href=True)
        title = " ".join(row.stripped_strings)
        if not links or not title:
            continue
        for link in links:
            target = urljoin(page_url, link["href"])
            if not target.startswith(("http://", "https://")):
                continue
            records.append({
                "id": _stable_id("legacy-board", target), "fuente": "boal_tablon_antiguo",
                "sede": "www.sedeelectronica.boal.es", "url": target,
                "titulo": link.get_text(" ", strip=True) or title,
                "descripcion": title,
            })
    return records


class BoalAyuntamientoAdapter(AyuntamientoAdapter):
    def _registry(self):
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", USER_AGENT)}
        timeout = float(self.config.get("timeout_s", 30))
        home = session.get(REGISTRY_HOME, headers=headers, timeout=timeout)
        home.raise_for_status()
        form = BeautifulSoup(home.content, "html.parser").find("form", action=re.compile("busquedaConsulta"))
        if form is None:
            raise RuntimeError("Official planning registry search form missing")
        search_url = urljoin(home.url, form.get("action", REGISTRY_SEARCH))
        response = session.post(search_url, data={
            "nombreConcejo": "", "accesoConcejo": "", "idConcejo": "7", "acceder": "Acceder",
        }, headers=headers, timeout=timeout)
        response.raise_for_status()
        rows = parse_registry_list(response.content, response.url)
        if not rows:
            raise RuntimeError("Official planning registry returned no Boal instruments")
        results = []
        for row in rows:
            detail = session.get(row["url"], headers=headers, timeout=timeout)
            detail.raise_for_status()
            meta = parse_registry_detail(detail.content, detail.url)
            publication = next((meta["metadata"].get(label) for label in (
                "publicación BOPA Texto Refundido", "publicación BOPA aprobación definitiva",
                "publicación BOPA aprobación inicial") if meta["metadata"].get(label)), None)
            date_match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", publication or "")
            date = f"{date_match.group(3)}-{date_match.group(2)}-{date_match.group(1)}" if date_match else None
            results.append({
                "id": _stable_id("rpgur", row["registry_id"]), "municipio": "Boal", "codigo_ine": "33007",
                "titulo": meta["metadata"].get("Denominación", row["titulo"]),
                "tipo": row["categoria_original"], "categoria_original": row["categoria_original"],
                "expediente": meta["metadata"].get("Expediente", row["expediente"]),
                "estado_original": meta["metadata"].get("Estado", row["estado_original"]),
                "fecha_publicacion": date, "url": detail.url, "fuente_url": response.url,
                "adjuntos": meta["adjuntos"], "source": "registro_planeamiento_asturias",
                "origen": "registro_planeamiento", "publication_ready": False,
                "geometry_status": "unavailable",
            })
        return results

    def backfill_proyectos(self, out_jsonl: Path):
        rows = self._registry()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "official_planning_registry"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps({"source": REGISTRY_HOME, **result}, ensure_ascii=False, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        primary = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        by_id = {row["id"]: row for row in primary.anuncios}
        clicks = primary.clicks
        truncated = primary.truncated
        try:
            response = requests.get(OLD_BOARD_URL.split("#", 1)[0], timeout=(5, 8), headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
            response.raise_for_status()
            legacy = parse_old_board(response.content, response.url)
            for record in legacy:
                by_id.setdefault(record["id"], record)
            if not legacy:
                # The old official entry point responded but its content could
                # not be parsed as a notice list, so completeness is unknown.
                truncated = True
        except requests.RequestException:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)
