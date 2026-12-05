-- Radar: «ubicación exacta» solo con evidencia de precisión.
--
-- Auditoría del 5-dic-2026: de 34 fichas de planeamiento marcadas como exactas,
-- 22 tenían el punto en el centro del municipio o en otro sitio. Causa:
-- radar_plan_calcular marcaba exacta cualquier ficha con proyecto.lat, y
-- municipio/geocode.py rellena lat/lng de los proyectos sin coordenadas con el
-- centro del municipio desplazado hasta 180 m (coord_source =
-- 'municipio_centroid_jitter'). Unas 31.500 de las 42.400 fichas «exactas»
-- (11.100 de 16.600 operaciones) son ese punto inventado.
--
-- Regla (homes.radar_ubicacion_precisa): exacta si el proyecto tiene geometría
-- del ámbito o su coordenada viene de la fuente (portal_geometry_*,
-- sigma_ambito, portal_explicit, datos_abiertos_obras, utm_jsonl). Nunca si
-- coord_source es municipio_* o portal_municipio_bbox.
--
-- Las fichas aproximadas conservan su punto (cerca del centro urbano), salvo
-- que caiga a más de 20 km del municipio (p. ej. Monòver situado en La Font de
-- la Figuera): entonces se usa el centro de homes.municipio.
--
-- `completitud` no cambia a propósito: decide la ficha `principal` de cada
-- asunto y cambiarla generaría avisos de «nueva operación» falsos.
--
-- Esta migración solo cambia la derivación. Las fichas existentes se corrigen
-- por lotes con db/radar_ubicacion_backfill.py (encola y llama a
-- homes.radar_plan_actualizar() y homes.radar_indice_sincronizar() solo para
-- planeamiento), que también actualiza homes.radar_indice, de la que dependen
-- los filtros conUbicacion y cerca de homes.radar_buscar.

CREATE OR REPLACE FUNCTION homes.radar_ubicacion_precisa(p_coord_source text, p_has_geometry boolean)
RETURNS boolean
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
AS $$
  SELECT CASE
    WHEN p_coord_source LIKE 'municipio%' OR p_coord_source = 'portal_municipio_bbox' THEN false
    WHEN COALESCE(p_has_geometry, false) THEN true
    ELSE COALESCE(p_coord_source ~ '^(portal_geometry_.+|sigma_ambito|portal_explicit|datos_abiertos_obras|utm_jsonl)$', false)
  END;
$$;
REVOKE ALL ON FUNCTION homes.radar_ubicacion_precisa(text, boolean) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_plan_calcular(p_ids text[])
 RETURNS SETOF homes.radar_ficha_plan
 LANGUAGE sql
 STABLE
 SET search_path TO 'homes', 'pg_catalog'
