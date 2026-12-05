#!/usr/bin/env python3
"""Recalcula por lotes las fichas de planeamiento que cambian con las reglas nuevas de la ficha.

Acompaña a 20261209050000_radar_ficha_fecha_cifras_etapa.sql (fecha del hito por la fecha
del hecho, cifras válidas, punto genérico de portal y etapa por trámite). Esa migración solo cambia
la derivación (homes.radar_plan_calcular). El refresco horario solo recalcula lo que entra en
homes.radar_cola, así que las fichas antiguas seguirían como estaban hasta que algo las toque.
Un único recálculo para todo; sustituye a db/radar_cifras_backfill.py de la rama radar-cifras.

1. Detecta, en solo lectura y por páginas de la clave primaria de radar_ficha_plan, las fichas
   cuyo hito, fecha del hito, etapa, cifras o ubicación cambian al recalcularlas.
2. Con --aplicar, las recalcula en lotes con la misma maquinaria que el cron
   (radar_plan_actualizar + radar_etiquetar + radar_indice_sincronizar), así
   radar_ficha_plan, etiquetas, radar_indice y la caché de opciones quedan coherentes.

Avisos: un cambio de reglas no es una novedad del expediente. Si radar_estado conservara los
valores antiguos, el siguiente radar_eventos de esas fichas emitiría «nuevo hito» (fichas que
ganan fecha), «avance de etapa» o «nueva operación» (asuntos cuya principal cambia) falsos.
Por eso cada lote fija radar_estado, sin generar eventos, solo para el «grupo» del lote: sus
ids y las fichas de su mismo asunto.

Cola: radar_plan_actualizar(false) vacía la cola ENTERA por diseño, así que el lote procesa
también lo que hayan encolado cargas reales. Eso es lo mismo que haría el cron, siempre que
esos proyectos conserven su radar_estado: radar_indice_sincronizar llama a radar_eventos con
las fichas que cambian y genera sus avisos auténticos en el propio lote. Por eso:
  - antes se anota qué hay en la cola (bf_previa);
  - del grupo solo se silencian las fichas que NO estaban ya en la cola (las que sí estaban
    tienen un cambio real pendiente y pasan por radar_eventos como cualquier otra);
  - los proyectos ajenos no se tocan: sus avisos salen en el lote, sin volver a encolarlos.
Ventana residual: un proyecto del grupo encolado entre la foto de la cola y el DELETE de
radar_plan_actualizar (milisegundos) quedaría silenciado.

Ventana entre la migración y el final del recálculo: el silenciado solo cubre los lotes. Lo que
encole una carga real mientras tanto lo recalcula el cron (o un lote, como «pendiente») con las
reglas nuevas frente a su radar_estado antiguo, y su aviso mezclaría el cambio real con el de
reglas. Para acotarlo: ejecutar homes.radar_refrescar() justo ANTES de aplicar la migración (vacía
la cola con las reglas viejas), aplicar la migración y lanzar --aplicar enseguida, fuera de horas
de carga. El script avisa si al empezar la cola no está vacía. Cero riesgo solo pausando el job
de pg_cron del refresco durante el recálculo (decisión del usuario).

  SUPABASE_DB_URL=... python3 db/radar_ficha_backfill.py                        # solo cuenta
  SUPABASE_DB_URL=... python3 db/radar_ficha_backfill.py --aplicar              # recalcula
  SUPABASE_DB_URL=... python3 db/radar_ficha_backfill.py --aplicar --verificar  # y vuelve a contar

La detección es un refresco completo de planeamiento en CPU (radar_plan_calcular por páginas):
pausa entre páginas y respeta la ventana del cron igual que los lotes.

Reanudable: el progreso (última clave detectada, fichas detectadas y lotes aplicados) se guarda
en --estado; con --reanudar sigue donde se quedó, sin repetir la detección.

radar_cache_opciones: la llama radar_indice_sincronizar en cada lote que cambia algo (va dentro
de esa función, que esta migración no redefine; la sesión de tipo de registro sí la redefine).
Para no ejecutarla por lote habría que añadirle un parámetro allí. Coste: un lote por cada 200 fichas.

Reglas de prod: transacciones cortas con SET LOCAL (el pooler es de modo transacción;
nunca SET de sesión ni sesión read-only), lecturas por índice, lotes pequeños con pausa
y nunca a la vez que el refresco programado (minuto 41).
"""

import argparse
import json
import datetime as dt
import os
import sys
import time

import psycopg2
import psycopg2.errors

