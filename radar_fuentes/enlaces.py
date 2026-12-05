"""Comprobador de enlaces de las fichas de Radar, leyendo el contenido.

Un comprobador por código de estado no sirve: las vistas previas de los tablones
Gestiona (`*.sedelectronica.es/preview-document/<uuid>`) responden 200 con una
página «Página deshabilitada» cuando el documento sale del tablón, y
`www-s.madrid.es` responde 200 tras redirigir a «servicio no disponible».

  python3 -m radar_fuentes.enlaces                 # diario: candidatos + lista de rotos
  python3 -m radar_fuentes.enlaces --seco          # comprueba sin escribir
  python3 -m radar_fuentes.enlaces --muestra 300   # además, 300 fichas al azar (informe)
  python3 -m radar_fuentes.enlaces --urls f.txt --seco   # una lista suelta

Qué comprueba:
- Candidatos: todos los enlaces `preview-document` de anuncios no retirados,
  proyectos, datos y hallazgos publicables (índices parciales de la migración
  20261209020000), y los que ya están en homes.radar_enlace_roto (para sacarlos
  si vuelven a funcionar).
- --muestra N: los enlaces que ve el cliente en N fichas al azar
  (homes.radar_detalle), para descubrir patrones rotos nuevos.

Qué escribe (homes.radar_enlace_roto, que lee homes.radar_enlace):
- Solo los detectores específicos (DETECTORES) marcan un enlace como roto; un
  404, un 403 o un error de red se cuentan en el informe pero no ocultan nada,
  porque muchas webs públicas bloquean a los robots o fallan a ratos.
- Un enlace de la lista que vuelve a cargar bien se borra de ella.

Base con muy poca CPU: lecturas por índice y escrituras por tandas en
transacciones cortas con SET LOCAL. Las peticiones van de una en una por host.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from urllib.parse import urlparse

UA = 'Mozilla/5.0 (compatible; homes-radar-enlaces/1.0)'
LEER_MAX = 400_000
PAUSA_HOST_S = 0.5
HILOS = 8

# Algunas sedes (FNMT, QuoVadis) no envían el certificado intermedio; se añaden
# aquí para verificar TLS sin desactivarlo.
CA_INTERMEDIAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ca_intermedias.pem')

_TITULO = re.compile(r'<title[^>]*>(.*?)</title>', re.I | re.S)
_VSURB = re.compile(r'^https?://(www-s|servpub)\.madrid\.es/VSURB_WBVISOR/', re.I)


def url_publica(url: str | None) -> str | None:
    """Igual que homes.radar_enlace, sin la lista de rotos."""
    url = (url or '').strip() or None
    if url and _VSURB.match(url):
        url = re.sub(r'^https?://(www-s|servpub)\.madrid\.es/', 'https://servpub.madrid.es/', url, flags=re.I)
        url = url.replace('%26', '&')
    return url


def _gestiona_deshabilitada(final_url: str, titulo: str, cuerpo: str) -> bool:
    host = urlparse(final_url).netloc.lower()
    return (host.endswith('.sedelectronica.es') or host.endswith('.sedelectronica.gal')) and bool(
        re.search(r'deshabilitad|inhabilitad', titulo, re.I)
        or 'se encuentra deshabilitada' in cuerpo or 'es troba deshabilitada' in cuerpo
    )


def _madrid_no_disponible(final_url: str, titulo: str, cuerpo: str) -> bool:
    return 'indexservicionodisponible' in final_url.lower()


def _vsurb_error(final_url: str, titulo: str, cuerpo: str) -> bool:
    return 'servpub.madrid.es/vsurb_wbvisor' in final_url.lower() and 'error en la aplicaci' in cuerpo.lower()


# (motivo, detector). Cada uno se ha visto en la auditoría del 5-dic-2026 y no
# da falsos positivos en las páginas válidas del mismo sitio.
DETECTORES = [
    ('gestiona_deshabilitada', _gestiona_deshabilitada),
    ('madrid_servicio_no_disponible', _madrid_no_disponible),
    ('madrid_visor_error', _vsurb_error),
]

# Señales genéricas: solo informan (falsos positivos frecuentes).
SENALES = re.compile(r'p[áa]gina no encontrada|not found|no disponible|deshabilitad|error 404', re.I)


@dataclass
class Resultado:
    url: str
    estado: str          # roto | ok | dudoso | error
    motivo: str = ''
    http: int | None = None
    final: str = ''
    titulo: str = ''


def _contexto_tls() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if os.path.exists(CA_INTERMEDIAS):
        ctx.load_verify_locations(CA_INTERMEDIAS)
    return ctx


def comprobar(url: str, ctx: ssl.SSLContext, timeout: float = 30) -> Resultado:
    destino = url_publica(url) or url
    try:
        req = urllib.request.Request(destino, headers={'User-Agent': UA, 'Accept-Language': 'es'})
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            codigo, final = r.status, r.geturl()
            crudo = r.read(LEER_MAX)
            juego = r.headers.get_content_charset() or 'utf-8'
    except urllib.error.HTTPError as e:
        codigo, final, crudo, juego = e.code, e.geturl() or destino, b'', 'utf-8'
    except Exception as e:  # red, TLS, tiempo: no se decide nada
        return Resultado(url, 'error', type(e).__name__ + ': ' + str(e)[:120])
    cuerpo = crudo.decode(juego, 'replace')
    m = _TITULO.search(cuerpo)
    titulo = re.sub(r'\s+', ' ', m.group(1)).strip()[:160] if m else ''
    for motivo, detector in DETECTORES:
        if detector(final, titulo, cuerpo):
            return Resultado(url, 'roto', motivo, codigo, final, titulo)
    if codigo >= 400:
        return Resultado(url, 'dudoso', f'http_{codigo}', codigo, final, titulo)
    if SENALES.search(titulo):
        return Resultado(url, 'dudoso', 'titulo_sospechoso', codigo, final, titulo)
    return Resultado(url, 'ok', '', codigo, final, titulo)


def comprobar_todas(urls: list[str], hilos: int = HILOS, pausa: float = PAUSA_HOST_S) -> list[Resultado]:
    """Un hilo por host (de `hilos` en `hilos`): nunca dos peticiones a la vez al mismo sitio."""
    ctx = _contexto_tls()
    por_host: dict[str, list[str]] = defaultdict(list)
    for u in dict.fromkeys(urls):
        por_host[urlparse(url_publica(u) or u).netloc.lower()].append(u)

    def host(lista: list[str]) -> list[Resultado]:
        out = []
        for i, u in enumerate(lista):
            if i:
                time.sleep(pausa)
            out.append(comprobar(u, ctx))
        return out

    with ThreadPoolExecutor(hilos) as ex:
        return [r for lote in ex.map(host, por_host.values()) for r in lote]


# --- Base de datos -----------------------------------------------------------
# Los predicados repiten literalmente los de los índices parciales.
SQL_CANDIDATOS = """
SELECT enlace FROM homes.radar_anuncio WHERE NOT retirado AND enlace LIKE '%/preview-document/%'
UNION
SELECT u FROM homes.proyecto p, LATERAL (VALUES (p.enlace), (p.visor_url)) v(u)
  WHERE (p.enlace LIKE '%/preview-document/%' OR p.visor_url LIKE '%/preview-document/%')
    AND u LIKE '%/preview-document/%'
