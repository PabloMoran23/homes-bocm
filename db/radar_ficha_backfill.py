#!/usr/bin/env python3
"""Recalcula por lotes las fichas de planeamiento que cambian con las reglas nuevas de la ficha.

Acompaña a 20261209050000_radar_ficha_fecha_cifras_etapa.sql (fecha del hito por la fecha
del hecho, cifras válidas y, cuando se integre, etapa por trámite). Esa migración solo cambia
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
Por eso cada lote fija radar_estado con los valores recalculados, sin generar eventos.
Contrapartida: un cambio real del expediente que coincida en ese mismo lote tampoco avisa.

  SUPABASE_DB_URL=... python3 db/radar_ficha_backfill.py            # solo cuenta
  SUPABASE_DB_URL=... python3 db/radar_ficha_backfill.py --aplicar  # recalcula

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

# `principal` no se compara: depende del grupo del asunto, que una página puede partir;
# radar_plan_actualizar recalcula el grupo entero.
PAGINA = """
WITH f AS (
  SELECT id, hito, hito_fecha, etapa, viviendas, superficie_m2, edificabilidad_m2, lat, lng, ubicacion_exacta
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
      IS DISTINCT FROM (n.hito, n.hito_fecha, n.etapa, n.viviendas, n.superficie_m2, n.edificabilidad_m2, n.lat, n.lng, n.ubicacion_exacta)), '{}') AS cambian
"""

LOTE = [
    "INSERT INTO homes.radar_cola (proyecto_id) SELECT unnest(%(ids)s::text[]) ON CONFLICT DO NOTHING",
    # Vacía la cola entera (también lo que hubiera encolado otra carga: es lo que haría el cron
    # a las :41) y recalcula esos proyectos y los de su mismo asunto.
    "CREATE TEMP TABLE bf_recalc ON COMMIT DROP AS SELECT unnest(homes.radar_plan_actualizar(false)) AS id",
    # Referencia de avisos = valores recalculados, sin eventos (cambio de reglas, no del expediente).
    """
    INSERT INTO homes.radar_estado AS s (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
    SELECT f.id, f.reglas, f.etapa, f.hito, f.hito_fecha, f.viviendas, GREATEST(f.superficie_m2, f.edificabilidad_m2), f.tiene_promotor
    FROM homes.radar_ficha f
    WHERE f.id IN (SELECT id FROM bf_recalc)
      AND f.es_urbanismo AND f.clase = 'operacion' AND f.principal
    ON CONFLICT (proyecto_id) DO UPDATE SET
      etapa = EXCLUDED.etapa, hito = EXCLUDED.hito, hito_fecha = EXCLUDED.hito_fecha,
      viviendas = EXCLUDED.viviendas, superficie_m2 = EXCLUDED.superficie_m2,
      tiene_promotor = EXCLUDED.tiene_promotor
    WHERE (s.etapa, s.hito, s.hito_fecha, s.viviendas, s.superficie_m2, s.tiene_promotor)
      IS DISTINCT FROM (EXCLUDED.etapa, EXCLUDED.hito, EXCLUDED.hito_fecha, EXCLUDED.viviendas, EXCLUDED.superficie_m2, EXCLUDED.tiene_promotor)
    """,
    "SELECT homes.radar_etiquetar(ARRAY(SELECT id FROM bf_recalc))",
    "SELECT homes.radar_indice_sincronizar(ARRAY(SELECT id FROM bf_recalc), '{}'::text[])",
]


def pendientes(conn, pagina: int) -> list[str]:
    ids: list[str] = []
    desde = ""
    while True:
        with conn.cursor() as cur:
            cur.execute("BEGIN READ ONLY")
            cur.execute("SET LOCAL statement_timeout = '60s'")
            cur.execute(PAGINA, {"desde": desde, "n": pagina})
            ultimo, cambian = cur.fetchone()
            cur.execute("ROLLBACK")
        if ultimo is None:
            return ids
        ids.extend(cambian)
        desde = ultimo
        time.sleep(0.2)


def esperar_fuera_del_cron() -> None:
    # El refresco horario corre a las :41; no pisarlo.
    while 38 <= dt.datetime.now(dt.timezone.utc).minute <= 50:
        time.sleep(30)


def lote(conn, ids: list[str]) -> dict:
    with conn.cursor() as cur:
        try:
            cur.execute("BEGIN")
            cur.execute("SET LOCAL statement_timeout = '5min'")
            cur.execute("SET LOCAL lock_timeout = '10s'")
            for sql in LOTE:
                cur.execute(sql, {"ids": ids})
            res = cur.fetchone()[0]
            cur.execute("COMMIT")
        except Exception:
            cur.execute("ROLLBACK")
            raise
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--aplicar", action="store_true", help="recalcular (sin esto, solo cuenta)")
    ap.add_argument("--lote", type=int, default=200, help="fichas por transacción")
    ap.add_argument("--pagina", type=int, default=500, help="fichas por consulta de detección")
    ap.add_argument("--pausa", type=float, default=5.0, help="segundos entre lotes")
    ap.add_argument("--max", type=int, default=0, help="recalcular como mucho N fichas (0 = todas)")
    args = ap.parse_args()

    url = os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Falta SUPABASE_DB_URL o DATABASE_URL")
    conn = psycopg2.connect(url, connect_timeout=10)
    conn.autocommit = True  # las transacciones se abren a mano
    t0 = time.monotonic()
    ids = pendientes(conn, args.pagina)
    print(f"fichas que cambian: {len(ids)} (detección {time.monotonic() - t0:.0f}s)")
    if args.max:
        ids = ids[:args.max]
    if not args.aplicar or not ids:
        print("ejemplos:", ids[:10])
        return
    for i in range(0, len(ids), args.lote):
        esperar_fuera_del_cron()
        t1 = time.monotonic()
        res = lote(conn, ids[i:i + args.lote])
        print(f"{min(i + args.lote, len(ids))}/{len(ids)} {res} {time.monotonic() - t1:.1f}s", flush=True)
        time.sleep(args.pausa)
    print(f"quedan: {len(pendientes(conn, args.pagina))}")


if __name__ == "__main__":
    main()