# `principal` no se compara: depende del grupo del asunto, que una página puede partir;
# radar_plan_actualizar recalcula el grupo entero.
PAGINA = """
WITH f AS (
  SELECT id, inv_id, hito, hito_fecha, etapa, viviendas, superficie_m2, edificabilidad_m2, lat, lng, ubicacion_exacta
  FROM homes.radar_ficha_plan
  WHERE id > %(desde)s
  ORDER BY id
  LIMIT %(n)s
),
n AS (
  SELECT * FROM homes.radar_plan_calcular(ARRAY(SELECT id FROM f))
)
SELECT (SELECT max(id) FROM f) AS ultimo,
  COALESCE((SELECT array_agg(f.id ORDER BY f.id) FROM f LEFT JOIN n ON n.id = f.id
    WHERE (f.hito, f.hito_fecha, f.etapa, f.viviendas, f.superficie_m2, f.edificabilidad_m2, f.lat, f.lng, f.ubicacion_exacta)
      IS DISTINCT FROM (n.hito, n.hito_fecha, n.etapa, n.viviendas, n.superficie_m2, n.edificabilidad_m2, n.lat, n.lng, n.ubicacion_exacta)), '{}') AS cambian,
  COALESCE((SELECT array_agg(f.id ORDER BY f.id) FROM f WHERE f.inv_id IS NULL), '{}') AS sin_inv,
  (SELECT count(*) FROM f) AS leidas
"""

LOTE = [
    # Foto de la cola antes del lote (cambios reales pendientes, propios o ajenos).
    "CREATE TEMP TABLE bf_previa ON COMMIT DROP AS SELECT DISTINCT proyecto_id FROM homes.radar_cola",
    # Como el cron (radar_refrescar): puntos genéricos de portal al día antes de recalcular.
    "SELECT homes.radar_punto_generico_actualizar()",
    # Sin índice único en proyecto_id hoy (la PK es id desde 20261204020000); ON CONFLICT por si vuelve.
    "INSERT INTO homes.radar_cola (proyecto_id) SELECT unnest(%(ids)s::text[]) ON CONFLICT DO NOTHING",
    # radar_plan_actualizar vacía la cola entera y recalcula esos proyectos y los de su asunto.
    "CREATE TEMP TABLE bf_recalc ON COMMIT DROP AS SELECT unnest(homes.radar_plan_actualizar(false)) AS id",
    # Grupo del lote: sus ids y las fichas de su mismo asunto, sin cambios reales pendientes.
    """
    CREATE TEMP TABLE bf_grupo ON COMMIT DROP AS
    SELECT r.id FROM bf_recalc r
    JOIN homes.radar_ficha_plan f ON f.id = r.id
    WHERE (f.id = ANY (%(ids)s::text[])
           OR f.asunto_id IN (SELECT asunto_id FROM homes.radar_ficha_plan WHERE id = ANY (%(ids)s::text[]) AND asunto_id IS NOT NULL))
      AND f.id NOT IN (SELECT proyecto_id FROM bf_previa)
    """,
    # Referencia de avisos = valores recalculados, sin eventos (cambio de reglas, no del expediente).
    """
    INSERT INTO homes.radar_estado AS s (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
    SELECT f.id, f.reglas, f.etapa, f.hito, f.hito_fecha, f.viviendas, GREATEST(f.superficie_m2, f.edificabilidad_m2), f.tiene_promotor
    FROM homes.radar_ficha f
    WHERE f.id IN (SELECT id FROM bf_grupo)
      -- Desde 20261209070000 radar_eventos sigue todos los expedientes principales, no solo es_urbanismo.
      AND f.clase = 'operacion' AND f.principal
    ON CONFLICT (proyecto_id) DO UPDATE SET
      etapa = EXCLUDED.etapa, hito = EXCLUDED.hito, hito_fecha = EXCLUDED.hito_fecha,
      viviendas = EXCLUDED.viviendas, superficie_m2 = EXCLUDED.superficie_m2,
      tiene_promotor = EXCLUDED.tiene_promotor
    WHERE (s.etapa, s.hito, s.hito_fecha, s.viviendas, s.superficie_m2, s.tiene_promotor)
      IS DISTINCT FROM (EXCLUDED.etapa, EXCLUDED.hito, EXCLUDED.hito_fecha, EXCLUDED.viviendas, EXCLUDED.superficie_m2, EXCLUDED.tiene_promotor)
    """,
    "SELECT homes.radar_etiquetar(ARRAY(SELECT id FROM bf_recalc))",
    # Sincroniza el índice y llama a radar_eventos con las fichas que cambian (avisos reales de ajenos y pendientes).
    "SELECT homes.radar_indice_sincronizar(ARRAY(SELECT id FROM bf_recalc), '{}'::text[])",
]


