"""Read Cervià de Ter's official e-TAULER and dedicated municipal edicts page."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from difflib import SequenceMatcher
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "1705020002"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API = "https://tauler.seu-e.cat/api"
EDICTES_URL = "https://cerviadeter.cat/seu-electronica/edictes/"
URBANISME_URL = "https://cerviadeter.cat/seu-electronica/urbanisme/"
PAGE_SIZE = 25
MAX_PAGES = 100
UA = "homes-municipio-cervia-de-ter/1.0"


def _request(url: str, *, data: bytes | None = None, timeout: int = 35) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "application/json,text/html,application/xml,*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read(4_000_001)


def _json(fetch: Callable[..., bytes], url: str) -> dict[str, Any]:
    raw = fetch(url)
    if len(raw) > 4_000_000:
        raise ValueError("e-TAULER response exceeded 4 MB")
    value = json.loads(raw.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("e-TAULER response was not a JSON object")
    return value


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        pass
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _plain(value: str) -> str:
    return " ".join(value.split())


def _cats(items: Any) -> tuple[str | None, str | None]:
    if not isinstance(items, list):
        return None, None
    categories = [f"{x.get('categoria')} / {x.get('subcategoria')}" if x.get("subcategoria") else str(x.get("categoria"))
                  for x in items if isinstance(x, dict) and x.get("categoria")]
    procedures = [str(x.get("subcategoria")) for x in items if isinstance(x, dict)
                  and x.get("concepte") == "Procedència" and x.get("subcategoria")]
    return ("; ".join(categories) or None, "; ".join(procedures) or None)


class _EdictesParser(HTMLParser):
    """Extract every linked edict on the municipality's dedicated BOP list."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.records: list[dict[str, str]] = []
        self._link = ""
        self._a_depth = 0
        self._a_text: list[str] = []
        self._row_text: list[str] = []
        self._row_link = ""
        self._item: dict[str, str] | None = None
        self._field: str | None = None
        self._field_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "div" and "hungryfeed_item" in (attrs.get("class") or "").split():
            self._item = {}
        if tag == "a":
            self._link = attrs.get("href") or ""
            self._a_depth = 1
            self._a_text = []
        if tag == "div" and self._item is not None:
            classes = (attrs.get("class") or "").split()
            if "hungryfeed_item_title" in classes:
                self._field, self._field_text = "title", []
            elif "hungryfeed_item_description" in classes:
                self._field, self._field_text = "description", []
        if tag in ("p", "li"):
            self._row_text = []
            self._row_link = ""

    def handle_data(self, data: str) -> None:
        if self._a_depth:
            self._a_text.append(data)
        if self._row_text is not None:
            self._row_text.append(data)
        if self._field:
            self._field_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._a_depth:
            self._row_link = self._link
            self._a_depth = 0
        if tag == "div" and self._field:
            value = _plain("".join(self._field_text))
            if self._item is not None and value:
                self._item[self._field] = value
                if self._field == "title":
                    self._item["url"] = self._link or ""
            self._field, self._field_text = None, []
        if tag == "div" and self._item is not None and "title" in self._item and "description" in self._item:
            match = re.search(r"Exercici:\s*(\d{4})\s+Bop:\s*(\d+)-\d+\s+Edicte:\s*(\d+)", self._item["description"], re.I)
            if match and self._item.get("url", "").startswith("https://"):
                year, issue, item = match.groups()
                title = self._item["title"]
                self.records.append({"title": title, "url": self._item["url"], "year": year,
                                     "issue": issue, "number": item, "description": self._item["description"]})
            self._item = None
        if tag in ("p", "li") and self._row_text is not None:
            text = _plain("".join(self._row_text))
            match = re.search(r"Exercici:\s*(\d{4})\s+Bop:\s*(\d+)-\d+\s+Edicte:\s*(\d+)", text, re.I)
            if match and self._row_link.startswith("https://"):
                title = text[match.end():].strip()
                year, issue, item = match.groups()
                if title:
                    self.records.append({"title": title, "url": self._row_link, "year": year, "issue": issue,
                                         "number": item, "description": text})
            self._row_text = []


