"""Read Alange's public notice board and SITEX planning register."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SITEX_REGISTER = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
SITEX_DETAIL = "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura={}"
BANDOMOVIL_URL = "https://www.bandomovil.com/alange"
BOARD_DOCUMENT_PATH = "/sede/tablonElectronico.do"
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?$")
_BANDO_DATE = re.compile(r"^(\d{1,2})-([A-Za-zÁÉÍÓÚáéíóúñÑ]+)-(\d{4})(?:\s+(\d{1,2}:\d{2}))?$")
_MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
           "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11,
           "diciembre": 12}
_ROOT_SECTION = "TABLONVIRTUAL"
_ID_QUERY = {"opc_id": "268", "pes_cod": "-1", "ent_id": "16", "idioma": "1"}


def _iso(value: Any) -> str | None:
    if not value:
        return None
    match = _DATE.match(str(value).strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _bandomovil_iso(value: str) -> str | None:
    match = _BANDO_DATE.match(value.strip())
    if not match or match[2].casefold() not in _MONTHS:
        return None
    try:
        return datetime(int(match[3]), _MONTHS[match[2].casefold()], int(match[1])).date().isoformat()
    except ValueError:
        return None


def parse_bandomovil_page(page: str) -> list[dict[str, Any]]:
    """Parse all posts rendered in Alange's municipal Bandos mirror."""
    soup = BeautifulSoup(page, "html.parser")
    rows = {}
    for link in soup.select("ul.post-list li a[href^='/alange/']"):
        match = re.fullmatch(r"/alange/(\d+)/0", link.get("href", ""))
        post = link.select_one(".post")
        if not match or not post:
            continue
        post_id = match.group(1)
        title_el = post.select_one("h3")
        date_el = post.select_one(".post-publication")
        category_el = post.select_one(".badge")
        body_el = post.select_one(".comunicadobody")
        title = title_el.get_text(" ", strip=True) if title_el else ""
        if not title:
            continue
        attachments = []
        for anchor in (body_el.select(".adjuntos a") if body_el else []):
            target = anchor.get("href")
            image = anchor.select_one("img[src]")
            if not target or target == "#":
                target = image.get("src") if image else None
            if target and target != "#":
                attachments.append({"titulo": anchor.get_text(" ", strip=True) or title,
                                    "url": urljoin(BANDOMOVIL_URL, target)})
        rows[post_id] = {
            "id": f"alange-bandomovil-{post_id}", "fuente": "bandomovil",
            "fuente_original": "bandomovil",
            "sede": "www.bandomovil.com", "titulo": title,
            "categoria": category_el.get_text(" ", strip=True) if category_el else None,
            "fecha_publicacion": _bandomovil_iso(date_el.get_text(" ", strip=True) if date_el else ""),
            "descripcion": body_el.get_text(" ", strip=True) if body_el else None,
            "url": urljoin(BANDOMOVIL_URL, link["href"]), "documento_id": post_id,
            "attachment_links": attachments, "raw": {},
        }
    return list(rows.values())


def _absolute(base: str, value: str | None) -> str | None:
    if not value:
        return None
    return urljoin(base, html.unescape(value))


