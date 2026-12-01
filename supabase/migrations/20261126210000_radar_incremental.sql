-- Radar incremental: el refresco recalcula solo los proyectos que cambiaron.
--
-- Antes, cada refresco recalculaba las 86.000 fichas de planeamiento (vista
-- materializada, ~3,5 min de CPU) y comparaba todo el catálogo. Ahora:
--   * homes.radar_cola: identificadores de proyectos pendientes de recalcular.
--     La llenan disparadores por sentencia (no por fila) en proyecto,
--     proyecto_tramite, proyecto_investigacion_actual, proyecto_investigacion,
--     proyecto_dato_extra y asunto. En las modificaciones de proyecto y
--     proyecto_tramite solo se encola si cambian columnas que usa el radar
--     (una carga que solo toca, p. ej., sigma_synced_at no genera trabajo).
--     Un error en el disparador solo emite un aviso: nunca hace fallar una carga.
--   * homes.radar_ficha_plan pasa de vista materializada a tabla.
--     homes.radar_plan_calcular(ids) es la misma derivación limitada a esos
--     proyectos (y a los que comparten asunto, para la marca `principal`).
--   * homes.radar_refrescar(): vacía la cola, recalcula esos proyectos,
--     rehace los anuncios (pequeña), sincroniza la tabla compacta solo para lo
--     recalculado + licencias/anuncios, y genera avisos solo de lo que cambió.
--   * homes.radar_refrescar_todo(): recálculo completo manual (caro; solo si
--     cambian las reglas de derivación).
-- También afina el filtro de anuncios (más ruido fuera y sin duplicados).

