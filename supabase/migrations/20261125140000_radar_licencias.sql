-- Radar: licencias de obra relevantes (Madrid y Valladolid) como operaciones
-- del catálogo, en fase «Edificación».
--
-- homes.licencia pesa más de 1 GB (raw_json) y tiene unas 260.000 filas, casi
-- todas obras menores y aperturas de locales. Para no recorrerla en cada
-- refresco del radar:
--   * homes.radar_licencia guarda solo las licencias seleccionadas (pocos miles
--     de filas). homes.refresh_radar_licencia() la rehace una vez al día.
--   * Madrid se selecciona por igualdad sobre una lista cerrada de tipos de
--     expediente (índice idx_homes_licencia_tipo) y Valladolid por municipio
--     (idx_homes_licencia_municipio_slug, unas 10.000 filas) y texto.
--   * Las fechas de texto se convierten solo en las filas ya seleccionadas.
--
-- La vista materializada del catálogo pasa a llamarse homes.radar_ficha_plan
-- (no se recalcula aquí) y homes.radar_ficha es ahora una vista que une el
-- planeamiento y las licencias, con la columna `fuente`. Las funciones que leen
-- homes.radar_ficha por nombre (búsqueda, opciones, avisos) siguen igual.
--
-- Las filas de licencias llevan reglas = 2: el siguiente refresco del radar
-- rehace la referencia de cambios sin generar avisos por la carga inicial.

