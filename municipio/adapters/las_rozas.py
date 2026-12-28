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

import requests

from municipio.adapters.portal import AyuntamientoAdapter

WP_BASE = "https://www.lasrozas.es"
TRANSP_BASE = "https://transparencia.lasrozas.es"
ENTITY_API = f"{TRANSP_BASE}/api/v1/entity-record/index-all"

PGOU_URL = f"{WP_BASE}/urbanismo-conservacion-y-medio-ambiente/urbanismo/PGOU"
PORTAL_URBANISMO = f"{WP_BASE}/gestiones-y-tramites/PortaldelCiudadano/Urbanismo"

# Planning inventories published on the oGov transparency portal.
PLANNING_ENTITIES: tuple[tuple[int, str, str], ...] = (
    (189, "plan-general-de-ordenacion-urbanistica-pgou", "PGOU/NPGOU"),
    (188, "mapa-y-planos-del-pgou", "plano PGOU"),
    (143, "modificaciones-del-pgou", "modificación PGOU"),
    (141, "planes-parciales", "plan parcial"),
    (140, "planes-especiales", "plan especial"),
    (137, "proyectos-de-parcelacion", "parcelación"),
    (13, "comisiones-informativas-servicios-a-la-ciudad", "acta comisión obras"),
    (142, "convenios-urbanisticos", "convenio"),
)

WAIT_PAGE = re.compile(r"One moment,\s*please", re.I)
WAIT_SECONDS = 6
WAIT_ATTEMPTS = 4

RE_LICENCIA = re.compile(
    r"(?i)(licencia|licencias|comunicaci[oó]n previa|declaraci[oó]n responsable|"
    r"autorizaci[oó]n (?:previa|urban)|inicio de obras)",
)
RE_FECHA_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
RE_FECHA_YM = re.compile(r"/(\d{4})-(\d{2})/")
RE_YEAR = re.compile(r"\b((?:19|20)\d{2})\b")
RE_DRUPAL_PDF = re.compile(
    r'href="((?:https://www\.lasrozas\.es)?/(?:sites/[^"]+\.pdf|sites/default/files/[^"]+\.pdf))"',
    re.I,
)
RE_PANEL_LICENCIA = re.compile(
    r'class="panel-title"[^>]*>\s*<a[^>]*>([^<]*[Ll]icencia[^<]{0,200})</a>',
    re.I,
)
RE_ISO_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def _stable_id(prefix: str, key: str) -> str:
    h = hashlib.sha256(key.encode("utf-8")).hexdigest()[:14]
    return f"las-rozas-{prefix}-{h}"


def _parse_fecha_dmy(text: str) -> str | None:
    m = RE_FECHA_DMY.search(text or "")
    if not m:
        return None
    try:
        return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))).strftime("%Y-%m-%d")
    except ValueError:
        return None


def _fecha_from_url(url: str) -> str | None:
    m = RE_FECHA_YM.search(url)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), 1).strftime("%Y-%m-%d")
        except ValueError:
            pass
    years = [int(x.group(1)) for x in RE_YEAR.finditer(Path(url).name) if 1980 <= int(x.group(1)) <= 2030]
    if years:
        return f"{max(years)}-01-01"
    return None


def _record_title(data: dict[str, Any]) -> str:
    parts = [
        _localized(data.get(key))
        for key in (
            "builderInputComponent",
            "builderInputComponent1",
            "builderInputComponent2",
            "builderInputComponent3",
        )
    ]
    descriptive = []
    for part in parts:
        if not part or re.fullmatch(r"\d{4}", part) or re.fullmatch(r"[\d\s./-]+", part):
            continue
        if part not in descriptive:
            descriptive.append(part)
    if descriptive:
        return " · ".join(descriptive)
    return next((p for p in parts if p), "")


def _localized(value: Any) -> str:
    if isinstance(value, dict):
        text = value.get("es") or value.get("en") or ""
        return unescape(str(text)).strip()
    if value is None:
        return ""
    return unescape(str(value)).strip()


def is_wait_page(html: str | bytes | None) -> bool:
    if html is None:
        return False
    text = html.decode("utf-8", "replace") if isinstance(html, bytes) else html
    return bool(WAIT_PAGE.search(text))


def _page_title(html: str, fallback: str = "") -> str:
    for pat in (
        r'<h1[^>]*class="[^"]*page-title[^"]*"[^>]*>([^<]+)',
        r"<h1[^>]*>([^<]+)",
        r"<title>([^<]+)",
    ):
        m = re.search(pat, html, re.I)
        if m:
            t = unescape(m.group(1).strip())
            t = re.sub(r"\s*[-|].*Ayuntamiento.*$", "", t, flags=re.I).strip()
            if t and len(t) > 3:
                return t[:500]
    return fallback


