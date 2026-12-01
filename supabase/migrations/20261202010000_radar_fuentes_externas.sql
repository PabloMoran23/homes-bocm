-- Radar: fuentes externas (Cataluña y Comunitat Valenciana) en homes.radar_licencia.
--
-- Ninguna gran ciudad salvo Madrid publica sus licencias de obra en abierto, así
-- que el radar suma señales oficiales equivalentes, cargadas por
-- radar_fuentes/cargar.py (fuera de la base, incremental, por tandas):
--   * Cataluña, por parcela catastral: certificados energéticos de edificio
--     terminado (obra nueva o gran rehabilitación) y cédulas de habitabilidad
--     de viviendas que nunca tuvieron cédula, agrupadas (primera ocupación de
--     un edificio con N viviendas).
--   * València: registros municipales de Programas de Actuación Integrada y
--     Aislada y de Agrupaciones de Interés Urbanístico; certificados
--     energéticos de edificios nuevos o reformados de la Comunitat Valenciana.
--
-- Esas filas no vienen de homes.licencia: licencia_id es NULL y
-- homes.refresh_radar_licencia() ya no las borra. Llevan su propia etapa,
-- instrumento, clase (cedula, certificado, registro) y cronología (eventos).

ALTER TABLE homes.radar_licencia ALTER COLUMN licencia_id DROP NOT NULL;
ALTER TABLE homes.radar_licencia
  ADD COLUMN IF NOT EXISTS etapa text NOT NULL DEFAULT 'Edificación',
  ADD COLUMN IF NOT EXISTS instrumento text NOT NULL DEFAULT 'Licencia',
  ADD COLUMN IF NOT EXISTS clase text NOT NULL DEFAULT 'licencia',
  ADD COLUMN IF NOT EXISTS superficie_m2 double precision,
  ADD COLUMN IF NOT EXISTS promotor_rol text,
  ADD COLUMN IF NOT EXISTS eventos jsonb,
  ADD COLUMN IF NOT EXISTS huella text;   -- hash del contenido: el cargador solo escribe lo que cambia
CREATE INDEX IF NOT EXISTS radar_licencia_externa ON homes.radar_licencia (id) INCLUDE (huella) WHERE licencia_id IS NULL;

CREATE OR REPLACE VIEW homes.radar_ficha AS
 SELECT p.id, p.titulo, p.clase, p.municipio, p.municipio_slug, p.provincia, p.lat, p.lng, p.ubicacion_exacta,
    p.etapa, p.instrumento, p.usos, p.viviendas, p.superficie_m2, p.edificabilidad_m2, p.tiene_promotor,
    p.hito, p.hito_fecha, p.inv_id, p.es_urbanismo, p.completitud, p.buscar, p.asunto_id, p.reglas,
    p.generado_at, p.principal, 'planeamiento'::text AS fuente
   FROM homes.radar_ficha_plan p
UNION ALL
 SELECT l.id, l.titulo, 'operacion'::text, l.municipio, l.municipio_slug, l.provincia, l.lat, l.lng,
    (l.lat IS NOT NULL), l.etapa, l.instrumento, l.usos, l.viviendas, l.superficie_m2, NULL::double precision,
    (l.promotor IS NOT NULL), l.hito, l.hito_fecha, NULL::bigint, true, l.completitud, l.buscar, NULL::uuid, 2,
    l.generado_at, true, 'licencia'::text
   FROM homes.radar_licencia l
UNION ALL
 SELECT a.id, a.titulo, 'operacion'::text, a.municipio, a.municipio_slug, a.provincia, a.lat, a.lng,
    false, a.etapa, a.instrumento, a.usos, a.viviendas, NULL::double precision, NULL::double precision,
    false, a.hito, a.hito_fecha, NULL::bigint, true, a.completitud, a.buscar, NULL::uuid, 3,
    a.generado_at, true, 'anuncio'::text
   FROM homes.radar_anuncio a;

-- Refresco diario de licencias municipales: no toca las filas externas.
CREATE OR REPLACE FUNCTION homes.refresh_radar_licencia()
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
 SET statement_timeout TO '5min'
AS $function$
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
  DELETE FROM homes.radar_licencia r WHERE r.licencia_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM radar_licencia_nueva n WHERE n.id = r.id);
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
$function$;

