"""Tests de la migración 20261209060000_radar_tipo_registro.sql en un Postgres desechable.

    python3 analisis/tipo/test_tipo_sql.py [fichas.jsonl.gz]

Necesita DATABASE_URL o el paquete pgserver (crea uno temporal). Crea un esquema homes mínimo,
carga la migración y comprueba:
  1. homes.radar_tipo_de da lo mismo que reglas.py (casos fijos y, si se pasa, todas las fichas locales);
  2. radar_tipificar respeta lo decidido por el LLM mientras no cambie el título;
  3. radar_indice_sincronizar guarda tipo/expediente/operacion y vacía etapa e instrumento donde no aplican;
  4. radar_buscar: sin «tipos» como antes; con «tipos» filtra; la tarjeta lleva el tipo.
"""
import gzip
import json
import os
import sys
import tempfile
from pathlib import Path

import psycopg2

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import reglas  # noqa: E402

MIG = (AQUI / '../../supabase/migrations/20261209060000_radar_tipo_registro.sql').read_text()
MIG2 = (AQUI / '../../supabase/migrations/20261209070000_radar_avisos_por_tipo.sql').read_text()

STUB = r"""
DROP SCHEMA IF EXISTS homes CASCADE; CREATE SCHEMA homes;
DO $$ BEGIN CREATE ROLE anon; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE authenticated; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE service_role; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
CREATE FUNCTION homes.radar_norm(p text) RETURNS text LANGUAGE sql IMMUTABLE AS
  $f$ SELECT regexp_replace(translate(lower(COALESCE(p, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc.'), '\s+', ' ', 'g'); $f$;
CREATE FUNCTION homes.radar_plano(p text) RETURNS text LANGUAGE sql IMMUTABLE AS $f$ SELECT homes.radar_norm(p) $f$;
CREATE FUNCTION homes.radar_fecha(p text) RETURNS date LANGUAGE sql IMMUTABLE AS $f$ SELECT CASE WHEN p ~ '^\d{4}-\d{2}-\d{2}' THEN left(p, 10)::date END $f$;
CREATE FUNCTION homes.haversine_m(a double precision, b double precision, c double precision, d double precision) RETURNS double precision LANGUAGE sql AS $f$ SELECT 0::double precision $f$;
CREATE FUNCTION homes.radar_etiquetas_de(text, text, text, text[], double precision, boolean, text, text, text, text[]) RETURNS text[] LANGUAGE sql AS $f$ SELECT '{}'::text[] $f$;
CREATE FUNCTION homes.radar_distrito_de(text, text, double precision, double precision, boolean) RETURNS text LANGUAGE sql AS $f$ SELECT NULL::text $f$;
CREATE FUNCTION homes.radar_eventos(text[]) RETURNS integer LANGUAGE sql AS $f$ SELECT 0 $f$;
CREATE FUNCTION homes.radar_cache_opciones() RETURNS void LANGUAGE sql AS $f$ SELECT $f$;
CREATE TABLE homes.radar_cache (clave text PRIMARY KEY, datos jsonb);
CREATE TABLE homes.proyecto_investigacion (id bigint PRIMARY KEY, resumen text);
CREATE TABLE homes.proyecto_dato_extra (id bigserial PRIMARY KEY, investigacion_id bigint, bloque text, clave text, etiqueta text, valor text, publicable boolean DEFAULT true);
CREATE TABLE homes.radar_ficha_plan (id text PRIMARY KEY, titulo text, clase text, instrumento text, inv_id bigint, es_urbanismo boolean,
  usos text[], viviendas double precision);
CREATE TABLE homes.radar_anuncio (id text PRIMARY KEY, titulo text, clase text, categoria text, instrumento text, usos text[], viviendas double precision,
  buscar text, generado_at timestamptz DEFAULT now());
CREATE TABLE homes.radar_licencia (id text PRIMARY KEY, titulo text, usos text[], viviendas double precision, distrito text);
CREATE TABLE homes.radar_etiqueta (id text PRIMARY KEY, etiquetas text[] NOT NULL DEFAULT '{}', actualizado_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE homes.radar_estado (proyecto_id text PRIMARY KEY, reglas integer NOT NULL, etapa text NOT NULL, hito text, hito_fecha date,
  viviendas double precision, superficie_m2 double precision, tiene_promotor boolean NOT NULL, visto_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE homes.radar_evento (id bigserial PRIMARY KEY, proyecto_id text NOT NULL, tipo text NOT NULL, detalle jsonb NOT NULL DEFAULT '{}',
  hecho_fecha date, detectado_at timestamptz NOT NULL DEFAULT now(), notificable boolean NOT NULL);
CREATE FUNCTION homes.radar_etapa_orden(p text) RETURNS integer LANGUAGE sql IMMUTABLE AS
  $f$ SELECT array_position(ARRAY['En tramitación', 'Aprobado', 'Gestión', 'Urbanización', 'Edificación'], p) $f$;
CREATE TABLE homes.radar_ficha (id text PRIMARY KEY, fuente text, es_urbanismo boolean, clase text, principal boolean, titulo text, reglas integer DEFAULT 1, hito text,
  municipio text, municipio_slug text, provincia text, lat double precision, lng double precision, ubicacion_exacta boolean,
  etapa text, instrumento text, usos text[], viviendas double precision, superficie_m2 double precision, edificabilidad_m2 double precision,
  tiene_promotor boolean, hito_fecha date, completitud integer, buscar text);
CREATE FUNCTION homes.radar_tarjeta(rf homes.radar_ficha) RETURNS jsonb LANGUAGE sql AS
  $f$ SELECT jsonb_build_object('id', rf.id, 'titulo', rf.titulo, 'etapa', rf.etapa, 'instrumento', rf.instrumento) $f$;
CREATE TABLE homes.radar_indice (id text PRIMARY KEY, fuente text NOT NULL, operacion boolean NOT NULL, titulo text, municipio text,
  municipio_slug text, provincia text, lat double precision, lng double precision, ubicacion_exacta boolean NOT NULL DEFAULT false,
  etapa text, instrumento text, usos text[] NOT NULL DEFAULT '{}', viviendas double precision, sup_max double precision,
  tiene_promotor boolean NOT NULL DEFAULT false, hito_fecha date, completitud integer NOT NULL DEFAULT 0, buscar text NOT NULL DEFAULT '',
  etiquetas text[] NOT NULL DEFAULT '{}', distrito text);
"""

