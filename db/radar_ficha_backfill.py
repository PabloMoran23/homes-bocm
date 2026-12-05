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

Reglas de prod: transacciones cortas con SET LOCAL (el pooler es de modo transacción;
nunca SET de sesión ni sesión read-only), lecturas por índice, lotes pequeños con pausa
y nunca a la vez que el refresco programado (minuto 41).
"""

import argparse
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
      AND f.es_urbanismo AND f.clase = 'operacion' AND f.principal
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


def pendientes(conn, pagina: int, pausa: float) -> list[str]:
    ids: list[str] = []
    desde = ""
    leidas = con_inv = sin_inv = cambian_sin = 0
    while True:
        esperar_fuera_del_cron()
        with conn.cursor() as cur:
            cur.execute("BEGIN READ ONLY")
            cur.execute("SET LOCAL statement_timeout = '60s'")
            cur.execute(PAGINA, {"desde": desde, "n": pagina})
            ultimo, cambian, sin, n = cur.fetchone()
            cur.execute("ROLLBACK")
        if ultimo is None:
            break
        sin_set = set(sin)
        leidas += n
        sin_inv += len(sin_set)
        cambian_sin += sum(1 for x in cambian if x in sin_set)
        ids.extend(cambian)
        desde = ultimo
        time.sleep(pausa)
    con_inv = leidas - sin_inv
    cambian_con = len(ids) - cambian_sin
    print(f"leídas {leidas}: con investigación {con_inv} (cambian {cambian_con}), "
          f"sin investigación {sin_inv} (cambian {cambian_sin})", flush=True)
    return ids


def esperar_fuera_del_cron() -> None:
    # El refresco horario corre a las :41. Ninguna transacción empieza entre :35 y :50, y el
    # statement_timeout del lote (5 min) hace que una que empiece a las :34 acabe antes de las :40.
    while 35 <= dt.datetime.now(dt.timezone.utc).minute <= 50:
        time.sleep(30)


REINTENTABLES = (psycopg2.errors.DeadlockDetected, psycopg2.errors.LockNotAvailable,
                 psycopg2.errors.SerializationFailure)


def lote(conn, ids: list[str]) -> dict:
    with conn.cursor() as cur:
        try:
            cur.execute("BEGIN")
            cur.execute("SET LOCAL statement_timeout = '5min'")  # no llega a las :41 (ver esperar_fuera_del_cron)
            cur.execute("SET LOCAL lock_timeout = '10s'")
            for sql in LOTE:
                cur.execute(sql, {"ids": ids})
            res = cur.fetchone()[0]
            cur.execute("COMMIT")
        except Exception:
            cur.execute("ROLLBACK")
            raise
    return res


def lote_con_reintentos(conn, ids: list[str], intentos: int = 3) -> dict:
    for n in range(1, intentos + 1):
        esperar_fuera_del_cron()
        try:
            return lote(conn, ids)
        except REINTENTABLES as e:
            if n == intentos:
                raise
            print(f"  reintento {n} tras {type(e).__name__}", flush=True)
            time.sleep(10 * n)


def cola_pendiente(conn) -> int:
    with conn.cursor() as cur:
        cur.execute("BEGIN READ ONLY")
        cur.execute("SET LOCAL statement_timeout = '30s'")
        cur.execute("SELECT count(*) FROM homes.radar_cola")
        n = cur.fetchone()[0]
        cur.execute("ROLLBACK")
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--aplicar", action="store_true", help="recalcular (sin esto, solo cuenta)")
    ap.add_argument("--lote", type=int, default=200, help="fichas por transacción")
    ap.add_argument("--pagina", type=int, default=500, help="fichas por consulta de detección")
    ap.add_argument("--pausa-pagina", type=float, default=1.5, help="segundos entre páginas de detección")
    ap.add_argument("--verificar", action="store_true", help="tras aplicar, volver a contar lo que queda (otro refresco completo)")
    ap.add_argument("--pausa", type=float, default=5.0, help="segundos entre lotes")
    ap.add_argument("--max", type=int, default=0, help="recalcular como mucho N fichas (0 = todas)")
    args = ap.parse_args()

    url = os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Falta SUPABASE_DB_URL o DATABASE_URL")
    conn = psycopg2.connect(url, connect_timeout=10)
    conn.autocommit = True  # las transacciones se abren a mano
    t0 = time.monotonic()
    ids = pendientes(conn, args.pagina, args.pausa_pagina)
    print(f"fichas que cambian: {len(ids)} (detección {time.monotonic() - t0:.0f}s)")
    if args.max:
        ids = ids[:args.max]
    if not args.aplicar or not ids:
        print("ejemplos:", ids[:10])
        return
    pend = cola_pendiente(conn)
    if pend:
        print(f"AVISO: la cola tiene {pend} proyectos al empezar; sus avisos mezclarán cambio real y de reglas "
              "(ver «Ventana» en la cabecera).", flush=True)
    for i in range(0, len(ids), args.lote):
        t1 = time.monotonic()
        res = lote_con_reintentos(conn, ids[i:i + args.lote])
        print(f"{min(i + args.lote, len(ids))}/{len(ids)} {res} {time.monotonic() - t1:.1f}s", flush=True)
        time.sleep(args.pausa)
    if args.verificar:
        print(f"quedan: {len(pendientes(conn, args.pagina, args.pausa_pagina))}")


if __name__ == "__main__":
    main()
