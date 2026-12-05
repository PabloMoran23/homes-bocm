-- Radar: que ninguna ficha muestre un enlace que no lleva a la fuente.
--
-- Auditoría del 5-dic-2026. Los enlaces `*.sedelectronica.es/preview-document/<uuid>`
-- (tablones Gestiona) responden 200, pero cuando el documento sale del tablón la
-- página dice «Página deshabilitada». Comprobados por contenido los 1.074 enlaces
-- distintos: 409 deshabilitados y 665 todavía válidos. El estado es por documento,
-- no por sede, y cambia con el tiempo, así que no se borran todos: se ocultan los
-- rotos y un comprobador diario (radar_fuentes/enlaces.py, workflow
-- radar-enlaces.yml) mantiene la lista.
--
-- 1. homes.radar_enlace_roto: URLs que el comprobador vio rotas, leídas por
--    contenido. Solo la escribe el comprobador.
-- 2. homes.radar_enlace(url): la URL que puede ver el cliente, o NULL.
--    · www-s.madrid.es/VSURB_WBVISOR redirige a «servicio no disponible»: se
--      reescribe a servpub.madrid.es, donde la misma ficha carga.
--    · En el visor de Madrid, `%26infoPubli=true` (el & codificado) da «Error en
--      la aplicación»; con `&` funciona. Se decodifica.
--    · Si la URL (original o reescrita) está en radar_enlace_roto, NULL.
-- 3. radar_tarjeta, radar_detalle y get_proyecto_info_extra pasan sus enlaces por
--    homes.radar_enlace. Un anuncio retirado del tablón no tiene enlace (los 38
--    retirados estaban deshabilitados). En planeamiento, si el enlace está roto se
--    usa el visor o el PDF del boletín.
--
-- Coste: una búsqueda por clave primaria en una tabla de ~500 filas por enlace.
-- Las definiciones de las tres funciones son las de prod a 5-dic-2026
-- (pg_get_functiondef) con solo esos cambios.

CREATE TABLE IF NOT EXISTS homes.radar_enlace_roto (
  url text PRIMARY KEY,
  motivo text NOT NULL,
  detectado_at timestamptz NOT NULL DEFAULT now(),
  comprobado_at timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE homes.radar_enlace_roto IS
  'Enlaces de fichas de Radar que llevan a una página deshabilitada o no disponible (comprobado por contenido). La escribe radar_fuentes/enlaces.py.';
ALTER TABLE homes.radar_enlace_roto ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON homes.radar_enlace_roto FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_enlace_roto TO service_role;

CREATE OR REPLACE FUNCTION homes.radar_enlace(p_url text)
 RETURNS text
 LANGUAGE sql
 STABLE PARALLEL SAFE
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
  WITH u AS (
    SELECT NULLIF(btrim(p_url), '') AS orig
  ), n AS (
    SELECT orig,
      CASE WHEN orig ~* '^https?://(www-s|servpub)\.madrid\.es/VSURB_WBVISOR/'
        THEN replace(regexp_replace(orig, '^https?://(www-s|servpub)\.madrid\.es/', 'https://servpub.madrid.es/', 'i'), '%26', '&')
        ELSE orig END AS url
    FROM u
  )
  SELECT CASE
    WHEN n.orig IS NULL THEN NULL
    WHEN EXISTS (SELECT 1 FROM homes.radar_enlace_roto r WHERE r.url = n.orig OR r.url = n.url) THEN NULL
    ELSE n.url END
  FROM n;
$function$;
REVOKE ALL ON FUNCTION homes.radar_enlace(text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION homes.radar_enlace(text) TO service_role;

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
      'hito', a.hito, 'hitoFecha', a.hito_fecha, 'resumen', a.resumen, 'enlace', CASE WHEN a.retirado THEN NULL ELSE homes.radar_enlace(a.enlace) END,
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
      'constructor', NULL, 'hito', l.hito, 'hitoFecha', l.hito_fecha, 'resumen', l.resumen, 'enlace', homes.radar_enlace(l.enlace),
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
      'enlace', COALESCE(homes.radar_enlace(p.enlace), homes.radar_enlace(p.visor_url), homes.radar_enlace(p.bocm_pdf_url)),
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
      SELECT jsonb_agg(jsonb_build_object('fecha', x.fecha, 'tramite', x.tramite, 'organo', x.organo, 'url', CASE WHEN a.retirado THEN NULL ELSE homes.radar_enlace(a.enlace) END) ORDER BY x.fecha DESC)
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
      SELECT jsonb_agg(jsonb_build_object('fecha', x.fecha, 'tramite', x.tramite, 'organo', x.organo, 'url', homes.radar_enlace(l.enlace)) ORDER BY x.fecha DESC)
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
      SELECT jsonb_agg(jsonb_build_object('fecha', homes.radar_fecha(t.fecha), 'tramite', t.tramite, 'organo', t.organo, 'url', homes.radar_enlace(t.visor_url))
        ORDER BY homes.radar_fecha(t.fecha) DESC NULLS LAST, t.orden DESC)
      FROM homes.proyecto_tramite t WHERE t.proyecto_id = f.id
    ), '[]'::jsonb)
  ) END
  FROM homes.radar_ficha f
  WHERE f.id = p_id;
