from __future__ import annotations

import hashlib
import json
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.geometry import geometry_centroid, record_geometry
from municipio.http import PortalReadError, fetch_text

WEB_BASE = "https://www.oviedo.es"
TRANSPARENCIA_BASE = "https://transparencia.oviedo.es"
SEDE_BASE = "https://sede.oviedo.es"
RPGUR_BASE = "https://www54.asturias.es/rpgur/action/publico"
MUNICIPIO = "Oviedo"
ID_PREFIX = "oviedo"

WFS_BASE = "http://visorrpgur.asturias.es:8090/geoserver/E79_ENTIDADES_URBANISTICAS/ows"
WFS_LAYER = "E79_ENTIDADES_URBANISTICAS:n01_AMBITO_INSTRUMENTO_CONSULTAS"
VISOR_BASE = "https://visorasturias.es/arcgis/rest/services/Asturias/Urbanismo/MapServer"
VISOR_CONCEJO = "33044"
VISOR_CA = Path(__file__).resolve().parents[2] / "data" / "municipios" / "oviedo" / "digicert-global-g2.pem"
# Planeamiento general vigente y planeamiento de desarrollo. El MapServer no
# manda el intermedio de DigiCert; el PEM es solo esa CA pública.
VISOR_LAYERS: tuple[tuple[int, str, str, tuple[str, ...]], ...] = (
    (13, "ID_Concejo", "NAME", ("AD_BOPA", "TR_BOPA", "AI_BOPA")),
    (16, "id_municip", "Nombre", ()),
)

DEFAULT_SEED_PAGES: list[str] = [
    f"{TRANSPARENCIA_BASE}/urbanismo-y-medio-ambiente/pgo",
    f"{TRANSPARENCIA_BASE}/urbanismo-y-medio-ambiente/planeamiento-de-desarrollo-planes-parciales-planes-especiales-estudios-de-detalle-y-estudios-de-implantacion/planes-parciales",
    f"{TRANSPARENCIA_BASE}/urbanismo-y-medio-ambiente/planeamiento-de-desarrollo-planes-parciales-planes-especiales-estudios-de-detalle-y-estudios-de-implantacion/planes-especiales",
    f"{TRANSPARENCIA_BASE}/urbanismo-y-medio-ambiente/planeamiento-de-desarrollo-planes-parciales-planes-especiales-estudios-de-detalle-y-estudios-de-implantacion/estudios-de-detalle",
    f"{TRANSPARENCIA_BASE}/urbanismo-y-medio-ambiente/actuaciones-urbanisticas-en-tramitacion",
    f"{TRANSPARENCIA_BASE}/urbanismo-y-medio-ambiente/convenios-urbanisticos",
    f"{WEB_BASE}/urbanismo",
    f"{WEB_BASE}/vive/urbanismo-e-infraestructuras/pgo",
]

DEFAULT_LICENCIA_PAGES: list[str] = [
    f"{SEDE_BASE}/tramites/licencias",
    f"{TRANSPARENCIA_BASE}/urbanismo-y-medio-ambiente/licencias-urbanisticas",
    f"{WEB_BASE}/urbanismo",
]

