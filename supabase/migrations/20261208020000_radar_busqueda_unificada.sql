-- Radar: búsqueda unificada de proyectos y licencias, por texto o por dirección.
--
-- 1. homes.licencia_indice: copia compacta de TODAS las licencias (homes.licencia
--    pesa 1,2 GB por raw_json) con lo que el radar enseña y un texto normalizado
--    para buscar. Unas 260.000 filas estrechas. Se mantiene sola con un disparador
--    por fila; la carga inicial va por tramos de id (ver el script de aplicación).
-- 2. homes.radar_licencias(p): licencias por texto (índice de trigramas), zona o
--    cercanía (índice por coordenadas). Excluye las que ya son tarjetas del radar
--    (homes.radar_licencia) para no repetirlas.
-- 3. homes.radar_buscar(p): admite `cerca` {lat, lng, radio} y el orden
--    `distancia`. En la búsqueda por cercanía solo entra lo que tiene ubicación
--    exacta (lo situado en el centro del municipio daría falsos «cercanos»).
--
-- Todo lo usa el servidor de la web con la clave de servicio (PostgREST corta a
-- los 8 s): cada consulta lee pocas filas por índice.

CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA extensions;

CREATE TABLE IF NOT EXISTS homes.licencia_indice (
  id bigint PRIMARY KEY,               -- homes.licencia.id
  municipio_slug text,
  municipio text,
  provincia text,
  distrito text,
  lat double precision,
  lng double precision,
  fecha date,                          -- concesión o, si no consta, alta
  tipo text,                           -- tipo de expediente
  uso text,
  procedimiento text,
  titulo text NOT NULL,
  direccion text,
  titular text,                        -- solo empresas y entidades, nunca personas
  proyecto_id text,
  buscar text NOT NULL
);

REVOKE ALL ON homes.licencia_indice FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON homes.licencia_indice TO service_role;

-- Fila del índice a partir de una licencia (misma regla de titular que el radar).
CREATE OR REPLACE FUNCTION homes.licencia_indice_fila(p_id bigint)
RETURNS homes.licencia_indice
LANGUAGE sql
STABLE
SET search_path = homes, extensions, pg_catalog
AS $$
  SELECT
    l.id,
    l.municipio_slug,
    m.nombre,
    COALESCE(mp.provincia, m.provincia),
    i.distrito,
    COALESCE(l.lat, i.lat),
    COALESCE(l.lng, i.lng),
    COALESCE(homes.radar_fecha(l.fecha_concesion), homes.radar_fecha(l.fecha_alta)),
    left(NULLIF(btrim(l.tipo_expediente), ''), 200),
    left(NULLIF(btrim(l.uso), ''), 120),
    left(NULLIF(btrim(l.procedimiento), ''), 160),
    left(COALESCE(NULLIF(regexp_replace(btrim(l.objeto), '\s+', ' ', 'g'), ''), NULLIF(btrim(l.tipo_expediente), ''), 'Licencia'), 400),
    left(NULLIF(btrim(i.direccion), ''), 240),
    CASE WHEN l.interesado ~* '(\m|,\s*)(s\.?\s?l\.?u?|s\.?\s?a\.?u?|sdad|ltda|s\.?\s?coop)\.?\s*$|\m(sociedad|cooperativa|fundaci[oó]n|empresa municipal|ayuntamiento)\M'
      THEN left(btrim(l.interesado), 160) END,
    l.proyecto_id,
    left(homes.radar_plano(concat_ws(' ', l.objeto, l.tipo_expediente, l.uso, i.direccion, i.distrito, m.nombre)), 1200)
  FROM homes.licencia l
  LEFT JOIN homes.inmueble i ON i.id = l.inmueble_id
  LEFT JOIN homes.municipio m ON m.slug = l.municipio_slug
  LEFT JOIN homes.radar_municipio_provincia mp ON mp.slug = l.municipio_slug
  WHERE l.id = p_id;
$$;