-- 1. Anuncios: filtro afinado.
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
    AND t ~ '\s'                       -- sin espacios = nombre de fichero o código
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
      b.t ~ '\m(bases|plaza|plazas|oposicion|bolsa de (trabajo|empleo)|proceso selectivo|jefe|tecnico/a|curso|cursos|taller(es)? de|padron|tasa|tasas|impuesto|iae|ibi|presupuesto|subvencion|ayudas?|becas?|fiestas?|festej|feria|atracciones|puestos ocasionales|mercadillo|jabali|caza|pastos|cementerio|elecciones|jurado|concurso|sorteo|navide|belen|garantia|mesa de contratacion|acta (de la )?(sesion|mesa)|nombramiento|oferta economica|modelo de|anexo [ivx]+|declaracion responsable \(|calendario|horario|consulta previa|matanzas?|ramas|denominacion de (viales|calles)|callejero|relacion de puestos|rpt|residuos?|vehiculos abandonados|notificacion infructuosa|proteccion de la legalidad|anuncio de notificacion)\M'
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
          AND u.t !~ 'caseta|feria|kiosco|quiosco|barra|chiringuito|vehicul|cargador|pastos|caza|madera|lena|nicho|sepultura|puesto|mercadillo|fiesta|cubierta|fotovoltaic|energetic|placas'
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
  ),
  unicos AS (
    SELECT x.*, row_number() OVER (PARTITION BY x.municipio_slug, x.fecha_publicacion,
      left(homes.radar_plano(COALESCE(NULLIF(x.descripcion, ''), x.titulo)), 160) ORDER BY x.id) AS rn
    FROM sel x WHERE x.entra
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
  FROM unicos s
  LEFT JOIN homes.municipio m ON m.slug = s.municipio_slug
  LEFT JOIN homes.radar_municipio_provincia rp ON rp.slug = s.municipio_slug
  WHERE s.rn = 1;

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

-- 2. Planeamiento: de vista materializada a tabla (buscar recortado a 600).
CREATE TABLE homes.radar_ficha_plan_t AS
SELECT id, titulo, clase, municipio, municipio_slug, provincia, lat, lng, ubicacion_exacta, etapa, instrumento, usos, viviendas, superficie_m2, edificabilidad_m2, tiene_promotor, hito, hito_fecha, inv_id, es_urbanismo, completitud, left(buscar, 600) AS buscar, asunto_id, reglas, generado_at, principal
FROM homes.radar_ficha_plan;
ALTER TABLE homes.radar_ficha_plan_t ADD PRIMARY KEY (id);
CREATE INDEX radar_ficha_plan_asunto ON homes.radar_ficha_plan_t (asunto_id) WHERE asunto_id IS NOT NULL;

CREATE OR REPLACE VIEW homes.radar_ficha AS
SELECT p.*, 'planeamiento'::text AS fuente FROM homes.radar_ficha_plan_t p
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

DROP MATERIALIZED VIEW homes.radar_ficha_plan;
ALTER TABLE homes.radar_ficha_plan_t RENAME TO radar_ficha_plan;
REVOKE ALL ON homes.radar_ficha_plan FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_ficha_plan TO service_role;

-- Derivación de las fichas de unos proyectos (misma lógica que la vista original).
CREATE OR REPLACE FUNCTION homes.radar_plan_calcular(p_ids text[])
RETURNS SETOF homes.radar_ficha_plan
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $calc$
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
  COALESCE(t.lat_ambito, t.lat_municipio) AS lat,
  COALESCE(t.lng_ambito, t.lng_municipio) AS lng,
  t.lat_ambito IS NOT NULL AS ubicacion_exacta,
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
$calc$;
REVOKE ALL ON FUNCTION homes.radar_plan_calcular(text[]) FROM PUBLIC, anon, authenticated;

-- 3. Cola de proyectos cambiados y disparadores.
CREATE TABLE IF NOT EXISTS homes.radar_cola (
  proyecto_id text PRIMARY KEY,
  encolado_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON homes.radar_cola FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_cola TO service_role;

CREATE OR REPLACE FUNCTION homes.radar_cola_encolar()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $trg$
BEGIN
  BEGIN
    IF TG_TABLE_NAME = 'proyecto' AND TG_OP = 'UPDATE' THEN
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT n.id FROM cambios n JOIN antes o ON o.id = n.id
      WHERE (o.denominacion, o.bocm_title, o.municipio, o.municipio_slug, o.lat, o.lng, o.centroid_lat, o.centroid_lng, o.tipo_figura, o.figura_codigo, o.tipo_legal, o.fase_normalizada, o.enlace, o.visor_url, o.bocm_pdf_url, o.bocm_promotor, o.fecha_aprob, o.bocm_pub_date) IS DISTINCT FROM (n.denominacion, n.bocm_title, n.municipio, n.municipio_slug, n.lat, n.lng, n.centroid_lat, n.centroid_lng, n.tipo_figura, n.figura_codigo, n.tipo_legal, n.fase_normalizada, n.enlace, n.visor_url, n.bocm_pdf_url, n.bocm_promotor, n.fecha_aprob, n.bocm_pub_date)
      ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'proyecto' THEN
      INSERT INTO homes.radar_cola (proyecto_id) SELECT DISTINCT id FROM cambios WHERE id IS NOT NULL ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'proyecto_tramite' AND TG_OP = 'UPDATE' THEN
      -- Solo si cambian fecha, trámite u orden (lo que usa la ficha).
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT d.proyecto_id FROM (
        (SELECT proyecto_id, fecha, tramite, orden FROM cambios EXCEPT ALL SELECT proyecto_id, fecha, tramite, orden FROM antes)
        UNION ALL
        (SELECT proyecto_id, fecha, tramite, orden FROM antes EXCEPT ALL SELECT proyecto_id, fecha, tramite, orden FROM cambios)
      ) d WHERE d.proyecto_id IS NOT NULL
      ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME IN ('proyecto_tramite', 'proyecto_investigacion_actual') THEN
      INSERT INTO homes.radar_cola (proyecto_id) SELECT DISTINCT proyecto_id FROM cambios WHERE proyecto_id IS NOT NULL ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'proyecto_investigacion' THEN
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT a.proyecto_id FROM homes.proyecto_investigacion_actual a JOIN cambios c ON c.id = a.investigacion_id
      ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'proyecto_dato_extra' THEN
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT a.proyecto_id FROM homes.proyecto_investigacion_actual a
      WHERE a.investigacion_id IN (SELECT DISTINCT investigacion_id FROM cambios)
      ON CONFLICT DO NOTHING;
    ELSIF TG_TABLE_NAME = 'asunto' THEN
      INSERT INTO homes.radar_cola (proyecto_id)
      SELECT DISTINCT a.proyecto_id FROM homes.proyecto_investigacion_actual a
      JOIN homes.proyecto_investigacion i ON i.id = a.investigacion_id
      WHERE i.asunto_id IN (SELECT id FROM cambios)
      ON CONFLICT DO NOTHING;
    END IF;
  EXCEPTION WHEN OTHERS THEN
    RAISE WARNING 'radar_cola_encolar (%, %): %', TG_TABLE_NAME, TG_OP, SQLERRM;
  END;
  RETURN NULL;
END;
$trg$;

DROP TRIGGER IF EXISTS radar_cola_ins ON homes.proyecto;
CREATE TRIGGER radar_cola_ins AFTER INSERT ON homes.proyecto REFERENCING NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_upd ON homes.proyecto;
CREATE TRIGGER radar_cola_upd AFTER UPDATE ON homes.proyecto REFERENCING OLD TABLE AS antes NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_del ON homes.proyecto;
CREATE TRIGGER radar_cola_del AFTER DELETE ON homes.proyecto REFERENCING OLD TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();

DROP TRIGGER IF EXISTS radar_cola_ins ON homes.proyecto_tramite;
CREATE TRIGGER radar_cola_ins AFTER INSERT ON homes.proyecto_tramite REFERENCING NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_upd ON homes.proyecto_tramite;
CREATE TRIGGER radar_cola_upd AFTER UPDATE ON homes.proyecto_tramite REFERENCING OLD TABLE AS antes NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_del ON homes.proyecto_tramite;
CREATE TRIGGER radar_cola_del AFTER DELETE ON homes.proyecto_tramite REFERENCING OLD TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();

DROP TRIGGER IF EXISTS radar_cola_ins ON homes.proyecto_investigacion_actual;
CREATE TRIGGER radar_cola_ins AFTER INSERT ON homes.proyecto_investigacion_actual REFERENCING NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_upd ON homes.proyecto_investigacion_actual;
CREATE TRIGGER radar_cola_upd AFTER UPDATE ON homes.proyecto_investigacion_actual REFERENCING OLD TABLE AS antes NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_del ON homes.proyecto_investigacion_actual;
CREATE TRIGGER radar_cola_del AFTER DELETE ON homes.proyecto_investigacion_actual REFERENCING OLD TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();

DROP TRIGGER IF EXISTS radar_cola_ins ON homes.proyecto_investigacion;
CREATE TRIGGER radar_cola_ins AFTER INSERT ON homes.proyecto_investigacion REFERENCING NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_upd ON homes.proyecto_investigacion;
CREATE TRIGGER radar_cola_upd AFTER UPDATE ON homes.proyecto_investigacion REFERENCING OLD TABLE AS antes NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_del ON homes.proyecto_investigacion;
CREATE TRIGGER radar_cola_del AFTER DELETE ON homes.proyecto_investigacion REFERENCING OLD TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();

DROP TRIGGER IF EXISTS radar_cola_ins ON homes.proyecto_dato_extra;
CREATE TRIGGER radar_cola_ins AFTER INSERT ON homes.proyecto_dato_extra REFERENCING NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_upd ON homes.proyecto_dato_extra;
CREATE TRIGGER radar_cola_upd AFTER UPDATE ON homes.proyecto_dato_extra REFERENCING OLD TABLE AS antes NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_del ON homes.proyecto_dato_extra;
CREATE TRIGGER radar_cola_del AFTER DELETE ON homes.proyecto_dato_extra REFERENCING OLD TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();

DROP TRIGGER IF EXISTS radar_cola_ins ON homes.asunto;
CREATE TRIGGER radar_cola_ins AFTER INSERT ON homes.asunto REFERENCING NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_upd ON homes.asunto;
CREATE TRIGGER radar_cola_upd AFTER UPDATE ON homes.asunto REFERENCING OLD TABLE AS antes NEW TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();
DROP TRIGGER IF EXISTS radar_cola_del ON homes.asunto;
CREATE TRIGGER radar_cola_del AFTER DELETE ON homes.asunto REFERENCING OLD TABLE AS cambios FOR EACH STATEMENT EXECUTE FUNCTION homes.radar_cola_encolar();

-- 4. Recalcular los proyectos de la cola (y los que comparten asunto con ellos).
CREATE OR REPLACE FUNCTION homes.radar_plan_actualizar(p_todo boolean DEFAULT false)
RETURNS text[]
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_ids text[];
BEGIN
  IF p_todo THEN
    DELETE FROM homes.radar_cola;
    SELECT array_agg(id) INTO v_ids FROM homes.proyecto;
  ELSE
    WITH t AS (DELETE FROM homes.radar_cola RETURNING proyecto_id) SELECT array_agg(proyecto_id) INTO v_ids FROM t;
    IF v_ids IS NULL THEN RETURN '{}'::text[]; END IF;
    -- `principal` se decide entre las fichas del mismo asunto: recalcular el grupo entero.
    SELECT array_agg(DISTINCT x) INTO v_ids FROM (
      SELECT unnest(v_ids) AS x
      UNION
      SELECT p.id FROM homes.radar_ficha_plan p
      WHERE p.asunto_id IN (
        SELECT asunto_id FROM homes.radar_ficha_plan WHERE id = ANY (v_ids) AND asunto_id IS NOT NULL
        UNION
        SELECT i.asunto_id FROM homes.proyecto_investigacion_actual a
        JOIN homes.proyecto_investigacion i ON i.id = a.investigacion_id
        WHERE a.proyecto_id = ANY (v_ids) AND i.asunto_id IS NOT NULL)
    ) s;
  END IF;

  DROP TABLE IF EXISTS radar_plan_nuevo;
  CREATE TEMP TABLE radar_plan_nuevo ON COMMIT DROP AS SELECT * FROM homes.radar_plan_calcular(v_ids);

  DELETE FROM homes.radar_ficha_plan p
  WHERE p.id = ANY (v_ids) AND NOT EXISTS (SELECT 1 FROM radar_plan_nuevo n WHERE n.id = p.id);

  INSERT INTO homes.radar_ficha_plan AS p SELECT * FROM radar_plan_nuevo
  ON CONFLICT (id) DO UPDATE SET
    titulo = EXCLUDED.titulo,
    clase = EXCLUDED.clase,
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
    superficie_m2 = EXCLUDED.superficie_m2,
    edificabilidad_m2 = EXCLUDED.edificabilidad_m2,
    tiene_promotor = EXCLUDED.tiene_promotor,
    hito = EXCLUDED.hito,
    hito_fecha = EXCLUDED.hito_fecha,
    inv_id = EXCLUDED.inv_id,
    es_urbanismo = EXCLUDED.es_urbanismo,
    completitud = EXCLUDED.completitud,
    buscar = EXCLUDED.buscar,
    asunto_id = EXCLUDED.asunto_id,
    reglas = EXCLUDED.reglas,
    generado_at = EXCLUDED.generado_at,
    principal = EXCLUDED.principal
  WHERE (p.titulo, p.clase, p.municipio, p.municipio_slug, p.provincia, p.lat, p.lng, p.ubicacion_exacta, p.etapa, p.instrumento, p.usos, p.viviendas, p.superficie_m2, p.edificabilidad_m2, p.tiene_promotor, p.hito, p.hito_fecha, p.inv_id, p.es_urbanismo, p.completitud, p.buscar, p.asunto_id, p.reglas, p.principal) IS DISTINCT FROM (EXCLUDED.titulo, EXCLUDED.clase, EXCLUDED.municipio, EXCLUDED.municipio_slug, EXCLUDED.provincia, EXCLUDED.lat, EXCLUDED.lng, EXCLUDED.ubicacion_exacta, EXCLUDED.etapa, EXCLUDED.instrumento, EXCLUDED.usos, EXCLUDED.viviendas, EXCLUDED.superficie_m2, EXCLUDED.edificabilidad_m2, EXCLUDED.tiene_promotor, EXCLUDED.hito, EXCLUDED.hito_fecha, EXCLUDED.inv_id, EXCLUDED.es_urbanismo, EXCLUDED.completitud, EXCLUDED.buscar, EXCLUDED.asunto_id, EXCLUDED.reglas, EXCLUDED.principal);

  RETURN v_ids;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_plan_actualizar(boolean) FROM PUBLIC, anon, authenticated;

-- 5. Avisos: solo de las fichas que cambiaron.
CREATE OR REPLACE FUNCTION homes.radar_eventos(p_ids text[])
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_eventos integer := 0;
  v_recientes date := current_date - 90;
BEGIN
  -- Sin referencia (primera vez): fijarla sin avisar.
  IF NOT EXISTS (SELECT 1 FROM homes.radar_estado LIMIT 1) THEN
    INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
    SELECT id, reglas, etapa, hito, hito_fecha, viviendas, GREATEST(superficie_m2, edificabilidad_m2), tiene_promotor
    FROM homes.radar_ficha WHERE es_urbanismo AND clase = 'operacion' AND principal;
    RETURN 0;
  END IF;
  IF p_ids IS NULL OR cardinality(p_ids) = 0 THEN RETURN 0; END IF;

  DROP TABLE IF EXISTS radar_actual;
  CREATE TEMP TABLE radar_actual ON COMMIT DROP AS
  SELECT id AS proyecto_id, reglas, etapa, hito, hito_fecha, viviendas,
    GREATEST(superficie_m2, edificabilidad_m2) AS superficie_m2, tiene_promotor
  FROM homes.radar_ficha
  WHERE id = ANY (p_ids) AND es_urbanismo AND clase = 'operacion' AND principal;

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
  SELECT proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor FROM radar_actual
  ON CONFLICT (proyecto_id) DO UPDATE SET
    etapa = EXCLUDED.etapa, hito = EXCLUDED.hito, hito_fecha = EXCLUDED.hito_fecha,
    viviendas = EXCLUDED.viviendas, superficie_m2 = EXCLUDED.superficie_m2,
    tiene_promotor = EXCLUDED.tiene_promotor, visto_at = now()
  WHERE (s.etapa, s.hito, s.hito_fecha, s.viviendas, s.superficie_m2, s.tiene_promotor)
    IS DISTINCT FROM (EXCLUDED.etapa, EXCLUDED.hito, EXCLUDED.hito_fecha, EXCLUDED.viviendas, EXCLUDED.superficie_m2, EXCLUDED.tiene_promotor);
  RETURN v_eventos;
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_eventos(text[]) FROM PUBLIC, anon, authenticated;

-- 6. Tabla compacta: solo lo recalculado de planeamiento + licencias y anuncios (pequeñas).
DROP FUNCTION IF EXISTS homes.radar_indice_sincronizar();
CREATE OR REPLACE FUNCTION homes.radar_indice_sincronizar(p_plan_ids text[], p_fuentes text[] DEFAULT ARRAY['licencia', 'anuncio'])
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_ids text[] := COALESCE(p_plan_ids, '{}');
  v_cambiadas text[];
  v_borradas text[];
  v_eventos integer;
BEGIN
  DROP TABLE IF EXISTS radar_indice_nuevo;
  CREATE TEMP TABLE radar_indice_nuevo ON COMMIT DROP AS
  SELECT f.id, f.fuente, (f.es_urbanismo AND f.clase = 'operacion' AND f.principal) IS TRUE AS operacion,
    f.titulo, f.municipio, f.municipio_slug, f.provincia, f.lat, f.lng, COALESCE(f.ubicacion_exacta, false) AS ubicacion_exacta,
    f.etapa, f.instrumento, COALESCE(f.usos, '{}') AS usos, f.viviendas,
    GREATEST(f.superficie_m2, f.edificabilidad_m2) AS sup_max, COALESCE(f.tiene_promotor, false) AS tiene_promotor,
    f.hito_fecha, COALESCE(f.completitud, 0) AS completitud, left(COALESCE(f.buscar, ''), 600) AS buscar
  FROM homes.radar_ficha f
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
    buscar = EXCLUDED.buscar
    WHERE (i.fuente, i.operacion, i.titulo, i.municipio, i.municipio_slug, i.provincia, i.lat, i.lng, i.ubicacion_exacta, i.etapa, i.instrumento, i.usos, i.viviendas, i.sup_max, i.tiene_promotor, i.hito_fecha, i.completitud, i.buscar) IS DISTINCT FROM (EXCLUDED.fuente, EXCLUDED.operacion, EXCLUDED.titulo, EXCLUDED.municipio, EXCLUDED.municipio_slug, EXCLUDED.provincia, EXCLUDED.lat, EXCLUDED.lng, EXCLUDED.ubicacion_exacta, EXCLUDED.etapa, EXCLUDED.instrumento, EXCLUDED.usos, EXCLUDED.viviendas, EXCLUDED.sup_max, EXCLUDED.tiene_promotor, EXCLUDED.hito_fecha, EXCLUDED.completitud, EXCLUDED.buscar)
    RETURNING i.id)
  SELECT array_agg(id) INTO v_cambiadas FROM w;

  v_eventos := homes.radar_eventos(v_cambiadas);

  IF v_cambiadas IS NOT NULL OR v_borradas IS NOT NULL OR NOT EXISTS (SELECT 1 FROM homes.radar_cache WHERE clave = 'opciones') THEN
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
  END IF;

  RETURN jsonb_build_object('recalculadas', cardinality(v_ids), 'cambiadas', COALESCE(cardinality(v_cambiadas), 0),
    'borradas', COALESCE(cardinality(v_borradas), 0), 'eventos', v_eventos);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_indice_sincronizar(text[], text[]) FROM PUBLIC, anon, authenticated;

-- 7. Refresco (programado) y refresco completo (manual).
CREATE OR REPLACE FUNCTION homes.radar_refrescar()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_ids text[];
BEGIN
  v_ids := homes.radar_plan_actualizar(false);
  PERFORM homes.refresh_radar_anuncio();
  RETURN homes.radar_indice_sincronizar(v_ids, ARRAY['anuncio']);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_refrescar() FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_refrescar_todo()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$
DECLARE
  v_ids text[];
BEGIN
  v_ids := homes.radar_plan_actualizar(true);
  PERFORM homes.refresh_radar_anuncio();
  RETURN homes.radar_indice_sincronizar(v_ids);
END;
$$;
REVOKE ALL ON FUNCTION homes.radar_refrescar_todo() FROM PUBLIC, anon, authenticated;

-- Nombre antiguo, por compatibilidad.
CREATE OR REPLACE FUNCTION homes.refresh_radar_ficha()
RETURNS jsonb
LANGUAGE sql
SECURITY DEFINER
SET search_path = homes, pg_catalog
AS $$ SELECT homes.radar_refrescar(); $$;
REVOKE ALL ON FUNCTION homes.refresh_radar_ficha() FROM PUBLIC, anon, authenticated;

-- 8. Tareas (siguen pausadas): el refresco incremental es barato y puede ir cada hora.
DO $cron$
BEGIN
  PERFORM cron.alter_job(jobid, schedule := '41 * * * *',
    command := 'SET statement_timeout = ''10min''; SELECT homes.radar_refrescar()')
  FROM cron.job WHERE jobname = 'refresh-radar-ficha';
  PERFORM cron.alter_job(jobid,
    command := 'SET statement_timeout = ''10min''; SELECT homes.refresh_radar_licencia(); SELECT homes.radar_indice_sincronizar(''{}''::text[], ARRAY[''licencia''])')
  FROM cron.job WHERE jobname = 'refresh-radar-licencia';
EXCEPTION WHEN OTHERS THEN
  RAISE WARNING 'radar cron not updated: %', SQLERRM;
END
$cron$;

-- 9. Lo que cambió desde el último refresco completo (hoy, 16:07 UTC) entra en la cola.
INSERT INTO homes.radar_cola (proyecto_id)
SELECT DISTINCT a.proyecto_id FROM homes.proyecto_investigacion_actual a
JOIN homes.proyecto_investigacion i ON i.id = a.investigacion_id
WHERE i.investigado_at >= timestamptz '2026-11-26 16:00+00'
ON CONFLICT DO NOTHING;
INSERT INTO homes.radar_cola (proyecto_id)
SELECT DISTINCT t.proyecto_id FROM homes.proyecto_tramite t
WHERE t.fetched_at >= timestamptz '2026-11-26 16:00+00'
ON CONFLICT DO NOTHING;

-- 10. Avisos de anuncios: la limpieza de duplicados no debe avisar.
ANALYZE homes.radar_ficha_plan;
