"""Genera supabase/migrations/20261209060000_radar_tipo_registro.sql.

    python3 analisis/tipo/generar_migracion.py

Parte de las definiciones vigentes en main (copiadas de sus migraciones) y les aplica
cambios exactos; si una definición vigente cambia y el texto ya no casa, falla.
No toca homes.radar_plan_calcular (lo redefine la migración integrada de fecha-hito/etapa).
"""
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, '..', '..')
MIG = os.path.join(RAIZ, 'supabase', 'migrations')
sys.path.insert(0, AQUI)
import reglas  # noqa: E402

SALIDA = os.path.join(MIG, '20261209060000_radar_tipo_registro.sql')


def funcion(fichero, nombre):
    """Texto de CREATE OR REPLACE FUNCTION <nombre>(... hasta su cierre $tag$; (la última definición del fichero)."""
    s = open(os.path.join(MIG, fichero)).read()
    i = s.rindex(f'CREATE OR REPLACE FUNCTION {nombre}(')
    tag = re.search(r'AS (\$\w*\$)', s[i:]).group(1)
    j = s.index(tag, s.index(tag, i) + len(tag)) + len(tag)
    j = s.index(';', j) + 1
    return s[i:j]


def cambiar(texto, antes, despues):
    assert texto.count(antes) == 1, f'no casa una vez: {antes[:80]!r} ({texto.count(antes)})'
    return texto.replace(antes, despues)


CODIGOS = ', '.join(f"'{c}'" for c in reglas.CODIGOS)
INSTR = ' '.join(f"WHEN '{k}' THEN '{v}'" for k, v in reglas.INSTRUMENTO.items())

# ---------------------------------------------------------------- radar_etiquetar (+ tipo)
etiquetar = funcion('20261127090000_radar_etiquetas.sql', 'homes.radar_etiquetar')
etiquetar = cambiar(etiquetar, '  RETURN v_n;\nEND;', '  -- Tipo de registro de las mismas fichas (homes.radar_tipo).\n  PERFORM homes.radar_tipificar(p_ids);\n  RETURN v_n;\nEND;')

# ---------------------------------------------------------------- radar_indice_sincronizar
sinc = funcion('20261130160000_radar_zonas_distrito.sql', 'homes.radar_indice_sincronizar')
sinc = cambiar(sinc,
    "    (f.es_urbanismo AND f.clase = 'operacion' AND f.principal AND NOT ('hace:no_urbanistico' = ANY (COALESCE(e.etiquetas, '{}')))) IS TRUE AS operacion,",
    "    -- «Operación»: expediente vivo y principal cuyo tipo es urbanístico o licencia/obra (antes: es_urbanismo\n"
    "    -- y sin la etiqueta hace:no_urbanistico). El resto de tipos se ve filtrando por tipo.\n"
    "    (f.clase = 'operacion' AND f.principal AND tp.tipo IN ('urbanistica', 'obra')) IS TRUE AS operacion,")
sinc = cambiar(sinc,
    "    f.etapa, f.instrumento, COALESCE(f.usos, '{}') AS usos, f.viviendas,",
    "    -- Lo que no es operación urbanística ni licencia u obra no lleva etapa, ni un instrumento de otro tipo.\n"
    "    CASE WHEN tp.tipo IN ('urbanistica', 'obra') THEN f.etapa END AS etapa,\n"
    "    CASE WHEN homes.radar_tipo_instrumento(f.instrumento) IS NULL OR homes.radar_tipo_instrumento(f.instrumento) = tp.tipo THEN f.instrumento END AS instrumento,\n"
    "    COALESCE(f.usos, '{}') AS usos, f.viviendas,")
sinc = cambiar(sinc,
    "    homes.radar_distrito_de(f.municipio_slug, l.distrito, f.lat, f.lng, COALESCE(f.ubicacion_exacta, false)) AS distrito\n",
    "    homes.radar_distrito_de(f.municipio_slug, l.distrito, f.lat, f.lng, COALESCE(f.ubicacion_exacta, false)) AS distrito,\n"
    "    tp.tipo,\n"
    "    (f.clase = 'operacion' AND f.principal) IS TRUE AS expediente\n")
sinc = cambiar(sinc,
    "  LEFT JOIN homes.radar_licencia l ON f.fuente = 'licencia' AND l.id = f.id\n",
    "  LEFT JOIN homes.radar_licencia l ON f.fuente = 'licencia' AND l.id = f.id\n"
    "  CROSS JOIN LATERAL (SELECT COALESCE((SELECT t.tipo FROM homes.radar_tipo t WHERE t.id = f.id),\n"
    "    homes.radar_tipo_provisional(f.fuente, f.es_urbanismo, e.etiquetas)) AS tipo) tp\n")
