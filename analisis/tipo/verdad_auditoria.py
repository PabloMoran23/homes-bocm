"""Verdad manual de la auditoría del 5-dic-2026, traducida a la lista de tipos.

Fuentes (en /home/pablo/homes/auditoria-radar-2026-12-05):
  * muestra_clasificada.csv: 300 fichas; «operacion» y «generico» → urbanística (planeamiento,
    anuncio) u obra (licencia); «fuera_dominio» → tipo puesto a mano abajo, leyendo la nota.
  * verificacion/resultado_lote*.jsonl: 58 fichas contrastadas con la fuente oficial;
    veredicto «no_es_operacion» → tipo a mano abajo.
  * referencia ciega de la sesión etapa (es_operacion=false) → tipo a mano abajo.

    python3 verdad_auditoria.py fichas.jsonl.gz      (imprime acierto y fallos de reglas.py)
"""
import csv
import glob
import gzip
import json
import os
import sys

from reglas import clasificar, provisional

AUD = '/home/pablo/homes/auditoria-radar-2026-12-05'
REF_ETAPA = '/home/pablo/homes/wt-etapa-sql/analisis/etapa/referencia_ciega_2026-12-05.jsonl'

# id → tipo, para lo que la auditoría marcó como «no es operación urbanística».
A_MANO = {
    # muestra_clasificada.csv (fuera_dominio)
    'ronda-proy-d995dbd39dbf4b': 'patrimonio',       # concesión de quiosco
    'el-ejido-proy-62b1165a9a2cc7': 'actividad',      # calificación ambiental heladería
    'granada-proy-ca10533704c064': 'otro',            # suplementos de crédito
    'camarma-de-esteruelas-proy-98dcae49ddd4d9': 'otro',  # composición Junta de Gobierno
    'lepe-proy-e8db94ae255930': 'normativa',          # ordenanza de tarifas de agua (prestación patrimonial)
    'cabanillas-de-la-sierra-proy-991672dd5d2a0a': 'obra',  # asfaltado de calle
    'llanera-proy-28859f86fabad3': 'obra',            # reparación depósito de agua
    'gijon-y-lugones-siero-proy-0a332f57a47257': 'obra',  # área de autocaravanas (obra pública)
    'benicasim-proy-c6587d4f2d5c5c': 'actividad',     # línea eléctrica de media tensión
    'dozon-proy-ab56321d24fa08': 'normativa',         # Plan Básico Autonómico de Galicia
    'valencia-proy-d4583d9e1c708d': 'urbanistica',    # modificación normativa del PG sin ámbito: sigue siendo urbanística
    'anu-gestiona-5a9ab67c391f89df5448': 'normativa',  # acuerdo de aplicación de decreto-ley de vivienda
    'bocm:bocm-2025-10-21-48-decad272c1f170b0': 'actividad',  # licencia de actividad depósito de coches
    'cat-9529409DF2892H': 'obra',                     # cédulas (licencia; sigue siendo obra)
    # Re-etiquetado por la taxonomía: la muestra solo decía «operación/genérico», no el tipo.
    'guijuelo-proy-25066d1a185f18': 'patrimonio', 'anu-gestiona-5f693b7bf83a46d80308': 'patrimonio',  # enajenación finca
    'anu-gestiona-de929f4b078fa654ea59': 'patrimonio', 'anu-gestiona-69b86ac2db909df9fa7b': 'patrimonio',  # enajenación parcelas / vivienda
    'navas-del-rey-proy-369cb83980c136': 'actividad',  # licencia de actividad de residencia
    'lpgc-proy-b558ad9ab94add': 'actividad', 'arcos-de-la-frontera-proy-9c0e5cc41d3a3b': 'actividad',  # planta de hidrógeno
    'anu-gestiona-e75a6fc572feaacd1052': 'otro',       # decreto genérico con códigos
    'anu-gestiona-3d988b4a353fc94b3825': 'otro',       # decreto de declaración de urgencia, opaco
    'lalfas-proy-ad20b03deeb3f6': 'otro',              # campaña municipal
    'benicasim-proy-c6587d4f2d5c5c': 'actividad',      # línea eléctrica (concesión en vía pecuaria)
    # Referencia ciega de la sesión etapa (es_operacion=false)
    'carmona-proy-5df102cdf4b234': 'urbanistica',      # ordenanza general de licencias urbanísticas
    'malaga-proy-c0a5f54c5d114f': 'otro',              # ficha de procedimiento
    'el-ejido-proy-39700d452c7759': 'actividad',       # calificación ambiental de taller
    'el-escorial-proy-d76c39d16a433b': 'otro',         # tráfico
    'espinosa-proy-b31586952eddc0': 'otro',            # presentación de un libro
}
# Títulos de muestra_clasificada fuera_dominio sin id en A_MANO: se resuelven por la nota.
NOTA = [
    ('licitaci', 'obra'), ('obra', 'obra'), ('asfalt', 'obra'), ('depósito', 'obra'), ('tubería', 'obra'),
    ('depuradora', 'obra'), ('pabellón', 'obra'), ('vial', 'obra'), ('autocaravanas', 'obra'), ('rehabilitación', 'obra'),
    ('protección civil', 'otro'), ('campaña', 'otro'), ('cultural', 'otro'),
    ('quiosco', 'patrimonio'), ('vía pecuaria', 'patrimonio'),
    ('calificación ambiental', 'actividad'), ('actividad', 'actividad'), ('eléctrica', 'actividad'),
    ('créditos', 'otro'), ('crédito', 'otro'), ('junta de gobierno', 'otro'), ('empleo', 'otro'), ('suministro', 'otro'),
    
    ('ordenanza', 'normativa'),
]