def _doc_record(board_url: str, section: dict[str, Any], doc: dict[str, Any],
                expediente: dict[str, Any] | None = None) -> dict[str, Any]:
    doc_id = str(doc.get("docId") or "").strip()
    verification = html.unescape(str(doc.get("docUrl") or ""))
    view_url = _absolute(board_url, verification)
    download_params = {**_ID_QUERY, "aDoc": "F", "documento": doc_id,
                      "codVerif": str(doc.get("codVerif") or ""), "opcion": "268"}
    download_url = urljoin(board_url, BOARD_DOCUMENT_PATH) + "?" + urlencode(download_params)
    identity = doc_id or hashlib.sha256(json.dumps(doc, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    rec: dict[str, Any] = {
        "id": f"alange-tab-{section.get('cod', 'unknown').lower()}-{identity}",
        "fuente": "tablon_municipal",
        "fuente_original": "sede_alange",
        "sede": urlparse(board_url).netloc,
        "seccion_codigo": str(section.get("cod") or ""),
        "categoria": str(section.get("nombre") or ""),
        "titulo": str(doc.get("docNom") or "").strip(),
        "fecha_publicacion": _iso(doc.get("docFpu")),
        "fecha_fin": _iso(doc.get("docFca")),
        "url": view_url or board_url,
        "documento_id": doc_id or None,
        "codigo_verificacion": doc.get("docCve") or None,
        "descripcion": None,
        "procedimiento": None,
        "attachment_links": [{"titulo": str(doc.get("docNom") or "Documento"), "url": download_url}],
        "raw": {k: v for k, v in doc.items()},
    }
    if expediente:
        rec.update({
            "expediente": "/".join(x for x in (str(expediente.get("anno") or "").strip(),
                                                   str(expediente.get("codigo") or "").strip()) if x),
            "procedimiento": expediente.get("tipoDes") or None,
            "descripcion": expediente.get("descripcion") or None,
            "fecha_publicacion": _iso(expediente.get("fechaPublicacion")) or rec["fecha_publicacion"],
            "fecha_fin": _iso(expediente.get("fechaCaducidad")) or rec["fecha_fin"],
            "expediente_titulo": expediente.get("nombre") or None,
        })
    return rec


def parse_documents(board_url: str, section: dict[str, Any], data: dict[str, Any],
                    expediente_details: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Convert one complete API response into notices, including expediente docs."""
    details = expediente_details or {}
    rows: dict[str, dict[str, Any]] = {}
    for doc in data.get("listaDocumentos") or []:
        rec = _doc_record(board_url, section, doc)
        rows[rec["id"]] = rec
    for expediente in data.get("listaExpedientes") or []:
        exp_id = str(expediente.get("idExp") or "")
        detail = details.get(exp_id) or {}
        exp_data = detail.get("expediente") or expediente
        docs = detail.get("listaDocumentos") or []
        if docs:
            for doc in docs:
                rec = _doc_record(board_url, section, doc, exp_data)
                rows[rec["id"]] = rec
        else:
            identity = exp_id or hashlib.sha256(json.dumps(expediente, sort_keys=True).encode()).hexdigest()
            rec = {
                "id": f"alange-exp-{section.get('cod', 'unknown').lower()}-{identity}",
                "fuente": "tablon_municipal", "sede": urlparse(board_url).netloc,
                "fuente_original": "sede_alange",
                "seccion_codigo": str(section.get("cod") or ""),
                "categoria": str(section.get("nombre") or ""),
                "titulo": str(exp_data.get("nombre") or "").strip(),
                "fecha_publicacion": _iso(exp_data.get("fechaPublicacion")),
                "fecha_fin": _iso(exp_data.get("fechaCaducidad")),
                "expediente": "/".join(x for x in (str(exp_data.get("anno") or "").strip(),
                                                       str(exp_data.get("codigo") or "").strip()) if x),
                "procedimiento": exp_data.get("tipoDes") or None,
                "descripcion": exp_data.get("descripcion") or None,
                "url": board_url, "attachment_links": [],
                "raw": {"expediente": exp_data},
            }
            rows[rec["id"]] = rec
    return list(rows.values())


def parse_planning_register(page: str) -> list[dict[str, Any]]:
    """Return Alange's current instruments from SITEX's public register."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for tr in soup.select("tr"):
        cells = [" ".join(td.stripped_strings) for td in tr.find_all("td", recursive=False)]
        if len(cells) < 5 or cells[3].casefold() != "alange" or cells[4].casefold() != "vigente":
            continue
        code, registry_date, kind, name, status = cells[:5]
        link = tr.select_one("a[href]")
        match = re.search(r"ptofigura=(\d+)", link.get("href", "")) if link else None
        if not match:
            raise ValueError(f"SITEX Alange row missing instrument identifier: {cells!r}")
        figure_id = match.group(1)
        detail_url = SITEX_DETAIL.format(figure_id)
        key = f"alange-sitex-{figure_id}"
        rows[key] = {
            "id": key, "municipio": "Alange", "codigo_ine": "06004",
            "titulo": f"{kind} — {code}", "tipo": "instrumento de planeamiento",
            "estado": status, "codigo_registro": code, "referencia": kind,
            "fecha_registro": _iso(registry_date), "url": detail_url,
            "inventory_url": SITEX_REGISTER, "source": "Junta de Extremadura",
            "origen": "SITEX_RPIU", "publication_ready": False,
            "geometry_status": "El registro no aporta geometría de proyectos.",
        }
    if not rows:
        raise ValueError("SITEX register contains no current Alange instruments")
    return list(rows.values())


class AlangeAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Diputación's dedicated Alange board mirror."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://accede.dip-badajoz.es")
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-alange/1.0")})

    def _get_json(self, board_url: str, csrf: str, *, opcion: str, subseccion: str,
                  exp_id: str | None = None) -> dict[str, Any]:
        payload = {"opcion": opcion, "opc_id": "268", "subseccion": subseccion, "CSRFToken": csrf}
        if exp_id:
            payload["expId"] = exp_id
        response = self._session.post(self._endpoint(board_url), data=payload, timeout=40)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or data.get("error"):
            raise ValueError("Alange board returned an error or invalid JSON")
        return data

    @staticmethod
    def _endpoint(board_url: str) -> str:
        parsed = urlparse(board_url)
        return urljoin(f"{parsed.scheme}://{parsed.netloc}", "/sede/tablonElectronico.do") + "?" + urlencode(
            {"pes_cod": "-1", "ent_id": "16", "idioma": "1"})

    def read_anuncios(self, board_url: str) -> BoardResult:
        response = self._session.get(board_url, timeout=40)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")
        token = soup.select_one('[name="CSRFToken"]')
        if not token or not token.get("value") or "Tablón Electrónico" not in soup.get_text(" ", strip=True):
            raise ValueError("Public response is not Alange's electronic notice board")
        csrf = token["value"]
        root = self._get_json(board_url, csrf, opcion="consultar", subseccion=_ROOT_SECTION)
        sections = list(root.get("listaSubsecciones") or [])
        if not sections and not root.get("listaDocumentos") and not root.get("listaExpedientes"):
            # Empty is complete only when the board explicitly rendered its empty message.
            if "No se han encontrado expedientes" not in soup.get_text(" ", strip=True):
                raise ValueError("Board returned no sections without an explicit empty confirmation")
        rows: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        truncated = False
        pages = 0

        def visit(section: dict[str, Any]) -> None:
            nonlocal truncated, pages
            code = str(section.get("cod") or "")
            if not code or code in visited:
                if code in visited:
                    truncated = True
                return
            if len(visited) >= 500:
                truncated = True
                return
            visited.add(code)
            try:
                data = self._get_json(board_url, csrf, opcion="consultar", subseccion=code)
                pages += 1
                child_sections = data.get("listaSubsecciones") or []
                details = {}
                for expediente in data.get("listaExpedientes") or []:
                    exp_id = str(expediente.get("idExp") or "")
                    if not exp_id:
                        truncated = True
                        continue
                    try:
                        details[exp_id] = self._get_json(
                            board_url, csrf, opcion="verDetalleExpediente", subseccion=code, exp_id=exp_id)
                        pages += 1
                    except (requests.RequestException, ValueError, json.JSONDecodeError):
                        truncated = True
                for rec in parse_documents(board_url, section, data, details):
                    rows.setdefault(rec["id"], rec)
                for child in child_sections:
                    visit(child)
            except (requests.RequestException, ValueError, json.JSONDecodeError):
                truncated = True

        for section in sections:
            visit(section)
        # The municipality links this public channel as its Bandos destination
        # in the transparency site. It is a distinct, dedicated notice mirror.
        bando_count = 0
        try:
            bando_response = self._session.get(BANDOMOVIL_URL, timeout=40)
            bando_response.raise_for_status()
            bando_rows = parse_bandomovil_page(bando_response.text)
            if not bando_rows:
                truncated = True
            for record in bando_rows:
                detail_response = self._session.get(record["url"], timeout=40)
                detail_response.raise_for_status()
                # Detail pages use a different wrapper; extract the richer body
                # directly while keeping the stable post identity.
                detail_soup = BeautifulSoup(detail_response.content, "html.parser")
                body = detail_soup.select_one(".comunicadobody")
                if body:
                    record["descripcion"] = body.get_text(" ", strip=True)
                    links = []
                    for anchor in body.select(".adjuntos a"):
                        target = anchor.get("href")
                        image = anchor.select_one("img[src]")
                        if not target or target == "#":
                            target = image.get("src") if image else None
                        if target and target != "#":
                            links.append({"titulo": anchor.get_text(" ", strip=True) or record["titulo"],
                                          "url": urljoin(BANDOMOVIL_URL, target)})
                    record["attachment_links"] = links
                bando_count += 1
                # Merge mirror duplicates while retaining the electronic-board ID.
                duplicate = next((existing for existing in rows.values()
                                  if str(existing.get("titulo", "")).casefold() == record["titulo"].casefold()
                                  and existing.get("fecha_publicacion") == record.get("fecha_publicacion")), None)
                if duplicate:
                    duplicate["attachment_links"] = list({item["url"]: item for item in
                        duplicate.get("attachment_links", []) + record.get("attachment_links", [])}.values())
                    if record.get("descripcion") and not duplicate.get("descripcion"):
                        duplicate["descripcion"] = record["descripcion"]
                    duplicate.setdefault("fuentes_adicionales", []).append(record["url"])
                else:
                    rows.setdefault(record["id"], record)
            # The public mirror exposes its 25 most recent posts and no archive
            # or next-page control. Treat its apparent 25-item ceiling as a gap.
            if bando_count == 25:
                truncated = True
        except (requests.RequestException, ValueError, AttributeError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=pages + 2 + bando_count,
                           truncated=truncated)

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = self._session.get(SITEX_REGISTER, timeout=60)
        response.raise_for_status()
        if len(response.content) > 5_000_000:
            raise ValueError("SITEX register exceeds reviewed response size")
        rows = parse_planning_register(response.text)
        return {**self._write_jsonl(out_jsonl, rows), "source": SITEX_REGISTER, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write_jsonl(out_jsonl, []), "disabled": True,
                "reason": "No separate public awarded-licence register was verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