sinc = cambiar(sinc, "    distrito = EXCLUDED.distrito\n",
               "    distrito = EXCLUDED.distrito,\n    tipo = EXCLUDED.tipo,\n    expediente = EXCLUDED.expediente\n")
sinc = cambiar(sinc, "i.etiquetas, i.distrito) IS DISTINCT FROM", "i.etiquetas, i.distrito, i.tipo, i.expediente) IS DISTINCT FROM")
sinc = cambiar(sinc, "EXCLUDED.etiquetas, EXCLUDED.distrito)\n", "EXCLUDED.etiquetas, EXCLUDED.distrito, EXCLUDED.tipo, EXCLUDED.expediente)\n")

# ---------------------------------------------------------------- radar_buscar (+ tipos)
buscar = funcion('20261208020000_radar_busqueda_unificada.sql', 'homes.radar_buscar')
buscar = cambiar(buscar, "  v_etapa text := NULLIF(p->>'etapa', '');\n",
    "  v_etapa text := NULLIF(p->>'etapa', '');\n"
    f"  v_tipos text[] := CASE WHEN jsonb_typeof(p->'tipos') = 'array' THEN NULLIF(ARRAY(SELECT DISTINCT x FROM jsonb_array_elements_text(p->'tipos') x WHERE x IN ({CODIGOS})), '{{}}') END;\n")
buscar = cambiar(buscar, """  IF v_ids IS NOT NULL THEN
    v_w := v_w || format('i.id = ANY (%L::text[])', v_ids);
  ELSE
    IF v_alcance <> 'archivo' THEN v_w := v_w || 'i.operacion'::text; END IF;
""", """  IF v_ids IS NOT NULL THEN
    v_w := v_w || format('i.id = ANY (%L::text[])', v_ids);
  END IF;
  -- Qué tipos entran. Con ids (cartera, fichas sueltas) no se filtra, salvo en los avisos (soloIds):
  -- ahí los ids son las fichas con eventos y la búsqueda guardada decide los tipos.
  -- Sin «tipos»: como siempre (operaciones urbanísticas y licencias u obras; el archivo, todo).
  -- Con «tipos»: expedientes de esos tipos (en el archivo, también registros y documentos).
  IF v_ids IS NULL OR COALESCE((p->>'soloIds')::boolean, false) THEN
    IF v_tipos IS NULL THEN
      IF v_alcance <> 'archivo' THEN v_w := v_w || 'i.operacion'::text; END IF;
    ELSE
      IF v_alcance <> 'archivo' THEN v_w := v_w || 'i.expediente'::text; END IF;
      v_w := v_w || format('i.tipo = ANY (%L::text[])', v_tipos);
    END IF;
  END IF;
  IF v_ids IS NULL THEN
""")
buscar = cambiar(buscar, "        i.viviendas, i.sup_max, i.completitud, i.tiene_promotor, i.hito_fecha, i.etiquetas, i.distrito\n",
                 "        i.viviendas, i.sup_max, i.completitud, i.tiene_promotor, i.hito_fecha, i.etiquetas, i.distrito, i.tipo, i.instrumento\n")
buscar = cambiar(buscar, "      SELECT i.id, i.etiquetas, i.distrito, row_number() OVER (ORDER BY %3$s) AS ord\n",
                 "      SELECT i.id, i.etiquetas, i.distrito, i.tipo, i.etapa, i.instrumento, row_number() OVER (ORDER BY %3$s) AS ord\n")
buscar = cambiar(buscar, "homes.radar_tarjeta(rf) || jsonb_build_object('etiquetas', to_jsonb(pg.etiquetas), 'distrito', pg.distrito)",
                 "homes.radar_tarjeta(rf) || jsonb_build_object('etiquetas', to_jsonb(pg.etiquetas), 'distrito', pg.distrito,\n"
                 "          'tipo', pg.tipo, 'etapa', pg.etapa, 'instrumento', pg.instrumento)")
buscar = cambiar(buscar, "(SELECT etapa, count(*) n FROM base GROUP BY etapa)", "(SELECT etapa, count(*) n FROM base WHERE etapa IS NOT NULL GROUP BY etapa)")
buscar = cambiar(buscar, "'etapa', m.etapa, 'exacta', m.ubicacion_exacta,", "'etapa', m.etapa, 'tipo', m.tipo, 'exacta', m.ubicacion_exacta,")