def tipo_por_nota(nota):
    n = nota.lower()
    for k, t in NOTA:
        if k in n:
            return t
    return None


def cargar_verdad():
    v = {}
    for r in csv.DictReader(open(f'{AUD}/muestra_clasificada.csv')):
        if r['clase'] in ('operacion', 'generico'):
            v[r['id']] = (A_MANO.get(r['id']) or ('obra' if r['fuente'] == 'licencia' else 'urbanistica'), 'muestra')
        else:
            v[r['id']] = (A_MANO.get(r['id']) or tipo_por_nota(r['nota']), 'muestra:' + r['nota'])
    for f in glob.glob(f'{AUD}/verificacion/resultado_lote*.jsonl'):
        for l in open(f):
            r = json.loads(l)
            if r['veredicto'] == 'no_es_operacion':
                v[r['id']] = (A_MANO[r['id']], 'verificacion')
            elif r['id'] not in v:
                v[r['id']] = A_MANO.get(r['id']) and (A_MANO[r['id']], 'verificacion') or ('obra' if r['fuente'] == 'licencia' else 'urbanistica', 'verificacion')
    if os.path.exists(REF_ETAPA):
        for l in open(REF_ETAPA):
            r = json.loads(l)
            if r['id'] not in v:
                v[r['id']] = (A_MANO.get(r['id'], 'urbanistica' if r.get('es_operacion') else None), 'ref_etapa')
    return v


if __name__ == '__main__':
    fichas = {}
    with gzip.open(sys.argv[1], 'rt') as fh:
        for l in fh:
            f = json.loads(l)
            fichas[f['id']] = f
    verdad = cargar_verdad()
    ok = dud = mal = sin = 0
    for i, (t, origen) in sorted(verdad.items()):
        f = fichas.get(i)
        if f is None or t is None:
            sin += 1
            if t is None:
                print('SIN TIPO', i, origen)
            continue
        p, motivo = clasificar(f)
        if p is None:
            dud += 1
            pv = provisional(f['fuente'], f.get('clase'), f.get('es_urbanismo'), f.get('etiquetas'))
            print(f'DUDOSO  verdad={t:11} provisional={pv:11} {f["titulo"][:100]}')
        elif p == t:
            ok += 1
        else:
            mal += 1
            print(f'FALLO   verdad={t:11} regla={p:11} [{motivo[:40]}] {f["titulo"][:100]}')
    n = ok + mal + dud
    print(f'\n{n} fichas con verdad: {ok} bien, {mal} mal, {dud} dudosas (sin ficha/tipo: {sin}); '
          f'precisión de lo decidido {ok / max(ok + mal, 1):.1%}, cobertura {(ok + mal) / max(n, 1):.1%}')
