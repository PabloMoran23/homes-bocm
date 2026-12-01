-- Radar eficiente en una base con muy poca CPU y memoria (17 MB de
-- shared_buffers): cada visita a la web debe leer pocas filas por índice.
--
-- Antes, radar_buscar y radar_opciones recorrían en cada llamada la vista
-- homes.radar_ficha (planeamiento 86.000 filas / 150 MB + licencias + anuncios):
-- con los filtros en una CTE de parámetros el planificador no podía usar
-- índices, y los textos largos (columna `buscar`, hasta 1.500 caracteres de
-- resumen) hacían cada fila pesada.
--
-- Ahora:
--   * homes.radar_indice: tabla compacta (sin textos largos salvo un `buscar`
--     recortado) con todas las fichas del catálogo y una marca `operacion`
--     (las que salen por defecto). Índices parciales por fecha, provincia y
--     municipio para lo que la web pide siempre.
--   * homes.radar_indice_sincronizar(): la mantiene al día escribiendo solo lo
--     que cambió (sin reescribir la tabla) y precalcula las opciones de los
--     filtros en homes.radar_cache. Se llama al final de cada refresco.
--   * homes.radar_buscar: SQL dinámico con los filtros como constantes, para
--     que el planificador use los índices parciales. La tarjeta solo se monta
--     para las 25 filas de la página.
--   * homes.radar_opciones: lee la caché (una fila).

CREATE TABLE IF NOT EXISTS homes.radar_indice (
  id text PRIMARY KEY,
  fuente text NOT NULL,
  operacion boolean NOT NULL,          -- es_urbanismo AND clase = 'operacion' AND principal
  titulo text,
  municipio text,
  municipio_slug text,
  provincia text,
  lat double precision,
  lng double precision,
  ubicacion_exacta boolean NOT NULL DEFAULT false,
  etapa text,
  instrumento text,
  usos text[] NOT NULL DEFAULT '{}',
  viviendas double precision,
  sup_max double precision,            -- GREATEST(superficie_m2, edificabilidad_m2)
  tiene_promotor boolean NOT NULL DEFAULT false,
  hito_fecha date,
  completitud integer NOT NULL DEFAULT 0,
  buscar text NOT NULL DEFAULT ''      -- recortado a 600 caracteres
);
REVOKE ALL ON homes.radar_indice FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_indice TO service_role;