CABECERA = f"""-- Tipo de registro de cada ficha de Radar (auditoría del 5-dic-2026).
--
-- Una de cada cuatro fichas de planeamiento marcadas como «operación» no lo era (suplementos de
-- crédito, quioscos, la Junta de Gobierno, tarifas de agua...). No se oculta nada: cada ficha lleva
-- un tipo de una lista cerrada ({CODIGOS}) que el cliente ve y por el que filtra.
--
--   * homes.radar_tipo: tipo por ficha y origen (regla | provisional | llm | manual). Las filas
--     llm/manual (clasificación por lotes en local, analisis/tipo/) se respetan mientras no cambie
--     el título (huella = md5 del título).
--   * homes.radar_tipo_de: reglas deterministas generadas por analisis/tipo/reglas.py ({reglas.VERSION}).
--   * homes.radar_tipificar(ids): calcula el tipo de esas fichas; lo llama homes.radar_etiquetar,
--     así que entra en todos los refrescos sin redefinir radar_refrescar ni radar_plan_calcular.
--   * homes.radar_indice: columnas tipo y expediente. «operacion» pasa a ser expediente principal de
--     tipo urbanística u obra; etapa solo en urbanística y obra; instrumento vaciado si es de otro tipo.
--   * homes.radar_buscar: filtro «tipos» (lista) y el tipo en cada tarjeta y punto del mapa. Sin
--     «tipos», operaciones urbanísticas y licencias u obras, como antes. Con ids y soloIds (avisos)
--     también se aplican operación y tipos: cada búsqueda guardada decide de qué tipos avisa.
--     (Qué fichas generan eventos lo amplía 20261209070000.)
--
-- Carga inicial: analisis/tipo/subir.py (por tandas, fuera de :38-:50).
"""

TABLA = f"""
CREATE TABLE IF NOT EXISTS homes.radar_tipo (
  id text PRIMARY KEY,
  tipo text NOT NULL CHECK (tipo IN ({CODIGOS})),
  origen text NOT NULL CHECK (origen IN ('regla', 'provisional', 'llm', 'manual')),
  motivo text,
  version text,
  huella text,
  actualizado_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON homes.radar_tipo FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_tipo TO service_role;
CREATE INDEX IF NOT EXISTS radar_tipo_origen ON homes.radar_tipo (origen) WHERE origen = 'provisional';

ALTER TABLE homes.radar_indice ADD COLUMN IF NOT EXISTS tipo text;
ALTER TABLE homes.radar_indice ADD COLUMN IF NOT EXISTS expediente boolean NOT NULL DEFAULT false;

-- Tipo al que pertenece cada instrumento del extractor (NULL = neutro, p. ej. «Anuncio municipal»).
CREATE OR REPLACE FUNCTION homes.radar_tipo_instrumento(p text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $f$ SELECT CASE p {INSTR} END $f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_instrumento(text) FROM PUBLIC, anon, authenticated;
"""

TIPIFICAR = """
-- Tipo de unas fichas leyendo solo sus filas (por clave primaria / índice), como radar_etiquetar.
CREATE OR REPLACE FUNCTION homes.radar_tipificar(p_ids text[])
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_n integer;
BEGIN
  IF COALESCE(cardinality(p_ids), 0) = 0 THEN RETURN 0; END IF;
  WITH calc AS (
    SELECT p.id, 'planeamiento'::text AS fuente, p.titulo, p.es_urbanismo,
      homes.radar_tipo_de('planeamiento', p.clase, NULL, p.instrumento, p.titulo, d.objeto, p.es_urbanismo) AS r
    FROM homes.radar_ficha_plan p
    LEFT JOIN LATERAL (
      SELECT string_agg(x.valor, ' ' ORDER BY x.id) AS objeto
      FROM homes.proyecto_dato_extra x
      WHERE x.investigacion_id = p.inv_id AND x.publicable
        AND (x.bloque = 'programa' OR homes.radar_norm(x.etiqueta) ~ '^(objeto|actividad|contenido)')
    ) d ON true
    WHERE p.id = ANY (p_ids)
    UNION ALL
    SELECT a.id, 'anuncio', a.titulo, NULL,
      homes.radar_tipo_de('anuncio', a.clase, a.categoria, a.instrumento, a.titulo, NULL, NULL)
    FROM homes.radar_anuncio a WHERE a.id = ANY (p_ids)
    UNION ALL
    SELECT l.id, 'licencia', l.titulo, NULL, ARRAY['obra', 'fuente:licencia']
    FROM homes.radar_licencia l WHERE l.id = ANY (p_ids)
  ), w AS (
    INSERT INTO homes.radar_tipo AS t (id, tipo, origen, motivo, version, huella, actualizado_at)
    SELECT c.id, COALESCE(c.r[1], homes.radar_tipo_provisional(c.fuente, c.es_urbanismo, e.etiquetas)),
      CASE WHEN c.r[1] IS NULL THEN 'provisional' ELSE 'regla' END, c.r[2], homes.radar_tipo_version(),
      md5(COALESCE(c.titulo, '')), now()
    FROM calc c LEFT JOIN homes.radar_etiqueta e ON e.id = c.id
    ON CONFLICT (id) DO UPDATE SET tipo = EXCLUDED.tipo, origen = EXCLUDED.origen, motivo = EXCLUDED.motivo,
      version = EXCLUDED.version, huella = EXCLUDED.huella, actualizado_at = now()
    -- Lo decidido por el LLM o a mano se respeta mientras no cambie el título.
    WHERE (t.origen NOT IN ('llm', 'manual') OR t.huella IS DISTINCT FROM EXCLUDED.huella)
      AND (t.tipo, t.origen, t.motivo, t.version, t.huella) IS DISTINCT FROM
          (EXCLUDED.tipo, EXCLUDED.origen, EXCLUDED.motivo, EXCLUDED.version, EXCLUDED.huella)
    RETURNING 1
  )
  SELECT count(*) INTO v_n FROM w;
  RETURN v_n;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_tipificar(text[]) FROM PUBLIC, anon, authenticated;
"""

