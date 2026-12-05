"""Junta en un solo fichero las entradas del clasificador de tipo para todas las fichas.

Lee la copia local de la auditoría (no toca prod):
    python3 analisis/tipo/cargar_local.py /home/pablo/homes/auditoria-radar-2026-12-05/datos fichas.jsonl.gz

Cada línea: id, fuente, clase, es_urbanismo, principal, operacion, instrumento, titulo,
hito, categoria (anuncios), objeto (bloque «programa» de la investigación), etiquetas.
Son los mismos campos que usa homes.radar_tipificar en SQL (salvo el resumen de la
investigación, que no está en la copia local).
"""
import gzip
import json
import sys

import pandas as pd

datos, salida = sys.argv[1], sys.argv[2]


def leer(nombre, **kw):
    return pd.read_csv(f'{datos}/{nombre}.csv.gz', low_memory=False, **kw)


ind = leer('radar_indice')[['id', 'fuente', 'operacion', 'etiquetas', 'etapa']]
plan = leer('radar_ficha_plan')[['id', 'titulo', 'clase', 'instrumento', 'hito', 'inv_id', 'es_urbanismo', 'principal']]
anu = leer('radar_anuncio')[['id', 'titulo', 'clase', 'instrumento', 'hito', 'categoria', 'resumen']]
lic = leer('radar_licencia')[['id', 'titulo', 'clase', 'instrumento', 'hito']]

extra = leer('proyecto_dato_extra', usecols=['investigacion_id', 'bloque', 'etiqueta', 'valor', 'publicable', 'id'])
extra = extra[(extra.publicable.astype(str).str.lower().isin(['t', 'true'])) & (
    (extra.bloque == 'programa') | extra.etiqueta.fillna('').str.lower().str.match(r'^(objeto|actividad|contenido)'))]
objeto = extra.sort_values('id').groupby('investigacion_id').valor.apply(lambda s: ' '.join(map(str, s))[:1500])

plan['objeto'] = plan.inv_id.map(objeto)
plan['fuente'] = 'planeamiento'
anu['fuente'] = 'anuncio'
lic['fuente'] = 'licencia'
todo = pd.concat([plan, anu, lic], ignore_index=True)
todo = todo.merge(ind[['id', 'operacion', 'etiquetas', 'etapa']], on='id', how='left')


def b(v):
    if pd.isna(v):
        return None
    return str(v).lower() in ('t', 'true', '1')


n = 0
with gzip.open(salida, 'wt') as out:
    for r in todo.itertuples(index=False):
        d = {k: (None if (not isinstance(v, (list, dict)) and pd.isna(v)) else v) for k, v in r._asdict().items()}
        for k in ('es_urbanismo', 'principal', 'operacion'):
            d[k] = b(d[k])
        d['etiquetas'] = [t for t in (d['etiquetas'] or '').strip('{}').split(',') if t]
        d.pop('inv_id', None)
        out.write(json.dumps(d, ensure_ascii=False) + '\n')
        n += 1
print(n, 'fichas')
