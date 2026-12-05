"""Retira de Radar las fichas de Cataluña (`cat-*`) que el cálculo actual ya no produce.

El cargador (`cargar.subir`) solo inserta y actualiza: si cambian las reglas de
`cataluna.py`, las fichas que dejan de calcularse siguen publicadas. Este script
las borra a partir de un volcado completo del cálculo nuevo.

  # 1) Volcado completo del cálculo nuevo, sin escribir (lecturas a la API y a la base por clave):
  python3 -m radar_fuentes.cargar --fuente cataluna --inicial --seco --volcar /tmp/cat_nuevas.json
  # 2) Plan de limpieza, sin escribir (por defecto):
  python3 -m radar_fuentes.limpiar_cataluna --volcado /tmp/cat_nuevas.json --plan /tmp/cat_limpieza.json
  # 3) Con el OK del usuario, aplicar:
  python3 -m radar_fuentes.limpiar_cataluna --volcado /tmp/cat_nuevas.json --plan /tmp/cat_limpieza.json --aplicar

Qué borra, por lotes de 500 y por clave primaria (transacciones cortas, SET LOCAL):
  homes.radar_licencia (solo licencia_id IS NULL), homes.radar_etiqueta,
  homes.radar_estado y homes.radar_cola; después, homes.radar_indice_sincronizar
  quita sus filas de homes.radar_indice (borra las que ya no están en radar_ficha).
Qué NO borra: homes.radar_evento (lo referencian los avisos de los usuarios, con
ON DELETE CASCADE) ni el seguimiento o los desbloqueos de los usuarios. Las fichas
que algún usuario sigue o ha desbloqueado se dejan fuera salvo --incluir-seguidas.

Salvaguardas: el volcado debe tener al menos --min-volcado fichas cat- (una
descarga a medias no puede vaciar Radar) y no se borran más de --max-borrar.
"""
import argparse, json, sys

import psycopg2

from .comun import db_url

LOTE = 500


def ids_volcado(ruta):
    return {f['id'] for f in json.load(open(ruta)) if str(f.get('id', '')).startswith('cat-')}


def plan(existentes, nuevas, seguidas, min_volcado, max_borrar, incluir_seguidas=False):
    """Ids a borrar. Lanza ValueError si el volcado parece incompleto o el borrado es excesivo."""
    if len(nuevas) < min_volcado:
        raise ValueError(f'el volcado solo tiene {len(nuevas)} fichas cat- (mínimo {min_volcado}): ¿descarga incompleta?')
    sobran = {i for i in existentes if i.startswith('cat-')} - set(nuevas)
    retenidas = set() if incluir_seguidas else sobran & set(seguidas)
    borrar = sorted(sobran - retenidas)
    if len(borrar) > max_borrar:
        raise ValueError(f'se borrarían {len(borrar)} fichas (máximo {max_borrar}): revisa el volcado o sube --max-borrar')
    return borrar, sorted(retenidas)


def leer(con, sql, params=None, limite='30s'):
    """Lectura en transacción de solo lectura (pooler en modo transacción: nada de SET de sesión)."""
    with con.cursor() as cur:
        # psycopg2 ya ha abierto la transacción: se marca de solo lectura con SET TRANSACTION.
        cur.execute(f"SET TRANSACTION READ ONLY; SET LOCAL statement_timeout = '{limite}'")
        cur.execute(sql, params)
        r = cur.fetchall()
    con.rollback()
    return r


def escribir(con, fn, limite='60s'):
    with con.cursor() as cur:
        cur.execute(f"SET LOCAL statement_timeout = '{limite}'; SET LOCAL lock_timeout = '10s'")
        r = fn(cur)
    con.commit()
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--volcado', required=True, help='JSON de cargar --fuente cataluna --inicial --seco --volcar')
    ap.add_argument('--plan', required=True, help='JSON donde se guarda la lista de ids a borrar y retenidas')
    ap.add_argument('--aplicar', action='store_true', help='borra de verdad (sin esto, solo calcula el plan)')
    ap.add_argument('--incluir-seguidas', action='store_true', help='borra también las que siguen o desbloquearon usuarios')
    ap.add_argument('--min-volcado', type=int, default=3000)
    ap.add_argument('--max-borrar', type=int, default=600)
    a = ap.parse_args()

    nuevas = ids_volcado(a.volcado)
    con = psycopg2.connect(db_url())
    # Índice parcial radar_licencia_externa (id) WHERE licencia_id IS NULL: lectura solo del índice.
    existentes = {r[0] for r in leer(con, "SELECT id FROM homes.radar_licencia WHERE licencia_id IS NULL")}
    candidatas = sorted(i for i in existentes if i.startswith('cat-') and i not in nuevas)
    seguidas = set()
    if candidatas:
        seguidas = {r[0] for r in leer(con, """
            SELECT proyecto_id FROM homes.radar_seguimiento WHERE proyecto_id = ANY (%s)
            UNION SELECT proyecto_id FROM homes.radar_ficha_desbloqueo WHERE proyecto_id = ANY (%s)""", (candidatas, candidatas))}
    try:
        borrar, retenidas = plan(existentes, nuevas, seguidas, a.min_volcado, a.max_borrar, a.incluir_seguidas)
    except ValueError as e:
        raise SystemExit(f'ABORTADO: {e}')
    eventos = leer(con, "SELECT count(*) FROM homes.radar_evento WHERE proyecto_id = ANY (%s)", (borrar,))[0][0] if borrar else 0
    json.dump({'borrar': borrar, 'retenidas_por_usuarios': retenidas, 'eventos_que_se_conservan': eventos},
              open(a.plan, 'w'), ensure_ascii=False, indent=1)
    print(f'cat- en la base {sum(1 for i in existentes if i.startswith("cat-"))}, en el volcado {len(nuevas)}; '
          f'a borrar {len(borrar)}, retenidas por usuarios {len(retenidas)}, eventos que se conservan {eventos}. Plan en {a.plan}')
    if not a.aplicar or not borrar:
        print('Sin --aplicar: no se ha escrito nada.')
        return
    hechos = 0
    for i in range(0, len(borrar), LOTE):
        lote = borrar[i:i + LOTE]

        def borrar_lote(cur, lote=lote):
            cur.execute("DELETE FROM homes.radar_licencia WHERE id = ANY (%s) AND licencia_id IS NULL", (lote,))
            n = cur.rowcount
            cur.execute("DELETE FROM homes.radar_etiqueta WHERE id = ANY (%s)", (lote,))
            cur.execute("DELETE FROM homes.radar_estado WHERE proyecto_id = ANY (%s)", (lote,))
            cur.execute("DELETE FROM homes.radar_cola WHERE proyecto_id = ANY (%s)", (lote,))
            return n
        hechos += escribir(con, borrar_lote)
        print(f'  borradas {hechos}/{len(borrar)}', flush=True)
    r = escribir(con, lambda cur: (cur.execute("SELECT homes.radar_indice_sincronizar('{}'::text[], ARRAY['licencia'])"),
                                   cur.fetchone()[0])[1], '10min')
    print(f'índice sincronizado: {json.dumps(r)}')
    con.close()


if __name__ == '__main__':
    sys.exit(main())