class Conexion:
    """Conexión con reconexión: el pooler puede cortar conexiones largas."""

    def __init__(self, url: str):
        self.url = url
        self.conn = None
        self.abrir()

    def abrir(self) -> None:
        try:
            if self.conn is not None:
                self.conn.close()
        except Exception:
            pass
        self.conn = psycopg2.connect(self.url, connect_timeout=10)
        self.conn.autocommit = True  # las transacciones se abren a mano
        self.pg17 = self.conn.server_version >= 170000  # transaction_timeout existe desde PG 17

    def cursor(self):
        return self.conn.cursor()


# Reintentables: interbloqueo, lock_timeout, serialización, timeouts (QueryCanceled) y pérdida de
# conexión (OperationalError/InterfaceError: se reconecta antes de reintentar).
REINTENTABLES = (psycopg2.errors.DeadlockDetected, psycopg2.errors.LockNotAvailable,
                 psycopg2.errors.SerializationFailure, psycopg2.errors.QueryCanceled,
                 psycopg2.OperationalError, psycopg2.InterfaceError)


def con_reintentos(cx: Conexion, accion, intentos: int = 3):
    for n in range(1, intentos + 1):
        esperar_fuera_del_cron()
        try:
            return accion()
        except REINTENTABLES as e:
            if n == intentos:
                raise
            print(f"  reintento {n} tras {type(e).__name__}: {str(e).strip()[:160]}", flush=True)
            if isinstance(e, (psycopg2.OperationalError, psycopg2.InterfaceError)) and not isinstance(e, psycopg2.errors.QueryCanceled):
                time.sleep(10 * n)
                cx.abrir()
            else:
                time.sleep(10 * n)


def transaccion(cx: Conexion, cuerpo, solo_lectura: bool, timeout: str):
    """Abre una transacción, ejecuta cuerpo(cur) y cierra. El ROLLBACK del error no tapa el original."""
    cur = cx.cursor()
    try:
        cur.execute("BEGIN READ ONLY" if solo_lectura else "BEGIN")
        # Prod es PG 17: transaction_timeout acota la transacción entera; statement_timeout, cada sentencia.
        if cx.pg17:
            cur.execute(f"SET LOCAL transaction_timeout = '{timeout}'")
        cur.execute(f"SET LOCAL statement_timeout = '{timeout}'")
        if not solo_lectura:
            cur.execute("SET LOCAL lock_timeout = '10s'")
        res = cuerpo(cur)
        cur.execute("ROLLBACK" if solo_lectura else "COMMIT")
        return res
    except Exception:
        try:
            cur.execute("ROLLBACK")
        except Exception:
            pass  # conexión caída: el error que importa es el original
        raise
    finally:
        try:
            cur.close()
        except Exception:
            pass


def guardar_estado(ruta: str, estado: dict) -> None:
    tmp = ruta + ".tmp"
    with open(tmp, "w") as f:
        json.dump(estado, f)
    os.replace(tmp, ruta)


def pendientes(cx: Conexion, pagina: int, pausa: float, estado: dict, ruta: str) -> list[str]:
    """Detección por páginas de la PK. Reanudable: el estado guarda la última clave y lo detectado."""
    det = estado.setdefault("deteccion", {"desde": "", "ids": [], "leidas": 0, "sin_inv": 0, "cambian_sin": 0, "fin": False})
    while not det["fin"]:
        def pag(cur):
            cur.execute(PAGINA, {"desde": det["desde"], "n": pagina})
            return cur.fetchone()
        ultimo, cambian, sin, n = con_reintentos(cx, lambda: transaccion(cx, pag, True, "60s"))
        if ultimo is None:
            det["fin"] = True
        else:
            sin_set = set(sin)
            det["leidas"] += n
            det["sin_inv"] += len(sin_set)
            det["cambian_sin"] += sum(1 for x in cambian if x in sin_set)
            det["ids"].extend(cambian)
            det["desde"] = ultimo
        guardar_estado(ruta, estado)
        if not det["fin"]:
            time.sleep(pausa)
    ids = det["ids"]
    con_inv = det["leidas"] - det["sin_inv"]
    print(f"leídas {det['leidas']}: con investigación {con_inv} (cambian {len(ids) - det['cambian_sin']}), "
          f"sin investigación {det['sin_inv']} (cambian {det['cambian_sin']})", flush=True)
    return ids