class _UrbanismeParser(HTMLParser):
    """Collect planning groups from the official urbanism page."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.groups: list[dict[str, Any]] = []
        self.current: dict[str, Any] | None = None
        self.tag_stack: list[str] = []
        self.capture: str | None = None
        self.parts: list[str] = []
        self.link: str | None = None
        self.anchor_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag in ("h2", "h3", "h4", "p"):
            self.capture, self.parts = tag, []
        if tag == "a":
            self.link, self.anchor_parts = attrs.get("href"), []

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.parts.append(data)
        if self.link:
            self.anchor_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.link:
            title = _plain("".join(self.anchor_parts))
            if title and re.search(r"POUM|pla parcial|pla especial|planejament|inventari de camins|projecte", title, re.I):
                self.current = {"title": title, "attachments": []}
                self.groups.append(self.current)
            if self.current is not None and self.link.startswith("http"):
                url = "https://" + self.link[len("http://"):] if self.link.startswith("http://") else self.link
                self.current["attachments"].append({"title": title, "url": url})
            self.link, self.anchor_parts = None, []
        if tag == self.capture and self.capture:
            title = _plain("".join(self.parts))
            if tag in ("h2", "h3", "h4") and title:
                self.current = {"title": title, "attachments": []}
                self.groups.append(self.current)
            elif tag == "p" and title:
                self.current = {"title": title, "attachments": []}
                self.groups.append(self.current)
            self.capture, self.parts = None, []


def _stable(title: str, source: str) -> str:
    return hashlib.sha256(f"{source}|{title}".encode("utf-8")).hexdigest()[:20]


class CerviaDeTerAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://cerviadeter.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        fetch = self.config.get("fetch_bytes") or _request
        notices: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        api_base = API
        page = 0
        total_pages: int | None = None
        while page < MAX_PAGES:
            query = urllib.parse.urlencode({"ens": ENS_ID, "locale": "ca", "page": page,
                                           "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc"})
            try:
                data = _json(fetch, f"{api_base}/edictes?{query}")
            except Exception:
                if page == 0:
                    raise
                truncated = True
                break
            pages += 1
            rows = data.get("edictes")
            if not isinstance(rows, list):
                truncated = True
                break
            if total_pages is None:
                total_pages = int(data.get("totalPages", 1))
            if not rows and page < total_pages:
                truncated = True
                break
            for item in rows:
                if not isinstance(item, dict) or not item.get("id_edicte"):
                    continue
                eid = str(item["id_edicte"])
                detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={urllib.parse.quote(eid)}"
                try:
                    detail = _json(fetch, f"{api_base}/edictes/{urllib.parse.quote(eid)}?ens={ENS_ID}&locale=ca")
                except Exception:
                    truncated = True
                    continue
                cats, procedure = _cats(detail.get("classificacions", item.get("classificacions")))
                attachments: list[dict[str, str]] = []
                for doc in detail.get("documents", []) if isinstance(detail.get("documents"), list) else []:
                    if not isinstance(doc, dict):
                        continue
                    for kind in ("uuidEdicte", "uuidDiligencia"):
                        uuid = doc.get(kind)
                        if uuid:
                            attachments.append({"title": "Edicte" if kind == "uuidEdicte" else "Diligència",
                                                "url": f"{api_base}/documents/{uuid}/info?ens={ENS_ID}"})
                for key in ("referencies", "adjunts"):
                    for att in detail.get(key, []) if isinstance(detail.get(key), list) else []:
                        if isinstance(att, dict) and att.get("url"):
                            attachments.append({"title": str(att.get("descripcio") or "Adjunt"), "url": str(att["url"])})
                expediente = None
                filename = None
                try:
                    evidence = fetch(f"{api_base}/edictes/{urllib.parse.quote(eid)}/evidencia?ens={ENS_ID}")
                    if len(evidence) > 2_000_000:
                        raise ValueError("oversized evidence response")
                    root = ET.fromstring(evidence)
                    params = {node.attrib.get("nom", ""): (node.text or "").strip()
                              for node in root.iter() if node.tag.endswith("Parametre")}
                    expediente, filename = params.get("EXPEDIENT") or None, params.get("FITXER") or None
                except (OSError, ValueError, ET.ParseError, urllib.error.URLError):
                    truncated = True
                rec = {
                    "id": f"etauler-{ENS_ID}-{eid}", "fuente": "etauler", "origen_fuente": "etauler", "source_id": eid,
                    "url": detail_url, "url_tablero": BOARD_URL,
                    "titulo": str(detail.get("titol") or item.get("titol") or ""),
                    "descripcion": str(detail.get("descripcio") or item.get("descripcio") or "") or None,
                    "fecha_publicacion": _iso(detail.get("data_publicacio") or item.get("data_publicacio")),
                    "fecha_fin": _iso(detail.get("data_retirada") or item.get("data_retirada")),
                    "categoria": cats, "procedimiento": procedure,
                    "clasificaciones_originales": detail.get("classificacions") or item.get("classificacions") or [],
                    "estado_fuente": detail.get("tags") or item.get("tags") or [],
                    "expediente": expediente, "archivo": filename, "adjuntos": attachments,
                }
                if rec["titulo"]:
                    notices[rec["id"]] = rec
            page += 1
            if total_pages is not None and page >= total_pages:
                break
        else:
            truncated = True
        if total_pages is not None and pages < total_pages:
            truncated = True

        # AOC e-TAULER exposes an archive through the same list API. The municipal
        # website also maintains a dedicated, current BOP-edicts mirror.
        try:
            html = fetch(EDICTES_URL).decode("utf-8", "replace")
            parser = _EdictesParser()
            parser.feed(html)
            # The municipal page displays ten RSS mirror items and exposes no
            # page/archive control. Treat a full ten-item response as capped.
            if len(parser.records) >= 10:
                truncated = True
            for item in parser.records:
                ident = f"bop-girona-{item['year']}-{item['issue']}-{item['number']}"
                rec = {"id": ident, "fuente": "municipal_bop_mirror", "origen_fuente": "municipal_bop_mirror", "source_id": ident,
                       "url": item["url"], "url_tablero": EDICTES_URL, "titulo": item["title"],
                       "descripcion": item["description"], "fecha_publicacion": None, "fecha_fin": None,
                       "categoria": None, "procedimiento": None,
                       "bop_ejercicio": item["year"], "bop_numero": item["issue"],
                       "bop_edicte": item["number"], "adjuntos": []}
                norm = _norm_title(rec["titulo"])
                duplicate = next((key for key, old in notices.items()
                                  if old.get("fuente") == "etauler"
                                  and _same_publication(old.get("titulo", ""), rec["titulo"])), None)
                if duplicate:
                    old = notices[duplicate]
                    old.setdefault("fuentes_relacionadas", []).append({"url": rec["url"], "fuente": rec["fuente"]})
                    old["bop_ejercicio"], old["bop_numero"], old["bop_edicte"] = item["year"], item["issue"], item["number"]
                else:
                    notices[ident] = rec
        except (OSError, UnicodeError, urllib.error.URLError, ValueError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=pages, truncated=truncated)

    def _planning_records(self) -> list[dict[str, Any]]:
        fetch = self.config.get("fetch_bytes") or _request
        parser = _UrbanismeParser()
        parser.feed(fetch(URBANISME_URL).decode("utf-8", "replace"))
        rows = []
        for group in parser.groups:
            title = group["title"]
            if not re.search(r"POUM|pla parcial|pla especial|conveni urbanístic|planejament|inventari de camins|projecte", title, re.I):
                continue
            rows.append({"id": "cervia-proy-" + _stable(title, URBANISME_URL),
                         "municipio": "Cervià de Ter", "codigo_ine": "17050", "titulo": title,
                         "tipo": "planeamiento", "fase": None, "fecha": None,
                         "fecha_publicacion": None, "fecha_aprob": None, "url": URBANISME_URL,
                         "url_documento": (group["attachments"][0]["url"] if group["attachments"] else None),
                         "adjuntos": group["attachments"], "source": "ayuntamiento",
                         "descripcion": None, "lat": None, "lon": None, "geometry": None,
                         "publication_ready": False,
                         "geometry_status": "El catálogo publica documentos, sin geometría de expediente verificada."})
        return rows

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": URBANISME_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público fiable de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)


def _norm_title(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"^ajuntament de cervia de ter\s*[-–:]\s*", "", text)
    text = re.sub(r"\s+2026\s*$", "", text)
    text = text.replace("avierna", "averna")
    return " ".join(text.split())


def _same_publication(left: str, right: str) -> bool:
    a, b = _norm_title(left), _norm_title(right)
    if a == b or SequenceMatcher(None, a, b).ratio() >= 0.94:
        return True
    stages = ("aprovacio inicial", "aprovacio definitiva", "aprovacio provisional")
    a_stage = next((stage for stage in stages if stage in a), None)
    b_stage = next((stage for stage in stages if stage in b), None)
    if a_stage and b_stage and a_stage != b_stage:
        return False
    numbers = lambda s: {str(int(n)) for n in re.findall(r"\d+", s)}
    return bool(numbers(a) and numbers(a) == numbers(b)
                and SequenceMatcher(None, a, b).ratio() >= 0.82)
