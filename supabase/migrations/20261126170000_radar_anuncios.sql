-- Radar: anuncios de los tablones municipales (homes.anuncio) como operaciones
-- del catálogo, y arreglo del refresco programado.
--
-- Refresco: la tarea de pg_cron arrancaba con el statement_timeout general de
-- la base (2 min) y el SET de la función no amplía un contador ya en marcha,
-- así que homes.refresh_radar_ficha() nunca terminaba. Ahora la tarea fija su
-- propio límite (25 min) y corre 4 veces al día en lugar de 8.
--
-- Anuncios: homes.anuncio es pequeña (~12.000 filas). homes.radar_anuncio guarda
-- solo los útiles para el radar y se rehace al principio de cada refresco
-- (segundos). Selección:
--   * visible_radar = true/false manda sobre todo lo demás;
--   * clases con valor para promoción/construcción, con un filtro de palabras
--     por clase para quitar ruido (casetas de feria, concursos, limpieza…);
--   * de «otros» y «normativa» solo lo que habla de urbanismo;
--   * se descartan los anuncios cuyo título y descripción no dicen nada.
-- Las filas llevan reglas = 3: el siguiente refresco rehace la referencia de
-- cambios sin avisar por la carga inicial.

CREATE TABLE IF NOT EXISTS homes.radar_anuncio (
  id text PRIMARY KEY,                 -- 'anu-' || homes.anuncio.id
  anuncio_id text NOT NULL,
  clase text,
  titulo text NOT NULL,
  titulo_original text,
  resumen text,
  municipio text,
  municipio_slug text NOT NULL,
  provincia text,
  lat double precision,
  lng double precision,
  etapa text NOT NULL,
  instrumento text NOT NULL,
  usos text[] NOT NULL DEFAULT '{}',
  viviendas double precision,
  hito text NOT NULL,
  hito_fecha date,
  fecha_fin date,
  retirado boolean NOT NULL DEFAULT false,
  sede text,
  expediente text,
  procedimiento text,
  categoria text,
  enlace text,
  buscar text NOT NULL,
  completitud integer NOT NULL,
  generado_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS radar_anuncio_fecha ON homes.radar_anuncio (hito_fecha DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS radar_anuncio_municipio ON homes.radar_anuncio (municipio_slug);
REVOKE ALL ON homes.radar_anuncio FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_anuncio TO service_role;

-- Texto sin acentos y en minúsculas.
CREATE OR REPLACE FUNCTION homes.radar_plano(p text)
RETURNS text
LANGUAGE sql
IMMUTABLE
AS $$ SELECT translate(lower(COALESCE(p, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc.'); $$;

-- Un título «informativo»: no es un nombre de fichero, un código o una
-- etiqueta genérica («ANUNCIO BOP», «EDICTO», «Planos NN SS_TR-08»…).
CREATE OR REPLACE FUNCTION homes.radar_texto_util(p text)
RETURNS boolean
LANGUAGE sql
IMMUTABLE
AS $$
  WITH t AS (SELECT btrim(regexp_replace(homes.radar_plano(p), '\s+', ' ', 'g')) AS t)
  SELECT length(t) >= 22
    AND t ~ '[a-z]{4,}.*[a-z]{4,}.*[a-z]{4,}'
    AND t !~ '^(anuncio|edicto|decreto|decret|documento|doc|bando|anexo|planos?|acta|providencia|resolucion|informe|memoria|pliego)s?( (bop|boe|bocm|dogv|bocyl|boja|bopa|web|municipal|publicado|de la convocatoria|tablon( de anuncios)?))?[^a-z]*$'
    AND t !~ '\.(pdf|docx?|odt|zip|jpe?g)\s*$'
    AND t !~ '^[a-z0-9_.\-]{1,30}$'
  FROM t;
$$;

CREATE OR REPLACE FUNCTION homes.refresh_radar_anuncio()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '2min'
AS $$
DECLARE
  v_filas integer;
BEGIN
  DROP TABLE IF EXISTS radar_anuncio_nuevo;
  CREATE TEMP TABLE radar_anuncio_nuevo ON COMMIT DROP AS
  WITH base AS (
    SELECT a.*,
      homes.radar_plano(concat_ws(' ', a.titulo, a.descripcion, a.procedimiento, a.categoria)) AS t,
      homes.radar_texto_util(a.titulo) AS titulo_util,
      homes.radar_texto_util(a.descripcion) AS descripcion_util
    FROM homes.anuncio a
    WHERE a.municipio_slug IS NOT NULL
      AND COALESCE(a.visible_radar, true)
  ),
  urb AS (
    SELECT b.*,
      b.t ~ 'urban|planeamiento|plan (general|parcial|especial)|pgou|pgom|normas subsidiarias|estudio de detalle|reparcel|compensacion|sector|unidad de ejecucion|suelo|parcela|solar|edific|licencia de obra|obra mayor|construccion|vivienda|nave|demolicion|ruina|calificacion|catalogo|evaluacion ambiental|autorizacion ambiental|fotovoltaic|eolic|subestacion|planta (solar|de)|hidrogeno|industrial|logistic|expropiacion|convenio urbanistico|declaracion de interes|actuacion urbanistica|proyecto de actuacion|uso del suelo|suelo (rustico|no urbanizable)'
        AS habla_urbanismo,
      -- Ruido común a todas las clases: personal, fiscalidad, fiestas, formularios, actos internos.
      b.t ~ '\m(bases|plaza|plazas|oposicion|bolsa de (trabajo|empleo)|proceso selectivo|jefe|tecnico/a|curso|cursos|taller(es)? de|padron|tasa|tasas|impuesto|iae|ibi|presupuesto|subvencion|ayudas?|becas?|fiestas?|festej|feria|atracciones|puestos ocasionales|mercadillo|jabali|caza|pastos|cementerio|elecciones|jurado|concurso|sorteo|navide|belen|garantia|mesa de contratacion|acta (de la )?(sesion|mesa)|nombramiento|oferta economica|modelo de|anexo [ivx]+|declaracion responsable \(|calendario|horario|consulta previa|matanzas?|ramas|denominacion de (viales|calles)|callejero)\M'
        AS ruido
    FROM base b
  ),
  sel AS (
    SELECT u.*,
      CASE
        WHEN u.visible_radar THEN true
        WHEN NOT (u.titulo_util OR u.descripcion_util) THEN false
        WHEN u.ruido THEN false
        WHEN u.clase IN ('planeamiento', 'licencia_obra', 'expropiacion', 'vivienda_protegida') THEN true
        WHEN u.clase = 'urbanismo_otro' THEN u.habla_urbanismo OR u.t ~ 'licencia|obra|proyecto|informacion publica'
        WHEN u.clase IN ('ambiental', 'energia') THEN u.t !~ 'reciclaje|incendios forestales|recogida|residuos domesticos|limpieza|poda|plagas|mosquito|ruido|calendario'
          AND u.t ~ 'informacion publica|autorizacion|calificacion|licencia|evaluacion|proyecto|instalacion|planta|declaracion de impacto'
        WHEN u.clase = 'enajenacion_patrimonio' THEN u.t ~ 'enajenacion|subasta|venta|permuta|derecho de superficie|cesion' AND u.t ~ 'parcela|solar|suelo|finca|terreno|inmueble|edificio|vivienda|\mlocal\M|nave|bien(es)? patrimonial|aprovechamiento urbanistico'
          AND u.t !~ 'caseta|feria|kiosco|quiosco|barra|chiringuito|vehicul|cargador|pastos|caza|madera|lena|nicho|sepultura|puesto|mercadillo|fiesta'
        WHEN u.clase IN ('contratacion_licitacion', 'contratacion_adjudicacion') THEN u.t ~ 'licitacion|adjudicacion|contrato|contratacion' AND u.t ~ '\mobras?\M|urbanizacion|construccion|rehabilitacion|reforma (de|del)|ampliacion (de|del)|pavimentacion|edificio|vivienda|nave|demolicion|redaccion (del|de) proyecto|direccion de obra|infraestructura'
          AND u.t !~ 'limpieza|catering|seguro|suministro de (material|combustible|energia)|servicio de (limpieza|comedor|transporte|socorrismo)|festej|espectacul|vehicul'
        WHEN u.clase = 'licencia_actividad' THEN u.t ~ 'licencia (de|municipal de) (actividad|apertura|obra)|calificacion ambiental|informacion publica' AND u.t !~ 'bono|fachadas'
        WHEN u.clase = 'convenio' THEN u.t ~ 'urban|suelo|parcela|planeamiento|gestion|cesion|aprovechamiento|monetizacion'
        WHEN u.clase = 'normativa' THEN u.t ~ 'urban|edificacion|construccion|suelo|plan general|normas subsidiarias|instalaciones? (fotovoltaic|solar)|vivienda|obras?' AND u.t !~ 'fiscal|tasa|precio publico|impuesto'
        WHEN u.clase IN ('otros', 'bando_aviso', 'notificacion') OR u.clase IS NULL THEN u.habla_urbanismo
          AND u.t ~ 'informacion publica|exposicion publica|aprobacion|licencia|proyecto|expediente|solicitud|declaracion|autorizacion'
          AND u.t !~ 'pastos|jurado|elecciones|padron|empleo|plaza|oposicion|bolsa de trabajo|subvencion|festej|fiesta|cementerio|tasa|presupuesto'
        ELSE false
      END AS entra
    FROM urb u
  )
  SELECT
    'anu-' || s.id AS id, s.id AS anuncio_id, s.clase,
    left(CASE
      WHEN s.titulo_util AND NOT (s.descripcion_util AND length(s.titulo) < 45 AND length(s.descripcion) > length(s.titulo) + 20)
        THEN btrim(regexp_replace(s.titulo, '\s+', ' ', 'g'))
      ELSE btrim(regexp_replace(s.descripcion, '\s+', ' ', 'g')) END, 180) AS titulo,
    s.titulo AS titulo_original,
    concat_ws(' ',
      CASE WHEN s.descripcion_util AND homes.radar_plano(s.descripcion) <> homes.radar_plano(s.titulo)
        THEN left(btrim(regexp_replace(s.descripcion, '\s+', ' ', 'g')), 500) || '.' END,
      'Publicado en el tablón de anuncios de ' || COALESCE(m.nombre, s.municipio_slug)
        || COALESCE(' el ' || to_char(s.fecha_publicacion, 'DD/MM/YYYY'), '') || '.',
      CASE WHEN s.expediente IS NOT NULL THEN 'Expediente ' || s.expediente || '.' END
    ) AS resumen,
    COALESCE(m.nombre, initcap(replace(s.municipio_slug, '-', ' '))) AS municipio, s.municipio_slug,
    COALESCE(rp.provincia, m.provincia) AS provincia,
    m.lat, m.lng,
    CASE
      WHEN s.t ~ 'aprobacion definitiva|aprovacio definitiva|aprobado definitivamente|entrada en vigor' THEN 'Aprobado'
      WHEN s.t ~ 'reparcel|compensacion|equidistribucion|expropiacion|programa de actuacion' THEN 'Gestión'
      WHEN s.t ~ 'proyecto de urbanizacion|obras de urbanizacion|recepcion (de (las )?obras|de la urbanizacion|urbanizacion)' THEN 'Urbanización'
      WHEN s.clase = 'licencia_obra' OR s.t ~ 'licencia de obras?|obra mayor|primera ocupacion|demolicion|construccion de|ejecucion de (las )?obras' THEN 'Edificación'
      WHEN s.t ~ 'aprobacion (inicial|provisional)|aprovacio inicial|informacion publica|informacio publica|exposicion publica|avance|evaluacion ambiental|consulta publica|alegaciones|autorizacion ambiental|calificacion ambiental' THEN 'En tramitación'
      WHEN s.clase = 'planeamiento' THEN 'En tramitación'
      ELSE 'Otros trámites'
    END AS etapa,
    CASE
      WHEN s.clase = 'enajenacion_patrimonio' THEN 'Venta de suelo y patrimonio'
      WHEN s.clase = 'contratacion_licitacion' THEN 'Licitación de obra'
      WHEN s.clase = 'contratacion_adjudicacion' THEN 'Adjudicación de obra'
      WHEN s.clase = 'vivienda_protegida' THEN 'Vivienda protegida'
      WHEN s.clase = 'expropiacion' THEN 'Expropiación'
      WHEN s.clase IN ('ambiental', 'energia') THEN 'Evaluación ambiental'
      WHEN s.clase = 'licencia_obra' THEN 'Licencia'
      WHEN s.clase = 'licencia_actividad' THEN 'Licencia de actividad'
      WHEN s.clase = 'convenio' THEN 'Convenio'
      WHEN s.clase = 'normativa' THEN 'Ordenanza'
      WHEN s.t ~ 'estudio de detalle|estudi de detall' THEN 'Estudio de detalle'
      WHEN s.t ~ 'plan parcial|pla parcial' THEN 'Plan parcial'
      WHEN s.t ~ 'plan especial|pla especial' THEN 'Plan especial'
      WHEN s.t ~ 'plan general|pgou|pgom|normas subsidiarias|modificacion puntual' THEN 'Plan general'
      ELSE 'Anuncio municipal'
    END AS instrumento,
    array_remove(ARRAY[
      CASE WHEN s.t ~ 'viviendas?|residencial|habitatges?' THEN 'Residencial' END,
      CASE WHEN s.t ~ 'hotel|hospedaje|apartamentos turisticos' THEN 'Hotelero' END,
      CASE WHEN s.t ~ 'oficinas|terciari|comercial' THEN 'Terciario' END,
      CASE WHEN s.t ~ 'industrial|logistic|\mnaves?\M' THEN 'Industrial y logístico' END,
      CASE WHEN s.t ~ 'equipamiento|dotacional|educativ|sanitari|deportiv|colegio|centro de salud' THEN 'Dotacional' END,
      CASE WHEN s.t ~ 'fotovoltaic|eolic|subestacion|planta solar|energia renovable|hidrogeno' THEN 'Energía' END
    ], NULL) AS usos,
    (regexp_match(s.t, '(\d{1,4})\s*(viviendas|apartamentos|alojamientos)'))[1]::double precision AS viviendas,
    CASE
      WHEN s.retirado_at IS NULL AND s.fecha_fin >= current_date THEN 'Anuncio en exposición hasta el ' || to_char(s.fecha_fin, 'DD/MM/YYYY')
      ELSE 'Anuncio en el tablón municipal'
    END AS hito,
    CASE WHEN s.fecha_publicacion <= current_date THEN s.fecha_publicacion END AS hito_fecha,
    s.fecha_fin, s.retirado_at IS NOT NULL AS retirado,
    s.sede, s.expediente, s.procedimiento, s.categoria, s.url AS enlace,
    homes.radar_plano(concat_ws(' ', s.titulo, s.descripcion, s.expediente, s.procedimiento, m.nombre, 'anuncio tablon')) AS buscar,
    (1 + (s.fecha_publicacion IS NOT NULL)::int + (s.descripcion_util)::int + (s.expediente IS NOT NULL)::int) AS completitud,
    now() AS generado_at
  FROM sel s
  LEFT JOIN homes.municipio m ON m.slug = s.municipio_slug
  LEFT JOIN homes.radar_municipio_provincia rp ON rp.slug = s.municipio_slug
  WHERE s.entra;

  DELETE FROM homes.radar_anuncio r WHERE NOT EXISTS (SELECT 1 FROM radar_anuncio_nuevo n WHERE n.id = r.id);
  INSERT INTO homes.radar_anuncio
  SELECT * FROM radar_anuncio_nuevo
  ON CONFLICT (id) DO UPDATE SET
    clase = EXCLUDED.clase, titulo = EXCLUDED.titulo, titulo_original = EXCLUDED.titulo_original, resumen = EXCLUDED.resumen,
    municipio = EXCLUDED.municipio, provincia = EXCLUDED.provincia, lat = EXCLUDED.lat, lng = EXCLUDED.lng,
    etapa = EXCLUDED.etapa, instrumento = EXCLUDED.instrumento, usos = EXCLUDED.usos, viviendas = EXCLUDED.viviendas,
    hito = EXCLUDED.hito, hito_fecha = EXCLUDED.hito_fecha, fecha_fin = EXCLUDED.fecha_fin, retirado = EXCLUDED.retirado,
    sede = EXCLUDED.sede, expediente = EXCLUDED.expediente, procedimiento = EXCLUDED.procedimiento,
    categoria = EXCLUDED.categoria, enlace = EXCLUDED.enlace, buscar = EXCLUDED.buscar,
    completitud = EXCLUDED.completitud, generado_at = EXCLUDED.generado_at
  WHERE (radar_anuncio.titulo, radar_anuncio.hito, radar_anuncio.hito_fecha, radar_anuncio.etapa, radar_anuncio.retirado, radar_anuncio.resumen)
    IS DISTINCT FROM (EXCLUDED.titulo, EXCLUDED.hito, EXCLUDED.hito_fecha, EXCLUDED.etapa, EXCLUDED.retirado, EXCLUDED.resumen);
  SELECT count(*) INTO v_filas FROM homes.radar_anuncio;
  RETURN jsonb_build_object('anuncios', v_filas);
END;
$$;
REVOKE ALL ON FUNCTION homes.refresh_radar_anuncio() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION homes.refresh_radar_anuncio() TO service_role;

-- Carga de los anuncios antes de cambiar la vista.
SELECT homes.refresh_radar_anuncio();

-- Catálogo = planeamiento + licencias + anuncios.
CREATE OR REPLACE VIEW homes.radar_ficha AS
SELECT p.*, 'planeamiento'::text AS fuente FROM homes.radar_ficha_plan p
UNION ALL
SELECT l.id, l.titulo, 'operacion'::text, l.municipio, l.municipio_slug, l.provincia, l.lat, l.lng,
  l.lat IS NOT NULL, 'Edificación'::text, 'Licencia'::text, l.usos, l.viviendas,
  NULL::double precision, NULL::double precision, l.promotor IS NOT NULL, l.hito, l.hito_fecha,
  NULL::bigint, true, l.completitud, l.buscar, NULL::uuid, 2, l.generado_at, true, 'licencia'::text
FROM homes.radar_licencia l
UNION ALL
SELECT a.id, a.titulo, 'operacion'::text, a.municipio, a.municipio_slug, a.provincia, a.lat, a.lng,
  false, a.etapa, a.instrumento, a.usos, a.viviendas,
  NULL::double precision, NULL::double precision, false, a.hito, a.hito_fecha,
  NULL::bigint, true, a.completitud, a.buscar, NULL::uuid, 3, a.generado_at, true, 'anuncio'::text
FROM homes.radar_anuncio a;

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
  PERFORM homes.refresh_radar_anuncio();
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

-- Tarjeta: planeamiento, licencias y anuncios.
CREATE OR REPLACE FUNCTION homes.radar_tarjeta(f homes.radar_ficha)
RETURNS jsonb
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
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

-- Ficha completa: los anuncios tienen como trámites la publicación y el fin de exposición.
CREATE OR REPLACE FUNCTION homes.radar_detalle(p_id text)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '20s'
AS $$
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

-- Refresco 4 veces al día con su propio límite de tiempo.
DO $cron$
BEGIN
  PERFORM cron.unschedule('refresh-radar-ficha');
  PERFORM cron.schedule('refresh-radar-ficha', '41 0,6,12,18 * * *',
    'SET statement_timeout = ''25min''; SELECT homes.refresh_radar_ficha()');
EXCEPTION WHEN OTHERS THEN
  RAISE WARNING 'radar cron not rescheduled: %', SQLERRM;
END
$cron$;