-- Carga por tramos de id (índice primario): cada llamada lee pocas filas.
CREATE OR REPLACE FUNCTION homes.licencia_indice_cargar(p_desde bigint, p_hasta bigint)
RETURNS integer
LANGUAGE sql
SET search_path = homes, extensions, pg_catalog
AS $$
  WITH filas AS (
    INSERT INTO homes.licencia_indice
    SELECT
      l.id, l.municipio_slug, m.nombre, COALESCE(mp.provincia, m.provincia), i.distrito,
      COALESCE(l.lat, i.lat), COALESCE(l.lng, i.lng),
      COALESCE(homes.radar_fecha(l.fecha_concesion), homes.radar_fecha(l.fecha_alta)),
      left(NULLIF(btrim(l.tipo_expediente), ''), 200),
      left(NULLIF(btrim(l.uso), ''), 120),
      left(NULLIF(btrim(l.procedimiento), ''), 160),
      left(COALESCE(NULLIF(regexp_replace(btrim(l.objeto), '\s+', ' ', 'g'), ''), NULLIF(btrim(l.tipo_expediente), ''), 'Licencia'), 400),
      left(NULLIF(btrim(i.direccion), ''), 240),
      CASE WHEN l.interesado ~* '(\m|,\s*)(s\.?\s?l\.?u?|s\.?\s?a\.?u?|sdad|ltda|s\.?\s?coop)\.?\s*$|\m(sociedad|cooperativa|fundaci[oó]n|empresa municipal|ayuntamiento)\M'
        THEN left(btrim(l.interesado), 160) END,
      l.proyecto_id,
      left(homes.radar_plano(concat_ws(' ', l.objeto, l.tipo_expediente, l.uso, i.direccion, i.distrito, m.nombre)), 1200)
    FROM homes.licencia l
    LEFT JOIN homes.inmueble i ON i.id = l.inmueble_id
    LEFT JOIN homes.municipio m ON m.slug = l.municipio_slug
    LEFT JOIN homes.radar_municipio_provincia mp ON mp.slug = l.municipio_slug
    WHERE l.id BETWEEN p_desde AND p_hasta
    ON CONFLICT (id) DO NOTHING
    RETURNING 1
  )
  SELECT count(*)::int FROM filas;
$$;

-- Mantenimiento: cada alta o cambio de una licencia rehace su fila.
CREATE OR REPLACE FUNCTION homes.licencia_indice_sincronizar()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = homes, extensions, pg_catalog
AS $$
DECLARE r homes.licencia_indice;
BEGIN
  r := homes.licencia_indice_fila(NEW.id);
  IF r.id IS NULL THEN RETURN NULL; END IF;
  INSERT INTO homes.licencia_indice VALUES (r.*)
  ON CONFLICT (id) DO UPDATE SET
    municipio_slug = EXCLUDED.municipio_slug, municipio = EXCLUDED.municipio, provincia = EXCLUDED.provincia,
    distrito = EXCLUDED.distrito, lat = EXCLUDED.lat, lng = EXCLUDED.lng, fecha = EXCLUDED.fecha,
    tipo = EXCLUDED.tipo, uso = EXCLUDED.uso, procedimiento = EXCLUDED.procedimiento, titulo = EXCLUDED.titulo,
    direccion = EXCLUDED.direccion, titular = EXCLUDED.titular, proyecto_id = EXCLUDED.proyecto_id, buscar = EXCLUDED.buscar;
  RETURN NULL;
END;
$$;

CREATE OR REPLACE FUNCTION homes.licencia_indice_borrar()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = homes, pg_catalog
AS $$
BEGIN
  DELETE FROM homes.licencia_indice WHERE id = OLD.id;
  RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS licencia_indice_sincronizar ON homes.licencia;
CREATE TRIGGER licencia_indice_sincronizar
  AFTER INSERT OR UPDATE OF objeto, tipo_expediente, uso, procedimiento, interesado, fecha_alta, fecha_concesion,
    lat, lng, inmueble_id, municipio_slug, proyecto_id
  ON homes.licencia FOR EACH ROW EXECUTE FUNCTION homes.licencia_indice_sincronizar();

DROP TRIGGER IF EXISTS licencia_indice_borrar ON homes.licencia;
CREATE TRIGGER licencia_indice_borrar
  AFTER DELETE ON homes.licencia FOR EACH ROW EXECUTE FUNCTION homes.licencia_indice_borrar();