UNION
SELECT fuente_url FROM homes.proyecto_dato_extra WHERE (publicable AND fuente_url LIKE '%/preview-document/%')
UNION
SELECT fuente_url FROM homes.proyecto_hallazgo WHERE (publicable AND fuente_url LIKE '%/preview-document/%')
UNION
SELECT url FROM homes.radar_enlace_roto
"""


def _tx(con, fn, limite='60s'):
    with con.cursor() as cur:
        cur.execute(f"SET LOCAL statement_timeout = '{limite}'; SET LOCAL lock_timeout = '10s'")
        r = fn(cur)
    con.commit()
    return r


def _sql(cur, q, args=None):
    cur.execute(q, args)
    return cur.fetchall()


def candidatos(con) -> list[str]:
    return [u for (u,) in _tx(con, lambda cur: _sql(cur, SQL_CANDIDATOS)) if u]


def urls_de_ficha(detalle: dict) -> list[str]:
    """Enlaces que ve el cliente en una ficha (salida de homes.radar_detalle)."""
    out = []
    tarjeta = detalle.get('tarjeta') or {}
    out.append(tarjeta.get('enlace'))
    out += [t.get('url') for t in detalle.get('tramites') or []]
    inv = detalle.get('investigacion') or {}
    out += [d.get('fuenteUrl') for d in inv.get('datos') or []]
    out += [h.get('fuenteUrl') for h in inv.get('hallazgos') or []]
    return [u for u in dict.fromkeys(out) if u and u.startswith('http')]


def muestra(con, n: int) -> list[str]:
    ids = [i for (i,) in _tx(con, lambda cur: _sql(
        cur, 'SELECT id FROM homes.radar_indice TABLESAMPLE SYSTEM (2) LIMIT %s', (n,)))]
    urls: list[str] = []
    for i in ids:
        (d,) = _tx(con, lambda cur: _sql(cur, 'SELECT homes.radar_detalle(%s)', (i,)), '20s')[0]
        urls += urls_de_ficha(d or {})
        time.sleep(0.05)
    return urls


def guardar(con, resultados: list[Resultado]) -> tuple[int, int]:
    rotos = [(r.url, r.motivo) for r in resultados if r.estado == 'roto']
    sanos = [r.url for r in resultados if r.estado == 'ok']
    for i in range(0, len(rotos), 500):
        lote = rotos[i:i + 500]
        _tx(con, lambda cur: cur.executemany(
            """INSERT INTO homes.radar_enlace_roto (url, motivo) VALUES (%s, %s)
               ON CONFLICT (url) DO UPDATE SET motivo = EXCLUDED.motivo, comprobado_at = now()""", lote))
    borrados = 0
    for i in range(0, len(sanos), 500):
        lote = sanos[i:i + 500]
        borrados += _tx(con, lambda cur: (cur.execute(
            'DELETE FROM homes.radar_enlace_roto WHERE url = ANY(%s)', (lote,)), cur.rowcount)[1])
    return len(rotos), borrados


def informe(resultados: list[Resultado]) -> dict:
    por_estado = Counter(r.estado for r in resultados)
    motivos = Counter((r.estado, r.motivo) for r in resultados if r.estado != 'ok')
    hosts = Counter((r.estado, urlparse(r.url).netloc) for r in resultados if r.estado in ('roto', 'dudoso'))
    return {
        'total': len(resultados),
        'estados': dict(por_estado),
        'motivos': {f'{e}:{m}': n for (e, m), n in motivos.most_common()},
        'hosts': {f'{e}:{h}': n for (e, h), n in hosts.most_common(30)},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seco', action='store_true', help='comprueba sin escribir en la base')
    ap.add_argument('--muestra', type=int, default=0, help='añade los enlaces de N fichas al azar')
    ap.add_argument('--urls', help='fichero con una URL por línea (no lee la base)')
    ap.add_argument('--salida', help='escribe aquí el detalle (JSONL)')
    a = ap.parse_args(argv)

    con = None
    if a.urls:
        urls = [l.strip() for l in open(a.urls) if l.strip()]
    else:
        import psycopg2
        from .comun import db_url
        con = psycopg2.connect(db_url())
        urls = candidatos(con)
        if a.muestra:
            urls += muestra(con, a.muestra)
    print(f'{len(set(urls))} enlaces a comprobar', file=sys.stderr)
    t0 = time.time()
    res = comprobar_todas(urls)
    rep = informe(res)
    rep['segundos'] = round(time.time() - t0)
    if a.salida:
        with open(a.salida, 'w') as f:
            for r in res:
                f.write(json.dumps(r.__dict__, ensure_ascii=False) + '\n')
    if con is not None and not a.seco:
        rep['marcados'], rep['recuperados'] = guardar(con, res)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    if con is not None:
        con.close()


if __name__ == '__main__':
    main()