-- Tarjeta: etapa, instrumento, superficie y clase propias de cada fila.
CREATE OR REPLACE FUNCTION homes.radar_tarjeta(f homes.radar_ficha)
 RETURNS jsonb
 LANGUAGE sql
 STABLE
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
  SELECT CASE WHEN f.fuente = 'anuncio' THEN (
    SELECT jsonb_build_object(
      'id', a.id, 'titulo', a.titulo, 'clase', 'operacion', 'fuente', 'anuncio', 'operacion', NULL,
      'municipio', a.municipio, 'municipioSlug', a.municipio_slug, 'provincia', a.provincia,
      'lat', a.lat, 'lng', a.lng, 'ubicacionExacta', false,
      'etapa', a.etapa, 'instrumento', a.instrumento, 'usos', to_jsonb(a.usos),
      'viviendas', a.viviendas, 'viviendasTexto', NULL, 'superficieM2', NULL, 'edificabilidadM2', NULL,
      'promotor', NULL, 'promotorRol', NULL, 'constructor', NULL,
      'hito', a.hito, 'hitoFecha', a.hito_fecha, 'resumen', a.resumen, 'enlace', a.enlace,
      'investigado', false, 'completitud', a.completitud,
      'anuncio', jsonb_build_object('clase', a.clase, 'sede', a.sede, 'expediente', a.expediente,
        'procedimiento', a.procedimiento, 'categoria', a.categoria, 'fechaPublicacion', a.hito_fecha,
        'fechaFin', a.fecha_fin, 'retirado', a.retirado, 'tituloOriginal', a.titulo_original),
      'cambio', (SELECT jsonb_build_object('tipo', e.tipo, 'detalle', e.detalle, 'detectadoAt', e.detectado_at)
        FROM homes.radar_evento e
        WHERE e.proyecto_id = f.id AND e.notificable AND e.detectado_at >= now() - interval '30 days'
        ORDER BY e.detectado_at DESC, e.id DESC LIMIT 1))
    FROM homes.radar_anuncio a WHERE a.id = f.id
  ) WHEN f.fuente = 'licencia' THEN (
    SELECT jsonb_build_object(
      'id', l.id, 'titulo', l.titulo, 'clase', 'operacion', 'fuente', 'licencia', 'operacion', NULL,
      'municipio', l.municipio, 'municipioSlug', l.municipio_slug, 'provincia', l.provincia,
      'lat', l.lat, 'lng', l.lng, 'ubicacionExacta', l.lat IS NOT NULL,
      'etapa', l.etapa, 'instrumento', l.instrumento, 'usos', to_jsonb(l.usos),
      'viviendas', l.viviendas, 'viviendasTexto', NULL, 'superficieM2', l.superficie_m2, 'edificabilidadM2', NULL,
      'promotor', l.promotor, 'promotorRol', CASE WHEN l.promotor IS NOT NULL THEN COALESCE(l.promotor_rol, 'Titular de la licencia') END,
      'constructor', NULL, 'hito', l.hito, 'hitoFecha', l.hito_fecha, 'resumen', l.resumen, 'enlace', l.enlace,
      'investigado', false, 'completitud', l.completitud,
      'licencia', jsonb_build_object('tipo', l.tipo, 'direccion', l.direccion, 'distrito', l.distrito,
        'expediente', l.expediente, 'procedimiento', l.procedimiento, 'tipoExpediente', l.tipo_expediente,
        'fechaSolicitud', l.fecha_solicitud, 'fechaConcesion', l.fecha_concesion, 'descripcion', l.descripcion,
        'fuente', l.fuente_nombre, 'clase', l.clase),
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
$function$;

-- Detalle: la cronología de las fuentes externas sale de `eventos`.
CREATE OR REPLACE FUNCTION homes.radar_detalle(p_id text)
 RETURNS jsonb
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO 'homes', 'pg_catalog'
 SET statement_timeout TO '20s'
AS $function$
  SELECT CASE WHEN f.fuente = 'anuncio' THEN jsonb_build_object(
    'tarjeta', homes.radar_tarjeta(f),
    'investigacion', NULL,
    'tramites', COALESCE((
      SELECT jsonb_agg(jsonb_build_object('fecha', x.fecha, 'tramite', x.tramite, 'organo', x.organo, 'url', a.enlace) ORDER BY x.fecha DESC)
      FROM homes.radar_anuncio a
      CROSS JOIN LATERAL (VALUES
        (a.hito_fecha, 'Publicado en el tablón de anuncios', 'Sede electrónica ' || COALESCE(a.sede, '')),
        (a.fecha_fin, 'Fin del plazo de exposición', NULL)
      ) AS x(fecha, tramite, organo)
      WHERE a.id = f.id AND x.fecha IS NOT NULL
    ), '[]'::jsonb)
  ) WHEN f.fuente = 'licencia' THEN jsonb_build_object(
    'tarjeta', homes.radar_tarjeta(f),
    'investigacion', NULL,
    'tramites', COALESCE((
      SELECT jsonb_agg(ev ORDER BY ev->>'fecha' DESC)
      FROM homes.radar_licencia l, jsonb_array_elements(l.eventos) ev
      WHERE l.id = f.id AND l.eventos IS NOT NULL
    ), (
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
$function$;

-- Etiquetas: tipos de las fuentes externas (regenerado con analisis/etiquetas/reglas.py --sql).
CREATE OR REPLACE FUNCTION homes.radar_etiquetas_de(
  p_fuente text, p_titulo text, p_instrumento text, p_usos text[], p_viviendas double precision,
  p_es_urbanismo boolean, p_resumen text, p_objeto text, p_cifras text, p_promotores text[])
RETURNS text[]
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE
SET search_path = homes, pg_catalog
AS $f$
DECLARE
  tit text := homes.radar_norm(p_titulo);
  breve text;
  res text;
  e text[] := '{}';
  o text[] := '{}';
  r record;
  n text;
  usos text[] := COALESCE(p_usos, '{}');
BEGIN
  IF p_fuente = 'licencia' THEN
    RETURN ARRAY[CASE trim(homes.radar_norm(split_part(p_titulo, ' · ', 1))) WHEN 'obra nueva' THEN 'hace:obra_nueva' WHEN 'primera ocupacion' THEN 'hace:obra_terminada' WHEN 'local a vivienda' THEN 'hace:cambio_uso' WHEN 'demolicion' THEN 'hace:demolicion' WHEN 'rehabilitacion integral' THEN 'hace:regeneracion' WHEN 'obra mayor residencial' THEN 'hace:obra_en_edificio' WHEN 'obra nueva terminada' THEN 'hace:obra_terminada' WHEN 'edificio terminado' THEN 'hace:obra_terminada' WHEN 'reforma de edificio' THEN 'hace:regeneracion' WHEN 'programa de actuacion integrada' THEN 'hace:gestion_suelo' WHEN 'programa de actuacion aislada' THEN 'hace:gestion_suelo' WHEN 'agrupacion de interes urbanistico' THEN 'hace:gestion_suelo' ELSE 'hace:obra_en_edificio' END];
  END IF;
  IF p_es_urbanismo IS FALSE OR (tit ~ '\yacta\y|bolsa de (trabajo|empleo)|\ybando\y|fiestas?|dia del|convocatoria|taller de empleo|expediente sancionador|subvencion|reuniones? (sobre|con)|oferta de empleo|proceso selectivo|procedimiento selectivo|tracto sucesivo|presupuestari|licencia (de actividad )?temporal|piscinas|informacion urbanistica -|ordenanza fiscal|impuesto|tasas? (por|de)\y|jornadas|^decreto \d+/\d{4}|^ley \d' AND tit !~ 'urban|suelo|vivienda|edifica|parcela') THEN
    RETURN ARRAY['hace:no_urbanistico'];
  END IF;
  breve := tit || ' ' || homes.radar_norm(p_objeto) || ' ' || homes.radar_norm(p_instrumento);
  res := left(homes.radar_norm(p_resumen), 900);
  FOR r IN SELECT * FROM (VALUES
    ('nuevo_desarrollo', 'breve', 'plan(es)? parcial|pla parcial|plan de sectorizacion|\yp\.? ?a\.? ?u\.?\y|programa de actuacion urbanistica|sector(es)? (de suelo )?urbanizable|suelo urbanizable (sectorizado|delimitado|no sectorizado)|nuevo sector|sectors? urbanitzables?|urbanizacion del sector'),
    ('reclasificacion', 'todo', 'reclasific|clasificacion (como|de) suelo urbanizable|de (suelo )?(no urbanizable|rustico) a (suelo )?urban|desclasific'),
    ('cambio_uso', 'breve', 'cambio(s)? de uso|cambio de (la )?calificacion|recalific|nueva calificacion|transformacion de(l)? uso|de (uso )?(industrial|terciario|dotacional|oficinas) a (uso )?(residencial|vivienda)|de (uso )?residencial a (uso )?(terciario|hotelero|dotacional)|implantacion del uso'),
    ('mas_edificabilidad', 'breve', '(incremento|aumento|mayor) (de |del |de la )?(la )?(edificabilidad|aprovechamiento|densidad|numero (maximo )?de viviendas)|(incremento|aumento) de (la )?altura|nueva planta adicional|remonta'),
    ('regeneracion', 'todo', 'regeneracion|renovacion urbana|rehabilitacion (urbana|de edificios|integral|de viviendas)|reforma interior|area de rehabilitacion|\yarru\y|area de regeneracion|reurbanizacion'),
    ('ordenacion_parcela', 'breve', 'estudio(s)? de detalle|ordena(r|cion de)? (los )?volumenes|ordenacion volumetrica|pla de millora urbana|pla especial de volums|plan especial (para|de) (la|el) (finca|parcela|edificio)'),
    ('implantacion_actividad', 'todo', 'control (urbanistico[- ]ambiental )?de usos|implantacion (del|de un|de la) (uso|actividad)|hospedaje|apartamentos turisticos|vivienda(s)? (de uso )?turistic|uso turistico'),
    ('equipamiento', 'breve', 'equipamiento|dotacional|colegio|centro (de salud|educativo|deportivo|cultural|de dia)|residencia (de mayores|de ancianos|para mayores|geriatrica|de estudiantes)|polideportivo|escuela|instituto de ensenanza|biblioteca|centro sociosanitario'),
    ('actividad_economica', 'breve', 'industrial|logistic|nave(s)? |terciario|oficinas|hotel|hotelero|centro comercial|parque empresarial|poligono'),
    ('gestion_suelo', 'breve', 'normalizacion de fincas|proyecto(s)? de urbanizacion|\ypu\.\d|\yu\.? ?[ae]\.? ?\d|\yue[ .-]?\d|reparcelacion|compensacion|expropiacion|unidad de (actuacion|ejecucion)|equidistribucion|convenio urbanistico'),
    ('proteccion_patrimonio', 'breve', 'plan especial de proteccion|pla especial de proteccio|\ypepri\y|catalogo|conjunto historico|bien(es)? de interes cultural|\ybic\y|casco historico|proteccion del patrimonio'),
    ('obra_publica', 'breve', 'obras? de (renovacion|mejora|urbanizacion de la|pavimentacion|reurbanizacion)|asfaltado|pavimentacion|renovacion (y mejora )?(urbana )?de la (avenida|calle|plaza)|proyecto de plaza|projecte de placa|carril bici|pantallas acusticas'),
    ('planeamiento_general', 'tit', 'plan general|normas subsidiarias|normas urbanisticas municipales|\ypgou\y|\ypgom\y|\ynnss\y|\ynum\y|pla general|plan de ordenacion municipal|plan municipal de vivienda'),
    ('ajuste_normativo', 'tit', 'correccion de error|error material|alineacion|rasante|ordenanza|normas? urbanistic|regulacion de|adaptacion (a la|al)|texto refundido|aparcamientos?|suspension de licencias')) AS t(k, campo, p)
  LOOP
    IF (CASE WHEN r.campo = 'tit' THEN tit ELSE breve END) ~ r.p OR (r.campo = 'todo' AND res ~ r.p) THEN
      e := e || r.k;
    END IF;
  END LOOP;
  IF 'planeamiento_general' = ANY (e) AND tit ~ 'modificaci|\ymp\y|en el (ambito|area|sector)|parcela|calle' THEN e := array_remove(e, 'planeamiento_general'); END IF;
  IF left(res, 350) ~ 'cambi\w* (de )?(la )?calificacion|recalific|cambio(s)? de uso' THEN e := e || 'cambio_uso'::text; END IF;
  IF p_instrumento = 'Estudio de detalle' THEN e := array_remove(e, 'nuevo_desarrollo') || 'ordenacion_parcela'::text; END IF;
  IF p_instrumento = 'Plan parcial' THEN e := e || 'nuevo_desarrollo'::text; END IF;
  IF p_instrumento IN ('Gestión urbanística', 'Proyecto de urbanización') THEN e := e || 'gestion_suelo'::text; END IF;
  IF usos && '{"Industrial y logístico","Terciario","Hotelero"}'::text[] AND NOT ('planeamiento_general' = ANY (e)) AND cardinality(usos) <= 2 THEN
    e := e || 'actividad_economica'::text;
  END IF;
  IF usos = ARRAY['Dotacional'] THEN e := e || 'equipamiento'::text; END IF;
  SELECT COALESCE(array_agg(DISTINCT 'hace:' || x), '{}') INTO o FROM unnest(e) x;
  IF ('Residencial' = ANY (usos) OR COALESCE(p_viviendas, 0) > 0 OR position('vivienda' in tit) > 0) AND NOT ('planeamiento_general' = ANY (e)) THEN
    FOR r IN SELECT * FROM (VALUES
      ('protegida', '\yvpo\y|\yvpp[bl]?\y|\yvpt\y|\yhpo\y|vivienda(s)? (de )?(proteccion|protegida)|proteccion (publica|oficial)|precio (tasado|limitado)|vivienda(s)? asequible|vivienda(s)? de precio'),
    ('unifamiliar', 'unifamiliar|adosad|pareada|chalet'),
    ('colectiva', 'colectiva|plurifamiliar|multifamiliar|bloque abierto|manzana cerrada')) AS t(k, p)
    LOOP
      IF (breve || ' ' || homes.radar_norm(p_cifras) || ' ' || left(res, 400)) ~ r.p THEN o := o || ('viv:' || r.k); END IF;
    END LOOP;
  END IF;
  FOREACH n IN ARRAY COALESCE(p_promotores[1:3], '{}') LOOP
    FOR r IN SELECT * FROM (VALUES
      ('junta_compensacion', 'junta de compensacion|junta de concertacion|agrupacion de interes urbanistico|\yaiu\y'),
    ('cooperativa', 'cooperativa|\ys\.? ?coop'),
    ('publico', 'ayuntamiento|ajuntament|concello|consejeria|conselleria|junta de (andalucia|castilla|extremadura|galicia|comunidades)|gobierno|generalitat|xunta|diputacion|cabildo|ministerio|\ysepes\y|\yemvs?\y|empresa municipal|sociedad (publica|municipal)|instituto (de la vivienda|municipal|valenciano)|\yivima\y|\yavs\y|\yadif\y|autoridad portuaria|comunidad de madrid|\yivvsa\y|\yvisesa\y|\yincasol\y|patronato|mancomunidad|universidad|\ysareb\y'),
    ('privado', '\ys\.? ?l\.?\y|\ys\.? ?a\.?\y|\yslu\y|sociedad limitada|sociedad anonima|socimi|promociones|inmobiliaria|construcciones|desarrollos|real estate|properties|inversiones|holding')) AS t(k, p)
    LOOP
      IF homes.radar_norm(n) ~ r.p THEN o := o || ('quien:' || r.k); EXIT; END IF;
    END LOOP;
  END LOOP;
  IF breve ~ 'junta de compensacion' THEN o := o || 'quien:junta_compensacion'::text; END IF;
  FOR r IN SELECT * FROM (VALUES
    ('venta_suelo', 'enajenacion|subasta|venta de (la |las )?parcela|concurso (publico )?(para la )?(enajenacion|adjudicacion) de (parcelas|suelo|solares)|venta de suelo|derecho de superficie'),
    ('junta_constituida', 'constitucion de la junta de compensacion|constituida la junta|escritura de constitucion'),
    ('licitacion_obra', 'licitacion|adjudicacion de (las )?obras|contrato de obras')) AS t(k, p)
  LOOP
    IF (breve || ' ' || left(res, 600)) ~ r.p THEN o := o || ('senal:' || r.k); END IF;
  END LOOP;
  RETURN ARRAY(SELECT DISTINCT x FROM unnest(o) x ORDER BY x);
END;
$f$;

