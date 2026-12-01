"""Carga incremental de las fuentes externas del radar en homes.radar_licencia.

  python3 -m radar_fuentes.cargar                      # diario: Cataluña y Valencia
  python3 -m radar_fuentes.cargar --fuente valencia --seco
  python3 -m radar_fuentes.cargar --fuente cataluna --inicial \\
      --local recientes.csv historial.csv cee.csv      # carga inicial desde ficheros

Base con muy poca CPU: todo el cálculo se hace aquí; en la base solo se leen
las huellas de las filas afectadas (por clave primaria) y se escriben las que
cambian, por tandas de 500 en transacciones cortas con SET LOCAL. Después se
etiquetan esas filas y se sincroniza la tabla compacta del radar.

--inicial fija además la referencia de avisos para las filas nuevas
(homes.radar_estado): la primera carga no genera avisos a los usuarios.
"""
import argparse, json, time
from datetime import date

import psycopg2
from psycopg2.extras import execute_values

from . import cataluna, valencia
from .comun import CAMPOS, Municipios, db_url

LOTE = 500


def tx(con, fn, limite='60s'):
    with con.cursor() as cur:
        cur.execute(f"SET LOCAL statement_timeout = '{limite}'; SET LOCAL lock_timeout = '10s'")
        r = fn(cur)
    con.commit()
    time.sleep(0.2)
    return r


def subir(con, filas, inicial=False, seco=False):
    ids = [f['id'] for f in filas]
    existentes = {}
    if seco and not tx(con, lambda cur: (cur.execute("SELECT 1 FROM information_schema.columns WHERE table_schema = 'homes' AND table_name = 'radar_licencia' AND column_name = 'huella'"), cur.fetchone())[1]):
        print('  (sin migrar: no se comparan huellas)')
        return ids, ids
    for i in range(0, len(ids), 2000):
        def leer(cur, lote=ids[i:i + 2000]):
            cur.execute("SELECT id, huella FROM homes.radar_licencia WHERE id = ANY (%s) AND licencia_id IS NULL", (lote,))
            return cur.fetchall()
        existentes.update(tx(con, leer))
    cambiadas = [f for f in filas if existentes.get(f['id']) != f['huella']]
    nuevas = [f['id'] for f in cambiadas if f['id'] not in existentes]
    print(f'  {len(filas)} filas: {len(cambiadas)} cambian ({len(nuevas)} nuevas)', flush=True)
    if seco or not cambiadas:
        return [f['id'] for f in cambiadas], nuevas
    cols = CAMPOS + ['huella']
    plantilla = '(' + ', '.join('%s::text[]' if c == 'usos' else '%s::jsonb' if c == 'eventos' else '%s' for c in cols) + ')'
    upd = ', '.join(f'{c} = EXCLUDED.{c}' for c in cols if c != 'id') + ', generado_at = now()'
    t = time.time()
    for i in range(0, len(cambiadas), LOTE):
        lote = [tuple(f[c] for c in cols) for f in cambiadas[i:i + LOTE]]
        def escribir(cur, lote=lote, ids_lote=[f['id'] for f in cambiadas[i:i + LOTE]]):
            execute_values(cur, f"""
            INSERT INTO homes.radar_licencia AS l ({', '.join(cols)}) VALUES %s
            ON CONFLICT (id) DO UPDATE SET {upd}
            WHERE l.licencia_id IS NULL AND l.huella IS DISTINCT FROM EXCLUDED.huella""", lote, template=plantilla, page_size=LOTE)
            if inicial:
                # Referencia de avisos en la misma transacción: ningún refresco puede verlas sin ella.
                cur.execute(REFERENCIA, (ids_lote,))
        tx(con, escribir)
    print(f'  escritas en {time.time() - t:.1f} s', flush=True)
    return [f['id'] for f in cambiadas], nuevas


REFERENCIA = """
    INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
    SELECT l.id, 2, l.etapa, l.hito, l.hito_fecha, l.viviendas, l.superficie_m2, l.promotor IS NOT NULL
    FROM homes.radar_licencia l WHERE l.id = ANY (%s)
    ON CONFLICT (proyecto_id) DO NOTHING"""