RE_LICENCIA = re.compile(
    r"(?i)(licencia|licencias|comunicaci[oó]n previa|declaraci[oó]n responsable|"
    r"autorizaci[oó]n (?:previa|urban)|ordenanza|normativa urban|edificaci[oó]n|obra (?:mayor|menor))",
)
RE_PROYECTO = re.compile(
    r"(?i)(urban|planeam|plan (?:parcial|especial|general)|pgo|pgou|convenio|"
    r"informaci[oó]n p[uú]blica|expediente|proyecto|modificaci[oó]n|reparcel|"
    r"estudio (?:ac[uú]stico|ambiental|de detalle|de implantaci[oó]n)|normas? (?:provisionales|subsidiarias)|"
    r"cat[aá]logo|actuaci[oó]n urban|ordenanza|aus[_ ]|peri )",
)
RE_FECHA_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
RE_YEAR = re.compile(r"\b((?:19|20)\d{2})\b")
RE_EXPEDIENTE = re.compile(r"\b(1191[-/]\d{6}|\d{3,4}[-/]\d{6})\b")
RE_DOC_LINK = re.compile(
    r'href="((?:https://(?:www\.)?oviedo\.es|https://transparencia\.oviedo\.es)?'
    r'/documents/[^"]+(?:\.pdf|-pdf)[^"]*)"',
    re.I,
)
RE_RPGUR_ROW = re.compile(
    r'idInstrumento=(\d+).*?<td>\s*([^<]*?)\s*</td>\s*<td>\s*([^<]*?)\s*</td>\s*'
    r'<td>\s*([^<]*?)\s*</td>\s*<td>\s*([^<]*?)\s*</td>\s*<td>\s*([^<]*?)\s*</td>\s*'
    r'<td>\s*([^<]*?)\s*</td>',
    re.S,
)
RE_RPGUR_TOTAL = re.compile(r'class="pagebanner">\s*([0-9.,]+)\s+registros? encontrad[oa]s?', re.I)
RE_RPGUR_PAGE = re.compile(r'class="selected_page">\s*(\d+)\s*</span>', re.I)
RE_DETAIL_FIELD = re.compile(
    r'label_consulta2">\s*([^<:]+?)\s*:?\s*</label>.*?'
    r'(?:label_form_consulta_enlace">\s*<a[^>]*>([^<]+)</a>|'
    r'label_form_consulta">\s*([^<]+?)\s*</label>)',
    re.S,
)


def _stable_id(kind: str, key: str) -> str:
    h = hashlib.sha256(key.encode("utf-8")).hexdigest()[:14]
    return f"{ID_PREFIX}-{kind}-{h}"


def _parse_fecha_dmy(text: str) -> str | None:
    m = RE_FECHA_DMY.search(text or "")
    if not m:
        return None
    try:
        return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))).strftime("%Y-%m-%d")
    except ValueError:
        return None


def _iso_from_year(text: str) -> str | None:
    years = [
        int(m.group(1))
        for m in RE_YEAR.finditer(text or "")
        if 1980 <= int(m.group(1)) <= 2030
    ]
    if not years:
        return None
    return f"{max(years)}-01-01"


def _strip_html(text: str) -> str:
    t = re.sub(r"<[^>]+>", " ", text or "")
    return unescape(re.sub(r"\s+", " ", t)).strip()


def _page_title(html: str, fallback: str = "") -> str:
    for pat in (r"<h1[^>]*>([^<]+)", r"<title>([^<]+)"):
        m = re.search(pat, html, re.I)
        if m:
            t = unescape(m.group(1).strip())
            t = re.sub(r"\s*[-|].*Oviedo.*$", "", t, flags=re.I).strip()
            if t and len(t) > 3:
                return t[:500]
    return fallback


def _tipo_proyecto(denominacion: str, clasificacion: str = "") -> str:
    blob = f"{denominacion} {clasificacion}".lower()
    if "pgo" in blob or "plan general" in blob or "pgou" in blob:
        return "PGO"
    if "plan especial" in blob or "pe " in blob:
        return "plan especial"
    if "plan parcial" in blob or "aus" in blob or "peri" in blob:
        return "plan parcial"
    if "estudio de detalle" in blob:
        return "estudio de detalle"
    if "estudio de implantaci" in blob:
        return "estudio de implantación"
    if "convenio" in blob:
        return "convenio urbanístico"
    if "catálogo" in blob or "catalogo" in blob:
        return "catálogo urbanístico"
    if "modificaci" in blob:
        return "modificación planeamiento"
    if "revisi" in blob:
        return "revisión planeamiento"
    if clasificacion.lower() == "gestión":
        return "gestión urbanística"
    if clasificacion.lower() == "general":
        return "planeamiento general"
    if clasificacion.lower() == "desarrollo":
        return "planeamiento desarrollo"
    return "instrumento urbanístico"


