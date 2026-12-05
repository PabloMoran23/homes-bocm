#!/usr/bin/env python3
"""Recalcula por lotes las fichas de planeamiento marcadas como «ubicación exacta» sin evidencia.

Acompaña a la migración 20261209010000_radar_ubicacion_exacta.sql: la migración solo
cambia homes.radar_plan_calcular; este script mete en la cola las fichas afectadas y las
recalcula con la misma maquinaria del refresco horario (radar_plan_actualizar +
radar_indice_sincronizar), así radar_ficha_plan y radar_indice quedan coherentes.

  SUPABASE_DB_URL=... python3 db/radar_ubicacion_backfill.py            # solo cuenta
  SUPABASE_DB_URL=... python3 db/radar_ubicacion_backfill.py --aplicar  # recalcula

Reglas de prod: transacciones cortas con SET LOCAL (el pooler es de modo transacción),
lotes pequeños con pausa, y nunca a la vez que el refresco programado (minuto 41).
"""

import argparse
import datetime as dt
import os
import time

import psycopg2

PENDIENTES = """
SELECT f.id
FROM homes.radar_ficha_plan f
JOIN homes.proyecto p ON p.id = f.id
WHERE f.ubicacion_exacta
  AND NOT homes.radar_ubicacion_precisa(p.coord_source, p.has_geometry)
ORDER BY f.id
"""


def pendientes(conn) -> list[str]:
    with conn.cursor() as cur:
        cur.execute("BEGIN READ ONLY")
        cur.execute("SET LOCAL statement_timeout = '60s'")
        cur.execute(PENDIENTES)
        ids = [r[0] for r in cur.fetchall()]
        cur.execute("ROLLBACK")
    return ids


def esperar_fuera_del_cron() -> None:
    # El refresco horario corre a las :41; no pisarlo.
    while 38 <= dt.datetime.now(dt.timezone.utc).minute <= 50:
        time.sleep(30)


def lote(conn, ids: list[str]) -> dict:
    with conn.cursor() as cur:
        cur.execute("BEGIN")
        cur.execute("SET LOCAL statement_timeout = '5min'")
        cur.execute("INSERT INTO homes.radar_cola (proyecto_id) SELECT unnest(%s::text[]) ON CONFLICT DO NOTHING", (ids,))
        cur.execute("SELECT homes.radar_indice_sincronizar(homes.radar_plan_actualizar(false), '{}'::text[])")
        res = cur.fetchone()[0]
        cur.execute("COMMIT")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--aplicar", action="store_true", help="recalcular (sin esto, solo cuenta)")
    ap.add_argument("--lote", type=int, default=2000)
    ap.add_argument("--pausa", type=float, default=5.0, help="segundos entre lotes")
    args = ap.parse_args()

    conn = psycopg2.connect(os.environ["SUPABASE_DB_URL"])
    conn.autocommit = True  # las transacciones se abren a mano
    ids = pendientes(conn)
    print(f"fichas exactas sin evidencia: {len(ids)}")
    if not args.aplicar or not ids:
        return
    for i in range(0, len(ids), args.lote):
        esperar_fuera_del_cron()
        t0 = time.monotonic()
        res = lote(conn, ids[i:i + args.lote])
        print(f"{min(i + args.lote, len(ids))}/{len(ids)} {res} {time.monotonic() - t0:.1f}s", flush=True)
        time.sleep(args.pausa)
    print(f"quedan: {len(pendientes(conn))}")


if __name__ == "__main__":
    main()
