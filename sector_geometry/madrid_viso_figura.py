"""Fichas del visor de Madrid por figura: urbanización y gestión.

El visor tiene dos formas de abrir un expediente:

- `expPlaneamiento.iam?exp=D/A/N` y `expGestion.iam?exp=D/A/N` (lo que ya lee
  `madrid_viso_fetch.visor_candidates`): sirven para el planeamiento, pero
  suelen salir vacías para los proyectos de urbanización y no traen las
  actuaciones de gestión.
- `expUrbanizacion.iam?figura=PU.xx.xxx` y `expGestion.iam?figura=UE.xx.xxx`
  (el `Enlace` del índice SIGMA): traen la aprobación del proyecto de
  urbanización, las actas de replanteo y recepción, y todas las actuaciones de
  gestión (estatutos, junta, reparcelación…) con sus fechas, más observaciones
  con los acuerdos y su BOCM.

Ejemplos (5-dic-2026): Las Tablas Oeste, 511/2024/30810 → PU.08.518, con la
aprobación definitiva del 12/03/2026 y las actas de replanteo de 2026; Los
Cerros, 714/2003/04967 → UE.19.315, con la reparcelación del 22/01/2026 y los
acuerdos del 12/02/2026 y el 03/09/2026 (BOCM 24/02/2026 y 16/09/2026).

Este módulo lee esas fichas y guarda su resultado en
`byGrupoExpediente[grupo]["figuras"][url]`. `madrid_export` une sus trámites
con los de la ficha `exp=` al exportar, así que llegan a `proyecto_tramite` del
mismo proyecto (id = grupo de expediente), sin crear otro.

Refresco incremental (`refresh_figuras`): en cada ejecución se piden
(a) las figuras de los expedientes activos (algún trámite desde `since_year`)
y (b) un presupuesto fijo de figuras en rotación, primero las nunca leídas y
después las leídas hace más tiempo. Así un expediente antiguo que se reactiva
(Los Cerros) se detecta en una vuelta de la rotación y desde entonces se
refresca en cada ejecución.
"""

from __future__ import annotations

import html as html_module
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any, Callable

from sector_geometry.madrid_viso_filters import parse_es_date

VISOR_SEGUIMIENTO = "https://servpub.madrid.es/VSURB_WBVISOR/seguimiento/"
# Solo estas fichas aportan trámites que la ficha `exp=` no da. La de
# planeamiento por figura repite la de `expPlaneamiento?exp=`.
FIGURA_PAGES = ("expUrbanizacion.iam", "expGestion.iam")

RE_FECHA = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")
RE_EXPEDIENTE = re.compile(r"^\d{3}/\d{4}/\d+$")
RE_BOCM = re.compile(r"\(\s*BOCM\s+(\d{1,2}/\d{1,2}/\d{4})\s*\)", re.I)
RE_EUROS = re.compile(r"([\d.]+(?:,\d+)?)\s*€")


def visor_publico(url: str | None) -> str | None:
    """www-s.madrid.es da «servicio no disponible»; la misma ficha carga en servpub.
    `%26` en la consulta da «Error en la aplicación» (igual que madrid_ayto_sync)."""
    if not url:
        return None
    u = str(url).strip()
    if not re.match(r"https?://(www-s|servpub)\.madrid\.es/VSURB_WBVISOR/", u, re.I):
        return None
    u = re.sub(r"^https?://(www-s|servpub)\.madrid\.es/", "https://servpub.madrid.es/", u, flags=re.I)
    return u.replace("%26", "&")


def figura_url(enlace: str | None) -> str | None:
    """URL pública de la ficha por figura de urbanización o gestión, o None."""
    u = visor_publico(enlace)
    if not u or "figura=" not in u.lower():
        return None
    if not any(f"/seguimiento/{p}" in u for p in FIGURA_PAGES):
        return None
    return u


# ------------------------------------------------------------------ parser
def _fold(s: str) -> str:
    import unicodedata

    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", html_module.unescape(s or "")).strip()