PIE = """
REVOKE ALL ON FUNCTION homes.radar_etiquetar(text[]) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION homes.radar_indice_sincronizar(text[], text[]) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION homes.radar_buscar(jsonb) FROM PUBLIC, anon, authenticated;

-- El índice de tipo se crea en la carga inicial (subir.py), por el pooler de sesión y CONCURRENTLY.
"""

out = '\n'.join([CABECERA, 'BEGIN;', TABLA, reglas.sql(), TIPIFICAR, etiquetar, '', sinc, '', buscar, PIE, 'COMMIT;', ''])
open(SALIDA, 'w').write(out)
print(SALIDA, len(out.splitlines()), 'líneas')


# ================================================================ 2.ª migración: avisos de todos los tipos
# radar_eventos generaba eventos solo para es_urbanismo. Con el tipo de registro, cada búsqueda guardada
# decide qué tipos avisan (radarMatchingIds aplica sus filtros), así que el evento debe existir para
# todo expediente principal. Antes hay que fijar radar_estado de los que no lo tenían, sin avisar
# (analisis/tipo/sembrar_estado.py por tandas; aquí se repite para el resto, que será casi nada).
SALIDA2 = os.path.join(MIG, '20261209070000_radar_avisos_por_tipo.sql')
eventos = funcion('20261126210000_radar_incremental.sql', 'homes.radar_eventos')
eventos = cambiar(eventos, "    FROM homes.radar_ficha WHERE es_urbanismo AND clase = 'operacion' AND principal;",
                  "    FROM homes.radar_ficha WHERE clase = 'operacion' AND principal;")
eventos = cambiar(eventos, "  WHERE id = ANY (p_ids) AND es_urbanismo AND clase = 'operacion' AND principal;",
                  "  WHERE id = ANY (p_ids) AND clase = 'operacion' AND principal;")
SIEMBRA = """
-- Estado inicial, sin eventos, de los expedientes que aún no lo tienen (antes solo se seguían los
-- es_urbanismo). Lo normal es que analisis/tipo/sembrar_estado.py ya lo haya hecho por tandas.
INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
SELECT f.id, f.reglas, f.etapa, f.hito, f.hito_fecha, f.viviendas, GREATEST(f.superficie_m2, f.edificabilidad_m2), f.tiene_promotor
FROM homes.radar_ficha f
WHERE f.clase = 'operacion' AND f.principal AND NOT EXISTS (SELECT 1 FROM homes.radar_estado s WHERE s.proyecto_id = f.id)
ON CONFLICT (proyecto_id) DO NOTHING;
"""
out2 = '\n'.join([
    "-- Radar: avisos de todos los tipos de registro (después de 20261209060000 y de su carga).",
    "-- Cada búsqueda guardada decide qué tipos avisan: sin tocar el filtro, operaciones urbanísticas y",
    "-- licencias u obras (radar_buscar con operacion); con «tipos», los marcados. La cartera avisa siempre.",
    "-- Orden: analisis/tipo/subir.py → analisis/tipo/sembrar_estado.py → esta migración.",
    '', 'BEGIN;', "SET LOCAL statement_timeout = '110s';", SIEMBRA, eventos,
    'REVOKE ALL ON FUNCTION homes.radar_eventos(text[]) FROM PUBLIC, anon, authenticated;', 'COMMIT;', ''])
open(SALIDA2, 'w').write(out2)
print(SALIDA2, len(out2.splitlines()), 'líneas')