def publicar(con, ids, nuevas, inicial):
    """Etiquetas, referencia de avisos (solo carga inicial) y tabla compacta."""
    t = time.time()
    for i in range(0, len(ids), 2000):
        tx(con, lambda cur, lote=ids[i:i + 2000]: cur.execute("SELECT homes.radar_etiquetar(%s)", (lote,)), '2min')
    if inicial and nuevas:
        # Referencia de avisos para todas las filas de la carga inicial (aunque una carga
        # anterior a medias ya las hubiera escrito): así nunca avisan como nuevas.
        for i in range(0, len(nuevas), 2000):
            tx(con, lambda cur, lote=nuevas[i:i + 2000]: cur.execute("""
                INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
                SELECT l.id, 2, l.etapa, l.hito, l.hito_fecha, l.viviendas, l.superficie_m2, l.promotor IS NOT NULL
                FROM homes.radar_licencia l WHERE l.id = ANY (%s)
                ON CONFLICT (proyecto_id) DO NOTHING""", (lote,)))
    r = tx(con, lambda cur: (cur.execute("SELECT homes.radar_indice_sincronizar('{}'::text[], ARRAY['licencia'])"), cur.fetchone()[0])[1], '10min')
    print(f'  etiquetas, avisos e índice en {time.time() - t:.1f} s: {json.dumps(r)}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fuente', choices=['cataluna', 'valencia', 'todas'], default='todas')
    ap.add_argument('--desde', type=date.fromisoformat, default=date(2023, 1, 1))
    ap.add_argument('--inicial', action='store_true')
    ap.add_argument('--local', nargs=3, metavar=('RECIENTES', 'HISTORIAL', 'CEE'))
    ap.add_argument('--cee-cv', nargs='*', metavar='PROVINCIA=CSV', help='CSV locales de certificados valencianos')
    ap.add_argument('--seco', action='store_true', help='calcula y compara, sin escribir')
    ap.add_argument('--volcar', help='guarda las filas calculadas en JSON')
    a = ap.parse_args()

    con = psycopg2.connect(db_url())
    # Sin carga inicial previa de cada fuente, el modo diario daría por nuevas todas sus fichas
    # y avisaría de todas. Se comprueba por fuente (prefijo de id).
    if not a.inicial and not a.seco:
        prefijos = {'cataluna': ['cat-'], 'valencia': ['vlc-', 'cv-']}
        listas = []
        for fuente in (['cataluna', 'valencia'] if a.fuente == 'todas' else [a.fuente]):
            hay = tx(con, lambda cur, ps=prefijos[fuente]: (cur.execute(
                "SELECT EXISTS (SELECT 1 FROM homes.radar_licencia WHERE licencia_id IS NULL AND id LIKE ANY (%s))",
                ([p + '%' for p in ps],)), cur.fetchone()[0])[1])
            if hay:
                listas.append(fuente)
            elif a.fuente == 'todas':
                # Con todas las fuentes, una sin preparar no bloquea a las demás.
                print(f'AVISO: se omite {fuente}, sin carga inicial (--fuente {fuente} --inicial).', flush=True)
            else:
                raise SystemExit(f'No hay carga inicial de {fuente}: ejecuta primero con --fuente {fuente} --inicial.')
        if not listas:
            raise SystemExit('Ninguna fuente tiene carga inicial: ejecuta primero con --inicial.')
        if a.fuente == 'todas' and len(listas) == 1:
            a.fuente = listas[0]
    munis = tx(con, Municipios)
    filas = []
    if a.fuente in ('valencia', 'todas'):
        t = time.time()
        reg = valencia.registros(munis)
        fic = dict(x.split('=', 1) for x in a.cee_cv) if a.cee_cv else None
        cee = valencia.certificados(munis, a.desde, fic)
        print(f'valencia: {len(reg)} registros, {len(cee)} certificados ({time.time() - t:.0f} s)', flush=True)
        filas += reg + cee
    if a.fuente in ('cataluna', 'todas'):
        t = time.time()
        fuente = cataluna.Local(*a.local) if a.local else cataluna.Api()
        cat = cataluna.calcular(fuente, munis, a.desde, inicial=a.inicial)
        print(f'cataluña: {len(cat)} operaciones ({time.time() - t:.0f} s)', flush=True)
        filas += cat
    vistos = set()
    filas = [f for f in filas if not (f['id'] in vistos or vistos.add(f['id']))]
    if a.volcar:
        json.dump(filas, open(a.volcar, 'w'), ensure_ascii=False, default=str, indent=0)
    ids, nuevas = subir(con, filas, a.inicial, a.seco)
    if a.inicial and not a.seco:
        # En la carga inicial, la referencia y las etiquetas cubren todas las filas de la carga.
        todas = [f['id'] for f in filas]
        publicar(con, todas, todas, True)
    elif ids and not a.seco:
        publicar(con, ids, nuevas, False)
    con.close()


if __name__ == '__main__':
    main()