CREATE TABLE IF NOT EXISTS homes.radar_cache (
  clave text PRIMARY KEY,
  datos jsonb NOT NULL,
  generado_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON homes.radar_cache FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_cache TO service_role;

-- Sincroniza homes.radar_indice con homes.radar_ficha escribiendo solo los
-- cambios, y recalcula la caché de opciones (sobre la tabla compacta).
CREATE OR REPLACE FUNCTION homes.radar_indice_sincronizar()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_borradas integer;
  v_escritas integer;
BEGIN
  DROP TABLE IF EXISTS radar_indice_nuevo;
  CREATE TEMP TABLE radar_indice_nuevo ON COMMIT DROP AS
  SELECT f.id, f.fuente, (f.es_urbanismo AND f.clase = 'operacion' AND f.principal) IS TRUE AS operacion,
    f.titulo, f.municipio, f.municipio_slug, f.provincia, f.lat, f.lng, COALESCE(f.ubicacion_exacta, false) AS ubicacion_exacta,
    f.etapa, f.instrumento, COALESCE(f.usos, '{}') AS usos, f.viviendas,
    GREATEST(f.superficie_m2, f.edificabilidad_m2) AS sup_max, COALESCE(f.tiene_promotor, false) AS tiene_promotor,
    f.hito_fecha, COALESCE(f.completitud, 0) AS completitud, left(COALESCE(f.buscar, ''), 600) AS buscar
  FROM homes.radar_ficha f;
  ALTER TABLE radar_indice_nuevo ADD PRIMARY KEY (id);

  DELETE FROM homes.radar_indice i WHERE NOT EXISTS (SELECT 1 FROM radar_indice_nuevo n WHERE n.id = i.id);
  GET DIAGNOSTICS v_borradas = ROW_COUNT;

  INSERT INTO homes.radar_indice AS i
  SELECT * FROM radar_indice_nuevo
  ON CONFLICT (id) DO UPDATE SET
    fuente = EXCLUDED.fuente, operacion = EXCLUDED.operacion, titulo = EXCLUDED.titulo, municipio = EXCLUDED.municipio,
    municipio_slug = EXCLUDED.municipio_slug, provincia = EXCLUDED.provincia, lat = EXCLUDED.lat, lng = EXCLUDED.lng,
    ubicacion_exacta = EXCLUDED.ubicacion_exacta, etapa = EXCLUDED.etapa, instrumento = EXCLUDED.instrumento,
    usos = EXCLUDED.usos, viviendas = EXCLUDED.viviendas, sup_max = EXCLUDED.sup_max,
    tiene_promotor = EXCLUDED.tiene_promotor, hito_fecha = EXCLUDED.hito_fecha, completitud = EXCLUDED.completitud,
    buscar = EXCLUDED.buscar
  WHERE (i.fuente, i.operacion, i.titulo, i.municipio, i.municipio_slug, i.provincia, i.lat, i.lng, i.ubicacion_exacta,
         i.etapa, i.instrumento, i.usos, i.viviendas, i.sup_max, i.tiene_promotor, i.hito_fecha, i.completitud, i.buscar)
    IS DISTINCT FROM
        (EXCLUDED.fuente, EXCLUDED.operacion, EXCLUDED.titulo, EXCLUDED.municipio, EXCLUDED.municipio_slug, EXCLUDED.provincia,
         EXCLUDED.lat, EXCLUDED.lng, EXCLUDED.ubicacion_exacta, EXCLUDED.etapa, EXCLUDED.instrumento, EXCLUDED.usos,
         EXCLUDED.viviendas, EXCLUDED.sup_max, EXCLUDED.tiene_promotor, EXCLUDED.hito_fecha, EXCLUDED.completitud, EXCLUDED.buscar);
  GET DIAGNOSTICS v_escritas = ROW_COUNT;

  -- Opciones de los filtros (antes se calculaban en cada visita).
  INSERT INTO homes.radar_cache (clave, datos, generado_at)
  SELECT 'opciones', jsonb_build_object(
    'actualizado', now(),
    'total', count(*),
    'novedades', count(*) FILTER (WHERE hito_fecha >= current_date - 365),
    'provincias', COALESCE((SELECT jsonb_agg(jsonb_build_object('nombre', provincia, 'total', n, 'novedades', nov) ORDER BY provincia)
      FROM (SELECT provincia, count(*) n, count(*) FILTER (WHERE hito_fecha >= current_date - 365) nov
            FROM homes.radar_indice WHERE operacion AND provincia IS NOT NULL GROUP BY provincia) x), '[]'::jsonb),
    'municipios', COALESCE((SELECT jsonb_agg(jsonb_build_object('slug', municipio_slug, 'nombre', municipio, 'provincia', provincia,
        'total', n, 'novedades', nov) ORDER BY municipio)
      FROM (SELECT municipio_slug, min(municipio) municipio, min(provincia) provincia, count(*) n,
              count(*) FILTER (WHERE hito_fecha >= current_date - 365) nov
            FROM homes.radar_indice WHERE operacion AND municipio_slug IS NOT NULL GROUP BY municipio_slug) x), '[]'::jsonb),
    'usos', (SELECT COALESCE(jsonb_agg(u ORDER BY u), '[]'::jsonb) FROM (SELECT DISTINCT unnest(usos) u FROM homes.radar_indice WHERE operacion) x),
    'instrumentos', (SELECT COALESCE(jsonb_agg(v ORDER BY v), '[]'::jsonb) FROM (SELECT DISTINCT instrumento v FROM homes.radar_indice WHERE operacion AND instrumento IS NOT NULL) x)
  ), now()
  FROM homes.radar_indice WHERE operacion
  ON CONFLICT (clave) DO UPDATE SET datos = EXCLUDED.datos, generado_at = EXCLUDED.generado_at;

  RETURN jsonb_build_object('borradas', v_borradas, 'escritas', v_escritas);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_indice_sincronizar() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION homes.radar_indice_sincronizar() TO service_role;

-- Búsqueda: SQL dinámico con los filtros como constantes (índices parciales).
CREATE OR REPLACE FUNCTION homes.radar_buscar(p jsonb)
RETURNS jsonb
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_alcance text := COALESCE(NULLIF(p->>'alcance', ''), 'novedades');
  v_ids text[] := CASE WHEN jsonb_typeof(p->'ids') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'ids')) END;
  v_zp text[] := CASE WHEN jsonb_typeof(p->'zonaProvincias') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaProvincias')) END;
  v_zm text[] := CASE WHEN jsonb_typeof(p->'zonaMunicipios') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaMunicipios')) END;
  v_etapa text := NULLIF(p->>'etapa', '');
  v_orden text := COALESCE(NULLIF(p->>'orden', ''), 'reciente');
  v_pagina integer := GREATEST(COALESCE(CASE WHEN p->>'pagina' ~ '^\d{1,6}$' THEN (p->>'pagina')::int END, 1), 1);
  v_por integer := LEAST(GREATEST(COALESCE(CASE WHEN p->>'porPagina' ~ '^\d{1,5}$' THEN (p->>'porPagina')::int END, 25), 1), 5000);
  v_mapa boolean := COALESCE((p->>'mapa')::boolean, false);
  v_desde date := homes.radar_fecha(p->>'desde');
  v_hasta date := homes.radar_fecha(p->>'hasta');
  v_w text[] := ARRAY['true'];
  v_order text;
  v_palabra text;
  v_out jsonb;
