-- Revisión de la búsqueda unificada (20261208020000), tras revisión adversarial:
--
-- 1. Planes por distritos de Madrid: licencia_indice guarda el distrito tal cual
--    («CENTRO») y las zonas usan el slug («centro»). Nueva columna distrito_slug
--    con índice; la zona solo compara los brazos que tienen valores.
-- 2. Palabras con punto («s.l», «1.5») no tienen trigramas y obligaban a recorrer
--    la tabla: se cortan por cualquier carácter no alfanumérico.
-- 3. Palabras muy frecuentes (> 20.000 licencias): se recorre el índice de fechas
--    filtrando el texto (encuentra las 1.001 más recientes enseguida). Las poco
--    frecuentes siguen yendo por trigramas.
-- 4. Orden por distancia: las 1.001 más cercanas, no las 1.001 más recientes.
-- 5. Disparadores SECURITY DEFINER (la ingesta puede escribir con otro rol), sin
--    reescribir filas que no cambian, y resincronización al cambiar un inmueble.
-- 6. radar_ficha_desbloquear: un límite nulo no significa «sin límite».
-- La carga de distrito_slug y los índices (distrito y GiST de puntos) se hacen fuera,
-- por tramos y CONCURRENTLY:
--   CREATE INDEX CONCURRENTLY licencia_indice_distrito ON homes.licencia_indice (distrito_slug, fecha DESC NULLS LAST) WHERE distrito_slug IS NOT NULL;
--   CREATE INDEX CONCURRENTLY licencia_indice_punto ON homes.licencia_indice USING gist (point(lng, lat)) WHERE lat IS NOT NULL;

ALTER TABLE homes.licencia_indice ADD COLUMN IF NOT EXISTS distrito_slug text;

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
    -- Fechas imposibles (años mal escritos, p. ej. 8202) no deben salir como las más recientes.
    (SELECT CASE WHEN d > current_date + 31 THEN NULL ELSE d END
       FROM COALESCE(homes.radar_fecha(l.fecha_concesion), homes.radar_fecha(l.fecha_alta)) AS d),
    left(NULLIF(btrim(l.tipo_expediente), ''), 200),
    left(NULLIF(btrim(l.uso), ''), 120),
    left(NULLIF(btrim(l.procedimiento), ''), 160),
    left(COALESCE(NULLIF(regexp_replace(btrim(l.objeto), '\s+', ' ', 'g'), ''), NULLIF(btrim(l.tipo_expediente), ''), 'Licencia'), 400),
    left(NULLIF(btrim(i.direccion), ''), 240),
    CASE WHEN l.interesado ~* '(\m|,\s*)(s\.?\s?l\.?u?|s\.?\s?a\.?u?|sdad|ltda|s\.?\s?coop)\.?\s*$|\m(sociedad|cooperativa|fundaci[oó]n|empresa municipal|ayuntamiento)\M'
      THEN left(btrim(l.interesado), 160) END,
    l.proyecto_id,
    left(homes.radar_plano(concat_ws(' ', l.objeto, l.tipo_expediente, l.uso, i.direccion, i.distrito, m.nombre)), 1200),
    homes.radar_distrito_slug(i.distrito)
  FROM homes.licencia l
  LEFT JOIN homes.inmueble i ON i.id = l.inmueble_id
  LEFT JOIN homes.municipio m ON m.slug = l.municipio_slug
  LEFT JOIN homes.radar_municipio_provincia mp ON mp.slug = l.municipio_slug
  WHERE l.id = p_id;
$$;

-- La carga por tramos ya no hace falta para altas nuevas (las hace el disparador),
-- pero se conserva coherente con la fila completa por si hay que rehacer el índice.
CREATE OR REPLACE FUNCTION homes.licencia_indice_cargar(p_desde bigint, p_hasta bigint)
RETURNS integer
LANGUAGE plpgsql
SET search_path = homes, extensions, pg_catalog
AS $$
DECLARE v_id bigint; v_n integer := 0; r homes.licencia_indice;
BEGIN
  FOR v_id IN SELECT id FROM homes.licencia WHERE id BETWEEN p_desde AND p_hasta LOOP
    r := homes.licencia_indice_fila(v_id);
    INSERT INTO homes.licencia_indice VALUES (r.*) ON CONFLICT (id) DO NOTHING;
    v_n := v_n + 1;
  END LOOP;
  RETURN v_n;
END;
$$;

CREATE OR REPLACE FUNCTION homes.licencia_indice_guardar(p_id bigint)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, extensions, pg_catalog
AS $$
DECLARE r homes.licencia_indice;
BEGIN
  r := homes.licencia_indice_fila(p_id);
  IF r.id IS NULL THEN RETURN; END IF;
  INSERT INTO homes.licencia_indice AS t VALUES (r.*)
  ON CONFLICT (id) DO UPDATE SET
    municipio_slug = EXCLUDED.municipio_slug, municipio = EXCLUDED.municipio, provincia = EXCLUDED.provincia,
    distrito = EXCLUDED.distrito, lat = EXCLUDED.lat, lng = EXCLUDED.lng, fecha = EXCLUDED.fecha,
    tipo = EXCLUDED.tipo, uso = EXCLUDED.uso, procedimiento = EXCLUDED.procedimiento, titulo = EXCLUDED.titulo,
    direccion = EXCLUDED.direccion, titular = EXCLUDED.titular, proyecto_id = EXCLUDED.proyecto_id, buscar = EXCLUDED.buscar,
    distrito_slug = EXCLUDED.distrito_slug
  -- Sin cambios no se reescribe la fila (ni se tocan los trigramas).
  WHERE (t.*) IS DISTINCT FROM (EXCLUDED.*);