AS $function$
WITH inv AS (
  SELECT a.proyecto_id, i.id AS inv_id, i.resumen, i.huecos, i.investigado_at, i.asunto_id, i.tipo_entrada
  FROM homes.proyecto_investigacion_actual a
  JOIN homes.proyecto_investigacion i ON i.id = a.investigacion_id
  WHERE a.proyecto_id = ANY (p_ids)
),
dato AS (
  SELECT d.*,
    ((d.confianza = 'alta')::int * 2 + COALESCE(d.destacado, false)::int + (d.fuente_tipo = 'oficial')::int) AS peso
  FROM homes.proyecto_dato_extra d
  WHERE d.publicable AND d.investigacion_id IN (SELECT inv_id FROM inv)
),
hito_valido AS (
  SELECT d.investigacion_id, d.etiqueta, d.fuente_fecha, d.peso
  FROM dato d
  WHERE d.fuente_fecha <= current_date
    AND (d.bloque = 'cronologia'
      OR (d.bloque = 'situacion' AND d.etiqueta ~* 'aprob|aprov|public|informaci|licenc|adjudic|inicio|recepci|reparcel|urbaniz|exposici'))
    AND d.etiqueta !~* 'estado actual|situaci[oó]n actual|revisi[oó]n de la p[aá]gina|consulta (de|en|a)|fuente|documento'
),
hitos AS (
  SELECT h.investigacion_id,
    (array_agg(left(h.etiqueta, 120) ORDER BY h.fuente_fecha DESC, h.peso DESC))[1] AS hito,
    max(h.fuente_fecha) AS hito_fecha
  FROM hito_valido h
  GROUP BY h.investigacion_id
),
cifras AS (
  SELECT d.investigacion_id,
    (array_agg(d.valor_numero ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'num_viviendas' AND d.valor_numero > 0 AND d.valor_numero < 100000 AND COALESCE(d.unidad, 'viviendas') IN ('viviendas', '') AND d.etiqueta ~* 'vivien|habitatg|residencial|alojamient|unidades' AND d.valor !~* 'aves|cabezas|plazas|animales|existentes|actuales|censad'))[1] AS viviendas,
    (array_agg(left(d.valor, 220) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'num_viviendas' AND d.valor_numero > 0 AND d.valor_numero < 100000 AND COALESCE(d.unidad, 'viviendas') IN ('viviendas', '') AND d.etiqueta ~* 'vivien|habitatg|residencial|alojamient|unidades' AND d.valor !~* 'aves|cabezas|plazas|animales|existentes|actuales|censad'))[1] AS viviendas_texto,
    (array_agg(d.valor_numero ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'sup_total_m2' AND d.valor_numero > 0))[1] AS superficie_m2,
    (array_agg(d.valor_numero ORDER BY d.peso DESC, d.orden) FILTER (WHERE (d.clave IN ('sup_edificable_m2', 'edificabilidad_total_m2', 'edificabilidad_maxima_m2t') OR (d.unidad = 'm2' AND d.etiqueta ~* 'edificab')) AND d.valor_numero > 0))[1] AS edificabilidad_m2,
    (array_agg(left(d.valor, 240) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'promotor' AND d.valor !~* 'sin (entidad|identificar)|no (consta|identificad)'))[1] AS promotor,
    (array_agg(left(d.etiqueta, 90) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'promotor' AND d.valor !~* 'sin (entidad|identificar)|no (consta|identificad)'))[1] AS promotor_rol,
    (array_agg(left(d.valor, 240) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'constructor'))[1] AS constructor,
    left(string_agg(d.valor, ' ' ORDER BY d.orden) FILTER (WHERE d.bloque = 'programa'), 1500) AS programa,
    count(*) AS datos
  FROM dato d
  GROUP BY d.investigacion_id
),
tramite AS (
  SELECT DISTINCT ON (t.proyecto_id) t.proyecto_id, t.fecha, t.tramite
  FROM (SELECT x.proyecto_id, homes.radar_fecha(x.fecha) AS fecha, x.tramite, x.orden FROM homes.proyecto_tramite x WHERE x.proyecto_id = ANY (p_ids)) t
  WHERE t.fecha <= current_date
  ORDER BY t.proyecto_id, t.fecha DESC, t.orden DESC
),
base AS (
  SELECT
    p.id,
    COALESCE(NULLIF(btrim(a.titulo), ''), NULLIF(btrim(p.denominacion), ''), NULLIF(btrim(p.bocm_title), ''), p.id) AS titulo_bruto,
    COALESCE(m.nombre, p.municipio) AS municipio,
    p.municipio_slug,
    COALESCE(rp.provincia, rp2.provincia, m.provincia) AS provincia,
    i.asunto_id,
    a.tipo AS asunto_tipo,
    pa.titulo AS operacion,
    COALESCE(p.lat, p.centroid_lat) AS lat_ambito,
    COALESCE(p.lng, p.centroid_lng) AS lng_ambito,
    m.lat AS lat_municipio,
    m.lng AS lng_municipio,
    homes.radar_ubicacion_precisa(p.coord_source, p.has_geometry) AS ubicacion_precisa,
    concat_ws(' ', p.tipo_figura, p.figura_codigo, p.tipo_legal, a.tipo, i.tipo_entrada) AS tipo_texto,
    p.fase_normalizada,
    COALESCE(NULLIF(p.enlace, ''), NULLIF(p.visor_url, ''), NULLIF(p.bocm_pdf_url, '')) AS enlace,
    i.inv_id, i.resumen, i.huecos, i.investigado_at,
    c.viviendas, c.viviendas_texto, c.superficie_m2, c.edificabilidad_m2,
    COALESCE(c.promotor, NULLIF(btrim(p.bocm_promotor), '')) AS promotor,
    CASE WHEN c.promotor IS NOT NULL THEN c.promotor_rol WHEN NULLIF(btrim(p.bocm_promotor), '') IS NOT NULL THEN 'Promotor' END AS promotor_rol,
    c.constructor, c.programa, COALESCE(c.datos, 0) AS datos,
    hito.fecha AS hito_fecha,
    hito.etiqueta AS hito
  FROM homes.proyecto p
  LEFT JOIN homes.municipio m ON m.slug = p.municipio_slug
  LEFT JOIN inv i ON i.proyecto_id = p.id
  LEFT JOIN homes.radar_municipio_provincia rp ON rp.slug = p.municipio_slug
  LEFT JOIN homes.radar_municipio_provincia rp2 ON p.municipio_slug IS NULL AND rp2.slug = lower(regexp_replace(p.municipio, '\s+', '-', 'g'))
  LEFT JOIN homes.asunto a ON a.id = i.asunto_id
  LEFT JOIN homes.asunto pa ON pa.id = a.padre_id
  LEFT JOIN cifras c ON c.investigacion_id = i.inv_id
  LEFT JOIN hitos hc ON hc.investigacion_id = i.inv_id
  LEFT JOIN tramite t ON t.proyecto_id = p.id
  LEFT JOIN LATERAL (
    SELECT x.fecha, x.etiqueta FROM (VALUES
      (hc.hito_fecha, hc.hito),
      (t.fecha, t.tramite),
      (CASE WHEN homes.radar_fecha(p.fecha_aprob) <= current_date THEN homes.radar_fecha(p.fecha_aprob) END, 'Aprobación'),
      (CASE WHEN p.bocm_pub_date <= current_date THEN p.bocm_pub_date END, 'Publicación en boletín oficial')
    ) AS x(fecha, etiqueta)
    WHERE x.fecha IS NOT NULL
    ORDER BY x.fecha DESC
    LIMIT 1
  ) hito ON true
  WHERE p.id = ANY (p_ids)
),
texto AS (
  SELECT b.*,
    translate(lower(COALESCE(b.hito, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc') AS t_hito,
    translate(lower(concat_ws(' ', b.tipo_texto, b.titulo_bruto)), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc') AS t_fase,
    translate(lower(concat_ws(' ', b.titulo_bruto, b.programa, left(b.resumen, 700))), 'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc') AS t_uso,
    translate(lower(concat_ws(' ', b.titulo_bruto, b.tipo_texto)), 'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc') AS t_titulo
  FROM base b
),
fichas AS (
SELECT
  t.id,
  CASE
    WHEN t.titulo_bruto ~* '\.(pdf|docx?|dwg|zip)\s*$|^https?://|^[A-Z0-9_ .\-/]{1,14}$|_[A-Za-z0-9]+_|^fichero\.'
      AND t.resumen IS NOT NULL
      THEN left(regexp_replace(split_part(t.resumen, '. ', 1), '\s+', ' ', 'g'), 140)
    ELSE left(regexp_replace(t.titulo_bruto, '\s+', ' ', 'g'), 180)
  END AS titulo,
  CASE
    WHEN t.inv_id IS NULL THEN 'registro'
    WHEN t.asunto_tipo = 'documento' THEN 'documento'
    ELSE 'operacion'
  END AS clase,
  t.municipio, t.municipio_slug, t.provincia,
  -- Punto: el del proyecto, salvo que sea aproximado y caiga a más de 20 km del
  -- municipio (geocodificación del nombre equivocada): entonces, el del municipio.
  CASE WHEN t.lat_ambito IS NOT NULL AND (t.ubicacion_precisa OR t.lat_municipio IS NULL
      OR homes.haversine_m(t.lng_ambito, t.lat_ambito, t.lng_municipio, t.lat_municipio) <= 20000)
    THEN t.lat_ambito ELSE t.lat_municipio END AS lat,
  CASE WHEN t.lat_ambito IS NOT NULL AND (t.ubicacion_precisa OR t.lat_municipio IS NULL
      OR homes.haversine_m(t.lng_ambito, t.lat_ambito, t.lng_municipio, t.lat_municipio) <= 20000)
    THEN t.lng_ambito ELSE t.lng_municipio END AS lng,
  -- Exacta solo con evidencia de precisión (geometría del ámbito o coordenada de la fuente).
  (t.lat_ambito IS NOT NULL AND t.ubicacion_precisa) AS ubicacion_exacta,
  COALESCE(
    CASE
      WHEN t.t_hito ~ 'licencia|obras? de edificacion|construccion|primera ocupacion|inicio de (las )?obras|ejecucion de (las )?obras' THEN 'Edificación'
      WHEN t.t_hito ~ 'urbanitzacio|urbanizacion|recepcion de (las )?obras' THEN 'Urbanización'
      WHEN t.t_hito ~ 'reparcel|compensacio|estatutos|equidistribucion|programa de actuacion|expropiacio' THEN 'Gestión'
      WHEN t.t_hito ~ 'aprobacion definitiva|aprovacio definitiva|entrada en vigor|aprobado definitivamente' THEN 'Aprobado'
      WHEN t.t_hito ~ 'aprobacion (inicial|provisional)|aprovacio inicial|informacion publica|informacio publica|exposicion publica|avance|evaluacion ambiental|admision a tramite|consulta publica|alegaciones' THEN 'En tramitación'
    END,
    CASE
      WHEN t.fase_normalizada = 'urbanizacion' THEN 'Urbanización'
      WHEN t.fase_normalizada = 'gestion' THEN 'Gestión'
      WHEN t.fase_normalizada = 'aprobacion_definitiva' THEN 'Aprobado'
      WHEN t.fase_normalizada IN ('aprobacion_inicial', 'aprobacion_provisional', 'informacion_publica', 'en_tramitacion') THEN 'En tramitación'
      WHEN t.t_fase ~ 'proyecto de urbanizacion|projecte d.urbanitzacio' THEN 'Urbanización'
      WHEN t.t_fase ~ 'reparcel|junta de compensacion|estatutos y bases' THEN 'Gestión'
    END,
    'Otros trámites'
  ) AS etapa,
  CASE
    WHEN t.t_titulo ~ 'estudio de detalle|estudi de detall' THEN 'Estudio de detalle'
    WHEN t.t_titulo ~ 'plan parcial|pla parcial' THEN 'Plan parcial'
    WHEN t.t_titulo ~ 'plan especial|pla especial' THEN 'Plan especial'
    WHEN t.t_titulo ~ 'reparcel|compensacio|estatutos|equidistribucion' THEN 'Gestión urbanística'
    WHEN t.t_titulo ~ 'proyecto de urbanizacion|projecte d.urbanitzacio' THEN 'Proyecto de urbanización'
    WHEN t.t_titulo ~ 'plan general|pgou|pgom|normas subsidiarias|modificacion puntual|modificacio puntual|planeamiento general' THEN 'Plan general'
    WHEN t.t_titulo ~ 'catalogo|cataleg|proteccion' THEN 'Catálogo y protección'
    WHEN t.t_titulo ~ 'licencia' THEN 'Licencia'
    WHEN t.t_titulo ~ 'convenio' THEN 'Convenio'
    WHEN t.t_titulo ~ 'evaluacion ambiental|informe ambiental' THEN 'Evaluación ambiental'
  END AS instrumento,
  array_remove(ARRAY[
    CASE WHEN t.viviendas > 0 OR t.t_uso ~ 'viviendas?|residencial|habitatges?' THEN 'Residencial' END,
    CASE WHEN t.t_uso ~ 'hotel|hospedaje|apartamentos turisticos' THEN 'Hotelero' END,
    CASE WHEN t.t_uso ~ 'oficinas|terciari|comercial' THEN 'Terciario' END,
    CASE WHEN t.t_uso ~ 'industrial|logistic|naves?' THEN 'Industrial y logístico' END,
    CASE WHEN t.t_uso ~ 'equipamiento|dotacional|educativ|sanitari|deportiv|colegio|centro de salud' THEN 'Dotacional' END,
    CASE WHEN t.t_uso ~ 'fotovoltaic|eolic|subestacion|planta solar|energia renovable' THEN 'Energía' END
  ], NULL) AS usos,
  t.viviendas, t.superficie_m2, t.edificabilidad_m2,
  t.promotor IS NOT NULL AS tiene_promotor,
  t.hito, t.hito_fecha,
  t.inv_id,
  (t.t_titulo !~ 'plazas? de |puestos? de |concurso (general )?de meritos|oferta de empleo|bolsa de (trabajo|empleo)|proceso selectivo|oposicion|pleno (ordinario|extraordinario)|convocatoria (de )?pleno|plantilla|presupuesto|ordenanza fiscal|higiene|limpieza|residuos|ruidos?|tenencia de animales|trafico|mercadillo|venta ambulante|precio publico|tasas? (por|de) |impuesto|padron|subvencion|ayudas? (a|al|para) |becas?|campamento|calendario|fiestas|festejos|recogida de|archivo historico|plan de emergencia|policia local|cementerio|elecciones|mesa de contratacion|natalidad|cambio climatico|accion por el clima|movilidad|igualdad|plan estrategico|plan de accion|plan local de|agenda urbana'
    AND (t.t_titulo ~ 'plan (general|parcial|especial|de ordenacion|de sectorizacion|director|de reforma|de mejora|de actuacion)|pla (general|parcial|especial)|planeamiento|pgou|pgom|pgo |urban|normas subsidiarias|normas urbanisticas|estudio de detalle|reparcel|compensacion|edific|vivienda|habitatge|licencia|obras?|parcela|sector|ambito|suelo|actuacion|calificacion|catalogo|nave|hotel|turistic|industrial|logistic|equipamiento|fotovoltaic|eolic|parque|convenio|ordenacion|modificacion|ape\.|ue[ .-]|sau|plan parcial|plan especial'
      OR t.viviendas IS NOT NULL OR t.edificabilidad_m2 IS NOT NULL)) IS TRUE AS es_urbanismo,
  ((t.viviendas IS NOT NULL OR t.superficie_m2 IS NOT NULL OR t.edificabilidad_m2 IS NOT NULL)::int
    + (t.promotor IS NOT NULL)::int + (t.hito_fecha IS NOT NULL)::int + (t.resumen IS NOT NULL)::int
    + (t.lat_ambito IS NOT NULL)::int) AS completitud,
  left(translate(lower(concat_ws(' ', t.titulo_bruto, t.municipio, t.provincia, t.promotor, t.constructor, t.id, left(t.resumen, 1500))),
    'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc'), 600) AS buscar,
  t.asunto_id,
  1 AS reglas,
  now() AS generado_at
FROM texto t
)
SELECT f.*,
  (f.asunto_id IS NULL OR row_number() OVER (PARTITION BY f.asunto_id
    ORDER BY f.completitud DESC, f.hito_fecha DESC NULLS LAST, f.id) = 1) AS principal
FROM fichas f
$function$;
REVOKE ALL ON FUNCTION homes.radar_plan_calcular(text[]) FROM PUBLIC, anon, authenticated;