def _documents(data: dict[str, Any]) -> list[dict[str, str]]:
    docs: list[dict[str, str]] = []
    seen: set[str] = set()
    for value in data.values():
        items = value if isinstance(value, list) else [value]
        for item in items:
            if not isinstance(item, dict):
                continue
            href = str(item.get("image") or item.get("path") or "")
            if not href or href in seen:
                continue
            ext = str(item.get("extension") or Path(href).suffix.lstrip(".")).lower()
            if ext not in {"pdf", "docx", "doc", "odt", "zip"} and not href.lower().endswith(
                (".pdf", ".docx", ".doc", ".odt", ".zip")
            ):
                continue
            seen.add(href)
            docs.append(
                {
                    "url": urllib.parse.urljoin(TRANSP_BASE + "/", href.lstrip("./")),
                    "name": Path(urllib.parse.unquote(href)).name,
                }
            )
    return docs


def parse_entity_records(
    payload: dict[str, Any] | list[Any],
    *,
    entity_id: int,
    tipo: str,
) -> list[dict[str, Any]]:
    rows_in = payload.get("data") if isinstance(payload, dict) else payload
    if not isinstance(rows_in, list):
        raise ValueError("Transparency entity payload missing data")
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for rec in rows_in:
        if not isinstance(rec, dict):
            continue
        if rec.get("dynamic_entity_id") not in (None, entity_id):
            continue
        data = rec.get("data") if isinstance(rec.get("data"), dict) else {}
        route = str(rec.get("route") or "")
        page_url = urllib.parse.urljoin(TRANSP_BASE + "/", route.lstrip("/")) if route else TRANSP_BASE
        title = _record_title(data)
        fecha = None
        raw_fecha = str(data.get("inputDateComponent") or "")
        m = RE_ISO_DATE.match(raw_fecha)
        if m:
            fecha = m.group(1)
        docs = _documents(data)
        if not title and docs:
            title = docs[0]["name"]
        if not title:
            continue
        keys = docs or [{"url": page_url, "name": title}]
        for doc in keys:
            rec_id = _stable_id("proy", f"{entity_id}:{rec.get('uuid') or rec.get('id')}:{doc['url']}")
            if rec_id in seen:
                continue
            seen.add(rec_id)
            row = {
                "id": rec_id,
                "municipio": "Las Rozas de Madrid",
                "titulo": title[:500],
                "fecha": fecha or _fecha_from_url(doc["url"]) or _parse_fecha_dmy(title),
                "tipo": tipo,
                "url": page_url,
                "source": "ayuntamiento",
                "origen": "transparencia",
            }
            if doc["url"] != page_url:
                row["pdf_url"] = doc["url"]
                if title == doc["name"] or len(title) < 8:
                    row["titulo"] = f"{title}: {doc['name']}"[:500]
            out.append(row)
    return out