END;
$$;

CREATE OR REPLACE FUNCTION homes.licencia_indice_sincronizar()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, extensions, pg_catalog
AS $$
BEGIN
  PERFORM homes.licencia_indice_guardar(NEW.id);
  RETURN NULL;
END;
$$;

CREATE OR REPLACE FUNCTION homes.licencia_indice_borrar()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
BEGIN
  DELETE FROM homes.licencia_indice WHERE id = OLD.id;
  RETURN NULL;
END;
$$;

-- Un inmueble geocodificado o renombrado actualiza sus licencias (índice por inmueble_id).
CREATE OR REPLACE FUNCTION homes.licencia_indice_inmueble()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, extensions, pg_catalog
AS $$
DECLARE v_id bigint;
BEGIN
  FOR v_id IN SELECT id FROM homes.licencia WHERE inmueble_id = NEW.id LOOP
    PERFORM homes.licencia_indice_guardar(v_id);
  END LOOP;
  RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS licencia_indice_inmueble ON homes.inmueble;
CREATE TRIGGER licencia_indice_inmueble
  AFTER UPDATE OF direccion, distrito, lat, lng ON homes.inmueble
  FOR EACH ROW WHEN (OLD.direccion IS DISTINCT FROM NEW.direccion OR OLD.distrito IS DISTINCT FROM NEW.distrito
    OR OLD.lat IS DISTINCT FROM NEW.lat OR OLD.lng IS DISTINCT FROM NEW.lng)
  EXECUTE FUNCTION homes.licencia_indice_inmueble();

REVOKE ALL ON FUNCTION homes.licencia_indice_guardar(bigint), homes.licencia_indice_sincronizar(),
  homes.licencia_indice_borrar(), homes.licencia_indice_inmueble() FROM PUBLIC, anon, authenticated;

-- Búsqueda de licencias (ver cabecera).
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
  v_zona text[] := ARRAY[]::text[];
  v_texto text[] := ARRAY[]::text[];
  v_order text := 'i.fecha DESC NULLS LAST, i.id DESC';
  -- Orden con el que se eligen las 1.001 de la base (por distancia: vecino más cercano en el índice GiST).
  v_order_base text;
  v_frecuente boolean := false;
  v_palabra text;
  v_out jsonb;