class OviedoAyuntamientoAdapter(AyuntamientoAdapter):
    """Liferay oviedo.es + transparencia + RPGUR Asturias; geometría parcial WFS."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or WEB_BASE)
        self.delay_s = float(self.config.get("request_delay_s", 0.35))
        self.rpgur_base = str(self.config.get("rpgur_base") or RPGUR_BASE).rstrip("/")
        self.rpgur_concejo_id = str(self.config.get("rpgur_concejo_id") or "44")
        self.wfs_url = str(self.config.get("wfs_url") or WFS_BASE)
        self.wfs_layer = str(self.config.get("wfs_layer") or WFS_LAYER)
        self.visor_base = str(self.config.get("visor_base") or VISOR_BASE).rstrip("/")
        self.visor_concejo = str(self.config.get("visor_concejo") or VISOR_CONCEJO)
        self.seed_pages = [str(u) for u in (self.config.get("seed_pages") or DEFAULT_SEED_PAGES)]
        self.licencia_pages = [str(u) for u in (self.config.get("licencia_pages") or DEFAULT_LICENCIA_PAGES)]
        self.max_crawl_pages = int(self.config.get("max_crawl_pages", 25))
        self.max_rpgur_pages = int(self.config.get("max_rpgur_pages", 30))
        self.fetch_rpgur_details = bool(self.config.get("fetch_rpgur_details", False))
        self._geom_index: dict[str, dict[str, Any]] | None = None
        self._rpgur_started = False

    def _fetch(self, url: str, *, data: bytes | None = None, encoding: str = "utf-8") -> str:
        time.sleep(self.delay_s)
        headers = {
            "User-Agent": self.config.get("user_agent", "poc-bocm-oviedo/1.0"),
        }
        if data is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=data, headers=headers)
        return fetch_text(req, encoding=encoding)

    def _fetch_json(self, url: str) -> Any:
        return json.loads(self._fetch(url))

    def _visor_ssl_context(self) -> ssl.SSLContext:
        context = ssl.create_default_context()
        if hasattr(ssl, "VERIFY_X509_PARTIAL_CHAIN"):
            context.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN
        context.load_verify_locations(cafile=str(VISOR_CA))
        return context

    def _fetch_visor_json(self, url: str) -> Any:
        time.sleep(self.delay_s)
        request = urllib.request.Request(
            url,
            headers={"User-Agent": self.config.get("user_agent", "poc-bocm-oviedo/1.0")},
        )
        with urllib.request.urlopen(request, timeout=45, context=self._visor_ssl_context()) as response:
            return json.loads(response.read().decode("utf-8", errors="replace"))

    def _parse_bopa_date(self, value: str) -> str | None:
        match = re.fullmatch(r"(\d{4})/(\d{2})/(\d{2})", (value or "").strip())
        if not match:
            return _parse_fecha_dmy(value)
        try:
            return datetime(int(match.group(1)), int(match.group(2)), int(match.group(3))).strftime("%Y-%m-%d")
        except ValueError:
            return None

    def _query_visor_layer(self, layer: int, where: str, fields: str) -> list[dict[str, Any]]:
        features: list[dict[str, Any]] = []
        seen: set[int] = set()
        offset = 0
        for _ in range(5):
            params = {
                "where": where,
                "outFields": fields,
                "returnGeometry": "false",
                "f": "json",
                "resultOffset": str(offset),
            }
            url = f"{self.visor_base}/{layer}/query?{urllib.parse.urlencode(params)}"
            data = self._fetch_visor_json(url)
            if not isinstance(data, dict):
                break
            batch = [row for row in data.get("features") or [] if isinstance(row, dict)]
            fresh: list[dict[str, Any]] = []
            for row in batch:
                attrs = row.get("attributes") or {}
                object_id = attrs.get("OBJECTID")
                if not isinstance(object_id, int) or object_id in seen:
                    continue
                seen.add(object_id)
                fresh.append(row)
            features.extend(fresh)
            if not fresh or not data.get("exceededTransferLimit"):
                break
            offset += len(batch)
        return features

    def _visor_record(self, layer: int, attrs: dict[str, Any], title_field: str, date_fields: tuple[str, ...]) -> dict[str, Any] | None:
        object_id = attrs.get("OBJECTID")
        title = str(attrs.get(title_field) or "").strip()
        if not isinstance(object_id, int) or not title:
            return None
        fecha = None
        for field in date_fields:
            fecha = self._parse_bopa_date(str(attrs.get(field) or ""))
            if fecha:
                break
        etiqueta = str(attrs.get("Etiqueta") or "").strip()
        url = f"{self.visor_base}/{layer}/{object_id}"
        return {
            "id": _stable_id("proy", f"visor:{layer}:{object_id}"),
            "municipio": MUNICIPIO,
            "titulo": title[:500],
            "fecha": fecha,
            "tipo": _tipo_proyecto(f"{title} {etiqueta}".strip()),
            "url": url,
            "source": "ayuntamiento",
            "origen": "visorasturias",
            "estado": "vigente" if layer == 13 else None,
        }

    def _collect_visor_proyectos(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for layer, where_field, title_field, date_fields in VISOR_LAYERS:
            names = ["OBJECTID", title_field, *date_fields]
            if layer == 16:
                names.append("Etiqueta")
            fields = ",".join(dict.fromkeys(names))
            where = f"{where_field}={self.visor_concejo}"
            for feature in self._query_visor_layer(layer, where, fields):
                attrs = feature.get("attributes") or {}
                if not isinstance(attrs, dict):
                    continue
                record = self._visor_record(layer, attrs, title_field, date_fields)
                if record:
                    rows.append(record)
        return rows

    def _abs_url(self, href: str, base: str = TRANSPARENCIA_BASE) -> str:
        return urllib.parse.urljoin(base, href)

    def _write_jsonl(self, path: Path, rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _load_jsonl(self, path: Path) -> list[dict[str, Any]]:
        if not path.is_file():
            return []
        rows: list[dict[str, Any]] = []
        with path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        obj = json.loads(line)
                        if isinstance(obj, dict):
                            rows.append(obj)
                    except json.JSONDecodeError:
                        pass
        return rows

    def _load_geom_index(self) -> dict[str, dict[str, Any]]:
        if self._geom_index is not None:
            return self._geom_index
        params = {
            "service": "WFS",
            "version": "1.0.0",
            "request": "GetFeature",
            "typeName": self.wfs_layer,
            "maxFeatures": "500",
            "outputFormat": "application/json",
            "srsName": "EPSG:4326",
            "CQL_FILTER": "Instrumento LIKE '%OVIEDO%'",
        }
        url = f"{self.wfs_url}?{urllib.parse.urlencode(params)}"
        index: dict[str, dict[str, Any]] = {}
        try:
            data = self._fetch_json(url)
            crs = ((data.get("crs") or {}).get("properties") or {}).get("name")
            for feat in data.get("features") or []:
                if not isinstance(feat, dict):
                    continue
                props = feat.get("properties") or {}
                geom = feat.get("geometry")
                inv_id = props.get("Id._Inventario_Registro_Urbanístico")
                if inv_id is None or not isinstance(geom, dict):
                    continue
                key = str(inv_id)
                index[key] = {
                    "geom_geojson": geom,
                    "geometry_crs": crs,
                    "geometry_source": "portal_wfs",
                    "geometry_source_url": url,
                    "coord_source": "portal_geometry_centroid",
                }
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError, OSError):
            pass
        self._geom_index = index
        return index

    def _attach_geometry(self, rec: dict[str, Any], id_instrumento: str | int | None = None) -> None:
        if record_geometry(rec):
            return
        if id_instrumento is None:
            return
        geom = self._load_geom_index().get(str(id_instrumento))
        if geom:
            rec.update(geom)
            centroid = geometry_centroid(geom["geom_geojson"])
            if centroid:
                rec["lat"], rec["lon"] = centroid

    def _fetch_rpgur_list(self) -> list[dict[str, str]]:
        rows: list[dict[str, str]] = []
        seen: set[str] = set()
        expected_total: int | None = None
        self._rpgur_started = False
        for page in range(1, self.max_rpgur_pages + 1):
            params = {
                "method": "listPublico",
                "idConcejo": self.rpgur_concejo_id,
                "estado": "V",
                "primeraVez": "false",
                "page": str(page),
            }
            url = f"{self.rpgur_base}/busquedaConsulta?{urllib.parse.urlencode(params)}"
            html = self._fetch(url, encoding="iso-8859-1")
            total = RE_RPGUR_TOTAL.search(html)
            selected_page = RE_RPGUR_PAGE.search(html)
            if total is None or selected_page is None or int(selected_page.group(1)) != page:
                raise ValueError(f"Oviedo RPGUR has no verified pagination for page {page}")
            reported_total = int(total.group(1).replace(".", "").replace(",", ""))
            if expected_total is None:
                expected_total = reported_total
            if not reported_total or reported_total != expected_total:
                raise ValueError(f"Oviedo RPGUR has an empty or inconsistent count on page {page}")
            page_rows = list(RE_RPGUR_ROW.finditer(html))
            if not page_rows:
                raise ValueError(f"Oviedo RPGUR returned no parsed instruments on page {page}")
            for m in page_rows:
                instrument_id = m.group(1)
                if instrument_id in seen:
                    raise ValueError(f"Oviedo RPGUR repeated instrument {instrument_id} on page {page}")
                seen.add(instrument_id)
                rows.append(
                    {
                        "id": instrument_id,
                        "ambito": _strip_html(m.group(2)),
                        "concejo": _strip_html(m.group(3)),
                        "clasificacion": _strip_html(m.group(4)),
                        "denominacion": _strip_html(m.group(5)),
                        "expediente": _strip_html(m.group(6)),
                        "estado": _strip_html(m.group(7)),
                    }
                )
            self._rpgur_started = True
            if len(rows) == expected_total:
                return rows
            if len(rows) > expected_total or not re.search(rf"[?&]page={page + 1}(?!\d)", unescape(html)):
                break
        raise ValueError(f"Oviedo RPGUR incomplete: read {len(rows)} of {expected_total} instruments")

    def _fetch_rpgur_detail(self, id_instrumento: str) -> dict[str, str]:
        url = (
            f"{self.rpgur_base}/gestionConsulta"
            f"?method=retrieve&idInstrumento={urllib.parse.quote(id_instrumento)}"
        )
        fields: dict[str, str] = {}
        try:
            html = self._fetch(url, encoding="iso-8859-1")
        except urllib.error.URLError:
            return fields
        for m in RE_DETAIL_FIELD.finditer(html):
            label = _strip_html(m.group(1)).rstrip(":").strip()
            value = _strip_html(m.group(2) or m.group(3) or "").strip()
            if label and value:
                fields[label] = value
        return fields

    def _best_fecha(self, detail: dict[str, str], denominacion: str, expediente: str = "") -> str | None:
        for key in (
            "publicación BOPA aprobación definitiva",
            "acuerdo aprobación definitiva",
            "publicación BOPA aprobación inicial",
            "acuerdo aprobación inicial",
        ):
            val = detail.get(key, "")
            parsed = _parse_fecha_dmy(val)
            if parsed:
                return parsed
        return _iso_from_year(f"{denominacion} {expediente}")

    def _collect_rpgur_proyectos(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for item in self._fetch_rpgur_list():
            id_inst = item["id"]
            denominacion = item["denominacion"]
            expediente = item["expediente"]
            detail: dict[str, str] = {}
            if self.fetch_rpgur_details:
                detail = self._fetch_rpgur_detail(id_inst)
            url = (
                f"{self.rpgur_base}/gestionConsulta"
                f"?method=retrieve&idInstrumento={id_inst}"
            )
            titulo = detail.get("Denominación", denominacion) or denominacion
            rec = {
                "id": _stable_id("proy", f"rpgur:{id_inst}"),
                "municipio": MUNICIPIO,
                "titulo": titulo[:500],
                "fecha": self._best_fecha(detail, titulo, expediente),
                "tipo": _tipo_proyecto(titulo, item.get("clasificacion", "")),
                "url": url,
                "source": "ayuntamiento",
                "origen": "rpgur",
                "expediente": expediente or detail.get("Expediente"),
                "estado": item.get("estado") or detail.get("Estado"),
                "clasificacion": item.get("clasificacion"),
                "id_instrumento": id_inst,
            }
            self._attach_geometry(rec, id_inst)
            rows.append(rec)
        return rows

    def _doc_title_from_href(self, href: str) -> str:
        path = urllib.parse.unquote(href.split("?")[0])
        name = Path(path).name
        name = re.sub(r"(-pdf|\.pdf)$", "", name, flags=re.I)
        return name.replace("-", " ").replace("_", " ").strip()

    def _crawl_liferay_documents(self) -> list[dict[str, Any]]:
        visited: set[str] = set()
        queue = list(self.seed_pages)
        rows: list[dict[str, Any]] = []
        seen_docs: set[str] = set()

        while queue and len(visited) < self.max_crawl_pages:
            page_url = queue.pop(0).rstrip("/")
            if page_url in visited:
                continue
            visited.add(page_url)
            try:
                html = self._fetch(page_url)
            except urllib.error.URLError:
                continue

            page_title = _page_title(html, "")
            if page_title and RE_PROYECTO.search(page_title):
                rec = {
                    "id": _stable_id("proy", page_url),
                    "municipio": MUNICIPIO,
                    "titulo": page_title,
                    "fecha": _iso_from_year(page_title),
                    "tipo": _tipo_proyecto(page_title),
                    "url": page_url,
                    "source": "ayuntamiento",
                    "origen": "liferay_page",
                }
                rows.append(rec)

            for m in RE_DOC_LINK.finditer(html):
                href = unescape(m.group(1))
                base = TRANSPARENCIA_BASE if "transparencia" in page_url else WEB_BASE
                link = self._abs_url(href, base) if href.startswith("/") else href
                key = link.split("?")[0]
                if key in seen_docs:
                    continue
                seen_docs.add(key)
                title = self._doc_title_from_href(link)
                blob = f"{title} {link} {page_title}"
                if not RE_PROYECTO.search(blob):
                    continue
                exp_m = RE_EXPEDIENTE.search(blob)
                rec = {
                    "id": _stable_id("proy", link),
                    "municipio": MUNICIPIO,
                    "titulo": (title if len(title) > 4 else page_title or "documento urbanismo")[:500],
                    "fecha": _iso_from_year(title) or _iso_from_year(page_title),
                    "tipo": _tipo_proyecto(title),
                    "url": page_url,
                    "pdf_url": link,
                    "source": "ayuntamiento",
                    "origen": "liferay_document",
                }
                if exp_m:
                    rec["expediente"] = exp_m.group(1).replace("/", "-")
                rows.append(rec)

            for m in re.finditer(
                r'href="(https://(?:www\.)?oviedo\.es/[^"#?]+|https://transparencia\.oviedo\.es/[^"#?]+)"',
                html,
                re.I,
            ):
                link = m.group(1).rstrip("/")
                if link not in visited and link not in queue and RE_PROYECTO.search(link):
                    queue.append(link)

        return rows

    def _collect_licencias(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        seen: set[str] = set()

        tramite_pages = [
            (f"{SEDE_BASE}/tramites/licencias", "Licencias urbanísticas y planeamiento (sede)"),
            (
                f"{SEDE_BASE}/tramites/licencias/08-licencia-obra-mayor-y-otras-actuaciones",
                "Solicitud de obra mayor y otras actuaciones",
            ),
            (
                f"{TRANSPARENCIA_BASE}/urbanismo-y-medio-ambiente/licencias-urbanisticas",
                "Licencias urbanísticas (transparencia)",
            ),
        ]
        for page_url, titulo in tramite_pages:
            rec_id = _stable_id("lic", page_url)
            if rec_id in seen:
                continue
            seen.add(rec_id)
            rows.append(
                {
                    "id": rec_id,
                    "fecha_concesion": None,
                    "tipo": "trámite licencia",
                    "distrito": None,
                    "lat": None,
                    "lon": None,
                    "titulo": titulo,
                    "url": page_url,
                    "source": "ayuntamiento",
                    "nota": "Sin tablón público de concesiones; página informativa de trámites",
                }
            )

        for page_url in self.licencia_pages:
            try:
                html = self._fetch(page_url)
            except urllib.error.URLError:
                continue

            page_title = _page_title(html, "")
            if page_title and RE_LICENCIA.search(page_title):
                rec_id = _stable_id("lic", page_url)
                if rec_id not in seen:
                    seen.add(rec_id)
                    rows.append(
                        {
                            "id": rec_id,
                            "fecha_concesion": None,
                            "tipo": "trámite licencia",
                            "distrito": None,
                            "lat": None,
                            "lon": None,
                            "titulo": page_title[:500],
                            "url": page_url,
                            "source": "ayuntamiento",
                            "nota": "Página informativa; sin listado de licencias concedidas",
                        }
                    )

            for m in RE_DOC_LINK.finditer(html):
                href = unescape(m.group(1))
                base = TRANSPARENCIA_BASE if "transparencia" in page_url else WEB_BASE
                link = self._abs_url(href, base) if href.startswith("/") else href
                title = self._doc_title_from_href(link)
                blob = f"{title} {link}"
                if not RE_LICENCIA.search(blob):
                    continue
                key = link.split("?")[0]
                if key in seen:
                    continue
                seen.add(key)
                rows.append(
                    {
                        "id": _stable_id("lic", link),
                        "fecha_concesion": _iso_from_year(title),
                        "tipo": "normativa licencias",
                        "distrito": None,
                        "lat": None,
                        "lon": None,
                        "titulo": title[:500],
                        "url": page_url,
                        "pdf_url": link,
                        "source": "ayuntamiento",
                        "nota": "Documento normativo; no concesión publicada",
                    }
                )
        return rows

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._collect_licencias()
        self._write_jsonl(out_jsonl, rows)
        return {"rows": len(rows), "status": "ok", "source": "tramites_informativos"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        existing = {r["id"]: r for r in self._load_jsonl(out_jsonl)}
        added = 0
        for rec in self._collect_licencias():
            if rec["id"] not in existing:
                existing[rec["id"]] = rec
                added += 1
        rows = list(existing.values())
        self._write_jsonl(out_jsonl, rows)
        state_path.write_text(
            json.dumps(
                {
                    "last_run": datetime.now(timezone.utc).isoformat(),
                    "count": len(rows),
                    "added": added,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return {"rows": len(rows), "added": added, "status": "ok"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        seen: set[str] = set()
        rows: list[dict[str, Any]] = []

        def add(rec: dict[str, Any]) -> None:
            if rec["id"] not in seen:
                seen.add(rec["id"])
                rows.append(rec)

        try:
            for rec in self._collect_rpgur_proyectos():
                add(rec)
        except (urllib.error.URLError, TimeoutError, OSError, PortalReadError) as exc:
            if rows or self._rpgur_started:
                raise
            visor_rows = self._collect_visor_proyectos()
            if not visor_rows:
                raise exc
            for rec in visor_rows:
                add(rec)
        for rec in self._crawl_liferay_documents():
            add(rec)

        self._write_jsonl(out_jsonl, rows)
        with_geom = sum(1 for r in rows if record_geometry(r))
        return {
            "rows": len(rows),
            "status": "ok",
            "rpgur": sum(1 for r in rows if r.get("origen") == "rpgur"),
            "visor": sum(1 for r in rows if r.get("origen") == "visorasturias"),
            "liferay": sum(1 for r in rows if str(r.get("origen", "")).startswith("liferay")),
            "with_geometry": with_geom,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        before = len(self._load_jsonl(out_jsonl))
        result = self.backfill_proyectos(out_jsonl)
        after = result["rows"]
        state_path.write_text(
            json.dumps(
                {
                    "last_run": datetime.now(timezone.utc).isoformat(),
                    "count": after,
                    "added": max(0, after - before),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return {"rows": after, "added": max(0, after - before), "status": "ok"}