def esperar_fuera_del_cron() -> None:
    # El refresco horario corre a las :41. Ninguna transacción empieza entre :35 y :50, y el
    # transaction_timeout del lote (5 min) hace que una que empiece a las :34 acabe antes de las :40.
    while 35 <= dt.datetime.now(dt.timezone.utc).minute <= 50:
        time.sleep(30)


def lote(cx: Conexion, ids: list[str]) -> dict:
    def cuerpo(cur):
        for sql in LOTE:
            cur.execute(sql, {"ids": ids})
        return cur.fetchone()[0]
    return transaccion(cx, cuerpo, False, "5min")


def cola_pendiente(cx: Conexion) -> int:
    def cuerpo(cur):
        cur.execute("SELECT count(*) FROM homes.radar_cola")
        return cur.fetchone()[0]
    return transaccion(cx, cuerpo, True, "30s")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--aplicar", action="store_true", help="recalcular (sin esto, solo cuenta)")
    ap.add_argument("--lote", type=int, default=200, help="fichas por transacción")
    ap.add_argument("--pagina", type=int, default=500, help="fichas por consulta de detección")
    ap.add_argument("--pausa-pagina", type=float, default=1.5, help="segundos entre páginas de detección")
    ap.add_argument("--verificar", action="store_true", help="tras aplicar, volver a contar lo que queda (otro refresco completo)")
    ap.add_argument("--pausa", type=float, default=5.0, help="segundos entre lotes")
    ap.add_argument("--max", type=int, default=0, help="recalcular como mucho N fichas (0 = todas)")
    ap.add_argument("--estado", default="radar_ficha_backfill.estado.json",
                    help="fichero de progreso (detección y lotes aplicados) para reanudar")
    ap.add_argument("--reanudar", action="store_true", help="continuar desde el fichero de estado")
    args = ap.parse_args()

    url = os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Falta SUPABASE_DB_URL o DATABASE_URL")
    if args.reanudar:
        with open(args.estado) as f:
            estado = json.load(f)
        print(f"reanudando: detección {'completa' if estado.get('deteccion', {}).get('fin') else 'parcial'}, "
              f"aplicadas {estado.get('aplicadas', 0)}", flush=True)
    else:
        if os.path.exists(args.estado):
            sys.exit(f"Ya existe {args.estado}: usa --reanudar o bórralo para empezar de cero")
        estado = {"inicio": dt.datetime.now(dt.timezone.utc).isoformat()}
    cx = Conexion(url)
    t0 = time.monotonic()
    ids = pendientes(cx, args.pagina, args.pausa_pagina, estado, args.estado)
    print(f"fichas que cambian: {len(ids)} (detección {time.monotonic() - t0:.0f}s)")
    if args.max:
        ids = ids[:args.max]
    if not args.aplicar or not ids:
        print("ejemplos:", ids[:10])
        return
    pend = cola_pendiente(cx)
    if pend:
        print(f"AVISO: la cola tiene {pend} proyectos al empezar; sus avisos mezclarán cambio real y de reglas "
              "(ver «Ventana» en la cabecera).", flush=True)
    hechas = estado.get("aplicadas", 0)
    for i in range(hechas, len(ids), args.lote):
        t1 = time.monotonic()
        parte = ids[i:i + args.lote]
        res = con_reintentos(cx, lambda: lote(cx, parte))
        estado["aplicadas"] = min(i + args.lote, len(ids))
        guardar_estado(args.estado, estado)
        print(f"{estado['aplicadas']}/{len(ids)} {res} {time.monotonic() - t1:.1f}s", flush=True)
        time.sleep(args.pausa)
    # radar_indice_sincronizar llama a radar_cache_opciones en cada lote con cambios (va dentro de
    # esa función, que no se redefine aquí). Al final, una vez más por si el último lote no cambió nada.
    con_reintentos(cx, lambda: transaccion(cx, lambda cur: cur.execute("SELECT homes.radar_cache_opciones()"), False, "5min"))
    if args.verificar:
        estado["deteccion"] = {"desde": "", "ids": [], "leidas": 0, "sin_inv": 0, "cambian_sin": 0, "fin": False}
        print(f"quedan: {len(pendientes(cx, args.pagina, args.pausa_pagina, estado, args.estado))}")


if __name__ == "__main__":
    main()