$function$;

CREATE OR REPLACE FUNCTION homes.get_proyecto_info_extra(p_id text)
 RETURNS jsonb
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO 'homes', 'public'
AS $function$
  WITH match AS (
    SELECT p.id
    FROM homes.proyecto_actividad p
    WHERE p.id = trim(p_id)
       OR p.expediente_grupo = trim(p_id)
       OR p.bocm_primary_id = trim(p_id)
       OR p.id = 'bocm:' || trim(p_id)
    LIMIT 1
  ),
  inv AS (
    SELECT i.*
    FROM homes.proyecto_investigacion i
    JOIN match m ON m.id = i.proyecto_id
    ORDER BY i.investigado_at DESC, i.id DESC
    LIMIT 1
  )
  SELECT jsonb_build_object(
    'id', i.id,
    'proyectoId', i.proyecto_id,
    'investigadoAt', i.investigado_at,
    'estado', i.estado,
    'resumen', i.resumen,
    'huecos', i.huecos,
    'tipoEntrada', i.tipo_entrada,
    'asuntoId', i.asunto_id,
    'titulo', (SELECT a.titulo FROM homes.asunto a WHERE a.id=i.asunto_id),
    'municipio', (SELECT a.municipio FROM homes.asunto a WHERE a.id=i.asunto_id),
    'padreId', (SELECT a.padre_id FROM homes.asunto a WHERE a.id=i.asunto_id),
    'razonPendiente', i.razon_pendiente,
    'datos', COALESCE((
      SELECT jsonb_agg(
        jsonb_build_object(
          'bloque', d.bloque,
          'clave', d.clave,
          'etiqueta', d.etiqueta,
          'valor', d.valor,
          'valorNumero', d.valor_numero,
          'unidad', d.unidad,
          'confianza', d.confianza,
          'fuenteTipo', d.fuente_tipo,
          'fuenteNombre', d.fuente_nombre,
          'fuenteUrl', homes.radar_enlace(d.fuente_url),
          'fuenteFecha', d.fuente_fecha,
          'extracto', d.extracto,
          'destacado', d.destacado,
          'orden', d.orden
        )
        ORDER BY d.orden, d.id
      )
      FROM homes.proyecto_dato_extra d
      WHERE d.investigacion_id = i.id
        AND d.publicable
    ), '[]'::jsonb),
    'hallazgos', COALESCE((
      SELECT jsonb_agg(
        jsonb_build_object(
          'titulo', h.titulo,
          'cuerpo', h.cuerpo,
          'fuenteNombre', h.fuente_nombre,
          'fuenteUrl', homes.radar_enlace(h.fuente_url),
          'fuenteFecha', h.fuente_fecha,
          'orden', h.orden
        )
        ORDER BY h.orden, h.id
      )
      FROM homes.proyecto_hallazgo h
      WHERE h.investigacion_id = i.id
        AND h.publicable
    ), '[]'::jsonb)
  )
  FROM inv i;
$function$;

-- Comprobación periódica: lanzada por pg_cron como el resto de workflows.
DO $$
BEGIN
  PERFORM cron.unschedule('gh-radar-enlaces') WHERE EXISTS (SELECT 1 FROM cron.job WHERE jobname = 'gh-radar-enlaces');
  PERFORM cron.schedule('gh-radar-enlaces', '37 6 * * *',
    $c$SELECT homes.github_disparar('radar-enlaces.yml')$c$);
EXCEPTION WHEN undefined_function OR invalid_schema_name OR undefined_table THEN
  RAISE WARNING 'pg_cron no disponible: lanzar radar-enlaces.yml a mano';
END $$;
