"""Genera supabase/migrations/20261127090000_radar_etiquetas.sql a partir de las
reglas (reglas.py) y de las funciones vigentes del radar."""
import os, subprocess

AQUI = os.path.dirname(os.path.abspath(__file__))
MIG = os.path.join(AQUI, '..', '..', 'supabase', 'migrations')

src = open(os.path.join(MIG, '20261126190000_radar_indice.sql')).read().split('\n')
buscar = '\n'.join(src[123:225])
assert buscar.startswith('CREATE OR REPLACE FUNCTION homes.radar_buscar') and 'REVOKE ALL ON FUNCTION homes.radar_buscar' in buscar


def sub(texto, antes, despues):
    assert antes in texto, antes[:80]
    return texto.replace(antes, despues)


buscar = sub(buscar, "  IF COALESCE((p->>'conPromotor')::boolean, false) THEN", """  IF NULLIF(p->>'hace', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'hace:' || (p->>'hace')); END IF;
  IF NULLIF(p->>'vivienda', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'viv:' || (p->>'vivienda')); END IF;
  IF NULLIF(p->>'quien', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'quien:' || (p->>'quien')); END IF;
  IF NULLIF(p->>'senal', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'senal:' || (p->>'senal')); END IF;
  IF COALESCE((p->>'conPromotor')::boolean, false) THEN""")
buscar = sub(buscar, "i.viviendas, i.sup_max, i.completitud, i.tiene_promotor, i.hito_fecha\n",
             "i.viviendas, i.sup_max, i.completitud, i.tiene_promotor, i.hito_fecha, i.etiquetas\n")
buscar = sub(buscar, "SELECT i.id, row_number() OVER (ORDER BY %3$s) AS ord",
             "SELECT i.id, i.etiquetas, row_number() OVER (ORDER BY %3$s) AS ord")
buscar = sub(buscar, "jsonb_agg(homes.radar_tarjeta(rf) ORDER BY pg.ord)",
             "jsonb_agg(homes.radar_tarjeta(rf) || jsonb_build_object('etiquetas', to_jsonb(pg.etiquetas)) ORDER BY pg.ord)")

reglas = subprocess.run(['python3', os.path.join(AQUI, 'reglas.py'), '--sql'], capture_output=True, text=True, check=True).stdout

inc = open(os.path.join(MIG, '20261126210000_radar_incremental.sql')).read()
a = inc.index('CREATE OR REPLACE FUNCTION homes.radar_indice_sincronizar(')
b = inc.index('REVOKE ALL ON FUNCTION homes.radar_indice_sincronizar(text[], text[])')
sinc = inc[a:b]
sinc = sub(sinc, "  SELECT f.id, f.fuente, (f.es_urbanismo AND f.clase = 'operacion' AND f.principal) IS TRUE AS operacion,",
           """  SELECT f.id, f.fuente,
    (f.es_urbanismo AND f.clase = 'operacion' AND f.principal AND NOT ('hace:no_urbanistico' = ANY (COALESCE(e.etiquetas, '{}')))) IS TRUE AS operacion,""")
sinc = sub(sinc, "left(COALESCE(f.buscar, ''), 600) AS buscar\n  FROM homes.radar_ficha f\n",
           "left(COALESCE(f.buscar, ''), 600) AS buscar,\n    COALESCE(e.etiquetas, '{}') AS etiquetas\n  FROM homes.radar_ficha f\n  LEFT JOIN homes.radar_etiqueta e ON e.id = f.id\n")
sinc = sub(sinc, "    buscar = EXCLUDED.buscar\n", "    buscar = EXCLUDED.buscar,\n    etiquetas = EXCLUDED.etiquetas\n")
sinc = sub(sinc, "i.completitud, i.buscar) IS DISTINCT FROM", "i.completitud, i.buscar, i.etiquetas) IS DISTINCT FROM")
sinc = sub(sinc, "EXCLUDED.completitud, EXCLUDED.buscar)\n", "EXCLUDED.completitud, EXCLUDED.buscar, EXCLUDED.etiquetas)\n")
c0 = sinc.index("    INSERT INTO homes.radar_cache")
c1 = sinc.index("  END IF;\n\n  RETURN")
cache = sinc[c0:c1]
sinc = sinc[:c0] + "    PERFORM homes.radar_cache_opciones();\n" + sinc[c1:]
cache = sub(cache, "      'instrumentos',", """      'etiquetas', COALESCE((SELECT jsonb_object_agg(t, jsonb_build_object('total', n, 'novedades', nov))
        FROM (SELECT t, count(*) n, count(*) FILTER (WHERE hito_fecha >= current_date - 365) nov
              FROM homes.radar_indice, unnest(etiquetas) t WHERE operacion GROUP BY t) x), '{}'::jsonb),
      'instrumentos',""")

PLANTILLA = open(os.path.join(AQUI, 'migracion.sql.tpl')).read()
mig = PLANTILLA.replace('{{REGLAS}}', reglas).replace('{{CACHE}}', cache).replace('{{SINC}}', sinc).replace('{{BUSCAR}}', buscar)
assert '{{' not in mig
open(os.path.join(MIG, '20261127090000_radar_etiquetas.sql'), 'w').write(mig)
print('ok', len(mig.split('\n')), 'líneas')