CASOS = [  # (fuente, clase, instrumento, titulo, objeto, tipo esperado)
    ('planeamiento', 'operacion', None, 'Aprobación inicial de cinco suplementos de crédito del Ayuntamiento de Granada', None, 'otro'),
    ('planeamiento', 'operacion', None, 'Información pública del pliego de concesión administrativa de uso privativo del quiosco en la urbanización ARI-UE30', None, 'patrimonio'),
    ('planeamiento', 'operacion', 'Plan general', 'Ordenanza reguladora de la prestación patrimonial de carácter público no tributaria por los servicios de distribución de aguas', None, 'normativa'),
    ('planeamiento', 'operacion', None, 'Anuncio BOCM: modificación de la composición de la Junta de Gobierno Local (exp. 1835/2023)', None, 'otro'),
    ('planeamiento', 'operacion', None, 'Expediente 1565/2025 de calificación ambiental para elaboración de helados en calle Alambre, 34', None, 'actividad'),
    ('planeamiento', 'operacion', None, 'Asfaltado y urbanización de la calle Fresno de Cabanillas de la Sierra', None, 'obra'),
    ('planeamiento', 'operacion', None, 'Proyecto de Urbanización del APE.06.08/M Subestación El Pilar', None, 'urbanistica'),
    ('planeamiento', 'operacion', 'Estudio de detalle', 'Estudio de Detalle para la colocación de Ascensor C/ Guridi 2. Aprobación Definitiva.', None, 'urbanistica'),
    ('planeamiento', 'registro', None, 'Ámbito planeamiento SITMURCIA — SGItr. ECOPARQUE.', None, 'urbanistica'),
    ('planeamiento', 'operacion', None, 'Proyecto #megustalalfas', None, None),
    ('anuncio', 'enajenacion_patrimonio', None, 'Venta de parcela', None, 'patrimonio'),
    ('licencia', 'licencia', None, 'Obra nueva · Calle Mayor 1', None, 'obra'),
]


def conectar():
    if os.environ.get('DATABASE_URL'):
        return psycopg2.connect(os.environ['DATABASE_URL'])
    import pgserver
    srv = pgserver.get_server(tempfile.mkdtemp(), cleanup_mode='delete')
    return psycopg2.connect(srv.get_uri())


