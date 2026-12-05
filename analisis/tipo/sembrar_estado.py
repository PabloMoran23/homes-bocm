"""Fija homes.radar_estado, sin generar eventos, de los expedientes que aún no lo tienen.

Hasta 20261209070000, radar_eventos solo seguía las fichas con es_urbanismo. Al seguir todos los
expedientes principales (clase='operacion' AND principal), los que no tenían estado darían un
«nueva operación» falso la primera vez que cambien. Este script fija su estado actual por tandas
ANTES de aplicar esa migración (que repite la siembra para lo que entre entre medias).

    python3 analisis/tipo/sembrar_estado.py [--probar]

No depende de la carga del tipo: lee radar_ficha (una pasada, solo ids) y escribe por tandas.
Solo SET LOCAL en el pooler de transacciones; evita los minutos :38-:50.
"""
import os
import sys
import time
from datetime import datetime

import psycopg2

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
url = [l.split('=', 1)[1].strip().strip('"') for l in open(os.path.join(RAIZ, '.env')) if l.startswith('SUPABASE_DB_URL=')][0]
PROBAR = '--probar' in sys.argv
c = psycopg2.connect(url)
cur = c.cursor()

cur.execute("SET LOCAL transaction_read_only = on")
cur.execute("SET LOCAL statement_timeout = '110s'")
cur.execute("""SELECT f.id FROM homes.radar_ficha f
  WHERE f.clase = 'operacion' AND f.principal AND NOT EXISTS (SELECT 1 FROM homes.radar_estado s WHERE s.proyecto_id = f.id) ORDER BY f.id""")
ids = [r[0] for r in cur.fetchall()]
c.rollback()
print(len(ids), 'expedientes sin estado', flush=True)

SQL = """INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
  SELECT f.id, f.reglas, f.etapa, f.hito, f.hito_fecha, f.viviendas, GREATEST(f.superficie_m2, f.edificabilidad_m2), f.tiene_promotor
  FROM homes.radar_ficha f WHERE f.id = ANY (%s)
  ON CONFLICT (proyecto_id) DO NOTHING"""
total = 0
for i in range(0, len(ids), 1000):
    while 38 <= datetime.now().minute <= 50:
        time.sleep(60)
    cur.execute("SET LOCAL statement_timeout = '60s'")
    if PROBAR:
        cur.execute('EXPLAIN ' + SQL, (ids[i:i + 1000],))
        print('\n'.join(r[0] for r in cur.fetchall()[:12]))
        c.rollback()
        break
    cur.execute(SQL, (ids[i:i + 1000],))
    total += cur.rowcount
    c.commit()
    time.sleep(0.3)
print('sembradas', total)
c.close()