BEGIN
  IF v_ids IS NOT NULL THEN
    v_w := v_w || format('i.id = ANY (%L::text[])', v_ids);
  ELSE
    IF v_alcance <> 'archivo' THEN v_w := v_w || 'i.operacion'::text; END IF;
    IF v_alcance = 'novedades' THEN v_w := v_w || format('i.hito_fecha >= %L::date', current_date - 365); END IF;
  END IF;
  IF v_zp IS NOT NULL OR v_zm IS NOT NULL THEN
    v_w := v_w || format('(i.provincia = ANY (%L::text[]) OR i.municipio_slug = ANY (%L::text[]))', COALESCE(v_zp, '{}'), COALESCE(v_zm, '{}'));
  END IF;
  IF NULLIF(p->>'provincia', '') IS NOT NULL THEN v_w := v_w || format('i.provincia = %L', p->>'provincia'); END IF;
  IF NULLIF(p->>'municipio', '') IS NOT NULL THEN v_w := v_w || format('i.municipio_slug = %L', p->>'municipio'); END IF;
  IF NULLIF(p->>'uso', '') IS NOT NULL THEN v_w := v_w || format('%L = ANY (i.usos)', p->>'uso'); END IF;
  IF NULLIF(p->>'instrumento', '') IS NOT NULL THEN v_w := v_w || format('i.instrumento = %L', p->>'instrumento'); END IF;
  IF v_desde IS NOT NULL THEN v_w := v_w || format('i.hito_fecha >= %L::date', v_desde); END IF;
  IF v_hasta IS NOT NULL THEN v_w := v_w || format('i.hito_fecha <= %L::date', v_hasta); END IF;
  IF p->>'minViviendas' ~ '^\d{1,9}$' THEN v_w := v_w || format('i.viviendas >= %s', (p->>'minViviendas')::bigint); END IF;
  IF p->>'minSuperficie' ~ '^\d{1,9}$' THEN v_w := v_w || format('i.sup_max >= %s', (p->>'minSuperficie')::bigint); END IF;
  IF COALESCE((p->>'conPromotor')::boolean, false) THEN v_w := v_w || 'i.tiene_promotor'::text; END IF;
  IF COALESCE((p->>'conUbicacion')::boolean, false) THEN v_w := v_w || 'i.ubicacion_exacta'::text; END IF;
  FOR v_palabra IN
    SELECT w FROM regexp_split_to_table(homes.radar_plano(left(COALESCE(p->>'q', ''), 200)), '\s+') AS w WHERE length(w) > 0 LIMIT 8
  LOOP
    v_w := v_w || format('i.buscar LIKE %L', '%' || replace(replace(replace(v_palabra, '\', '\\'), '%', '\%'), '_', '\_') || '%');
  END LOOP;

  v_order := CASE v_orden
      WHEN 'viviendas' THEN 'i.viviendas DESC NULLS LAST, '
      WHEN 'superficie' THEN 'i.sup_max DESC NULLS LAST, '
      WHEN 'completitud' THEN 'i.completitud DESC, '
      WHEN 'nombre' THEN 'i.titulo ASC, '
      ELSE '' END || 'i.hito_fecha DESC NULLS LAST, i.completitud DESC, i.id';

  EXECUTE format($q$
    WITH base AS MATERIALIZED (
      SELECT i.id, i.titulo, i.municipio, i.municipio_slug, i.lat, i.lng, i.ubicacion_exacta, i.etapa,
        i.viviendas, i.sup_max, i.completitud, i.tiene_promotor, i.hito_fecha
      FROM homes.radar_indice i
      WHERE %1$s
    ),
    filtrado AS MATERIALIZED (
      SELECT * FROM base i WHERE %2$s
    ),
    pagina AS (
      SELECT i.id, row_number() OVER (ORDER BY %3$s) AS ord
      FROM (SELECT * FROM filtrado i ORDER BY %3$s OFFSET %4$s LIMIT %5$s) i
    )
    SELECT jsonb_build_object(
      'total', (SELECT count(*) FROM filtrado),
      'pagina', %6$s,
      'porPagina', %5$s,
      'filas', COALESCE((SELECT jsonb_agg(homes.radar_tarjeta(rf) ORDER BY pg.ord)
        FROM pagina pg JOIN homes.radar_ficha rf ON rf.id = pg.id), '[]'::jsonb),
      'etapas', COALESCE((SELECT jsonb_object_agg(etapa, n) FROM (SELECT etapa, count(*) n FROM base GROUP BY etapa) e), '{}'::jsonb),
      'resumen', (SELECT jsonb_build_object(
        'municipios', count(DISTINCT municipio_slug),
        'conViviendas', count(*) FILTER (WHERE viviendas IS NOT NULL),
        'viviendas', COALESCE(sum(viviendas), 0),
        'conPromotor', count(*) FILTER (WHERE tiene_promotor),
        'ubicadas', count(*) FILTER (WHERE lat IS NOT NULL)
      ) FROM filtrado),
      'puntos', %7$s
    )$q$,
    array_to_string(v_w, ' AND '),
    CASE WHEN v_etapa IS NULL THEN 'true' ELSE format('i.etapa = %L', v_etapa) END,
    v_order,
    (v_pagina - 1) * v_por,
    v_por,
    v_pagina,
    CASE WHEN v_mapa THEN $m$COALESCE((
      SELECT jsonb_agg(jsonb_build_object('id', m.id, 'titulo', m.titulo, 'lat', m.lat, 'lng', m.lng,
        'etapa', m.etapa, 'exacta', m.ubicacion_exacta, 'municipio', m.municipio, 'viviendas', m.viviendas))
      FROM (SELECT * FROM filtrado WHERE lat IS NOT NULL ORDER BY ubicacion_exacta DESC, hito_fecha DESC NULLS LAST LIMIT 2500) m
    ), '[]'::jsonb)$m$ ELSE 'NULL::jsonb' END
  ) INTO v_out;
  RETURN v_out;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_buscar(jsonb) FROM PUBLIC, anon, authenticated;

-- Opciones: una fila precalculada.
CREATE OR REPLACE FUNCTION homes.radar_opciones()
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT datos FROM homes.radar_cache WHERE clave = 'opciones';
$$;
REVOKE ALL ON FUNCTION homes.radar_opciones() FROM PUBLIC, anon, authenticated;

-- Refresco completo: catálogo de planeamiento (+ anuncios) y tabla compacta.
CREATE OR REPLACE FUNCTION homes.radar_refrescar()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_ficha jsonb;
BEGIN
  v_ficha := homes.refresh_radar_ficha();
  RETURN v_ficha || jsonb_build_object('indice', homes.radar_indice_sincronizar());
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_refrescar() FROM PUBLIC, anon, authenticated;

-- Las tareas siguen pausadas (active = false); solo cambia lo que ejecutan.
DO $cron$
BEGIN
  PERFORM cron.alter_job(jobid, command := 'SET statement_timeout = ''25min''; SELECT homes.radar_refrescar()')
  FROM cron.job WHERE jobname = 'refresh-radar-ficha';
  PERFORM cron.alter_job(jobid, command := 'SET statement_timeout = ''10min''; SELECT homes.refresh_radar_licencia(); SELECT homes.radar_indice_sincronizar()')
  FROM cron.job WHERE jobname = 'refresh-radar-licencia';
EXCEPTION WHEN OTHERS THEN
  RAISE WARNING 'radar cron not updated: %', SQLERRM;
END
$cron$;

-- Carga inicial (una lectura del catálogo) y, después, los índices.
SELECT homes.radar_indice_sincronizar();
CREATE INDEX IF NOT EXISTS radar_indice_op_fecha ON homes.radar_indice (hito_fecha DESC NULLS LAST, id) WHERE operacion;
CREATE INDEX IF NOT EXISTS radar_indice_op_municipio ON homes.radar_indice (municipio_slug, hito_fecha DESC NULLS LAST) WHERE operacion;
CREATE INDEX IF NOT EXISTS radar_indice_op_provincia ON homes.radar_indice (provincia, hito_fecha DESC NULLS LAST) WHERE operacion;
CREATE INDEX IF NOT EXISTS radar_indice_fecha ON homes.radar_indice (hito_fecha DESC NULLS LAST, id);
CREATE INDEX IF NOT EXISTS radar_indice_municipio ON homes.radar_indice (municipio_slug, hito_fecha DESC NULLS LAST);
ANALYZE homes.radar_indice;
