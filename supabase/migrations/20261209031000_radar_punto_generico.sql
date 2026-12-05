-- Radar: puntos genéricos del portal (no cuentan como ubicación exacta).
--
-- Algunos portales municipales dan a muchos expedientes la misma geometría
-- por defecto (coord_source = portal_geometry_centroid): por ejemplo, 110
-- ámbitos de Villena en un mismo punto, incluido «Reparto de mascarillas».
-- Medido en prod el 5-dic-2026: con 15 o más ámbitos distintos por punto
-- hay 5 puntos y 312 proyectos (Villena 110, Calahorra 48, Molina de
-- Segura 44 y 22, Benidorm 16). Con umbrales más
-- bajos caen ámbitos reales (APE/APR de Madrid con varias fichas). Los 77
-- planos de Leganés en un punto son 3 ámbitos y no se tocan.
--
-- Ámbito = asunto de la investigación vigente; si no hay, sector_geo_key,
-- sector_key o el propio proyecto.
--
-- Esta migración crea la tabla y su mantenimiento incremental. La condición
-- que la usa va en homes.radar_plan_calcular (migración integrada de la
-- ficha):
--   (t.lat_ambito IS NOT NULL AND t.ubicacion_precisa
--    AND NOT EXISTS (SELECT 1 FROM homes.radar_punto_generico g
--                    WHERE g.lat = t.lat_ambito AND g.lng = t.lng_ambito)) AS ubicacion_exacta
-- Orden: esta migración antes que la integrada (20261209050000), que valida la
-- tabla al crear radar_plan_calcular. Las fichas afectadas las recalcula el
-- recálculo único de la integrada (db/radar_ficha_backfill.py), sin avisos:
-- NO ejecutar radar_punto_generico_encolar() en esta puesta en marcha (el cron
-- las recalcularía contra un radar_estado antiguo y daría avisos falsos).
--
-- Antes de aplicar: radar_refrescar y radar_refrescar_todo se redefinen sobre
-- la versión de prod del 5-dic-2026. Comprobar que no han cambiado:
--   md5(pg_get_functiondef('homes.radar_refrescar'::regproc))      = 56ba701a0305077974c279d14abab83c
--   md5(pg_get_functiondef('homes.radar_refrescar_todo'::regproc)) = 3b01b3830d7e1dbfb1ef9d433f602b0b
-- Si difieren, rehacer sobre la versión de prod (solo se añade la primera línea PERFORM).

CREATE TABLE IF NOT EXISTS homes.radar_punto_generico (
  lat double precision NOT NULL,
  lng double precision NOT NULL,
  municipio_slug text,
  ambitos integer NOT NULL,
  calculado_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (lat, lng)
);
REVOKE ALL ON homes.radar_punto_generico FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_punto_generico TO service_role;

-- Umbral único, para cambiarlo en un solo sitio.
CREATE OR REPLACE FUNCTION homes.radar_punto_generico_umbral()
RETURNS integer LANGUAGE sql IMMUTABLE AS $$ SELECT 15 $$;

-- Proyectos con ubicación precisa en un punto (por los índices de coordenadas
-- de proyecto: idx_homes_proyecto_coords e idx_homes_proyecto_centroid).
CREATE OR REPLACE FUNCTION homes.radar_punto_proyectos(p_lat double precision, p_lng double precision)
RETURNS TABLE (id text, municipio_slug text, ambito text)
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
  SELECT p.id, p.municipio_slug,
    COALESCE(i.asunto_id::text, p.sector_geo_key, p.sector_key, p.id) AS ambito
  FROM homes.proyecto p
  LEFT JOIN homes.proyecto_investigacion_actual a ON a.proyecto_id = p.id
  LEFT JOIN homes.proyecto_investigacion i ON i.id = a.investigacion_id
  WHERE ((p.lat = p_lat AND p.lng = p_lng)
      OR (p.lat IS NULL AND p.centroid_lat = p_lat AND p.centroid_lng = p_lng))
    AND homes.radar_ubicacion_precisa(p.coord_source, p.has_geometry);
$$;
REVOKE ALL ON FUNCTION homes.radar_punto_proyectos(double precision, double precision) FROM PUBLIC, anon, authenticated;

-- Recalcula los puntos dados y devuelve cuántos entraron o salieron de la
-- tabla. Con p_encolar, si un punto entra o sale de la
-- tabla, encola los proyectos que están en él (salvo p_excluir, que ya se van
-- a recalcular).
CREATE OR REPLACE FUNCTION homes.radar_punto_generico_puntos(p_lat double precision[], p_lng double precision[], p_excluir text[] DEFAULT '{}', p_encolar boolean DEFAULT true)
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  r record;
  v_n integer;
  v_mun text;
  v_era boolean;
  v_cambios integer := 0;
