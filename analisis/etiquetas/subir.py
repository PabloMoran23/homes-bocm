"""Carga inicial de etiquetas calculadas en local (reglas.py) en producción, por tandas.

  python3 subir.py etiquetas.json

1. homes.radar_etiqueta (insert/update por tandas de 5.000).
2. homes.radar_indice.etiquetas y quita de «operación» lo marcado como no urbanístico.
3. Índice GIN, ANALYZE y caché de opciones.

Solo SET LOCAL (el pooler comparte conexiones): cada tanda es una transacción.
"""
import json, os, sys, time
import psycopg2
from psycopg2.extras import execute_values

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
url = [l.split('=', 1)[1].strip().strip('"') for l in open(os.path.join(RAIZ, '.env')) if l.startswith('SUPABASE_DB_URL=')][0]
etiquetas = json.load(open(sys.argv[1]))
ids = sorted(etiquetas)
c = psycopg2.connect(url)
cur = c.cursor()


def tx(fn, limite='60s'):
    cur.execute(f"SET LOCAL statement_timeout = '{limite}'")
    r = fn()
    c.commit()
    time.sleep(0.3)
    return r


t = time.time()
for i in range(0, len(ids), 5000):
    lote = [(k, etiquetas[k]) for k in ids[i:i + 5000]]
    tx(lambda: execute_values(cur, """
        INSERT INTO homes.radar_etiqueta AS e (id, etiquetas) VALUES %s
        ON CONFLICT (id) DO UPDATE SET etiquetas = EXCLUDED.etiquetas, actualizado_at = now()
        WHERE e.etiquetas IS DISTINCT FROM EXCLUDED.etiquetas""", lote, template='(%s, %s::text[])', page_size=1000))
print('radar_etiqueta', len(ids), round(time.time() - t), 's', flush=True)

total = 0
for i in range(0, len(ids), 5000):
    lote = ids[i:i + 5000]
    def actualizar():
        cur.execute("""
            UPDATE homes.radar_indice i
            SET etiquetas = e.etiquetas,
                operacion = i.operacion AND NOT ('hace:no_urbanistico' = ANY (e.etiquetas))
            FROM homes.radar_etiqueta e
            WHERE e.id = i.id AND i.id = ANY (%s) AND i.etiquetas IS DISTINCT FROM e.etiquetas""", (lote,))
        return cur.rowcount
    total += tx(actualizar)
print('radar_indice', total, round(time.time() - t), 's', flush=True)

tx(lambda: cur.execute("CREATE INDEX IF NOT EXISTS radar_indice_etiquetas ON homes.radar_indice USING gin (etiquetas)"), '5min')
tx(lambda: cur.execute("ANALYZE homes.radar_indice"), '5min')
tx(lambda: cur.execute("SELECT homes.radar_cache_opciones()"), '2min')
print('índice y caché', round(time.time() - t), 's')
c.close()