CREATE TABLE IF NOT EXISTS homes.radar_licencia (
  id text PRIMARY KEY,                 -- 'lic-' || homes.licencia.id
  licencia_id bigint NOT NULL,
  tipo text NOT NULL,                  -- Obra nueva, Primera ocupación, Demolición…
  titulo text NOT NULL,
  resumen text,
  municipio text,
  municipio_slug text NOT NULL,
  provincia text,
  lat double precision,
  lng double precision,
  usos text[] NOT NULL DEFAULT '{}',
  viviendas double precision,
  promotor text,                       -- solo si el titular es una empresa
  hito text NOT NULL,
  hito_fecha date,
  fecha_solicitud date,
  fecha_concesion date,
  direccion text,
  distrito text,
  expediente text,
  procedimiento text,
  tipo_expediente text,
  descripcion text,
  enlace text,
  fuente_nombre text NOT NULL,
  buscar text NOT NULL,
  completitud integer NOT NULL,
  generado_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS radar_licencia_fecha ON homes.radar_licencia (hito_fecha DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS radar_licencia_municipio ON homes.radar_licencia (municipio_slug);
REVOKE ALL ON homes.radar_licencia FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_licencia TO service_role;

-- Tipos de expediente de Madrid que interesan, con su categoría. Los demás
-- (declaraciones responsables de obra menor, actividad, funcionamiento,
-- licencias básicas…) se quedan fuera.
CREATE OR REPLACE FUNCTION homes.radar_licencia_tipo_madrid(p_tipo text)
RETURNS text
LANGUAGE sql
IMMUTABLE
AS $$
  SELECT CASE
    WHEN p_tipo IN ('Declaración Responsable - Primera Ocupación', 'PRIMERA OCUPACIÓN Y FUNCIONAMIENTO',
      'Licencia de 1ª ocupación y funcionamiento', 'PRIMERA OCUPACIÓN') THEN 'Primera ocupación'
    WHEN p_tipo IN ('OBRAS DE NUEVA PLANTA', 'OBRAS DE NUEVA PLANTA/IMPLANATACIÓN DE NUEVA ACTIVIDAD',
      'OBRAS NUEVA PLANTA/IMP. NUEVA ACT.', 'NUEVA EDIFICACIÓN ESPECIALES DE RECUPERACIÓN TIPOLÓGICA',
      'OBRAS NUEVA EDIFICACIÓN CON SUSTITUCIÓN', 'OBRAS DE NUEVA EDIFICACIÓN ESPECIALES DE RECONSTRUCCIÓN',
      'OBRAS NUEVA EDIFICACIÓN POR AMPLIACIÓN', 'OBRAS DE SUSTITUCIÓN', 'OBRAS SUSTITUCIÓN/IMPL. NUEVA ACTIVID') THEN 'Obra nueva'
    WHEN p_tipo IN ('PA Demolición total', 'OBRAS DE DEMOLICIÓN TOTAL', 'DEMOLICIÓN TOTAL') THEN 'Demolición'
    WHEN p_tipo IN ('OC Obras transformación locales en viviendas', 'OBRAS DE TRASFORMACION DE LOCALES EN VIVIENDAS.') THEN 'Local a vivienda'
    WHEN p_tipo IN ('OBRAS DE REESTRUCTURACIÓN GENERAL', 'OBRAS DE REESTRUCTURACIÓN TOTAL',
      'OBRAS DE REESTRUCTURACIÓN GENERAL/MODIFICACIÓN DE ACTIVIDAD', 'OBRAS DE REESTRUCTURACIÓN GENERAL/TO.') THEN 'Rehabilitación integral'
    -- Desde 2025 Madrid no publica el tipo de obra; la licencia urbanística
    -- (no la declaración responsable) corresponde a obra mayor.
    WHEN p_tipo IN ('LICENCIA URBANÍSTICA RESIDENCIAL', 'Licencia urbanística residencial',
      'Licencia urbanística residencial sujeta a Ley 3/2024') THEN 'Obra mayor residencial'
  END;
$$;

CREATE OR REPLACE FUNCTION homes.radar_licencia_tipos_madrid()
RETURNS text[]
LANGUAGE sql
IMMUTABLE
AS $$
  SELECT ARRAY['Declaración Responsable - Primera Ocupación', 'PRIMERA OCUPACIÓN Y FUNCIONAMIENTO',
    'Licencia de 1ª ocupación y funcionamiento', 'PRIMERA OCUPACIÓN',
    'OBRAS DE NUEVA PLANTA', 'OBRAS DE NUEVA PLANTA/IMPLANATACIÓN DE NUEVA ACTIVIDAD',
    'OBRAS NUEVA PLANTA/IMP. NUEVA ACT.', 'NUEVA EDIFICACIÓN ESPECIALES DE RECUPERACIÓN TIPOLÓGICA',
    'OBRAS NUEVA EDIFICACIÓN CON SUSTITUCIÓN', 'OBRAS DE NUEVA EDIFICACIÓN ESPECIALES DE RECONSTRUCCIÓN',
    'OBRAS NUEVA EDIFICACIÓN POR AMPLIACIÓN', 'OBRAS DE SUSTITUCIÓN', 'OBRAS SUSTITUCIÓN/IMPL. NUEVA ACTIVID',
    'PA Demolición total', 'OBRAS DE DEMOLICIÓN TOTAL', 'DEMOLICIÓN TOTAL',
    'OC Obras transformación locales en viviendas', 'OBRAS DE TRASFORMACION DE LOCALES EN VIVIENDAS.',
    'OBRAS DE REESTRUCTURACIÓN GENERAL', 'OBRAS DE REESTRUCTURACIÓN TOTAL',
    'OBRAS DE REESTRUCTURACIÓN GENERAL/MODIFICACIÓN DE ACTIVIDAD', 'OBRAS DE REESTRUCTURACIÓN GENERAL/TO.',
    'LICENCIA URBANÍSTICA RESIDENCIAL', 'Licencia urbanística residencial',
    'Licencia urbanística residencial sujeta a Ley 3/2024'];
$$;

-- Valladolid publica una descripción libre de la obra.
CREATE OR REPLACE FUNCTION homes.radar_licencia_tipo_texto(p_texto text)
RETURNS text
LANGUAGE sql
IMMUTABLE
AS $$
  WITH t AS (SELECT translate(lower(COALESCE(p_texto, '')), 'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc') AS t)
  SELECT CASE
    WHEN t ~ 'primera ocupacion' AND t !~ 'fotovoltaic|placas|solar' THEN 'Primera ocupación'
    WHEN t ~ 'locales? .{0,40}(a|en|para) (uso de )?viviendas?|cambio de uso.{0,60}viviend|adecuacion (de )?local a vivienda|local a vivienda' THEN 'Local a vivienda'
    WHEN t ~ 'obra nueva|nueva planta|nueva construccion|edificio de nueva|construccion de (una |un |\d+ )?(viviendas?|edificio|vivienda unifamiliar)|promocion de \d+ viviendas' THEN 'Obra nueva'
    WHEN t ~ '^\s*(obras? de |proyecto de )?(demolicion|derribo) (total |completa )?(de|del) (la |el |un |una )?(edificio|edificacion|nave|vivienda unifamiliar|construccion|inmueble|casa)' THEN 'Demolición'
    WHEN t ~ 'rehabilitacion integral (de|del) (edificio|inmueble)|reestructuracion (general|total)' THEN 'Rehabilitación integral'
  END
  FROM t;
$$;

CREATE OR REPLACE FUNCTION homes.refresh_radar_licencia()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '5min'
AS $$
DECLARE
  v_filas integer;
BEGIN
  DROP TABLE IF EXISTS radar_licencia_nueva;
  CREATE TEMP TABLE radar_licencia_nueva ON COMMIT DROP AS
  WITH candidatas AS (
    -- Madrid: índice por tipo de expediente. Sin leer raw_json (pesa mucho).
    SELECT l.id, l.municipio_slug, l.inmueble_id, l.fecha_alta, l.fecha_concesion, l.procedimiento, l.tipo_expediente,
      l.uso, l.interesado, l.objeto, l.lat, l.lng,
      homes.radar_licencia_tipo_madrid(l.tipo_expediente) AS tipo
    FROM homes.licencia l
    WHERE l.tipo_expediente = ANY (homes.radar_licencia_tipos_madrid())
      AND l.municipio_slug = 'madrid'
    UNION ALL
    -- Valladolid: índice por municipio (unas 10.000 filas); se clasifica por la descripción.
    SELECT l.id, l.municipio_slug, l.inmueble_id, l.fecha_alta, l.fecha_concesion, l.procedimiento, l.tipo_expediente,
      l.uso, NULL, l.objeto, l.lat, l.lng,
      homes.radar_licencia_tipo_texto(l.objeto)
    FROM homes.licencia l
    WHERE l.municipio_slug = 'valladolid'
  ),
  fechas AS (
    SELECT c.*,
      CASE WHEN homes.radar_fecha(c.fecha_concesion) <= current_date THEN homes.radar_fecha(c.fecha_concesion) END AS f_concesion,
      CASE WHEN homes.radar_fecha(c.fecha_alta) <= current_date THEN homes.radar_fecha(c.fecha_alta) END AS f_solicitud
    FROM candidatas c
    WHERE c.tipo IS NOT NULL
  ),
  datos AS (
    SELECT f.*, r.url, r.expediente_raw,
      COALESCE(NULLIF(btrim(i.direccion), ''), NULLIF(btrim(r.direccion_raw), '')) AS direccion,
      initcap(lower(COALESCE(NULLIF(btrim(i.distrito), ''), NULLIF(btrim(r.distrito_raw), '')))) AS distrito,
      COALESCE(f.lat, i.lat) AS lat_ok, COALESCE(f.lng, i.lng) AS lng_ok,
      COALESCE(f.f_concesion, f.f_solicitud) AS fecha,
      -- Titular: solo empresas y entidades, nunca nombres de personas.
      CASE WHEN f.interesado ~* '(\m|,\s*)(s\.?\s?l\.?u?|s\.?\s?a\.?u?|sdad|ltda|s\.?\s?coop)\.?\s*$|\m(sociedad|cooperativa|fundaci[oó]n|empresa municipal|ayuntamiento)\M'
        THEN left(btrim(f.interesado), 160) END AS promotor,
      (regexp_match(translate(lower(COALESCE(f.objeto, '')), 'áéíóú', 'aeiou'), '(\d{1,4})\s*(viviendas|apartamentos|alojamientos)'))[1]::double precision AS viviendas
    FROM fechas f
    LEFT JOIN homes.inmueble i ON i.id = f.inmueble_id
    -- raw_json solo de las licencias ya seleccionadas, y solo si falta la dirección o es Valladolid.
    LEFT JOIN LATERAL (
      SELECT x.raw_json->>'direccion' AS direccion_raw, x.raw_json->>'distrito' AS distrito_raw, NULL::text AS url, NULL::text AS expediente_raw
      FROM homes.licencia x WHERE f.municipio_slug = 'madrid' AND i.direccion IS NULL AND x.id = f.id
      UNION ALL
      SELECT x.raw_json->>'emplazamiento', x.raw_json->>'distrito', x.raw_json->>'url', x.raw_json->>'expediente'
      FROM homes.licencia x WHERE f.municipio_slug = 'valladolid' AND x.id = f.id
    ) r ON true
    WHERE COALESCE(f.f_concesion, f.f_solicitud) >= DATE '2020-01-01'
  )
  SELECT
    'lic-' || d.id AS id, d.id AS licencia_id, d.tipo,
    left(d.tipo || COALESCE(' · ' || initcap(lower(d.direccion)), ''), 180) AS titulo,
    concat_ws(' ',
      CASE
        WHEN d.f_concesion IS NOT NULL THEN format('%s concedida el %s.', d.tipo_expediente_texto, to_char(d.f_concesion, 'DD/MM/YYYY'))
        WHEN d.f_solicitud IS NOT NULL THEN format('%s presentada el %s.', d.tipo_expediente_texto, to_char(d.f_solicitud, 'DD/MM/YYYY'))
      END,
      CASE WHEN d.municipio_slug = 'valladolid' AND d.objeto IS NOT NULL THEN 'Obra: ' || left(btrim(d.objeto), 400) || '.' END,
      CASE WHEN d.direccion IS NOT NULL THEN 'Ubicación: ' || initcap(lower(d.direccion)) || COALESCE(' (distrito ' || d.distrito || ')', '') || '.' END,
      'Fuente: ' || d.fuente_nombre || '.'
    ) AS resumen,
    COALESCE(m.nombre, initcap(d.municipio_slug)) AS municipio, d.municipio_slug,
    COALESCE(rp.provincia, m.provincia) AS provincia,
    d.lat_ok AS lat, d.lng_ok AS lng,
    CASE
      WHEN d.tipo IN ('Local a vivienda', 'Obra mayor residencial') OR d.uso ~* 'residencial|vivienda' OR d.tipo_expediente ~* 'residencial' THEN ARRAY['Residencial']
      WHEN d.uso ~* 'terciario|comercial|oficina' THEN ARRAY['Terciario']
      WHEN d.uso ~* 'industrial' THEN ARRAY['Industrial y logístico']
      WHEN d.uso ~* 'dotacional|equipamiento' THEN ARRAY['Dotacional']
      ELSE '{}'::text[]
    END AS usos,
    d.viviendas, d.promotor,
    CASE
      WHEN d.tipo = 'Primera ocupación' THEN CASE WHEN d.f_concesion IS NOT NULL THEN 'Primera ocupación concedida' ELSE 'Declaración de primera ocupación' END
      WHEN d.f_concesion IS NOT NULL THEN 'Licencia concedida: ' || lower(d.tipo)
      ELSE 'Solicitud de licencia: ' || lower(d.tipo)
    END AS hito,
    d.fecha AS hito_fecha, d.f_solicitud AS fecha_solicitud, d.f_concesion AS fecha_concesion,
    initcap(lower(d.direccion)) AS direccion, d.distrito,
    d.expediente_raw AS expediente, d.procedimiento, d.tipo_expediente,
    CASE WHEN d.municipio_slug = 'valladolid' THEN left(btrim(d.objeto), 600) END AS descripcion,
    d.url AS enlace, d.fuente_nombre,
    translate(lower(concat_ws(' ', d.tipo, d.direccion, d.distrito, m.nombre, d.promotor, d.tipo_expediente, d.objeto, 'licencia')),
      'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc') AS buscar,
    ((d.viviendas IS NOT NULL)::int + (d.promotor IS NOT NULL)::int + (d.fecha IS NOT NULL)::int + 1 + (d.lat_ok IS NOT NULL)::int) AS completitud,
    now() AS generado_at
  FROM (
    SELECT x.*,
      CASE WHEN x.municipio_slug = 'madrid' THEN 'datos abiertos del Ayuntamiento de Madrid' ELSE 'visor de licencias del Ayuntamiento de Valladolid' END AS fuente_nombre,
      CASE
        WHEN x.tipo = 'Primera ocupación' THEN 'Primera ocupación'
        WHEN x.tipo_expediente ~* '^declaraci' THEN 'Declaración responsable'
        ELSE 'Licencia'
      END AS tipo_expediente_texto
    FROM datos x
  ) d
  LEFT JOIN homes.municipio m ON m.slug = d.municipio_slug
  LEFT JOIN homes.radar_municipio_provincia rp ON rp.slug = d.municipio_slug;

  -- Sustitución en una transacción: el radar nunca ve la tabla vacía.
  DELETE FROM homes.radar_licencia r WHERE NOT EXISTS (SELECT 1 FROM radar_licencia_nueva n WHERE n.id = r.id);
  INSERT INTO homes.radar_licencia
  SELECT * FROM radar_licencia_nueva
  ON CONFLICT (id) DO UPDATE SET
    tipo = EXCLUDED.tipo, titulo = EXCLUDED.titulo, resumen = EXCLUDED.resumen, municipio = EXCLUDED.municipio,
    provincia = EXCLUDED.provincia, lat = EXCLUDED.lat, lng = EXCLUDED.lng, usos = EXCLUDED.usos,
    viviendas = EXCLUDED.viviendas, promotor = EXCLUDED.promotor, hito = EXCLUDED.hito, hito_fecha = EXCLUDED.hito_fecha,
    fecha_solicitud = EXCLUDED.fecha_solicitud, fecha_concesion = EXCLUDED.fecha_concesion, direccion = EXCLUDED.direccion,
    distrito = EXCLUDED.distrito, expediente = EXCLUDED.expediente, procedimiento = EXCLUDED.procedimiento,
    tipo_expediente = EXCLUDED.tipo_expediente, descripcion = EXCLUDED.descripcion, enlace = EXCLUDED.enlace,
    fuente_nombre = EXCLUDED.fuente_nombre, buscar = EXCLUDED.buscar, completitud = EXCLUDED.completitud,
    generado_at = EXCLUDED.generado_at
  WHERE (radar_licencia.hito, radar_licencia.hito_fecha, radar_licencia.titulo, radar_licencia.promotor, radar_licencia.viviendas)
    IS DISTINCT FROM (EXCLUDED.hito, EXCLUDED.hito_fecha, EXCLUDED.titulo, EXCLUDED.promotor, EXCLUDED.viviendas);
  SELECT count(*) INTO v_filas FROM homes.radar_licencia;
  RETURN jsonb_build_object('licencias', v_filas);
END;
$$;
REVOKE ALL ON FUNCTION homes.refresh_radar_licencia() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION homes.refresh_radar_licencia() TO service_role;

-- Catálogo = planeamiento (vista materializada) + licencias.
ALTER MATERIALIZED VIEW homes.radar_ficha RENAME TO radar_ficha_plan;
DROP FUNCTION IF EXISTS homes.radar_tarjeta(homes.radar_ficha_plan);

CREATE VIEW homes.radar_ficha AS
SELECT p.*, 'planeamiento'::text AS fuente FROM homes.radar_ficha_plan p
UNION ALL
SELECT l.id, l.titulo, 'operacion'::text, l.municipio, l.municipio_slug, l.provincia, l.lat, l.lng,
  l.lat IS NOT NULL, 'Edificación'::text, 'Licencia'::text, l.usos, l.viviendas,
  NULL::double precision, NULL::double precision, l.promotor IS NOT NULL, l.hito, l.hito_fecha,
  NULL::bigint, true, l.completitud, l.buscar, NULL::uuid, 2, l.generado_at, true, 'licencia'::text
FROM homes.radar_licencia l;
REVOKE ALL ON homes.radar_ficha FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_ficha TO service_role;

-- Refresco cada 3 h: recalcula solo el planeamiento; las licencias ya están en su tabla.
CREATE OR REPLACE FUNCTION homes.refresh_radar_ficha()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '20min'
AS $$
DECLARE
  v_reglas integer;
  v_eventos integer := 0;
  v_recientes date := current_date - 90;
BEGIN
  REFRESH MATERIALIZED VIEW CONCURRENTLY homes.radar_ficha_plan;
  SELECT max(reglas) INTO v_reglas FROM homes.radar_ficha;

  DROP TABLE IF EXISTS radar_actual;
  CREATE TEMP TABLE radar_actual ON COMMIT DROP AS
  SELECT id AS proyecto_id, etapa, hito, hito_fecha, viviendas,
    GREATEST(superficie_m2, edificabilidad_m2) AS superficie_m2, tiene_promotor
  FROM homes.radar_ficha
  WHERE es_urbanismo AND clase = 'operacion' AND principal;

  -- Primera carga o reglas nuevas: fijar la referencia sin avisar.
  IF NOT EXISTS (SELECT 1 FROM homes.radar_estado WHERE reglas = v_reglas) THEN
    DELETE FROM homes.radar_estado;
    INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
    SELECT proyecto_id, v_reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor FROM radar_actual;
    RETURN jsonb_build_object('referencia', true, 'operaciones', (SELECT count(*) FROM radar_actual), 'eventos', 0);
  END IF;

  INSERT INTO homes.radar_evento (proyecto_id, tipo, detalle, hecho_fecha, notificable)
  SELECT a.proyecto_id, 'nueva_operacion',
    jsonb_build_object('etapa', a.etapa, 'hito', a.hito), a.hito_fecha,
    COALESCE(a.hito_fecha >= v_recientes, false)
  FROM radar_actual a
  LEFT JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  WHERE s.proyecto_id IS NULL
  UNION ALL
  SELECT a.proyecto_id, 'nuevo_hito',
    jsonb_build_object('antes', s.hito, 'antesFecha', s.hito_fecha, 'despues', a.hito), a.hito_fecha,
    a.hito_fecha >= v_recientes
  FROM radar_actual a
  JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  WHERE a.hito_fecha > COALESCE(s.hito_fecha, '-infinity'::date)
  UNION ALL
  SELECT a.proyecto_id, 'avance_etapa',
    jsonb_build_object('antes', s.etapa, 'despues', a.etapa), a.hito_fecha,
    COALESCE(a.hito_fecha >= v_recientes, false)
  FROM radar_actual a
  JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  WHERE homes.radar_etapa_orden(a.etapa) > COALESCE(homes.radar_etapa_orden(s.etapa), 0)
  UNION ALL
  SELECT a.proyecto_id, 'nuevo_dato', jsonb_build_object('campo', d.campo, 'valor', d.valor), a.hito_fecha, true
  FROM radar_actual a
  JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  CROSS JOIN LATERAL (VALUES
    ('viviendas', to_jsonb(a.viviendas), a.viviendas IS NOT NULL AND s.viviendas IS NULL),
    ('superficie', to_jsonb(a.superficie_m2), a.superficie_m2 IS NOT NULL AND s.superficie_m2 IS NULL),
    ('promotor', to_jsonb(true), a.tiene_promotor AND NOT s.tiene_promotor)
  ) AS d(campo, valor, nuevo)
  WHERE d.nuevo;
  GET DIAGNOSTICS v_eventos = ROW_COUNT;

  INSERT INTO homes.radar_estado AS s (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
  SELECT proyecto_id, v_reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor FROM radar_actual
  ON CONFLICT (proyecto_id) DO UPDATE SET
    etapa = EXCLUDED.etapa, hito = EXCLUDED.hito, hito_fecha = EXCLUDED.hito_fecha,
    viviendas = EXCLUDED.viviendas, superficie_m2 = EXCLUDED.superficie_m2,
    tiene_promotor = EXCLUDED.tiene_promotor, visto_at = now()
  WHERE (s.etapa, s.hito, s.hito_fecha, s.viviendas, s.superficie_m2, s.tiene_promotor)
    IS DISTINCT FROM (EXCLUDED.etapa, EXCLUDED.hito, EXCLUDED.hito_fecha, EXCLUDED.viviendas, EXCLUDED.superficie_m2, EXCLUDED.tiene_promotor);

  RETURN jsonb_build_object('referencia', false, 'operaciones', (SELECT count(*) FROM radar_actual), 'eventos', v_eventos);
END;
$$;
REVOKE ALL ON FUNCTION homes.refresh_radar_ficha() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION homes.refresh_radar_ficha() TO service_role;

-- Tarjeta: planeamiento como antes; licencias desde homes.radar_licencia.
CREATE OR REPLACE FUNCTION homes.radar_tarjeta(f homes.radar_ficha)
RETURNS jsonb
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
  SELECT CASE WHEN f.fuente = 'licencia' THEN (
    SELECT jsonb_build_object(
      'id', l.id, 'titulo', l.titulo, 'clase', 'operacion', 'fuente', 'licencia', 'operacion', NULL,
      'municipio', l.municipio, 'municipioSlug', l.municipio_slug, 'provincia', l.provincia,
      'lat', l.lat, 'lng', l.lng, 'ubicacionExacta', l.lat IS NOT NULL,
      'etapa', 'Edificación', 'instrumento', 'Licencia', 'usos', to_jsonb(l.usos),
      'viviendas', l.viviendas, 'viviendasTexto', NULL, 'superficieM2', NULL, 'edificabilidadM2', NULL,
      'promotor', l.promotor, 'promotorRol', CASE WHEN l.promotor IS NOT NULL THEN 'Titular de la licencia' END,
      'constructor', NULL, 'hito', l.hito, 'hitoFecha', l.hito_fecha, 'resumen', l.resumen, 'enlace', l.enlace,
      'investigado', false, 'completitud', l.completitud,
      'licencia', jsonb_build_object('tipo', l.tipo, 'direccion', l.direccion, 'distrito', l.distrito,
        'expediente', l.expediente, 'procedimiento', l.procedimiento, 'tipoExpediente', l.tipo_expediente,
        'fechaSolicitud', l.fecha_solicitud, 'fechaConcesion', l.fecha_concesion, 'descripcion', l.descripcion,
        'fuente', l.fuente_nombre),
      'cambio', (SELECT jsonb_build_object('tipo', e.tipo, 'detalle', e.detalle, 'detectadoAt', e.detectado_at)
        FROM homes.radar_evento e
        WHERE e.proyecto_id = f.id AND e.notificable AND e.detectado_at >= now() - interval '30 days'
        ORDER BY e.detectado_at DESC, e.id DESC LIMIT 1))
    FROM homes.radar_licencia l WHERE l.id = f.id
  ) ELSE (
    WITH d AS (
      SELECT x.clave, x.etiqueta, x.valor, x.valor_numero, x.unidad, x.orden,
        ((x.confianza = 'alta')::int * 2 + COALESCE(x.destacado, false)::int + (x.fuente_tipo = 'oficial')::int) AS peso
      FROM homes.proyecto_dato_extra x
      WHERE x.investigacion_id = f.inv_id AND x.publicable AND x.clave IN ('promotor', 'constructor', 'num_viviendas')
    ),
    promotor AS (
      SELECT left(valor, 240) AS nombre, left(etiqueta, 90) AS rol FROM d
      WHERE clave = 'promotor' AND valor !~* 'sin (entidad|identificar)|no (consta|identificad)'
      ORDER BY peso DESC, orden LIMIT 1
    )
    SELECT jsonb_build_object(
      'id', f.id, 'titulo', f.titulo, 'clase', f.clase, 'fuente', 'planeamiento',
      'operacion', (SELECT left(pa.titulo, 180) FROM homes.asunto a JOIN homes.asunto pa ON pa.id = a.padre_id WHERE a.id = f.asunto_id),
      'municipio', f.municipio, 'municipioSlug', f.municipio_slug, 'provincia', f.provincia,
      'lat', f.lat, 'lng', f.lng, 'ubicacionExacta', f.ubicacion_exacta,
      'etapa', f.etapa, 'instrumento', f.instrumento, 'usos', to_jsonb(f.usos),
      'viviendas', f.viviendas,
      'viviendasTexto', (SELECT left(valor, 220) FROM d WHERE clave = 'num_viviendas' AND valor_numero = f.viviendas ORDER BY peso DESC, orden LIMIT 1),
      'superficieM2', f.superficie_m2, 'edificabilidadM2', f.edificabilidad_m2,
      'promotor', COALESCE((SELECT nombre FROM promotor), NULLIF(btrim(p.bocm_promotor), '')),
      'promotorRol', COALESCE((SELECT rol FROM promotor), CASE WHEN NULLIF(btrim(p.bocm_promotor), '') IS NOT NULL THEN 'Promotor' END),
      'constructor', (SELECT left(valor, 240) FROM d WHERE clave = 'constructor' ORDER BY peso DESC, orden LIMIT 1),
      'hito', f.hito, 'hitoFecha', f.hito_fecha,
      'resumen', (SELECT left(regexp_replace(i.resumen, '\s+', ' ', 'g'), 420) FROM homes.proyecto_investigacion i WHERE i.id = f.inv_id),
      'enlace', COALESCE(NULLIF(p.enlace, ''), NULLIF(p.visor_url, ''), NULLIF(p.bocm_pdf_url, '')),
      'investigado', f.inv_id IS NOT NULL, 'completitud', f.completitud,
      'cambio', (SELECT jsonb_build_object('tipo', e.tipo, 'detalle', e.detalle, 'detectadoAt', e.detectado_at)
        FROM homes.radar_evento e
        WHERE e.proyecto_id = f.id AND e.notificable AND e.detectado_at >= now() - interval '30 days'
        ORDER BY e.detectado_at DESC, e.id DESC LIMIT 1)
    )
    FROM (SELECT 1) one
    LEFT JOIN homes.proyecto p ON p.id = f.id
  ) END;
$$;
REVOKE ALL ON FUNCTION homes.radar_tarjeta(homes.radar_ficha) FROM PUBLIC, anon, authenticated;

-- Ficha completa: las licencias no tienen investigación; sus trámites son la
-- solicitud y la concesión.
CREATE OR REPLACE FUNCTION homes.radar_detalle(p_id text)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '20s'
AS $$
  SELECT CASE WHEN f.fuente = 'licencia' THEN jsonb_build_object(
    'tarjeta', homes.radar_tarjeta(f),
    'investigacion', NULL,
    'tramites', COALESCE((
      SELECT jsonb_agg(jsonb_build_object('fecha', x.fecha, 'tramite', x.tramite, 'organo', x.organo, 'url', l.enlace) ORDER BY x.fecha DESC)
      FROM homes.radar_licencia l
      CROSS JOIN LATERAL (VALUES
        (l.fecha_concesion, CASE WHEN l.tipo = 'Primera ocupación' THEN 'Primera ocupación concedida' ELSE 'Licencia concedida' END, l.fuente_nombre),
        (l.fecha_solicitud, CASE WHEN l.tipo_expediente ~* '^declaraci' THEN 'Declaración responsable presentada' ELSE 'Solicitud de licencia' END, l.fuente_nombre)
      ) AS x(fecha, tramite, organo)
      WHERE l.id = f.id AND x.fecha IS NOT NULL
    ), '[]'::jsonb)
  ) ELSE jsonb_build_object(
    'tarjeta', homes.radar_tarjeta(f),
    'investigacion', homes.get_proyecto_info_extra(f.id),
    'tramites', COALESCE((
      SELECT jsonb_agg(jsonb_build_object('fecha', homes.radar_fecha(t.fecha), 'tramite', t.tramite, 'organo', t.organo, 'url', t.visor_url)
        ORDER BY homes.radar_fecha(t.fecha) DESC NULLS LAST, t.orden DESC)
      FROM homes.proyecto_tramite t WHERE t.proyecto_id = f.id
    ), '[]'::jsonb)
  ) END
  FROM homes.radar_ficha f
  WHERE f.id = p_id;
$$;
REVOKE ALL ON FUNCTION homes.radar_detalle(text) FROM PUBLIC, anon, authenticated;

-- Carga inicial de las licencias (no recalcula el planeamiento).
SELECT homes.refresh_radar_licencia();

-- Licencias: una vez al día, de madrugada.
DO $cron$
BEGIN
  PERFORM cron.schedule('refresh-radar-licencia', '17 3 * * *', 'SELECT homes.refresh_radar_licencia()');
EXCEPTION WHEN OTHERS THEN
  RAISE WARNING 'radar licencias cron not scheduled: %', SQLERRM;
END
$cron$;