BEGIN
  FOR r IN SELECT DISTINCT x.lat, x.lng FROM unnest(p_lat, p_lng) AS x(lat, lng) WHERE x.lat IS NOT NULL AND x.lng IS NOT NULL LOOP
    SELECT count(DISTINCT q.ambito), min(q.municipio_slug) INTO v_n, v_mun FROM homes.radar_punto_proyectos(r.lat, r.lng) q;
    v_era := EXISTS (SELECT 1 FROM homes.radar_punto_generico g WHERE g.lat = r.lat AND g.lng = r.lng);
    IF v_n >= homes.radar_punto_generico_umbral() THEN
      INSERT INTO homes.radar_punto_generico AS g (lat, lng, municipio_slug, ambitos)
      VALUES (r.lat, r.lng, v_mun, v_n)
      ON CONFLICT (lat, lng) DO UPDATE SET ambitos = EXCLUDED.ambitos, municipio_slug = EXCLUDED.municipio_slug, calculado_at = now()
      WHERE g.ambitos IS DISTINCT FROM EXCLUDED.ambitos;
    ELSIF v_era THEN
      DELETE FROM homes.radar_punto_generico g WHERE g.lat = r.lat AND g.lng = r.lng;
    END IF;
    IF v_era IS DISTINCT FROM (v_n >= homes.radar_punto_generico_umbral()) THEN
      v_cambios := v_cambios + 1;
      IF p_encolar THEN
        INSERT INTO homes.radar_cola (proyecto_id)
        SELECT q.id FROM homes.radar_punto_proyectos(r.lat, r.lng) q
        WHERE NOT (q.id = ANY (COALESCE(p_excluir, '{}')))
        ON CONFLICT DO NOTHING;
      END IF;
    END IF;
  END LOOP;
  RETURN v_cambios;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_punto_generico_puntos(double precision[], double precision[], text[], boolean) FROM PUBLIC, anon, authenticated;

-- Incremental: los puntos de los proyectos de la cola, el nuevo (proyecto) y
-- el anterior (radar_ficha_plan), para que un proyecto que se va de un punto
-- también lo recalcule. Lee la cola sin vaciarla: luego la vacía
-- radar_plan_actualizar.
CREATE OR REPLACE FUNCTION homes.radar_punto_generico_actualizar()
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_ids text[];
  v_lat double precision[];
  v_lng double precision[];
BEGIN
  SELECT array_agg(proyecto_id) INTO v_ids FROM homes.radar_cola;
  IF v_ids IS NULL THEN RETURN 0; END IF;
  SELECT array_agg(x.lat), array_agg(x.lng) INTO v_lat, v_lng FROM (
    SELECT COALESCE(p.lat, p.centroid_lat) AS lat, COALESCE(p.lng, p.centroid_lng) AS lng
    FROM homes.proyecto p WHERE p.id = ANY (v_ids)
    UNION
    SELECT f.lat, f.lng FROM homes.radar_ficha_plan f WHERE f.id = ANY (v_ids)
  ) x;
  RETURN homes.radar_punto_generico_puntos(v_lat, v_lng, v_ids);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_punto_generico_actualizar() FROM PUBLIC, anon, authenticated;

-- Completo: candidatos = puntos de radar_ficha_plan con 15 o más fichas (las
-- fichas genéricas conservan su punto, así que siguen siendo candidatos), más
-- los que ya están en la tabla. Recorre radar_ficha_plan (tabla estrecha), no
-- proyecto. No encola: se usa en la carga inicial y en radar_refrescar_todo,
-- que ya lo recalcula todo.
CREATE OR REPLACE FUNCTION homes.radar_punto_generico_todo()
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_lat double precision[];
  v_lng double precision[];
BEGIN
  SELECT array_agg(x.lat), array_agg(x.lng) INTO v_lat, v_lng FROM (
    SELECT f.lat, f.lng FROM homes.radar_ficha_plan f
    WHERE f.lat IS NOT NULL
    GROUP BY f.lat, f.lng HAVING count(*) >= homes.radar_punto_generico_umbral()
    UNION
    SELECT g.lat, g.lng FROM homes.radar_punto_generico g
  ) x;
  RETURN homes.radar_punto_generico_puntos(v_lat, v_lng, '{}', false);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_punto_generico_todo() FROM PUBLIC, anon, authenticated;

-- Encola todas las fichas de los puntos genéricos. Solo para uso manual futuro
-- (p. ej. si cambia el umbral); no forma parte de la puesta en marcha.
CREATE OR REPLACE FUNCTION homes.radar_punto_generico_encolar()
RETURNS integer
LANGUAGE sql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
  WITH e AS (
    INSERT INTO homes.radar_cola (proyecto_id)
    SELECT q.id FROM homes.radar_punto_generico g CROSS JOIN LATERAL homes.radar_punto_proyectos(g.lat, g.lng) q
    ON CONFLICT DO NOTHING
    RETURNING 1)
  SELECT count(*)::integer FROM e;
$$;
REVOKE ALL ON FUNCTION homes.radar_punto_generico_encolar() FROM PUBLIC, anon, authenticated;

-- Refrescos: los puntos se actualizan antes de recalcular las fichas.
CREATE OR REPLACE FUNCTION homes.radar_refrescar()
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
DECLARE
  v_ids text[];
BEGIN
  PERFORM homes.radar_punto_generico_actualizar();
  v_ids := homes.radar_plan_actualizar(false);
  PERFORM homes.refresh_radar_anuncio();
  PERFORM homes.radar_etiquetar(v_ids || homes.radar_anuncios_sin_etiquetar());
  RETURN homes.radar_indice_sincronizar(v_ids, ARRAY['anuncio']);
END;
$function$;

CREATE OR REPLACE FUNCTION homes.radar_refrescar_todo()
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
DECLARE
  v_ids text[];
BEGIN
  PERFORM homes.radar_punto_generico_todo();
  v_ids := homes.radar_plan_actualizar(true);
  PERFORM homes.refresh_radar_anuncio();
  PERFORM homes.radar_etiquetar(v_ids || homes.radar_anuncios_sin_etiquetar());
  RETURN homes.radar_indice_sincronizar(v_ids);
END;
$function$;

-- Carga inicial (no encola nada). Esperado el 5-dic-2026: 5 puntos.
SELECT homes.radar_punto_generico_todo() AS puntos_que_entran;
SELECT count(*) AS puntos_genericos, sum(ambitos) AS ambitos FROM homes.radar_punto_generico;