-- Índices (se crean tras la carga inicial; ver el script de aplicación).
CREATE INDEX IF NOT EXISTS licencia_indice_buscar ON homes.licencia_indice USING gin (buscar extensions.gin_trgm_ops);
CREATE INDEX IF NOT EXISTS licencia_indice_coords ON homes.licencia_indice (lat, lng) WHERE lat IS NOT NULL;
CREATE INDEX IF NOT EXISTS licencia_indice_municipio ON homes.licencia_indice (municipio_slug, fecha DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS licencia_indice_provincia ON homes.licencia_indice (provincia, fecha DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS licencia_indice_fecha ON homes.licencia_indice (fecha DESC NULLS LAST, id);

-- Cercanía en el catálogo del radar (solo ubicación exacta).
CREATE INDEX IF NOT EXISTS radar_indice_coords ON homes.radar_indice (lat, lng) WHERE ubicacion_exacta AND lat IS NOT NULL;

-- Búsqueda de licencias. Parámetros: q, provincia, municipio, zonaProvincias,
-- zonaMunicipios, zonaDistritos, cerca {lat, lng, radio}, desde, hasta, pagina,
-- porPagina, mapa. El total se cuenta hasta 1.000 («1.000+»): se toman las 1.001
-- más recientes y sobre ellas se ordena y pagina.
CREATE OR REPLACE FUNCTION homes.radar_licencias(p jsonb)
RETURNS jsonb
LANGUAGE plpgsql
STABLE SECURITY DEFINER
SET search_path = homes, extensions, pg_catalog
AS $$
DECLARE
  v_zp text[] := CASE WHEN jsonb_typeof(p->'zonaProvincias') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaProvincias')) END;
  v_zm text[] := CASE WHEN jsonb_typeof(p->'zonaMunicipios') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaMunicipios')) END;
  v_zd text[] := CASE WHEN jsonb_typeof(p->'zonaDistritos') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaDistritos')) END;
  v_pagina integer := GREATEST(COALESCE(CASE WHEN p->>'pagina' ~ '^\d{1,6}$' THEN (p->>'pagina')::int END, 1), 1);
  v_por integer := LEAST(GREATEST(COALESCE(CASE WHEN p->>'porPagina' ~ '^\d{1,4}$' THEN (p->>'porPagina')::int END, 25), 1), 1000);
  v_mapa boolean := COALESCE((p->>'mapa')::boolean, false);
  v_desde date := homes.radar_fecha(p->>'desde');
  v_hasta date := homes.radar_fecha(p->>'hasta');
  v_lat double precision;
  v_lng double precision;
  v_radio double precision;
  v_w text[] := ARRAY['NOT EXISTS (SELECT 1 FROM homes.radar_licencia r WHERE r.id = ''lic-'' || i.id)'];
  v_order text := 'i.fecha DESC NULLS LAST, i.id DESC';
  v_texto text[] := ARRAY[]::text[];
  v_palabra text;
  v_out jsonb;
BEGIN
  IF jsonb_typeof(p->'cerca') = 'object' AND (p->'cerca'->>'lat') ~ '^-?\d+(\.\d+)?$' AND (p->'cerca'->>'lng') ~ '^-?\d+(\.\d+)?$' THEN
    v_lat := (p->'cerca'->>'lat')::double precision;
    v_lng := (p->'cerca'->>'lng')::double precision;
    v_radio := LEAST(GREATEST(COALESCE(CASE WHEN p->'cerca'->>'radio' ~ '^\d{1,5}$' THEN (p->'cerca'->>'radio')::double precision END, 500), 100), 3000);
    v_w := v_w || format('i.lat BETWEEN %s AND %s AND i.lng BETWEEN %s AND %s',
      v_lat - v_radio / 111000.0, v_lat + v_radio / 111000.0,
      v_lng - v_radio / (111000.0 * cos(radians(v_lat))), v_lng + v_radio / (111000.0 * cos(radians(v_lat))));
    v_w := v_w || format('homes.haversine_m(%s, %s, i.lng, i.lat) <= %s', v_lng, v_lat, v_radio);
    IF p->>'orden' = 'distancia' THEN v_order := format('homes.haversine_m(%s, %s, i.lng, i.lat), i.fecha DESC NULLS LAST', v_lng, v_lat); END IF;
  END IF;
  IF v_zp IS NOT NULL OR v_zm IS NOT NULL OR v_zd IS NOT NULL THEN
    v_w := v_w || format('(i.provincia = ANY (%L::text[]) OR i.municipio_slug = ANY (%L::text[]) OR i.distrito = ANY (%L::text[]))',
      COALESCE(v_zp, '{}'), COALESCE(v_zm, '{}'), COALESCE(v_zd, '{}'));
  END IF;
  IF NULLIF(p->>'provincia', '') IS NOT NULL THEN v_w := v_w || format('i.provincia = %L', p->>'provincia'); END IF;
  IF NULLIF(p->>'municipio', '') IS NOT NULL THEN v_w := v_w || format('i.municipio_slug = %L', p->>'municipio'); END IF;
  IF v_desde IS NOT NULL THEN v_w := v_w || format('i.fecha >= %L::date', v_desde); END IF;
  IF v_hasta IS NOT NULL THEN v_w := v_w || format('i.fecha <= %L::date', v_hasta); END IF;
  -- Palabras de 3 o más letras: las que el índice de trigramas resuelve sin recorrer la tabla.
  FOR v_palabra IN
    SELECT w FROM regexp_split_to_table(homes.radar_plano(left(COALESCE(p->>'q', ''), 200)), '[^a-z0-9.ñ]+') AS w WHERE length(w) >= 3 LIMIT 8
  LOOP
    v_texto := v_texto || format('t.buscar LIKE %L', '%' || replace(replace(replace(v_palabra, '\', '\\'), '%', '\%'), '_', '\_') || '%');
  END LOOP;
  -- Con texto, primero las coincidencias por el índice de trigramas (como mucho
  -- 20.000) y después el orden por fecha: recorrer el índice de fechas filtrando
  -- el texto lee la tabla entera cuando la palabra es poco frecuente.
  IF cardinality(v_texto) > 0 THEN
    v_w := v_w || format('i.id IN (SELECT t.id FROM homes.licencia_indice t WHERE %s LIMIT 20000)', array_to_string(v_texto, ' AND '));
  END IF;

  EXECUTE format($q$
    WITH base AS MATERIALIZED (
      SELECT i.* FROM homes.licencia_indice i WHERE %1$s ORDER BY i.fecha DESC NULLS LAST, i.id DESC LIMIT 1001
    )
    SELECT jsonb_build_object(
      'total', (SELECT count(*) FROM base),
      'masDe', (SELECT count(*) FROM base) > 1000,
      'pagina', %4$s,
      'porPagina', %3$s,
      'filas', COALESCE((SELECT jsonb_agg(jsonb_build_object(
          'id', 'licencia-' || x.id, 'titulo', x.titulo, 'tipo', x.tipo, 'uso', x.uso, 'procedimiento', x.procedimiento,
          'direccion', x.direccion, 'distrito', x.distrito, 'municipio', x.municipio, 'municipioSlug', x.municipio_slug,
          'provincia', x.provincia, 'fecha', x.fecha, 'lat', x.lat, 'lng', x.lng, 'titular', x.titular, 'proyectoId', x.proyecto_id))
        FROM (SELECT * FROM homes.licencia_indice i WHERE i.id IN (SELECT id FROM base) ORDER BY %2$s OFFSET %5$s LIMIT %3$s) x), '[]'::jsonb),
      'puntos', %6$s
    )$q$,
    array_to_string(v_w, ' AND '),
    v_order,
    v_por,
    v_pagina,
    (v_pagina - 1) * v_por,
    CASE WHEN v_mapa THEN $m$COALESCE((SELECT jsonb_agg(jsonb_build_object('id', 'licencia-' || b.id, 'titulo', b.titulo, 'lat', b.lat, 'lng', b.lng, 'tipo', b.tipo, 'fecha', b.fecha))
      FROM (SELECT * FROM base WHERE lat IS NOT NULL LIMIT 1000) b), '[]'::jsonb)$m$ ELSE 'NULL::jsonb' END
  ) INTO v_out;
  RETURN v_out;
END;
$$;

CREATE OR REPLACE FUNCTION public.radar_licencias(p jsonb)
RETURNS jsonb
LANGUAGE sql
STABLE SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$ SELECT homes.radar_licencias(p) $$;

REVOKE ALL ON FUNCTION homes.radar_licencias(jsonb), public.radar_licencias(jsonb), homes.licencia_indice_fila(bigint),
  homes.licencia_indice_cargar(bigint, bigint) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_licencias(jsonb) TO service_role;

-- Búsqueda del radar con cercanía (`cerca`) y orden por distancia. Basada en la
-- definición vigente en producción el 2026-12-05 (que va por delante del repo).
CREATE OR REPLACE FUNCTION homes.radar_buscar(p jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
DECLARE
  v_alcance text := COALESCE(NULLIF(p->>'alcance', ''), 'novedades');
  v_ids text[] := CASE WHEN jsonb_typeof(p->'ids') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'ids')) END;
  v_zp text[] := CASE WHEN jsonb_typeof(p->'zonaProvincias') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaProvincias')) END;
  v_zm text[] := CASE WHEN jsonb_typeof(p->'zonaMunicipios') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaMunicipios')) END;
  v_zd text[] := CASE WHEN jsonb_typeof(p->'zonaDistritos') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'zonaDistritos')) END;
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
  v_lat double precision;
  v_lng double precision;
  v_radio double precision;
BEGIN
  IF v_ids IS NOT NULL THEN
    v_w := v_w || format('i.id = ANY (%L::text[])', v_ids);
  ELSE
    IF v_alcance <> 'archivo' THEN v_w := v_w || 'i.operacion'::text; END IF;
    IF v_alcance = 'novedades' THEN v_w := v_w || format('i.hito_fecha >= %L::date', current_date - 365); END IF;
  END IF;
  IF v_zp IS NOT NULL OR v_zm IS NOT NULL OR v_zd IS NOT NULL THEN
    v_w := v_w || format('(i.provincia = ANY (%L::text[]) OR i.municipio_slug = ANY (%L::text[]) OR i.distrito = ANY (%L::text[]))',
      COALESCE(v_zp, '{}'), COALESCE(v_zm, '{}'), COALESCE(v_zd, '{}'));
  END IF;
  IF NULLIF(p->>'provincia', '') IS NOT NULL THEN v_w := v_w || format('i.provincia = %L', p->>'provincia'); END IF;
  IF NULLIF(p->>'municipio', '') IS NOT NULL THEN v_w := v_w || format('i.municipio_slug = %L', p->>'municipio'); END IF;
  IF NULLIF(p->>'uso', '') IS NOT NULL THEN v_w := v_w || format('%L = ANY (i.usos)', p->>'uso'); END IF;
  IF NULLIF(p->>'instrumento', '') IS NOT NULL THEN v_w := v_w || format('i.instrumento = %L', p->>'instrumento'); END IF;
  IF v_desde IS NOT NULL THEN v_w := v_w || format('i.hito_fecha >= %L::date', v_desde); END IF;
  IF v_hasta IS NOT NULL THEN v_w := v_w || format('i.hito_fecha <= %L::date', v_hasta); END IF;
  IF p->>'minViviendas' ~ '^\d{1,9}$' THEN v_w := v_w || format('i.viviendas >= %s', (p->>'minViviendas')::bigint); END IF;
  IF p->>'minSuperficie' ~ '^\d{1,9}$' THEN v_w := v_w || format('i.sup_max >= %s', (p->>'minSuperficie')::bigint); END IF;
  IF NULLIF(p->>'hace', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'hace:' || (p->>'hace')); END IF;
  IF NULLIF(p->>'vivienda', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'viv:' || (p->>'vivienda')); END IF;
  IF NULLIF(p->>'quien', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'quien:' || (p->>'quien')); END IF;
  IF NULLIF(p->>'senal', '') IS NOT NULL THEN v_w := v_w || format('i.etiquetas @> ARRAY[%L]', 'senal:' || (p->>'senal')); END IF;
  IF COALESCE((p->>'conPromotor')::boolean, false) THEN v_w := v_w || 'i.tiene_promotor'::text; END IF;
  IF COALESCE((p->>'conUbicacion')::boolean, false) THEN v_w := v_w || 'i.ubicacion_exacta'::text; END IF;
  -- Cercanía a una dirección: solo lo que tiene ubicación exacta (bbox por índice + distancia real).
  IF jsonb_typeof(p->'cerca') = 'object' AND (p->'cerca'->>'lat') ~ '^-?\d+(\.\d+)?$' AND (p->'cerca'->>'lng') ~ '^-?\d+(\.\d+)?$' THEN
    v_lat := (p->'cerca'->>'lat')::double precision;
    v_lng := (p->'cerca'->>'lng')::double precision;
    v_radio := LEAST(GREATEST(COALESCE(CASE WHEN p->'cerca'->>'radio' ~ '^\d{1,5}$' THEN (p->'cerca'->>'radio')::double precision END, 500), 100), 3000);
    v_w := v_w || 'i.ubicacion_exacta'::text;
    v_w := v_w || format('i.lat BETWEEN %s AND %s AND i.lng BETWEEN %s AND %s',
      v_lat - v_radio / 111000.0, v_lat + v_radio / 111000.0,
      v_lng - v_radio / (111000.0 * cos(radians(v_lat))), v_lng + v_radio / (111000.0 * cos(radians(v_lat))));
    v_w := v_w || format('homes.haversine_m(%s, %s, i.lng, i.lat) <= %s', v_lng, v_lat, v_radio);
  END IF;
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
      WHEN 'distancia' THEN CASE WHEN v_lat IS NOT NULL THEN format('homes.haversine_m(%s, %s, i.lng, i.lat), ', v_lng, v_lat) ELSE '' END
      ELSE '' END || 'i.hito_fecha DESC NULLS LAST, i.completitud DESC, i.id';

  -- Solo ids (avisos): sin tarjetas, recuentos ni mapa.
  IF COALESCE((p->>'soloIds')::boolean, false) THEN
    EXECUTE format('SELECT COALESCE(jsonb_agg(x.id), ''[]''::jsonb) FROM (SELECT i.id FROM homes.radar_indice i WHERE %s AND %s LIMIT 5000) x',
      array_to_string(v_w, ' AND '), CASE WHEN v_etapa IS NULL THEN 'true' ELSE format('i.etapa = %L', v_etapa) END) INTO v_out;
    RETURN jsonb_build_object('ids', v_out);
  END IF;

  EXECUTE format($q$
    WITH base AS MATERIALIZED (
      SELECT i.id, i.titulo, i.municipio, i.municipio_slug, i.lat, i.lng, i.ubicacion_exacta, i.etapa,
        i.viviendas, i.sup_max, i.completitud, i.tiene_promotor, i.hito_fecha, i.etiquetas, i.distrito
      FROM homes.radar_indice i
      WHERE %1$s
    ),
    filtrado AS MATERIALIZED (
      SELECT * FROM base i WHERE %2$s
    ),
    pagina AS (
      SELECT i.id, i.etiquetas, i.distrito, row_number() OVER (ORDER BY %3$s) AS ord
      FROM (SELECT * FROM filtrado i ORDER BY %3$s OFFSET %4$s LIMIT %5$s) i
    )
    SELECT jsonb_build_object(
      'total', (SELECT count(*) FROM filtrado),
      'pagina', %6$s,
      'porPagina', %5$s,
      'filas', COALESCE((SELECT jsonb_agg(homes.radar_tarjeta(rf) || jsonb_build_object('etiquetas', to_jsonb(pg.etiquetas), 'distrito', pg.distrito) ORDER BY pg.ord)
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
$function$;

-- Total de licencias para la cabecera del radar. Recuento exacto por el índice
-- primario; la web lo guarda 15 minutos junto a las opciones del radar.
CREATE OR REPLACE FUNCTION public.radar_licencias_total()
RETURNS bigint
LANGUAGE sql
STABLE SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$ SELECT count(*) FROM homes.licencia_indice $$;

REVOKE ALL ON FUNCTION public.radar_licencias_total() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_licencias_total() TO service_role;