class _Filas(HTMLParser):
    """Aplana el HTML en filas (<tr>) en orden de documento, cada una con el texto
    de sus celdas propias (las tablas anidadas forman filas aparte)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.filas: list[list[str]] = []
        self._tr: list[list[str]] = []      # pila de filas abiertas
        self._td: list[list[str] | None] = []  # pila de celdas abiertas (texto)
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "tr":
            self._tr.append([])
            self._td.append(None)
        elif tag in ("td", "th") and self._tr:
            self._td[-1] = []
        elif tag == "br" and self._td and self._td[-1] is not None:
            self._td[-1].append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag in ("td", "th") and self._tr and self._td[-1] is not None:
            self._tr[-1].append(_clean("".join(self._td[-1])))
            self._td[-1] = None
        elif tag == "tr" and self._tr:
            fila = self._tr.pop()
            self._td.pop()
            self.filas.append(fila)

    def handle_data(self, data):
        if self._skip:
            return
        if self._td and self._td[-1] is not None:
            self._td[-1].append(data)


def _titulo_seccion(celdas: list[str]) -> str | None:
    """Fila de título: una sola celda con texto, en mayúsculas, que no es cabecera."""
    llenas = [c for c in celdas if c and c != "-"]
    if len(llenas) != 1:
        return None
    t = llenas[0]
    if len(t) < 6 or len(t) > 120 or t != t.upper() or not re.search(r"[A-ZÁÉÍÓÚÑ]", t):
        return None
    f = _fold(t)
    if f.startswith(("fecha", "observaciones", "tramitacion")) or "imprimir" in f:
        return None
    return t


def _sentence_case(t: str) -> str:
    t = t.strip().rstrip(":")
    return t[:1].upper() + t[1:].lower() if t else t


def parse_visor_figura(html_bytes: bytes, url: str | None = None) -> dict[str, Any]:
    """Trámites, presupuesto y observaciones de una ficha por figura.

    Devuelve {"tramitacion": [{fecha, tramite, organo, expediente, visorUrl}],
    "presupuestoEur", "plazoMeses", "observaciones", "sinDatosVisor"}.
    """
    text = html_bytes.decode("utf-8", errors="replace")
    p = _Filas()
    p.feed(text)
    out: dict[str, Any] = {
        "sinDatosVisor": "no se han encontrado datos" in _fold(html_module.unescape(text)),
        "tramitacion": [],
    }
    seccion: str | None = None
    expediente: str | None = None
    vistos: set[tuple[str, str]] = set()
    observaciones: list[str] = []
    en_obs = False
    for celdas in p.filas:
        if not celdas:
            continue
        primera = celdas[0]
        fp = _fold(primera)
        if fp.startswith("observaciones"):
            en_obs = True
            continue
        if en_obs:
            obs = " ".join(c for c in celdas if c)
            if obs:
                observaciones.append(obs)
            continue
        t = _titulo_seccion(celdas)
        if t:
            seccion, expediente = t, None
            continue
        # «Expediente: 511/2024/28742»
        for i, c in enumerate(celdas):
            if _fold(c).startswith("expediente"):
                resto = [x for x in celdas[i + 1:] if x]
                if resto and RE_EXPEDIENTE.match(resto[0].split()[0]):
                    expediente = resto[0].split()[0]
        # «Presupuesto | 106.698.553 € | Plazo de ejecución (meses): | 60»
        for i, c in enumerate(celdas[:-1]):
            fc = _fold(c)
            if fc.startswith("presupuesto") and "presupuestoEur" not in out:
                m = RE_EUROS.search(celdas[i + 1])
                if m:
                    try:
                        out["presupuestoEur"] = float(m.group(1).replace(".", "").replace(",", "."))
                    except ValueError:
                        pass
            if fc.startswith("plazo de ejecucion") and "plazoMeses" not in out:
                if celdas[i + 1].strip().isdigit():
                    out["plazoMeses"] = int(celdas[i + 1].strip())
        # Fila de trámite: «dd/mm/aaaa | trámite | órgano o nº de expediente | …»
        if RE_FECHA.match(primera) and len(celdas) >= 2 and celdas[1]:
            tramite = celdas[1]
            resto = [c for c in celdas[2:] if c and c != "-"]
            organo = None
            exp_fila = expediente
            for c in resto:
                if RE_EXPEDIENTE.match(c.split()[0]):
                    exp_fila = c.split()[0]
                elif organo is None:
                    organo = c
            etiqueta = f"{_sentence_case(seccion)}: {tramite}" if seccion else tramite
            clave = (primera, _fold(etiqueta))
            if clave in vistos:
                continue
            vistos.add(clave)
            out["tramitacion"].append(
                {"fecha": primera, "tramite": etiqueta[:300], "organo": organo,
                 "expediente": exp_fila, "visorUrl": url}
            )
    obs = "\n".join(observaciones).strip()
    if obs:
        out["observaciones"] = obs[:4000]
        out["tramitacion"].extend(_tramites_observaciones(obs, url))
    return out


def _tramites_observaciones(obs: str, url: str | None) -> list[dict[str, Any]]:
    """Las observaciones citan acuerdos con su publicación: «… (BOCM 24/02/2026).»
    Cada cita da un trámite «Publicación en el BOCM» con el acuerdo que la precede."""
    out = []
    inicio = 0
    for m in RE_BOCM.finditer(obs):
        trozo = _clean(obs[inicio:m.start()])
        inicio = m.end()
        # Quedarse con el arranque del acuerdo («La Junta de Gobierno de 03/09/2026 acordó…»).
        trozo = re.sub(r"^[\s.;,)]+", "", trozo)
        resumen = trozo[:220].rstrip() + ("…" if len(trozo) > 220 else "")
        out.append({"fecha": m.group(1), "tramite": f"Publicación en el BOCM: {resumen}" if resumen else "Publicación en el BOCM",
                    "organo": "Boletín Oficial CM", "expediente": None, "visorUrl": url})
    return out


# ------------------------------------------------------------------ unión y refresco
def tramites_figuras(rec: dict[str, Any]) -> list[dict[str, Any]]:
    figs = rec.get("figuras") if isinstance(rec.get("figuras"), dict) else {}
    out: list[dict[str, Any]] = []
    for url in sorted(figs):
        f = figs[url]
        if isinstance(f, dict):
            out.extend(t for t in (f.get("tramitacion") or []) if isinstance(t, dict))
    return out


def tramitacion_completa(rec: dict[str, Any]) -> list[dict[str, Any]]:
    """Trámites de la ficha `exp=` más los de las fichas por figura, sin repetir
    (misma fecha y mismo trámite) y en orden cronológico."""
    base = [t for t in (rec.get("tramitacion") or []) if isinstance(t, dict)]
    extra = tramites_figuras(rec)
    if not extra:
        return base
    vistos = {(str(t.get("fecha") or ""), _fold(str(t.get("tramite") or ""))) for t in base}
    out = list(base)
    for t in extra:
        k = (str(t.get("fecha") or ""), _fold(str(t.get("tramite") or "")))
        # El trámite de figura lleva la sección delante («Proyecto de urbanización: Aprobación…»):
        # si la ficha exp= ya tiene el mismo día y el mismo trámite sin sección, no se repite.
        corto = (k[0], _fold(str(t.get("tramite") or "")).split(": ", 1)[-1])
        if k in vistos or corto in vistos:
            continue
        vistos.add(k)
        out.append({k2: v for k2, v in t.items() if k2 in ("fecha", "tramite", "organo", "visorUrl")})

    def _key(t: dict[str, Any]):
        d = parse_es_date(t.get("fecha"))
        return (d is None, d or datetime.min)

    return sorted(out, key=_key)


def figuras_por_grupo(expedientes: list[dict[str, Any]], grupo_de: Callable[[str], str]) -> dict[str, list[str]]:
    """Todas las URL por figura (urbanización/gestión) de cada grupo de expediente.
    Un mismo grupo puede tener varias filas en SIGMA (p. ej. el plan parcial y su
    unidad de ejecución)."""
    out: dict[str, list[str]] = {}
    for row in expedientes:
        num = row.get("EXP_TX_NUMERO")
        u = figura_url(row.get("Enlace"))
        if not num or not u:
            continue
        lst = out.setdefault(grupo_de(str(num)), [])
        if u not in lst:
            lst.append(u)
    return out


def plan_refresco(
    figuras: dict[str, list[str]],
    by_g: dict[str, Any],
    *,
    activo: Callable[[str, dict[str, Any]], bool],
    presupuesto: int,
) -> tuple[list[tuple[str, str]], dict[str, int]]:
    """Qué fichas pedir: todas las de expedientes activos y, además, `presupuesto`
    fichas en rotación (nunca leídas primero, luego las más antiguas).
    presupuesto < 0 = todas (carga inicial)."""
    activas: list[tuple[str, str]] = []
    resto: list[tuple[str, str, str]] = []
    for g in sorted(figuras):
        rec = by_g.get(g) or {}
        figs = rec.get("figuras") if isinstance(rec.get("figuras"), dict) else {}
        es_activo = activo(g, rec)
        for u in figuras[g]:
            if es_activo:
                activas.append((g, u))
            else:
                leida = str((figs.get(u) or {}).get("fetchedAt") or "")
                resto.append((leida, g, u))
    # Nunca leídas ("" ordena primero), luego las más antiguas; a igualdad, expedientes más nuevos.
    resto.sort(key=lambda x: (x[0], -_anyo(x[1]), x[1]))
    rotacion = [(g, u) for _, g, u in (resto if presupuesto < 0 else resto[:presupuesto])]
    return activas + rotacion, {"activas": len(activas), "rotacion": len(rotacion), "pendientes": len(resto) - len(rotacion)}


def _anyo(grupo: str) -> int:
    partes = grupo.split("/")
    return int(partes[1]) if len(partes) > 1 and partes[1].isdigit() else 0


def aplicar_figura(rec: dict[str, Any], url: str, parsed: dict[str, Any] | None, *, ahora: str | None = None) -> None:
    """Guarda el resultado de una ficha en rec["figuras"][url]. Si la petición falla
    (parsed None) se conserva lo anterior y solo se anota el intento."""
    figs = rec.setdefault("figuras", {})
    ahora = ahora or datetime.now(timezone.utc).isoformat()
    prev = figs.get(url) if isinstance(figs.get(url), dict) else {}
    if parsed is None:
        figs[url] = {**prev, "fetchedAt": ahora, "error": True}
        return
    figs[url] = {**{k: v for k, v in parsed.items() if k != "sinDatosVisor"},
                 "sinDatosVisor": bool(parsed.get("sinDatosVisor")), "fetchedAt": ahora}