def main():
    c = conectar()
    c.autocommit = True
    cur = c.cursor()
    cur.execute(STUB)
    cur.execute(MIG)
    fallos = 0

    def tipo_sql(f, cl, ins, tit, obj, es=True):
        cur.execute('SELECT homes.radar_tipo_de(%s, %s, NULL, %s, %s, %s, %s)', (f, cl, ins, tit, obj, es))
        return cur.fetchone()[0]

    for f, cl, ins, tit, obj, esperado in CASOS:
        r = tipo_sql(f, cl, ins, tit, obj)
        py = reglas.tipo_de(f, cl, None, ins, tit, obj, True)
        if r[0] != esperado or r[0] != py[0]:
            fallos += 1
            print('FALLO caso', tit[:60], 'sql', r, 'py', py, 'esperado', esperado)
    print('casos fijos:', len(CASOS) - fallos, '/', len(CASOS))

    # 1. Paridad Python/SQL en todas las fichas locales.
    if len(sys.argv) > 1:
        filas = [json.loads(l) for l in gzip.open(sys.argv[1], 'rt')]
        cur.execute('CREATE TEMP TABLE f (id text, fuente text, clase text, instrumento text, titulo text, objeto text, es boolean)')
        from psycopg2.extras import execute_values
        execute_values(cur, 'INSERT INTO f VALUES %s', [(x['id'], x['fuente'], x['clase'], x['instrumento'], x['titulo'], x['objeto'], x['es_urbanismo']) for x in filas], page_size=5000)
        cur.execute('SELECT id, (homes.radar_tipo_de(fuente, clase, NULL, instrumento, titulo, objeto, es))[1] FROM f')
        sql = dict(cur.fetchall())
        dif = [(x['id'], sql[x['id']], reglas.clasificar(x)[0], x['titulo']) for x in filas if sql[x['id']] != reglas.clasificar(x)[0]]
        print(f'paridad Python/SQL: {len(filas) - len(dif)} / {len(filas)}')
        for d in dif[:15]:
            print('  DIF', d)
        fallos += bool(dif)

    # 2-4. Flujo: etiquetar → tipificar → sincronizar → buscar.
    cur.execute("""
      INSERT INTO homes.radar_ficha_plan (id, titulo, clase, instrumento, es_urbanismo) VALUES
        ('p1', 'Modificación puntual del PGOU en la UE-3', 'operacion', 'Plan general', true),
        ('p2', 'Aprobación inicial de suplementos de crédito', 'operacion', 'Plan general', true),
        ('p3', 'Proyecto #megustalalfas', 'operacion', NULL, true),
        ('p4', 'Concesión de uso privativo del quiosco del parque', 'operacion', NULL, false);
      INSERT INTO homes.radar_licencia (id, titulo) VALUES ('l1', 'Obra nueva · Calle Mayor 1');
      INSERT INTO homes.radar_ficha (id, fuente, es_urbanismo, clase, principal, titulo, etapa, instrumento, hito_fecha, completitud)
      SELECT id, 'planeamiento', es_urbanismo, clase, true, titulo, 'Aprobado', instrumento, current_date, 1 FROM homes.radar_ficha_plan
      UNION ALL SELECT 'l1', 'licencia', true, 'operacion', true, 'Obra nueva · Calle Mayor 1', 'Edificación', 'Licencia', current_date, 1;
      -- El LLM decidió p3 en local.
      INSERT INTO homes.radar_tipo (id, tipo, origen, huella) VALUES ('p3', 'otro', 'llm', md5('Proyecto #megustalalfas'));
    """)
    cur.execute("SELECT homes.radar_etiquetar(ARRAY['p1','p2','p3','p4','l1'])")
    cur.execute("SELECT id, tipo, origen FROM homes.radar_tipo ORDER BY id")
    tipos = {i: (t, o) for i, t, o in cur.fetchall()}
    esperado = {'l1': ('obra', 'regla'), 'p1': ('urbanistica', 'regla'), 'p2': ('otro', 'regla'), 'p3': ('otro', 'llm'), 'p4': ('patrimonio', 'regla')}
    print('tipificar:', 'ok' if tipos == esperado else f'FALLO {tipos}')
    fallos += tipos != esperado
    # Cambia el título de p3: deja de valer la decisión del LLM.
    cur.execute("UPDATE homes.radar_ficha_plan SET titulo = 'Plan parcial del sector 5' WHERE id = 'p3'; SELECT homes.radar_tipificar(ARRAY['p3'])")
    cur.execute("SELECT tipo, origen FROM homes.radar_tipo WHERE id = 'p3'")
    r = cur.fetchone()
    print('título cambiado:', 'ok' if r == ('urbanistica', 'regla') else f'FALLO {r}')
    fallos += r != ('urbanistica', 'regla')
    cur.execute("UPDATE homes.radar_ficha_plan SET titulo = 'Proyecto #megustalalfas' WHERE id = 'p3'; SELECT homes.radar_tipificar(ARRAY['p3'])")
    cur.execute("SELECT tipo, origen FROM homes.radar_tipo WHERE id = 'p3'")
    r = cur.fetchone()
    print('dudoso sin LLM → provisional:', 'ok' if r == ('urbanistica', 'provisional') else f'FALLO {r}')
    fallos += r != ('urbanistica', 'provisional')
    # La siguiente carga del LLM lo vuelve a decidir.
    cur.execute("UPDATE homes.radar_tipo SET tipo = 'otro', origen = 'llm' WHERE id = 'p3'")

    cur.execute("SELECT homes.radar_indice_sincronizar(ARRAY['p1','p2','p3','p4'], ARRAY['licencia'])")
    cur.execute("SELECT id, tipo, expediente, operacion, etapa, instrumento FROM homes.radar_indice ORDER BY id")
    ind = {r[0]: r[1:] for r in cur.fetchall()}
    esperado = {
        'l1': ('obra', True, True, 'Edificación', 'Licencia'),
        'p1': ('urbanistica', True, True, 'Aprobado', 'Plan general'),
        'p2': ('otro', True, False, None, None),
        'p3': ('otro', True, False, None, None),          # provisional/LLM: otro
        'p4': ('patrimonio', True, False, None, None),
    }
    print('índice:', 'ok' if ind == esperado else f'FALLO {ind}')
    fallos += ind != esperado

    def buscar(p):
        cur.execute('SELECT homes.radar_buscar(%s::jsonb)', (json.dumps(p),))
        return cur.fetchone()[0]

    b = buscar({'alcance': 'todas'})
    ids = sorted(x['id'] for x in b['filas'])
    print('buscar sin tipos:', 'ok' if ids == ['l1', 'p1'] else f'FALLO {ids}')
    fallos += ids != ['l1', 'p1']
    b = buscar({'alcance': 'todas', 'tipos': ['otro', 'patrimonio', 'inventado']})
    ids = sorted(x['id'] for x in b['filas'])
    ok = ids == ['p2', 'p3', 'p4'] and all(x['etapa'] is None and x['tipo'] for x in b['filas']) and b['etapas'] == {}
    print('buscar con tipos:', 'ok' if ok else f'FALLO {ids} {b}')
    fallos += not ok
    b = buscar({'alcance': 'todas', 'tipos': ['urbanistica'], 'soloIds': True})
    print('avisos (soloIds) con tipos:', 'ok' if b['ids'] == ['p1'] else f'FALLO {b}')
    fallos += b['ids'] != ['p1']
    # Avisos: los ids son las fichas con eventos; con soloIds manda la búsqueda guardada (tipos u operación).
    b = buscar({'alcance': 'todas', 'ids': ['p1', 'p2', 'p4'], 'soloIds': True})
    ok = sorted(b['ids']) == ['p1']
    b = buscar({'alcance': 'todas', 'ids': ['p1', 'p2', 'p4'], 'soloIds': True, 'tipos': ['patrimonio']})
    ok = ok and b['ids'] == ['p4']
    print('avisos con ids filtran por tipo:', 'ok' if ok else f'FALLO {b}')
    fallos += not ok
    b = buscar({'alcance': 'todas', 'ids': ['p1', 'p2', 'p4']})
    ids = sorted(x['id'] for x in b['filas'])
    print('cartera con ids sin filtrar:', 'ok' if ids == ['p1', 'p2', 'p4'] else f'FALLO {ids}')
    fallos += ids != ['p1', 'p2', 'p4']

    # 5. Avisos de todos los tipos: siembra sin eventos y, después, eventos también sin es_urbanismo.
    cur.execute("INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, tiene_promotor) SELECT id, 1, etapa, false FROM homes.radar_ficha WHERE es_urbanismo")
    cur.execute("UPDATE homes.radar_ficha SET tiene_promotor = false WHERE tiene_promotor IS NULL")
    cur.execute(MIG2)
    cur.execute("SELECT count(*) FROM homes.radar_evento")
    n0 = cur.fetchone()[0]
    cur.execute("SELECT proyecto_id FROM homes.radar_estado ORDER BY 1")
    est = [r[0] for r in cur.fetchall()]
    ok = n0 == 0 and est == ['l1', 'p1', 'p2', 'p3', 'p4']
    print('siembra sin avisos:', 'ok' if ok else f'FALLO {n0} {est}')
    fallos += not ok
    cur.execute("""INSERT INTO homes.radar_ficha (id, fuente, es_urbanismo, clase, principal, titulo, etapa, hito_fecha, completitud, tiene_promotor)
      VALUES ('p5', 'planeamiento', false, 'operacion', true, 'Venta de parcela municipal', 'Otros trámites', current_date, 1, false)""")
    cur.execute("UPDATE homes.radar_ficha SET hito_fecha = current_date + 1 WHERE id = 'p4'")
    cur.execute("SELECT homes.radar_eventos(ARRAY['p4', 'p5'])")
    cur.execute("SELECT proyecto_id, tipo FROM homes.radar_evento ORDER BY 1")
    ev = cur.fetchall()
    ok = ev == [('p4', 'nuevo_hito'), ('p5', 'nueva_operacion')]
    print('eventos sin es_urbanismo:', 'ok' if ok else f'FALLO {ev}')
    fallos += not ok
    print('FALLOS:', fallos)
    sys.exit(1 if fallos else 0)


if __name__ == '__main__':
    main()
