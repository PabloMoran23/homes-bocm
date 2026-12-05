"""Carga inicial del tipo de registro en producción, por tandas. Requiere la migración
20261209060000_radar_tipo_registro.sql aplicada y el OK del usuario.

    python3 analisis/tipo/subir.py llm_dudosos_2026-12-05.jsonl.gz [--probar]

1. homes.radar_tipo: las decisiones del LLM (origen 'llm', huella = md5 del título).
2. homes.radar_tipificar por tandas de 2.000 ids: reglas en SQL para todo lo demás
   (respeta las filas del LLM cuyo título no ha cambiado).
3. homes.radar_indice: tipo, expediente, operacion, etapa e instrumento por UPDATE directo
   (sin radar_indice_sincronizar, para no generar avisos ni recalcular la caché en cada tanda).
4. Índice por tipo (CONCURRENTLY, pooler de sesión 5432), ANALYZE y caché de opciones.

--probar: solo EXPLAIN de cada sentencia, sin escribir.
Solo SET LOCAL en el pooler de transacciones: cada tanda es una transacción.
Evita los minutos :38-:50 (snapshots de pg_cron).
"""
import gzip
import json
import os
import sys
import time
from datetime import datetime

import psycopg2
from psycopg2.extras import execute_values

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
url = [l.split('=', 1)[1].strip().strip('"') for l in open(os.path.join(RAIZ, '.env')) if l.startswith('SUPABASE_DB_URL=')][0]
PROBAR = '--probar' in sys.argv
llm = [json.loads(l) for l in gzip.open(sys.argv[1], 'rt')]
c = psycopg2.connect(url)
cur = c.cursor()


def esperar_ventana():
    while 38 <= datetime.now().minute <= 50:
        print('esperando a que acaben los snapshots (:38-:50)…', flush=True)
        time.sleep(60)


def tx(sql, args=None, limite='60s'):
    esperar_ventana()
    cur.execute(f"SET LOCAL statement_timeout = '{limite}'")
    if PROBAR:
        cur.execute('EXPLAIN ' + sql, args)
        print('\n'.join(r[0] for r in cur.fetchall()[:12]))
        c.rollback()
        return 0
    cur.execute(sql, args)
    n = cur.rowcount
    c.commit()
    time.sleep(0.3)
    return n


t = time.time()
# 1. Decisiones del LLM (la huella se calcula en el servidor con el título vigente: si cambió, no se usa).
for i in range(0, len(llm), 2000):
    lote = [(x['id'], x['tipo'], f"llm:{x['confianza']}") for x in llm[i:i + 2000]]
    esperar_ventana()
    cur.execute("SET LOCAL statement_timeout = '60s'")
    cur.execute('CREATE TEMP TABLE IF NOT EXISTS llm_tmp (id text, tipo text, motivo text) ON COMMIT DROP')
    execute_values(cur, 'INSERT INTO llm_tmp VALUES %s', lote)
    sql = """INSERT INTO homes.radar_tipo AS t (id, tipo, origen, motivo, version, huella)
        SELECT l.id, l.tipo, 'llm', l.motivo, 'llm-2026-12-05', md5(COALESCE(f.titulo, ''))
        FROM llm_tmp l JOIN homes.radar_ficha f ON f.id = l.id
        ON CONFLICT (id) DO UPDATE SET tipo = EXCLUDED.tipo, origen = 'llm', motivo = EXCLUDED.motivo,
          version = EXCLUDED.version, huella = EXCLUDED.huella, actualizado_at = now()
        WHERE t.origen <> 'manual'"""
    if PROBAR:
        cur.execute('EXPLAIN ' + sql)
        print('\n'.join(r[0] for r in cur.fetchall()[:12]))
        c.rollback()
        break
    cur.execute(sql)
    c.commit()
print('llm', len(llm), round(time.time() - t), 's', flush=True)

# 2. Reglas para todas las fichas del índice.
cur.execute("SET LOCAL transaction_read_only = on")
cur.execute("SET LOCAL statement_timeout = '60s'")
cur.execute('SELECT id FROM homes.radar_indice ORDER BY id')
ids = [r[0] for r in cur.fetchall()]
c.rollback()
for i in range(0, len(ids), 2000):
    tx('SELECT homes.radar_tipificar(%s)', (ids[i:i + 2000],))
    if PROBAR:
        break
print('tipificar', len(ids), round(time.time() - t), 's', flush=True)

# 3. Índice de búsqueda.
total = 0
for i in range(0, len(ids), 2000):
    total += tx("""
        UPDATE homes.radar_indice i SET
          tipo = n.tipo, expediente = n.expediente, operacion = n.operacion,
          etapa = n.etapa, instrumento = n.instrumento
        FROM (SELECT f.id, t.tipo, (f.clase = 'operacion' AND f.principal) IS TRUE AS expediente,
                (f.clase = 'operacion' AND f.principal AND t.tipo IN ('urbanistica', 'obra')) IS TRUE AS operacion,
                CASE WHEN t.tipo IN ('urbanistica', 'obra') THEN f.etapa END AS etapa,
                CASE WHEN homes.radar_tipo_instrumento(f.instrumento) IS NULL
                  OR homes.radar_tipo_instrumento(f.instrumento) = t.tipo THEN f.instrumento END AS instrumento
              FROM homes.radar_tipo t JOIN homes.radar_ficha f ON f.id = t.id WHERE t.id = ANY (%s)) n
        WHERE n.id = i.id
          -- Solo las filas que cambian (evita reescribir las 105.000).
          AND (i.tipo, i.expediente, i.operacion, i.etapa, i.instrumento)
              IS DISTINCT FROM (n.tipo, n.expediente, n.operacion, n.etapa, n.instrumento)""", (ids[i:i + 2000],))
    if PROBAR:
        break
print('radar_indice', total, round(time.time() - t), 's', flush=True)
if PROBAR:
    sys.exit(0)

# 4. Índice por tipo, estadísticas y caché.
s = psycopg2.connect(url.replace(':6543/', ':5432/'))
s.autocommit = True
sc = s.cursor()
try:
    sc.execute("SET statement_timeout = '15min'")
    sc.execute('CREATE INDEX CONCURRENTLY IF NOT EXISTS radar_indice_tipo ON homes.radar_indice (tipo, hito_fecha DESC)')
    # Las tandas dejan tuplas muertas en radar_indice: VACUUM además de ANALYZE.
    sc.execute('VACUUM (ANALYZE) homes.radar_indice')
    sc.execute('ANALYZE homes.radar_tipo')
finally:
    sc.execute('RESET statement_timeout')
sc.execute("SELECT indisvalid FROM pg_index WHERE indexrelid = 'homes.radar_indice_tipo'::regclass")
print('índice válido:', sc.fetchone()[0])
s.close()
tx('SELECT homes.radar_cache_opciones()', limite='2min')
print('hecho', round(time.time() - t), 's')
c.close()