class LasRozasAyuntamientoAdapter(AyuntamientoAdapter):
    """Drupal PGOU plus the oGov transparency inventories."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or WP_BASE)
        self.delay_s = float(self.config.get("request_delay_s", 0.35))
        self._ssl_ctx = ssl.create_default_context()
        if self.config.get("sede_insecure_ssl", True):
            self._ssl_ctx.check_hostname = False
            self._ssl_ctx.verify_mode = ssl.CERT_NONE
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": self.config.get("user_agent", "poc-bocm-las-rozas/1.0")}
        )

    def _fetch(self, url: str) -> str:
        last = ""
        last_error: Exception | None = None
        for attempt in range(WAIT_ATTEMPTS):
            time.sleep(self.delay_s)
            try:
                if "sede.lasrozas.es" in url:
                    req = urllib.request.Request(
                        url,
                        headers={"User-Agent": self.config.get("user_agent", "poc-bocm-las-rozas/1.0")},
                    )
                    with urllib.request.urlopen(req, timeout=60, context=self._ssl_ctx) as resp:
                        last = resp.read().decode("utf-8", errors="replace")
                else:
                    resp = self.session.get(url, timeout=60)
                    resp.raise_for_status()
                    last = resp.text
            except (requests.RequestException, urllib.error.URLError, TimeoutError) as exc:
                last_error = exc
                if attempt + 1 < WAIT_ATTEMPTS:
                    time.sleep(WAIT_SECONDS)
                    continue
                raise
            if not is_wait_page(last):
                return last
            if attempt + 1 < WAIT_ATTEMPTS:
                time.sleep(WAIT_SECONDS)
        if last_error:
            raise last_error
        raise ValueError(f"Municipal wait page: {url}")

    def _fetch_json(self, url: str) -> Any:
        time.sleep(self.delay_s)
        resp = self.session.get(url, timeout=60, headers={"Accept": "application/json"})
        resp.raise_for_status()
        return resp.json()

    def _abs_url(self, href: str, base: str = WP_BASE) -> str:
        return urllib.parse.urljoin(base, href)

    def _collect_transparencia(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        errors: list[str] = []
        for entity_id, _slug, tipo in PLANNING_ENTITIES:
            url = f"{ENTITY_API}?dynamic_entity_id={entity_id}"
            try:
                payload = self._fetch_json(url)
                parsed = parse_entity_records(payload, entity_id=entity_id, tipo=tipo)
            except (requests.RequestException, ValueError, json.JSONDecodeError) as exc:
                errors.append(f"{entity_id}: {exc}")
                continue
            for rec in parsed:
                if rec["id"] not in seen:
                    seen.add(rec["id"])
                    rows.append(rec)
        if not rows and errors:
            raise ValueError("Transparency inventories unavailable: " + "; ".join(errors))
        return rows

    def _collect_drupal_pgou(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        try:
            html = self._fetch(PGOU_URL)
        except (urllib.error.URLError, requests.RequestException, ValueError):
            return rows
        title = _page_title(html, "PGOU Las Rozas")
        for m in RE_DRUPAL_PDF.finditer(html):
            pdf = self._abs_url(m.group(1))
            if "AnverTurismo" in pdf:
                continue
            name = unescape(urllib.parse.unquote(Path(pdf).name))
            rec_id = _stable_id("proy", pdf)
            if rec_id in seen:
                continue
            seen.add(rec_id)
            rows.append(
                {
                    "id": rec_id,
                    "municipio": "Las Rozas de Madrid",
                    "titulo": f"{title}: {name}"[:500],
                    "fecha": _fecha_from_url(pdf),
                    "tipo": "PGOU/NPGOU",
                    "url": PGOU_URL,
                    "pdf_url": pdf,
                    "source": "ayuntamiento",
                    "origen": "drupal_pgou",
                }
            )
        return rows

    def _collect_licencias_portal(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        try:
            html = self._fetch(PORTAL_URBANISMO)
        except (urllib.error.URLError, requests.RequestException, ValueError):
            return rows
        seen: set[str] = set()
        for m in RE_PANEL_LICENCIA.finditer(html):
            title = unescape(re.sub(r"\s+", " ", m.group(1)).strip())
            if not RE_LICENCIA.search(title):
                continue
            rec_id = _stable_id("lic", title)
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
                    "titulo": title[:500],
                    "url": PORTAL_URBANISMO,
                    "source": "ayuntamiento",
                    "nota": "Trámite informativo Portal del Ciudadano; no concesión publicada",
                }
            )
        return rows

    def _write_jsonl(self, path: Path, rows: list[dict[str, Any]]) -> None:
        with path.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _load_jsonl(self, path: Path) -> list[dict[str, Any]]:
        if not path.is_file():
            return []
        rows: list[dict[str, Any]] = []
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rows.append(json.loads(line))
        return rows

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._collect_licencias_portal()
        self._write_jsonl(out_jsonl, rows)
        return {"rows": len(rows), "status": "ok", "source": "portal_ciudadano"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        existing = {r["id"]: r for r in self._load_jsonl(out_jsonl)}
        added = 0
        for rec in self._collect_licencias_portal():
            if rec["id"] not in existing:
                added += 1
            existing[rec["id"]] = rec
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

        transparencia_error: Exception | None = None
        try:
            for rec in self._collect_transparencia():
                add(rec)
        except Exception as exc:
            transparencia_error = exc
        for rec in self._collect_drupal_pgou():
            add(rec)

        if not rows:
            if transparencia_error:
                raise ValueError(f"No planning inventory: {transparencia_error}") from transparencia_error
            raise ValueError("No planning inventory")

        self._write_jsonl(out_jsonl, rows)
        return {
            "rows": len(rows),
            "status": "ok",
            "transparencia": sum(1 for r in rows if r.get("origen") == "transparencia"),
            "drupal_pgou": sum(1 for r in rows if r.get("origen") == "drupal_pgou"),
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        before = len(self._load_jsonl(out_jsonl))
        stats = self.backfill_proyectos(out_jsonl)
        after = stats["rows"]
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
        return {"rows": after, "added": max(0, after - before), "status": "ok", **{
            k: stats[k] for k in ("transparencia", "drupal_pgou") if k in stats
        }}
