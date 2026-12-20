"""La Algaba's official PGOU document folder, grouped by planning instrument.

Coverage is deliberately the PGOU folder, not the whole transparency tree.
Unexpected documents/pagination fail closed so that an incomplete inventory
cannot silently replace a previous extraction.

When the municipal sede does not complete TLS, the same refresh reads the
Junta de Andalucía SITUA catalogue of approved plans for INE 41007. An HTTP
error or a changed folder still fails closed and does not switch sources.
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


SOURCE = (
    "https://laalgaba.sedelectronica.es/transparency/"
    "5985c8b3-4e2b-44ac-be3d-bd5515df4147/"
)
HOST = "laalgaba.sedelectronica.es"
SITUA_BASE = "https://ws132.juntadeandalucia.es/situadifusion/pages/"
SITUA_SEARCH = SITUA_BASE + "search.jsf"
SITUA_INVENTORY = SITUA_BASE + "figuras.jsf"
INE = "41007"
SITUA_PROVINCIA = "SEVILLA"
SITUA_MUNICIPIO = "ALGABA, LA"
SITUA_SCOPE = "MUNICIPAL - Municipal ALGABA, LA"
SITUA_LIMITATIONS = [
    "La sede municipal no completó el TLS; el inventario es el catálogo SITUA de planes aprobados (INE 41007), no la carpeta PGOU.",
    "La fecha de aprobación es la de la ficha SITUA, no el último acuerdo del expediente.",
    "Los enlaces de descarga son los que publica SITUA y pueden exigir la sesión del visor.",
]
# Reformado primero: el documento homónimo sin esa palabra es otro instrumento.
_REFORMADO = re.compile(
    r"documento (?:de )?reformado de modificacion puntual (?:del pgou )?"
    r"n[o.]?\s*(\d+)(?: del pgou)?(?:\.?diligenciado)?"
)
_MODIFICACION = re.compile(
    r"documento (?:de )?modificacion puntual (?:del pgou )?(?:n[o.]?\s*)?(\d+)"
    r"(?: del pgou| pgou)(?:\.[a-z0-9]+)?"
)


def normalized(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(text.lower().split())


def parse_inventory(html: str, url: str = SOURCE) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table.TransparencyListPanel")
    if table is None or "PLANEAMIENTO URBANÍSTICO/PGOU" not in soup.get_text(" ", strip=True):
        raise ValueError("Missing official PGOU folder/breadcrumb")
    for control in soup.select("button, a, input"):
        label = normalized(" ".join([
            control.get_text(" ", strip=True), control.get("value", ""),
            control.get("aria-label", ""), control.get("title", ""),
        ]))
        if (re.search(r"mostrar mas|siguiente|next|cargar mas", label)
                or "next" in control.get("rel", [])
                or control.get("class") and any("pagin" in c.lower() for c in control["class"])):
            raise ValueError("PGOU folder has pagination; review crawler before extraction")

    groups: dict[str, dict] = {}
    seen = set()
    for anchor in table.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(url, anchor["href"])
        parsed = urlparse(target)
        if (parsed.scheme != "https" or parsed.hostname != HOST
                or not re.fullmatch(r"/preview-document/[0-9a-f-]{36}", parsed.path)
                or parsed.query or parsed.fragment):
            raise ValueError(f"Unexpected document or subfolder in PGOU inventory: {title}")
        key_title = normalized(title)
        if key_title in {"normas_urbanisticas", "planos pgou", "memoria general"}:
            key, instrument = "pgou", "Plan General de Ordenación Urbanística de La Algaba"
            kind = "plan_general_ordenacion_urbanistica"
        else:
            reformado = _REFORMADO.fullmatch(key_title)
            plain = None if reformado else _MODIFICACION.fullmatch(key_title)
            if reformado:
                number = reformado.group(1)
                key = f"pgou-modificacion-{number}-reformado"
                instrument = f"Reformado de la Modificación Puntual n.º {number} del PGOU de La Algaba"
            elif plain:
                # El título publicado no dice «reformado»; no se pliega en ese grupo.
                number = plain.group(1)
                key = f"pgou-modificacion-{number}"
                instrument = f"Modificación Puntual n.º {number} del PGOU de La Algaba"
            else:
                raise ValueError(f"Unclassified PGOU document; review grouping: {title}")
            kind = "modificacion_planeamiento"
        if target in seen:
            continue
        seen.add(target)
        if key not in groups:
            groups[key] = {
                "id": f"la-algaba-{key}", "municipio": "La Algaba",
                "codigo_ine": "41007", "provincia": "Sevilla",
                "titulo": instrument, "tipo": kind,
                "url": target, "inventory_url": url,
                "source": "ayuntamiento", "origen": "inventario_documental_pgou",
                "documentos": [], "publication_ready": False,
                "geometry_status": "unavailable",
                "coverage": "carpeta_pgou_parcial_municipal",
            }
        groups[key]["documentos"].append({"titulo": title, "url": target, "inventory_url": url})
    if not groups:
        raise ValueError("Empty PGOU document inventory")
    return list(groups.values())


def _hidden_fields(html: str):
    soup = BeautifulSoup(html, "html.parser")
    form = soup.find("form")
    if not form or not form.select_one('input[name="javax.faces.ViewState"]'):
        raise ValueError("SITUA form/ViewState missing")
    fields = {item["name"]: item.get("value", "") for item in form.select("input[type=hidden][name]")}
    return form, fields


def parse_situa_page(payload: dict) -> tuple[int, list[dict]]:
    """One DataTables page of approved plans. The caller must read every page."""
    total = int(payload["iTotalDisplayRecords"])
    rows = payload["aaData"]
    if total < 1 or not isinstance(rows, list):
        raise ValueError("Invalid SITUA inventory page")
    parsed = []
    for cells in rows:
        if (len(cells) != 8 or cells[0].strip() != SITUA_PROVINCIA
                or cells[1].strip() != SITUA_MUNICIPIO):
            raise ValueError("Unexpected municipality or inventory schema")
        anchor = BeautifulSoup(cells[6], "html.parser").select_one("a.docuPlan[name]")
        if not anchor or not re.fullmatch(r"\d+", str(anchor["name"])):
            raise ValueError("Missing instrument identifier")
        parsed.append({
            "source_id": str(anchor["name"]),
            "figura": cells[2].strip(),
            "fecha_aprob": datetime.strptime(cells[3], "%d/%m/%y").date().isoformat(),
            "conforme_a": cells[4].strip(),
        })
    return total, parsed


def parse_situa_detail(html: str, instrument: dict) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    code = soup.select_one('input[name="codFigura"]')
    if not code or code.get("value") != instrument["source_id"]:
        raise ValueError("Wrong instrument detail")
    fields = {}
    for label in soup.select(".area-filter-label"):
        value = label.find_parent("td").find_next_sibling("td")
        if value:
            fields[label.get_text(" ", strip=True).rstrip(":")] = value.get_text(" ", strip=True)
    if fields.get("Ámbito Territorial") != SITUA_SCOPE:
        raise ValueError("Detail territory mismatch")
    figure = fields.get("Figura", "")
    if not figure.startswith(instrument["figura"] + " - "):
        raise ValueError("Detail figure mismatch")
    expected_date = datetime.fromisoformat(instrument["fecha_aprob"]).strftime("%d/%m/%y")
    if fields.get("Fecha de Aprobación") != expected_date:
        raise ValueError("Detail approval date mismatch")
    script = next(
        (node.get_text() for node in soup.select("script") if re.search(r"\bvar\s+mapa\s*=", node.get_text())),
        "",
    )
    match = re.search(r"\bvar\s+mapa\s*=\s*", script)
    if not match:
        raise ValueError("Missing complete document map")
    entries, _ = json.JSONDecoder().raw_decode(script[match.end():].lstrip())
    documents: dict[str, dict] = {}
    for entry in entries:
        anchor = BeautifulSoup(entry["enlace"], "html.parser").select_one("a.descargaDoc[href]")
        if not anchor or not re.fullmatch(r"descargaDocumentos\.jsf\?doc=\d+", anchor["href"]):
            raise ValueError("Unexpected document link")
        url = urljoin(SITUA_BASE, anchor["href"])
        document = documents.setdefault(url, {
            "titulo": entry["nombre"].strip(),
            "url": url,
            "grupos_fuente": [],
        })
        if entry["clave"] not in document["grupos_fuente"]:
            document["grupos_fuente"].append(entry["clave"])
    if not documents:
        raise ValueError("Instrument without source documents")
    title = figure + " — La Algaba"
    if fields.get("Objeto"):
        title += " — " + fields["Objeto"]
    return {
        "id": "la-algaba-situa-" + instrument["source_id"],
        "municipio": "La Algaba",
        "codigo_ine": INE,
        "provincia": "Sevilla",
        "titulo": title,
        "tipo": "planeamiento_urbanistico",
        "fecha_aprob": instrument["fecha_aprob"],
        "fecha_aprob_alcance": "fecha de la ficha SITUA, no último acuerdo ni vigencia consolidada",
        "estado_fuente": fields.get("Estado"),
        "conforme_a": instrument["conforme_a"],
        "url": SITUA_SEARCH,
        "inventory_url": SITUA_INVENTORY,
        "source_id": instrument["source_id"],
        "source": "junta_de_andalucia",
        "origen": "situa_planes_aprobados",
        "source_request": {"method": "POST", "url": SITUA_INVENTORY, "codigos": INE},
        "documentos": list(documents.values()),
        "publication_ready": False,
        "geometry_status": "unavailable",
        "coverage": "situa_planes_aprobados",
        "limitations": SITUA_LIMITATIONS,
    }


class LaAlgabaAyuntamientoAdapter(AyuntamientoAdapter):
    SOURCE = SOURCE

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        temporary.replace(path)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        try:
            response = requests.get(
                self.SOURCE, timeout=40,
                headers={"User-Agent": "municipio-la-algaba/1.0 (public planning inventory)"},
            )
        except (requests.ConnectionError, requests.Timeout):
            return self._backfill_situa(out_jsonl)
        response.raise_for_status()
        if response.url.rstrip("/") != self.SOURCE.rstrip("/"):
            raise ValueError("Unexpected PGOU folder redirect")
        rows = parse_inventory(response.text, response.url)
        # Optional local capture for reproducible research, configured by the caller.
        if self.config.get("capture_dir"):
            capture = Path(self.config["capture_dir"])
            capture.mkdir(parents=True, exist_ok=True)
            (capture / "pgou-live.html").write_text(response.text, encoding="utf-8")
        self._write(out_jsonl, rows)
        return {
            "count": len(rows), "written": len(rows),
            "documents": sum(len(row["documentos"]) for row in rows),
            "source_urls": [response.url], "coverage": "carpeta_pgou_parcial_municipal",
        }

    def _situa_request(self, session: requests.Session, method: str, url: str, **kwargs):
        host = urlparse(SITUA_BASE).hostname
        if urlparse(url).hostname != host:
            raise ValueError("Unexpected SITUA host")
        response = session.request(method, url, timeout=40, **kwargs)
        response.raise_for_status()
        if urlparse(response.url).hostname != host:
            raise ValueError("Unexpected SITUA redirect")
        return response

    def _open_situa(self, session: requests.Session):
        initial = self._situa_request(session, "GET", SITUA_SEARCH)
        form, data = _hidden_fields(initial.text)
        data.update({
            "municipiosseleccionados": INE,
            "munNomCod": json.dumps([{"id": INE, "nombre": "La Algaba"}], ensure_ascii=False),
            "radioButton": "aprobado",
        })
        button = form.select_one('a[id$=":commandRedirige"]')
        if not button:
            raise ValueError("Missing SITUA search command")
        data[button["id"]] = button["id"]
        result = self._situa_request(session, "POST", urljoin(SITUA_SEARCH, form["action"]), data=data)
        _, fields = _hidden_fields(result.text)
        if fields.get("codigosMunicipios") != INE:
            raise ValueError("SITUA search lost municipality filter")
        return result

    def _backfill_situa(self, out_jsonl: Path) -> dict:
        with requests.Session() as session:
            session.headers["User-Agent"] = "municipio-la-algaba/1.0 (public planning inventory)"
            result = self._open_situa(session)
            instruments: list[dict] = []
            expected = None
            while expected is None or len(instruments) < expected:
                offset = len(instruments)
                response = self._situa_request(
                    session, "POST", SITUA_INVENTORY,
                    data={
                        "codigos": INE,
                        "iDisplayStart": offset,
                        "iDisplayLength": 8,
                        "sEcho": offset + 1,
                    },
                )
                total, page = parse_situa_page(response.json())
                if expected is not None and total != expected:
                    raise ValueError("Inventory changed during pagination")
                expected = total
                known = {item["source_id"] for item in instruments}
                if not page or any(item["source_id"] in known for item in page):
                    raise ValueError("Empty/repeated inventory page; refusing partial output")
                instruments.extend(page)
                if len({item["source_id"] for item in instruments}) != len(instruments) or len(instruments) > total:
                    raise ValueError("Inconsistent inventory totals/identifiers")
            rows = []
            for instrument in instruments:
                if rows:
                    result = self._open_situa(session)
                form, data = _hidden_fields(result.text)
                button = form.select_one('a[id$=":tipoPlaneamiento"]')
                if not button:
                    raise ValueError("Missing document command")
                data.update({"codFigura": instrument["source_id"], button["id"]: button["id"]})
                detail = self._situa_request(
                    session, "POST", urljoin(SITUA_BASE, form["action"]), data=data,
                )
                rows.append(parse_situa_detail(detail.text, instrument))
        self._write(out_jsonl, rows)
        return {
            "count": len(rows),
            "written": len(rows),
            "documents": sum(len(row["documentos"]) for row in rows),
            "source_urls": [SITUA_SEARCH, SITUA_INVENTORY],
            "coverage": "situa_planes_aprobados",
            "fallback": "sede_tls",
            "limitations": SITUA_LIMITATIONS,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        # Full snapshot of this folder; no inferred incremental watermark.
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        self._write(out_jsonl, [])
        return {"count": 0, "disabled": True, "reason": "No verified granted-licence inventory"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