BEGIN
  IF jsonb_typeof(p->'cerca') = 'object' AND (p->'cerca'->>'lat') ~ '^-?\d+(\.\d+)?$' AND (p->'cerca'->>'lng') ~ '^-?\d+(\.\d+)?$' THEN
    v_lat := (p->'cerca'->>'lat')::double precision;
    v_lng := (p->'cerca'->>'lng')::double precision;
    v_radio := LEAST(GREATEST(COALESCE(CASE WHEN p->'cerca'->>'radio' ~ '^\d{1,5}$' THEN (p->'cerca'->>'radio')::double precision END, 500), 100), 3000);
    -- Recuadro por el índice GiST de puntos (licencia_indice_punto) y distancia real después.
    v_w := v_w || format('i.lat IS NOT NULL AND point(i.lng, i.lat) <@ box(point(%s, %s), point(%s, %s))',
      v_lng - v_radio / (111000.0 * cos(radians(v_lat))), v_lat - v_radio / 111000.0,
      v_lng + v_radio / (111000.0 * cos(radians(v_lat))), v_lat + v_radio / 111000.0);
    v_w := v_w || format('homes.haversine_m(%s, %s, i.lng, i.lat) <= %s', v_lng, v_lat, v_radio);
    IF p->>'orden' = 'distancia' THEN
      v_order := format('homes.haversine_m(%s, %s, i.lng, i.lat), i.fecha DESC NULLS LAST, i.id DESC', v_lng, v_lat);
      v_order_base := format('point(i.lng, i.lat) <-> point(%s, %s)', v_lng, v_lat);
    END IF;
  END IF;
  -- Zona del plan: solo los brazos con valores, cada uno con su índice.
  IF cardinality(v_zp) > 0 THEN v_zona := v_zona || format('i.provincia = ANY (%L::text[])', v_zp); END IF;
  IF cardinality(v_zm) > 0 THEN v_zona := v_zona || format('i.municipio_slug = ANY (%L::text[])', v_zm); END IF;
  IF cardinality(v_zd) > 0 THEN v_zona := v_zona || format('i.distrito_slug = ANY (%L::text[])', v_zd); END IF;
  IF cardinality(v_zona) > 0 THEN v_w := v_w || ('(' || array_to_string(v_zona, ' OR ') || ')'); END IF;
  IF NULLIF(p->>'provincia', '') IS NOT NULL THEN v_w := v_w || format('i.provincia = %L', p->>'provincia'); END IF;
  IF NULLIF(p->>'municipio', '') IS NOT NULL THEN v_w := v_w || format('i.municipio_slug = %L', p->>'municipio'); END IF;
  IF v_desde IS NOT NULL THEN v_w := v_w || format('i.fecha >= %L::date', v_desde); END IF;
  IF v_hasta IS NOT NULL THEN v_w := v_w || format('i.fecha <= %L::date', v_hasta); END IF;
  -- Palabras alfanuméricas de 3 o más caracteres: todas tienen trigramas.
  FOR v_palabra IN
    SELECT w FROM regexp_split_to_table(homes.radar_plano(left(COALESCE(p->>'q', ''), 200)), '[^a-z0-9]+') AS w WHERE length(w) >= 3 LIMIT 8
  LOOP
    v_texto := v_texto || format('t.buscar LIKE %L', '%' || v_palabra || '%');
  END LOOP;
  IF cardinality(v_texto) > 0 THEN
    -- ¿Más de 20.000 coincidencias? Entonces conviene recorrer las fechas filtrando el texto.
    EXECUTE format('SELECT count(*) > 20000 FROM (SELECT 1 FROM homes.licencia_indice t WHERE %s LIMIT 20001) x',
      array_to_string(v_texto, ' AND ')) INTO v_frecuente;
    IF v_frecuente THEN
      v_w := v_w || replace(array_to_string(v_texto, ' AND '), 't.buscar', 'i.buscar');
    ELSE
      v_w := v_w || format('i.id IN (SELECT t.id FROM homes.licencia_indice t WHERE %s)', array_to_string(v_texto, ' AND '));
    END IF;
  END IF;

  EXECUTE format($q$
    WITH base AS MATERIALIZED (
      SELECT i.id, i.titulo, i.tipo, i.uso, i.procedimiento, i.direccion, i.distrito, i.municipio, i.municipio_slug,
        i.provincia, i.fecha, i.lat, i.lng, i.titular, i.proyecto_id
      FROM homes.licencia_indice i WHERE %1$s ORDER BY %7$s LIMIT 1001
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
        FROM (SELECT * FROM base i ORDER BY %2$s OFFSET %5$s LIMIT %3$s) x), '[]'::jsonb),
      'puntos', %6$s
    )$q$,
    array_to_string(v_w, ' AND '),
    v_order,
    v_por,
    v_pagina,
    (v_pagina - 1) * v_por,
    CASE WHEN v_mapa THEN $m$COALESCE((SELECT jsonb_agg(jsonb_build_object('id', 'licencia-' || b.id, 'titulo', b.titulo, 'lat', b.lat, 'lng', b.lng, 'tipo', b.tipo, 'fecha', b.fecha))
      FROM (SELECT * FROM base WHERE lat IS NOT NULL LIMIT 1000) b), '[]'::jsonb)$m$ ELSE 'NULL::jsonb' END,
    COALESCE(v_order_base, v_order)
  ) INTO v_out;
  RETURN v_out;
END;
$$;

-- Desbloqueos: un límite nulo cuenta como cero, nunca como ilimitado.
CREATE OR REPLACE FUNCTION public.radar_ficha_desbloquear(p_user uuid, p_proyecto text, p_limite integer)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_mes date := homes.radar_mes_actual();
  v_usados integer;
BEGIN
  IF p_proyecto IS NULL OR length(p_proyecto) NOT BETWEEN 1 AND 200 THEN
    RAISE EXCEPTION 'proyecto no válido';
  END IF;
  PERFORM pg_advisory_xact_lock(hashtextextended('radar_ficha_desbloqueo:' || p_user::text, 0));
  IF EXISTS (SELECT 1 FROM homes.radar_ficha_desbloqueo WHERE user_id = p_user AND mes = v_mes AND proyecto_id = p_proyecto) THEN
    SELECT count(*) INTO v_usados FROM homes.radar_ficha_desbloqueo WHERE user_id = p_user AND mes = v_mes;
    RETURN jsonb_build_object('ok', true, 'ya', true, 'usados', v_usados);
  END IF;
  SELECT count(*) INTO v_usados FROM homes.radar_ficha_desbloqueo WHERE user_id = p_user AND mes = v_mes;
  IF p_limite IS NULL OR v_usados >= p_limite THEN
    RETURN jsonb_build_object('ok', false, 'ya', false, 'usados', v_usados);
  END IF;
  INSERT INTO homes.radar_ficha_desbloqueo (user_id, proyecto_id, mes) VALUES (p_user, p_proyecto, v_mes);
  RETURN jsonb_build_object('ok', true, 'ya', false, 'usados', v_usados + 1);
END;
$$;

-- Limpieza de las fechas imposibles ya cargadas.
UPDATE homes.licencia_indice SET fecha = NULL WHERE fecha > current_date + 31;
