-- Zonas por municipio y, en Madrid capital, por distrito (tarifa 2026-11-30).
-- Profesional elige hasta 5 municipios; Madrid capital se elige por sus 21
-- distritos (cada uno cuenta como un municipio), porque la ciudad entera tiene
-- tanto movimiento como 60 pueblos.
--
-- El distrito de cada ficha de Madrid sale de la licencia (que ya lo trae) o,
-- si no, del edificio más cercano de homes.inmueble (80.000 edificios con
-- distrito y coordenadas), copiado a una tabla de puntos con índice GiST para
-- que cada búsqueda sea una consulta por índice. Solo con ubicación exacta.

CREATE TABLE IF NOT EXISTS homes.radar_distrito (
  slug text PRIMARY KEY,
  nombre text NOT NULL
);
REVOKE ALL ON homes.radar_distrito FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_distrito TO service_role;

CREATE OR REPLACE FUNCTION homes.radar_distrito_slug(p text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $$ SELECT NULLIF(btrim(regexp_replace(homes.radar_plano(p), '[^a-z0-9]+', '-', 'g'), '-'), ''); $$;

INSERT INTO homes.radar_distrito (slug, nombre) VALUES
  (homes.radar_distrito_slug('Centro'), 'Centro'),
  (homes.radar_distrito_slug('Arganzuela'), 'Arganzuela'),
  (homes.radar_distrito_slug('Retiro'), 'Retiro'),
  (homes.radar_distrito_slug('Salamanca'), 'Salamanca'),
  (homes.radar_distrito_slug('Chamartín'), 'Chamartín'),
  (homes.radar_distrito_slug('Tetuán'), 'Tetuán'),
  (homes.radar_distrito_slug('Chamberí'), 'Chamberí'),
  (homes.radar_distrito_slug('Fuencarral-El Pardo'), 'Fuencarral-El Pardo'),
  (homes.radar_distrito_slug('Moncloa-Aravaca'), 'Moncloa-Aravaca'),
  (homes.radar_distrito_slug('Latina'), 'Latina'),
  (homes.radar_distrito_slug('Carabanchel'), 'Carabanchel'),
  (homes.radar_distrito_slug('Usera'), 'Usera'),
  (homes.radar_distrito_slug('Puente de Vallecas'), 'Puente de Vallecas'),
  (homes.radar_distrito_slug('Moratalaz'), 'Moratalaz'),
  (homes.radar_distrito_slug('Ciudad Lineal'), 'Ciudad Lineal'),
  (homes.radar_distrito_slug('Hortaleza'), 'Hortaleza'),
  (homes.radar_distrito_slug('Villaverde'), 'Villaverde'),
  (homes.radar_distrito_slug('Villa de Vallecas'), 'Villa de Vallecas'),
  (homes.radar_distrito_slug('Vicálvaro'), 'Vicálvaro'),
  (homes.radar_distrito_slug('San Blas-Canillejas'), 'San Blas-Canillejas'),
  (homes.radar_distrito_slug('Barajas'), 'Barajas')
ON CONFLICT (slug) DO UPDATE SET nombre = EXCLUDED.nombre;

CREATE TABLE IF NOT EXISTS homes.radar_madrid_punto (
  distrito text NOT NULL REFERENCES homes.radar_distrito(slug),
  geom public.geometry(Point, 4326) NOT NULL
);
REVOKE ALL ON homes.radar_madrid_punto FROM PUBLIC, anon, authenticated;
TRUNCATE homes.radar_madrid_punto;
INSERT INTO homes.radar_madrid_punto (distrito, geom)
SELECT d.slug, public.ST_SetSRID(public.ST_MakePoint(i.lng, i.lat), 4326)
FROM homes.inmueble i JOIN homes.radar_distrito d ON d.slug = homes.radar_distrito_slug(i.distrito)
WHERE i.lat IS NOT NULL AND i.lng IS NOT NULL;
CREATE INDEX IF NOT EXISTS radar_madrid_punto_geom ON homes.radar_madrid_punto USING gist (geom);
ANALYZE homes.radar_madrid_punto;

-- Distrito de una ficha de Madrid capital (null fuera de Madrid o sin datos).
CREATE OR REPLACE FUNCTION homes.radar_distrito_de(p_municipio text, p_distrito text, p_lat double precision, p_lng double precision, p_exacta boolean)
RETURNS text
LANGUAGE sql
STABLE
SET search_path = homes, public, pg_catalog
AS $$
  SELECT CASE WHEN p_municipio IS DISTINCT FROM 'madrid' THEN NULL ELSE COALESCE(
    (SELECT d.slug FROM homes.radar_distrito d WHERE d.slug = homes.radar_distrito_slug(p_distrito)),
    (SELECT p.distrito FROM homes.radar_madrid_punto p
     WHERE p_exacta AND p_lat IS NOT NULL AND p_lng IS NOT NULL
       AND public.ST_DWithin(p.geom, public.ST_SetSRID(public.ST_MakePoint(p_lng, p_lat), 4326), 0.01)
     ORDER BY p.geom OPERATOR(public.<->) public.ST_SetSRID(public.ST_MakePoint(p_lng, p_lat), 4326)
     LIMIT 1)) END;
$$;
REVOKE ALL ON FUNCTION homes.radar_distrito_de(text, text, double precision, double precision, boolean) FROM PUBLIC, anon, authenticated;

ALTER TABLE homes.radar_indice ADD COLUMN IF NOT EXISTS distrito text;

CREATE OR REPLACE FUNCTION homes.radar_indice_sincronizar(p_plan_ids text[], p_fuentes text[] DEFAULT ARRAY['licencia'::text, 'anuncio'::text])
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
AS $f$
DECLARE
  v_ids text[] := COALESCE(p_plan_ids, '{}');
  v_cambiadas text[];
  v_borradas text[];
  v_eventos integer;
BEGIN
  DROP TABLE IF EXISTS radar_indice_nuevo;
  CREATE TEMP TABLE radar_indice_nuevo ON COMMIT DROP AS
  SELECT f.id, f.fuente,
    (f.es_urbanismo AND f.clase = 'operacion' AND f.principal AND NOT ('hace:no_urbanistico' = ANY (COALESCE(e.etiquetas, '{}')))) IS TRUE AS operacion,
    f.titulo, f.municipio, f.municipio_slug, f.provincia, f.lat, f.lng, COALESCE(f.ubicacion_exacta, false) AS ubicacion_exacta,
    f.etapa, f.instrumento, COALESCE(f.usos, '{}') AS usos, f.viviendas,
    GREATEST(f.superficie_m2, f.edificabilidad_m2) AS sup_max, COALESCE(f.tiene_promotor, false) AS tiene_promotor,
    f.hito_fecha, COALESCE(f.completitud, 0) AS completitud, left(COALESCE(f.buscar, ''), 600) AS buscar,
    COALESCE(e.etiquetas, '{}') AS etiquetas,
    homes.radar_distrito_de(f.municipio_slug, l.distrito, f.lat, f.lng, COALESCE(f.ubicacion_exacta, false)) AS distrito
  FROM homes.radar_ficha f
  LEFT JOIN homes.radar_etiqueta e ON e.id = f.id
  LEFT JOIN homes.radar_licencia l ON f.fuente = 'licencia' AND l.id = f.id
  WHERE f.fuente = ANY (p_fuentes) OR (f.fuente = 'planeamiento' AND f.id = ANY (v_ids));
  ALTER TABLE radar_indice_nuevo ADD PRIMARY KEY (id);

  WITH b AS (
    DELETE FROM homes.radar_indice i
    WHERE (i.fuente = ANY (p_fuentes) OR (i.fuente = 'planeamiento' AND i.id = ANY (v_ids)))
      AND NOT EXISTS (SELECT 1 FROM radar_indice_nuevo n WHERE n.id = i.id)
    RETURNING i.id)
  SELECT array_agg(id) INTO v_borradas FROM b;

  WITH w AS (
    INSERT INTO homes.radar_indice AS i
    SELECT * FROM radar_indice_nuevo
    ON CONFLICT (id) DO UPDATE SET
      fuente = EXCLUDED.fuente,
    operacion = EXCLUDED.operacion,
    titulo = EXCLUDED.titulo,
    municipio = EXCLUDED.municipio,
    municipio_slug = EXCLUDED.municipio_slug,
    provincia = EXCLUDED.provincia,
    lat = EXCLUDED.lat,
    lng = EXCLUDED.lng,
    ubicacion_exacta = EXCLUDED.ubicacion_exacta,
    etapa = EXCLUDED.etapa,
    instrumento = EXCLUDED.instrumento,
    usos = EXCLUDED.usos,
    viviendas = EXCLUDED.viviendas,
    sup_max = EXCLUDED.sup_max,
    tiene_promotor = EXCLUDED.tiene_promotor,
    hito_fecha = EXCLUDED.hito_fecha,
    completitud = EXCLUDED.completitud,
    buscar = EXCLUDED.buscar,
    etiquetas = EXCLUDED.etiquetas,
    distrito = EXCLUDED.distrito
    WHERE (i.fuente, i.operacion, i.titulo, i.municipio, i.municipio_slug, i.provincia, i.lat, i.lng, i.ubicacion_exacta, i.etapa, i.instrumento, i.usos, i.viviendas, i.sup_max, i.tiene_promotor, i.hito_fecha, i.completitud, i.buscar, i.etiquetas, i.distrito) IS DISTINCT FROM (EXCLUDED.fuente, EXCLUDED.operacion, EXCLUDED.titulo, EXCLUDED.municipio, EXCLUDED.municipio_slug, EXCLUDED.provincia, EXCLUDED.lat, EXCLUDED.lng, EXCLUDED.ubicacion_exacta, EXCLUDED.etapa, EXCLUDED.instrumento, EXCLUDED.usos, EXCLUDED.viviendas, EXCLUDED.sup_max, EXCLUDED.tiene_promotor, EXCLUDED.hito_fecha, EXCLUDED.completitud, EXCLUDED.buscar, EXCLUDED.etiquetas, EXCLUDED.distrito)
    RETURNING i.id)
  SELECT array_agg(id) INTO v_cambiadas FROM w;

  v_eventos := homes.radar_eventos(v_cambiadas);

  IF v_cambiadas IS NOT NULL OR v_borradas IS NOT NULL OR NOT EXISTS (SELECT 1 FROM homes.radar_cache WHERE clave = 'opciones') THEN
    PERFORM homes.radar_cache_opciones();
  END IF;

  RETURN jsonb_build_object('recalculadas', cardinality(v_ids), 'cambiadas', COALESCE(cardinality(v_cambiadas), 0),
    'borradas', COALESCE(cardinality(v_borradas), 0), 'eventos', v_eventos);
END;
$f$
;

CREATE OR REPLACE FUNCTION homes.radar_buscar(p jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
AS $f$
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
$f$
;

CREATE OR REPLACE FUNCTION homes.radar_cache_opciones()
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
AS $f$
BEGIN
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
      'etiquetas', COALESCE((SELECT jsonb_object_agg(t, jsonb_build_object('total', n, 'novedades', nov))
        FROM (SELECT t, count(*) n, count(*) FILTER (WHERE hito_fecha >= current_date - 365) nov
              FROM homes.radar_indice, unnest(etiquetas) t WHERE operacion GROUP BY t) x), '{}'::jsonb),
      'distritos', COALESCE((SELECT jsonb_agg(jsonb_build_object('slug', d.slug, 'nombre', d.nombre, 'total', COALESCE(x.n, 0), 'novedades', COALESCE(x.nov, 0)) ORDER BY d.nombre)
        FROM homes.radar_distrito d
        LEFT JOIN (SELECT distrito, count(*) n, count(*) FILTER (WHERE hito_fecha >= current_date - 365) nov
                   FROM homes.radar_indice WHERE operacion AND distrito IS NOT NULL GROUP BY distrito) x ON x.distrito = d.slug), '[]'::jsonb),
      'instrumentos', (SELECT COALESCE(jsonb_agg(v ORDER BY v), '[]'::jsonb) FROM (SELECT DISTINCT instrumento v FROM homes.radar_indice WHERE operacion AND instrumento IS NOT NULL) x)
    ), now()
    FROM homes.radar_indice WHERE operacion
    ON CONFLICT (clave) DO UPDATE SET datos = EXCLUDED.datos, generado_at = EXCLUDED.generado_at;
END;
$f$
;

-- Distrito de unas fichas (para comprobar la zona al abrir una ficha suelta).
CREATE OR REPLACE FUNCTION public.radar_distritos(p_ids text[])
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  SELECT COALESCE(jsonb_object_agg(id, distrito), '{}'::jsonb) FROM homes.radar_indice WHERE id = ANY (p_ids[1:1000]) AND distrito IS NOT NULL;
$$;
REVOKE ALL ON FUNCTION public.radar_distritos(text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_distritos(text[]) TO service_role;

-- Zonas guardadas: los distritos se guardan como {type: 'distrito', value: slug}.
-- La carga inicial de radar_indice.distrito se hace por tandas desde fuera
-- (UPDATE ... WHERE municipio_slug = 'madrid'), después el índice y la caché.
